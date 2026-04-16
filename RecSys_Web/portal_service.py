from __future__ import annotations

import json
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from typing import Any, Dict, List, Optional

import feedparser
import requests
from werkzeug.security import check_password_hash, generate_password_hash

from portal_db import (
    CompatConnection,
    CompatRow,
    create_mysql_connection,
    create_sqlite_connection,
    ensure_mysql_database,
    resolve_backend,
)
from translation_service import TranslationService


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_now_iso() -> str:
    return _utc_now().isoformat()


def _parse_iso_datetime(value: Any) -> Optional[datetime]:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _normalize_whitespace(text: Any) -> str:
    text = str(text or "")
    return re.sub(r"\s+", " ", text).strip()


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        if value is None:
            return int(default)
        text = str(value).strip()
        if not text:
            return int(default)
        return int(float(text))
    except Exception:
        return int(default)


def _normalize_rich_text(text: Any, *, max_len: int = 12000) -> str:
    raw = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    raw = re.sub(r"[ \t]+\n", "\n", raw)
    raw = re.sub(r"\n{4,}", "\n\n\n", raw)
    raw = raw.strip()
    if len(raw) > max_len:
        raw = raw[:max_len].rstrip()
    return raw


def _normalize_article_text(text: Any, *, max_len: int = 16000) -> str:
    raw = str(text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    raw = re.sub(r"[ \t]+\n", "\n", raw)
    raw = re.sub(r"\n[ \t]+", "\n", raw)
    raw = re.sub(r"[ \t]{2,}", " ", raw)
    raw = re.sub(r"(?m)^[ \t]*(?:[-•·・]\s*){2,}", "• ", raw)
    raw = re.sub(r"(?m)^[ \t]*(?:[-•·・]\s*)+$", "", raw)
    raw = re.sub(r"\n{3,}", "\n\n", raw)
    raw = raw.strip()
    if len(raw) > max_len:
        raw = raw[:max_len].rstrip()
    return raw


def _strip_tags_preserve_breaks(html: Any) -> str:
    source = str(html or "")
    source = re.sub(r"<script[\s\S]*?</script>", " ", source, flags=re.I)
    source = re.sub(r"<style[\s\S]*?</style>", " ", source, flags=re.I)
    source = re.sub(r"<noscript[\s\S]*?</noscript>", " ", source, flags=re.I)
    source = re.sub(r"<br\s*/?>", "\n", source, flags=re.I)
    source = re.sub(r"</(p|div|article|section|li|h[1-6]|tr|blockquote)>", "\n", source, flags=re.I)
    source = re.sub(r"<li[^>]*>", "- ", source, flags=re.I)
    source = re.sub(r"<[^>]+>", " ", source)
    source = unescape(source)
    # Some feeds escape HTML tags (&lt;img ...&gt;); strip again after unescape.
    source = re.sub(r"<[^>]+>", " ", source)
    return _normalize_article_text(source, max_len=20000)


def _strip_tags(html: Any) -> str:
    text = re.sub(r"<[^>]+>", " ", str(html or ""))
    return _normalize_whitespace(unescape(text))


def _domain_of(url: Any) -> str:
    try:
        parsed = urllib.parse.urlparse(str(url or "").strip())
        return (parsed.netloc or "").lower()
    except Exception:
        return ""


def _request_proxies() -> Optional[Dict[str, str]]:
    http_proxy = _normalize_whitespace(
        os.environ.get("NEWS_HTTP_PROXY")
        or os.environ.get("HTTP_PROXY")
        or os.environ.get("http_proxy")
    )
    https_proxy = _normalize_whitespace(
        os.environ.get("NEWS_HTTPS_PROXY")
        or os.environ.get("HTTPS_PROXY")
        or os.environ.get("https_proxy")
        or http_proxy
    )
    proxies: Dict[str, str] = {}
    if http_proxy:
        proxies["http"] = http_proxy
    if https_proxy:
        proxies["https"] = https_proxy
    return proxies or None


def _looks_like_proxy_failure(exc: Exception) -> bool:
    msg = str(exc or "").lower()
    if not msg:
        return False
    if "proxyerror" in msg:
        return True
    if "unable to connect to proxy" in msg:
        return True
    if "127.0.0.1" in msg and "7890" in msg:
        return True
    if "localhost" in msg and "proxy" in msg:
        return True
    return False


def _normalize_source_lang(value: Any) -> str:
    code = str(value or "").strip().lower()
    if code in {"zh", "ja", "en"}:
        return code
    return "zh"


def _source_lang_label(code: Any) -> str:
    normalized = _normalize_source_lang(code)
    if normalized == "ja":
        return "日文"
    if normalized == "en":
        return "英文"
    return "中文"


def _infer_source_lang(source_name: Any, base_url: Any) -> str:
    name = str(source_name or "").strip().lower()
    url = str(base_url or "").strip().lower()
    domain = _domain_of(url)
    if re.search(r"[\u3040-\u30ff]", str(source_name or "")):
        return "ja"
    if re.search(r"[\u4e00-\u9fff]", str(source_name or "")):
        return "zh"
    if domain.endswith(".jp") or any(key in domain for key in ("animeanime.jp", "animatetimes.com", "mantan-web.jp", "pashplus.jp")):
        return "ja"
    if domain.endswith(".tw") or domain.endswith(".hk") or domain.endswith(".cn") or any(
        key in domain for key in ("gamer.com.tw", "chuapp.com", "cxacg.com", "hotacg.com", "yimoe.cc")
    ):
        return "zh"
    if re.search(r"(english|global|international|news)", name):
        return "en"
    return "en"


def _parse_news_datetime(value: Any) -> Optional[datetime]:
    text = str(value or "").strip()
    if not text:
        return None
    dt = _parse_iso_datetime(text)
    if dt:
        return dt
    try:
        dt2 = parsedate_to_datetime(text)
        if dt2:
            if dt2.tzinfo is None:
                dt2 = dt2.replace(tzinfo=timezone.utc)
            return dt2
    except Exception:
        pass
    for fmt in ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y.%m.%d %H:%M:%S", "%Y.%m.%d"):
        try:
            tmp = datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
            return tmp
        except Exception:
            continue
    m = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})(?:\s+(\d{1,2}):(\d{1,2}))?", text)
    if m:
        month = int(m.group(1))
        day = int(m.group(2))
        hour = int(m.group(3) or 0)
        minute = int(m.group(4) or 0)
        now = _utc_now()
        try:
            return datetime(now.year, month, day, hour, minute, tzinfo=timezone.utc)
        except Exception:
            return None
    return None


def _normalize_published_at(value: Any) -> str:
    dt = _parse_news_datetime(value)
    if dt:
        return dt.astimezone(timezone.utc).isoformat()
    raw = _normalize_whitespace(value)
    return raw or _utc_now_iso()


def _safe_excerpt(text: Any, limit: int = 140) -> str:
    text = _normalize_whitespace(text)
    if len(text) <= limit:
        return text
    return f"{text[: limit - 1].rstrip()}..."


def _looks_like_utility_page(title: Any, url: Any) -> bool:
    title_lower = _normalize_whitespace(title).lower()
    path_lower = ""
    try:
        parsed = urllib.parse.urlparse(str(url or "").strip())
        path_lower = (parsed.path or "").lower()
    except Exception:
        path_lower = ""
    if re.search(
        r"(privacy\s*policy|cookie\s*policy|terms(?:\s+of\s+service)?|about\s+us|contact\s+us|sitemap|faq|rss|プライバシーポリシー|クッキーポリシー|利用規約|お問い合わせ|よくあるご質問|隐私政策|用户协议|联系我们)",
        title_lower,
        flags=re.I,
    ):
        return True
    if re.search(
        r"(^|/)(privacy|cookie|terms|about|contact|sitemap|faq|login|signup|register|account)(/|$)",
        path_lower,
        flags=re.I,
    ):
        return True
    return False


def _derive_anchor_title(title_html: Any, anchor_open: Any = "", block_html: Any = "") -> str:
    title = _strip_tags(title_html)
    if len(title) < 6:
        for attr in ("aria-label", "title", "data-title"):
            attr_match = re.search(rf'{attr}\s*=\s*["\']([^"\']+)["\']', str(anchor_open or ""), flags=re.I)
            if attr_match:
                title = _strip_tags(attr_match.group(1))
                if len(title) >= 6:
                    break
    if len(title) < 6:
        img_alt = re.search(
            r"<img[^>]+alt\s*=\s*['\"]([^'\"]{3,260})['\"]",
            str(title_html or ""),
            flags=re.I,
        )
        if img_alt:
            title = _strip_tags(img_alt.group(1))
    lookup_scope = f"{str(title_html or '')}\n{str(block_html or '')}"
    if (len(title) < 6 or len(title) > 110) and lookup_scope.strip():
        for pattern in (
            r"<h[1-4][^>]*>([\s\S]*?)</h[1-4]>",
            r"<p[^>]+class=[\"'][^\"']*(?:title|heading|ttl)[^\"']*[\"'][^>]*>([\s\S]*?)</p>",
            r"<div[^>]+class=[\"'][^\"']*(?:title|heading|ttl)[^\"']*[\"'][^>]*>([\s\S]*?)</div>",
        ):
            heading_match = re.search(pattern, lookup_scope, flags=re.I)
            if heading_match:
                heading_text = _strip_tags(heading_match.group(1))
                if len(heading_text) >= 6:
                    title = heading_text
                    break
    title = re.sub(r"^\s*(?:pick\s*up|pickup|pr|ad)\s*", "", _normalize_whitespace(title), flags=re.I)
    if len(title) > 220:
        shortened = re.split(
            r"\s(?=\d{4}[/-]|\d{1,2}月\d{1,2}日|\d{1,2}/\d{1,2})",
            title,
            maxsplit=1,
            flags=re.I,
        )[0].strip()
        if len(shortened) >= 6:
            title = shortened
    if len(title) > 220:
        title = title[:220].rstrip(" -|·•:：")
    return title


def _looks_like_polluted_article_text(text: Any, domain: Any = "") -> bool:
    text_raw = str(text or "")
    if not text_raw:
        return False
    text_norm = _normalize_whitespace(text_raw)
    if not text_norm:
        return False
    text_lower = text_norm.casefold()
    domain_lower = _normalize_whitespace(domain).lower()

    common_markers = (
        "recent comments",
        "related news",
        "trending tags",
        "search news",
        "rss feed",
        "猜你喜歡",
        "延伸報導",
        "推薦閱讀",
        "相关文章",
    )
    if sum(1 for marker in common_markers if marker in text_lower) >= 2:
        return True

    if "myanimelist.net" in domain_lower:
        mal_markers = (
            "recent comments",
            "related news",
            "trending tags",
            "search news",
            "spring 20",
            "summer 20",
            "new anime",
        )
        if any(marker in text_lower for marker in mal_markers):
            return True

    if "mantan-web.jp" in domain_lower:
        mantan_markers = (
            "あなたにオススメ",
            "関連記事",
            "アニメ 最新記事",
            "アニメ　アーカイブ",
            "maidig tv",
            "maidigitv",
            "写真を見る",
        )
        if any(marker in text_norm for marker in mantan_markers):
            return True

    return False


def _is_snapshot_text_better(existing_text: Any, snapshot_text: Any, domain: Any = "") -> bool:
    existing = _normalize_article_text(existing_text, max_len=32000)
    snapshot = _normalize_article_text(snapshot_text, max_len=32000)
    if not snapshot:
        return False
    if len(snapshot) < 120:
        return False
    if not existing:
        return True
    if snapshot == existing:
        return False

    domain_lower = _normalize_whitespace(domain).lower()
    existing_len = len(existing)
    snapshot_len = len(snapshot)
    existing_polluted = _looks_like_polluted_article_text(existing, domain_lower)
    snapshot_polluted = _looks_like_polluted_article_text(snapshot, domain_lower)
    if existing_polluted and (not snapshot_polluted):
        return True

    if "myanimelist.net" in domain_lower:
        if existing_len <= 520 and snapshot_len >= max(160, int(existing_len * 1.08)):
            return True
        if ("recent comments" in existing.casefold()) and ("recent comments" not in snapshot.casefold()):
            return True

    if "mantan-web.jp" in domain_lower:
        if snapshot_len >= max(160, int(existing_len * 0.28)):
            return True

    return bool(
        snapshot_len >= max(160, int(existing_len * 0.45))
        or existing_len <= 260
    )


def _normalize_media_url(raw: Any, *, base_url: str = "") -> str:
    value = _normalize_whitespace(unescape(raw))
    if not value:
        return ""
    value = value.strip("'\"")
    value = value.replace("\\/", "/")
    value = re.sub(r"\\u0*02[fF]", "/", value)
    value = re.sub(r"\\u0*026", "&", value)
    value = value.replace("&amp;", "&")
    if value.startswith("//"):
        value = f"https:{value}"
    if base_url:
        value = urllib.parse.urljoin(base_url, value)
    value = value.split("#")[0].strip()
    try:
        parsed = urllib.parse.urlsplit(value)
        host = (parsed.netloc or "").lower()
        path = (parsed.path or "").lower()
        is_image_path = bool(re.search(r"\.(png|jpe?g|webp|gif|bmp|avif|svg)$", path, flags=re.I))
        if parsed.query and (is_image_path or "chinajoy.net" in host or "oss-" in host):
            unstable_keys = {
                "token",
                "auth",
                "auth_key",
                "authorization",
                "signature",
                "expires",
                "exp",
                "x-amz-signature",
                "x-amz-security-token",
                "x-amz-expires",
                "x-oss-signature",
                "x-oss-expires",
            }
            kept_params: List[tuple[str, str]] = []
            changed = False
            for key, val in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
                lower = str(key or "").lower()
                value_text = str(val or "")
                looks_bearer = bool(re.search(r"bearer", value_text, flags=re.I))
                looks_jwt = bool(re.search(r"eyJ[A-Za-z0-9_-]{8,}", value_text)) and len(value_text) > 80
                if lower in unstable_keys and (
                    "chinajoy.net" in host or looks_bearer or looks_jwt or len(value_text) > 180
                ):
                    changed = True
                    continue
                kept_params.append((key, val))
            if changed:
                value = urllib.parse.urlunsplit(
                    (
                        parsed.scheme,
                        parsed.netloc,
                        parsed.path,
                        urllib.parse.urlencode(kept_params, doseq=True),
                        "",
                    )
                )
    except Exception:
        pass
    return value


def _is_unwanted_image_url(url: Any) -> bool:
    value = str(url or "").strip().lower()
    if not value:
        return True
    blocked_patterns = (
        r"s\.w\.org/images/core/emoji",
        r"/emoji/\d+x\d+/",
        r"/wp-includes/images/smilies/",
        r"cropped-logo",
        r"/favicon",
        r"/apple-touch-icon",
        r"gravatar\.com/avatar",
        r"/avatar/",
        r"/icon/",
        r"/icons/",
        r"/logo(?:[-_./]|$)",
        r"placeholder",
        r"spacer\.(?:gif|png)",
    )
    return any(re.search(pattern, value, flags=re.I) for pattern in blocked_patterns)


def _looks_like_image_url(url: Any) -> bool:
    value = str(url or "").strip().lower()
    if not value:
        return False
    if value.startswith("data:") or value.startswith("javascript:"):
        return False
    if _is_unwanted_image_url(value):
        return False
    if re.search(r"\.(png|jpe?g|webp|gif|bmp|avif)(\?|$)", value, flags=re.I):
        return True
    return bool(re.search(r"(wp-content/uploads|/images/|/img/|image/|/thumb/|thumbnail)", value, flags=re.I))


def _to_bilibili_embed_url(raw: Any) -> str:
    value = _normalize_media_url(raw)
    if not value:
        return ""
    if re.search(r"player\.bilibili\.com/player\.html", value, flags=re.I):
        try:
            parsed = urllib.parse.urlparse(value if value.startswith("http") else f"https:{value}")
            query = urllib.parse.parse_qs(parsed.query or "")
            bvid_value = (query.get("bvid") or [None])[0]
            page_value = (query.get("page") or ["1"])[0]
            if bvid_value and re.search(r"\bBV[0-9A-Za-z]{10}\b", str(bvid_value), flags=re.I):
                bvid_match = re.search(r"\b(BV[0-9A-Za-z]{10})\b", str(bvid_value), flags=re.I)
                if bvid_match:
                    page = str(page_value or "1")
                    if not page.isdigit():
                        page = "1"
                    return (
                        "https://player.bilibili.com/player.html"
                        f"?bvid={urllib.parse.quote(bvid_match.group(1))}&page={page}"
                    )
        except Exception:
            pass
        return value if value.startswith("http") else f"https:{value}"
    bvid_match = re.search(r"\b(BV[0-9A-Za-z]{10})\b", value, flags=re.I)
    if not bvid_match:
        try:
            parsed = urllib.parse.urlparse(value)
            bvid_value = (urllib.parse.parse_qs(parsed.query).get("bvid") or [None])[0]
        except Exception:
            bvid_value = None
        if bvid_value:
            bvid_match = re.search(r"\b(BV[0-9A-Za-z]{10})\b", str(bvid_value), flags=re.I)
    if not bvid_match:
        return ""
    bvid = bvid_match.group(1)
    return f"https://player.bilibili.com/player.html?bvid={urllib.parse.quote(bvid)}&page=1"


def _looks_like_video_url(url: Any) -> bool:
    value = str(url or "").strip()
    if not value:
        return False
    if _to_bilibili_embed_url(value):
        return True
    lower = value.lower()
    return bool(
        re.search(
            r"(player\.bilibili\.com|bilibili\.com|b23\.tv|youtube\.com|youtube-nocookie\.com|youtu\.be|platform\.twitter\.com/embed/tweet\.html|twitter\.com/.+/status|x\.com/.+/status|\.mp4(\?|$)|\.webm(\?|$)|\.m3u8(\?|$))",
            lower,
            flags=re.I,
        )
    )


def _extract_image_urls_from_text(text: Any, *, base_url: str = "", limit: int = 12) -> List[str]:
    source = str(text or "")
    if not source:
        return []
    raw_candidates = [source, unescape(source), unescape(source).replace("\\/", "/")]
    seen: set[str] = set()
    images: List[str] = []

    def push(raw: Any) -> None:
        if len(images) >= int(limit):
            return
        candidate = _normalize_media_url(raw, base_url=base_url)
        if not candidate or candidate in seen:
            return
        if candidate.lower().startswith("data:") or candidate.lower().startswith("javascript:"):
            return
        if not _looks_like_image_url(candidate):
            return
        seen.add(candidate)
        images.append(candidate[:512])

    for raw_text in raw_candidates:
        for img_tag in re.finditer(r"<img[^>]*>", raw_text, flags=re.I):
            tag = img_tag.group(0)
            for attr in (
                "src",
                "data-src",
                "data-original",
                "data-lazy-src",
                "data-ks-lazyload",
                "data-url",
                "data-image",
                "data-orig-file",
                "data-large-file",
                "data-medium-file",
                "data-thumb",
            ):
                attr_match = re.search(rf"{attr}\s*=\s*[\"']([^\"']+)[\"']", tag, flags=re.I)
                if attr_match:
                    push(attr_match.group(1))
                    break
            for srcset_attr in ("srcset", "data-srcset"):
                srcset_match = re.search(rf'{srcset_attr}\s*=\s*["\']([^"\']+)["\']', tag, flags=re.I)
                if srcset_match:
                    srcset_items = [x.strip() for x in srcset_match.group(1).split(",") if x.strip()]
                    if srcset_items:
                        push(srcset_items[-1].split(" ")[0])
                        break
            if len(images) >= int(limit):
                break
        if len(images) >= int(limit):
            break

    if len(images) < int(limit):
        for raw_text in raw_candidates:
            for markdown_match in re.finditer(r"!\[[^\]]*]\((https?://[^)\s]+)\)", raw_text, flags=re.I):
                push(markdown_match.group(1))
                if len(images) >= int(limit):
                    break
            if len(images) >= int(limit):
                break

    if len(images) < int(limit):
        for raw_text in raw_candidates:
            for url_match in re.finditer(r"https?://[^\s\"'<>\\)]+", raw_text, flags=re.I):
                raw_url = url_match.group(0)
                push(raw_url)
                try:
                    parsed = urllib.parse.urlparse(_normalize_media_url(raw_url))
                    query = urllib.parse.parse_qs(parsed.query or "")
                    for key in ("pic", "image", "img", "src", "media", "thumb", "thumbnail", "url"):
                        for val in query.get(key, []) or []:
                            push(urllib.parse.unquote(val))
                except Exception:
                    pass
                if len(images) >= int(limit):
                    break
            if len(images) >= int(limit):
                break

    return images[: int(limit)]


def _extract_video_urls_from_text(text: Any, *, base_url: str = "", limit: int = 8) -> List[str]:
    source = str(text or "")
    if not source:
        return []
    raw_candidates = [source, unescape(source), unescape(source).replace("\\/", "/")]
    seen: set[str] = set()
    videos: List[str] = []

    def push(raw: Any) -> None:
        if len(videos) >= int(limit):
            return
        normalized = _normalize_media_url(raw, base_url=base_url)
        if not normalized:
            return
        bilibili_embed = _to_bilibili_embed_url(normalized)
        if bilibili_embed:
            normalized = bilibili_embed
        if normalized in seen:
            return
        if not _looks_like_video_url(normalized):
            return
        seen.add(normalized)
        videos.append(normalized[:512])

    for raw_text in raw_candidates:
        for tag_match in re.finditer(r"<(?:iframe|video|source|a)[^>]*>", raw_text, flags=re.I):
            tag = tag_match.group(0)
            for attr in ("src", "href", "data-src", "data-url", "data-player", "data-video"):
                attr_match = re.search(rf"{attr}\s*=\s*[\"']([^\"']+)[\"']", tag, flags=re.I)
                if attr_match:
                    push(attr_match.group(1))
            if len(videos) >= int(limit):
                break
        if len(videos) >= int(limit):
            break

    if len(videos) < int(limit):
        for raw_text in raw_candidates:
            for url_match in re.finditer(r"https?://[^\s\"'<>\\)]+", raw_text, flags=re.I):
                raw_url = url_match.group(0)
                push(raw_url)
                try:
                    parsed = urllib.parse.urlparse(_normalize_media_url(raw_url))
                    query = urllib.parse.parse_qs(parsed.query or "")
                    for key in ("url", "video", "play", "player", "src"):
                        for val in query.get(key, []) or []:
                            push(urllib.parse.unquote(val))
                except Exception:
                    pass
                if len(videos) >= int(limit):
                    break
            if len(videos) >= int(limit):
                break

    if len(videos) < int(limit):
        merged = "\n".join(raw_candidates)
        for bvid_match in re.finditer(r"\bBV[0-9A-Za-z]{10}\b", merged, flags=re.I):
            push(bvid_match.group(0))
            if len(videos) >= int(limit):
                break

    return videos[: int(limit)]


def _build_content_blocks_from_html(
    html: Any,
    *,
    base_url: str = "",
    max_blocks: int = 180,
    include_div_blocks: bool = False,
) -> List[Dict[str, str]]:
    raw_html = str(html or "")
    if (not raw_html) or ("<" not in raw_html):
        return []

    cleaned_html = re.sub(r"<script[\s\S]*?</script>", " ", raw_html, flags=re.I)
    cleaned_html = re.sub(r"<style[\s\S]*?</style>", " ", cleaned_html, flags=re.I)
    cleaned_html = re.sub(r"<!--[\s\S]*?-->", " ", cleaned_html, flags=re.I)
    if not _normalize_whitespace(cleaned_html):
        return []

    blocks: List[Dict[str, str]] = []
    seen_media: set[str] = set()
    last_text = ""

    def append_text(raw: Any, *, bullet: bool = False, min_len: int = 2) -> None:
        nonlocal last_text
        if len(blocks) >= int(max_blocks):
            return
        text_val = _normalize_article_text(_strip_tags_preserve_breaks(raw), max_len=1200)
        if bullet and text_val:
            text_val = re.sub(r"^(?:[-•·・]\s*)+", "", text_val).strip()
            if not text_val:
                return
            text_val = f"• {text_val}"
        if re.fullmatch(r"(?:[-•·・]\s*)+", text_val):
            return
        if len(text_val) < int(min_len):
            return
        if text_val == last_text:
            return
        last_text = text_val
        blocks.append({"type": "text", "text": text_val})

    def append_image(raw: Any) -> None:
        if len(blocks) >= int(max_blocks):
            return
        candidate = _normalize_media_url(raw, base_url=base_url)
        if not candidate:
            return
        if _is_unwanted_image_url(candidate) or (not _looks_like_image_url(candidate)):
            return
        key = f"img::{candidate}"
        if key in seen_media:
            return
        seen_media.add(key)
        blocks.append({"type": "image", "url": candidate[:512]})

    def append_video(raw: Any) -> None:
        if len(blocks) >= int(max_blocks):
            return
        candidate = _normalize_media_url(raw, base_url=base_url)
        if not candidate:
            return
        bilibili_embed = _to_bilibili_embed_url(candidate)
        if bilibili_embed:
            candidate = bilibili_embed
        if not _looks_like_video_url(candidate):
            return
        key = f"vid::{candidate}"
        if key in seen_media:
            return
        seen_media.add(key)
        blocks.append({"type": "video", "url": candidate[:512]})

    def extract_img_source(tag_html: str) -> str:
        for attr in (
            "src",
            "data-src",
            "data-original",
            "data-lazy-src",
            "data-url",
            "data-image",
            "data-orig-file",
            "data-large-file",
            "data-medium-file",
            "data-ks-lazyload",
            "data-thumb",
        ):
            attr_match = re.search(rf"{attr}\s*=\s*[\"']([^\"']+)[\"']", tag_html, flags=re.I)
            if attr_match:
                return attr_match.group(1)
        for srcset_attr in ("srcset", "data-srcset"):
            srcset_match = re.search(rf'{srcset_attr}\s*=\s*["\']([^"\']+)["\']', tag_html, flags=re.I)
            if srcset_match:
                srcset_items = [x.strip() for x in srcset_match.group(1).split(",") if x.strip()]
                if srcset_items:
                    return srcset_items[-1].split(" ")[0]
        return ""

    block_stream_parts = [
        r"<h[1-6][^>]*>[\s\S]*?</h[1-6]>",
        r"<figure[^>]*>[\s\S]*?</figure>",
        r"<p[^>]*>[\s\S]*?</p>",
        r"<li[^>]*>[\s\S]*?</li>",
        r"<noscript[^>]*>[\s\S]*?</noscript>",
        r"<img[^>]*>",
        r"<iframe[^>]*>[\s\S]*?</iframe>",
        r"<video[^>]*>[\s\S]*?</video>",
    ]
    if include_div_blocks:
        block_stream_parts.insert(3, r"<div[^>]*>[\s\S]*?</div>")
    block_stream = re.compile(r"(" + r"|".join(block_stream_parts) + r")", flags=re.I)
    media_split = re.compile(
        r"(<img[^>]*>|<iframe[^>]*>[\s\S]*?</iframe>|<video[^>]*>[\s\S]*?</video>)",
        flags=re.I,
    )
    skip_div_classes = re.compile(
        r"class\s*=\s*[\"'][^\"']*(?:share|comment|related|footer|header|sidebar|advert|ad-|sns|pagination|nav-|tag_area|single_bnr|dynamic-reply|promotenews|gamecard|article_gamercard|platform-tag|gnn-label|gn-lbox3a)[^\"']*[\"']",
        flags=re.I,
    )

    for matched in block_stream.finditer(cleaned_html):
        if len(blocks) >= int(max_blocks):
            break
        node = matched.group(1)
        node_lower = node.lower()
        if node_lower.startswith("<h"):
            append_text(node, min_len=2)
            continue
        if node_lower.startswith("<figure"):
            img_match = re.search(r"<img[^>]*>", node, flags=re.I)
            if img_match:
                append_image(extract_img_source(img_match.group(0)))
            else:
                link_match = re.search(r'<a[^>]+href\s*=\s*["\']([^"\']+)["\']', node, flags=re.I)
                if link_match:
                    append_image(link_match.group(1))
            caption_match = re.search(r"<figcaption[^>]*>([\s\S]*?)</figcaption>", node, flags=re.I)
            if caption_match:
                append_text(caption_match.group(1), min_len=2)
            continue
        if node_lower.startswith("<li"):
            append_text(node, bullet=True, min_len=1)
            continue
        if node_lower.startswith("<noscript"):
            for img_tag in re.finditer(r"<img[^>]*>", node, flags=re.I):
                append_image(extract_img_source(img_tag.group(0)))
            continue
        if node_lower.startswith("<img"):
            append_image(extract_img_source(node))
            continue
        if node_lower.startswith("<iframe"):
            src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', node, flags=re.I)
            if src_match:
                append_video(src_match.group(1))
            continue
        if node_lower.startswith("<video"):
            src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', node, flags=re.I)
            if src_match:
                append_video(src_match.group(1))
            for source_tag in re.finditer(r"<source[^>]*>", node, flags=re.I):
                src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', source_tag.group(0), flags=re.I)
                if src_match:
                    append_video(src_match.group(1))
            continue

        if node_lower.startswith("<div") and skip_div_classes.search(node):
            continue

        inner = re.sub(r"^<(?:p|div)[^>]*>", "", node, flags=re.I)
        inner = re.sub(r"</(?:p|div)>\s*$", "", inner, flags=re.I)
        cursor = 0
        media_found = False
        for media_match in media_split.finditer(inner):
            media_found = True
            append_text(inner[cursor: media_match.start()], min_len=2)
            media_node = media_match.group(1)
            media_node_lower = media_node.lower()
            if media_node_lower.startswith("<img"):
                append_image(extract_img_source(media_node))
            elif media_node_lower.startswith("<iframe"):
                src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', media_node, flags=re.I)
                if src_match:
                    append_video(src_match.group(1))
            elif media_node_lower.startswith("<video"):
                src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', media_node, flags=re.I)
                if src_match:
                    append_video(src_match.group(1))
                for source_tag in re.finditer(r"<source[^>]*>", media_node, flags=re.I):
                    src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', source_tag.group(0), flags=re.I)
                    if src_match:
                        append_video(src_match.group(1))
            cursor = media_match.end()
        if media_found:
            append_text(inner[cursor:], min_len=2)
        else:
            append_text(inner, min_len=2)

    if blocks:
        return blocks[: int(max_blocks)]

    # Plain-text fallback when HTML tags are malformed.
    fallback = _normalize_article_text(_strip_tags_preserve_breaks(cleaned_html), max_len=12000)
    for line in (fallback or "").split("\n"):
        text_line = _normalize_whitespace(line)
        if len(text_line) >= 2:
            blocks.append({"type": "text", "text": text_line})
            if len(blocks) >= int(max_blocks):
                break
    return blocks[: int(max_blocks)]


def _to_bool_int(value: Any, default: int = 0) -> int:
    if value is None:
        return 1 if int(default) else 0
    if isinstance(value, bool):
        return 1 if value else 0
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return 1
    if text in {"0", "false", "no", "off"}:
        return 0
    if text.isdigit():
        return 1 if int(text) else 0
    return 1 if int(default) else 0


def _extract_mentions(text: Any) -> List[str]:
    matches = re.findall(r"@([a-zA-Z0-9_]{3,24})", str(text or ""))
    seen = set()
    users: List[str] = []
    for raw in matches:
        name = _normalize_whitespace(raw).lower()
        if not name or name in seen:
            continue
        seen.add(name)
        users.append(name)
    return users


def _parse_tags_safe(raw: Any) -> List[str]:
    if isinstance(raw, list):
        base = raw
    else:
        base = re.split("[,|/\\s\u3001\uFF0C]+", str(raw or ""))
    cleaned: List[str] = []
    seen = set()
    for tag in base:
        value = _normalize_whitespace(tag).strip("#")
        if len(value) < 1 or len(value) > 24:
            continue
        lowered = value.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        cleaned.append(value)
    return cleaned[:8]


def _safe_tags(raw: Any) -> List[str]:
    if isinstance(raw, list):
        base = raw
    else:
        base = re.split("[,|/\\s\u3001\uFF0C]+", str(raw or ""))
    cleaned: List[str] = []
    seen = set()
    for tag in base:
        value = _normalize_whitespace(tag).strip("#")
        if len(value) < 1 or len(value) > 24:
            continue
        lowered = value.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        cleaned.append(value)
    return cleaned[:8]


def _contains_cjk(text: Any) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", str(text or "")))


def _needs_translation(text: Any) -> bool:
    raw = _normalize_whitespace(text)
    if not raw:
        return False
    if _contains_cjk(raw):
        return False
    return bool(re.search(r"[A-Za-z]{3,}", raw))


def _normalize_target_lang(value: Any) -> str:
    raw = str(value or "").strip().lower()
    mapping = {
        "zh": "zh",
        "zh-cn": "zh",
        "zh_hans": "zh",
        "zh-hans": "zh",
        "cn": "zh",
        "en": "en",
        "en-us": "en",
        "en-gb": "en",
        "ja": "ja",
        "jp": "ja",
        "ja-jp": "ja",
    }
    return mapping.get(raw, "zh")


def _detect_text_lang(text: Any) -> str:
    raw = str(text or "").strip()
    if not raw:
        return "unknown"
    ja_count = len(re.findall(r"[\u3040-\u30ff\u31f0-\u31ff]", raw))
    zh_count = len(re.findall(r"[\u4e00-\u9fff]", raw))
    latin_count = len(re.findall(r"[A-Za-z]", raw))
    cjk_count = ja_count + zh_count

    if ja_count >= max(2, int(cjk_count * 0.18)):
        return "ja"
    if latin_count >= max(12, int(cjk_count * 1.25)):
        return "en"
    if zh_count >= max(2, int(latin_count * 0.8)):
        return "zh"
    if latin_count >= 6 and cjk_count >= 2:
        return "mixed"
    if zh_count:
        return "zh"
    if latin_count >= 3:
        return "en"
    return "unknown"


def _needs_translation_to_target(text: Any, target_lang: str) -> bool:
    raw = str(text or "").strip()
    if not raw:
        return False
    target = _normalize_target_lang(target_lang)
    detected = _detect_text_lang(raw)
    if detected == "unknown":
        return bool(re.search(r"[A-Za-z\u4e00-\u9fff\u3040-\u30ff]", raw))
    if detected == "mixed":
        latin_count = len(re.findall(r"[A-Za-z]", raw))
        zh_count = len(re.findall(r"[\u4e00-\u9fff]", raw))
        ja_count = len(re.findall(r"[\u3040-\u30ff\u31f0-\u31ff]", raw))
        cjk_count = zh_count + ja_count
        if target == "zh":
            return latin_count >= max(10, cjk_count)
        if target == "ja":
            return ja_count < 4 and latin_count >= max(8, cjk_count)
        return cjk_count >= max(6, int(latin_count * 0.5))
    return detected != target


@dataclass
class _AuthUser:
    id: int
    username: str
    display_name: str
    role: str
    bio: str
    avatar_seed: str
    created_at: str


class PortalService:
    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir)
        self.db_path = self.base_dir / "acg_portal.sqlite3"
        self.db_backend = resolve_backend()
        self.mysql_host = (os.environ.get("PORTAL_DB_HOST", "127.0.0.1") or "127.0.0.1").strip()
        self.mysql_port = int(os.environ.get("PORTAL_DB_PORT", "3306") or "3306")
        self.mysql_name = (os.environ.get("PORTAL_DB_NAME", "acg_portal") or "acg_portal").strip()
        self.mysql_user = (os.environ.get("PORTAL_DB_USER", "root") or "root").strip()
        self.mysql_password = (os.environ.get("PORTAL_DB_PASSWORD", "") or "").strip()
        self.admin_seed_password = "admin123456"
        self.demo_seed_password = "demo123456"
        self.translation = TranslationService()
        self._news_refresh_lock = threading.Lock()
        self._news_translation_prewarm_lock = threading.Lock()
        self.news_translation_prewarm_enabled = (
            str(os.environ.get("NEWS_TRANSLATION_PREWARM", "1") or "1").strip().lower() in {"1", "true", "yes", "on"}
        )
        self.news_translation_prewarm_limit = min(
            max(_safe_int(os.environ.get("NEWS_TRANSLATION_PREWARM_LIMIT", 160), 160), 0),
            1200,
        )
        raw_prewarm_targets = str(os.environ.get("NEWS_TRANSLATION_PREWARM_TARGETS", "zh,en,ja") or "zh,en,ja")
        normalized_targets: List[str] = []
        for token in raw_prewarm_targets.split(","):
            value = _normalize_target_lang(token.strip())
            if value and value not in normalized_targets:
                normalized_targets.append(value)
        self.news_translation_prewarm_targets = tuple(normalized_targets or ["zh", "en", "ja"])
        self._init_db()
        for attempt in range(3):
            try:
                self._seed_defaults()
                break
            except sqlite3.OperationalError as exc:
                if "locked" not in str(exc).lower() or attempt >= 2:
                    raise
                time.sleep(0.4 * (attempt + 1))

    def _connect(self) -> CompatConnection:
        if self.db_backend == "mysql":
            return create_mysql_connection(
                host=self.mysql_host,
                port=self.mysql_port,
                user=self.mysql_user,
                password=self.mysql_password,
                database=self.mysql_name,
            )
        return create_sqlite_connection(self.db_path)

    def _sqlite_schema_sql(self) -> str:
        return """
            PRAGMA journal_mode=WAL;

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                bio TEXT NOT NULL DEFAULT '',
                avatar_seed TEXT NOT NULL DEFAULT '',
                bangumi_user TEXT NOT NULL DEFAULT '',
                steam_id TEXT NOT NULL DEFAULT '',
                notify_mention INTEGER NOT NULL DEFAULT 1,
                notify_reply INTEGER NOT NULL DEFAULT 1,
                notify_email INTEGER NOT NULL DEFAULT 0,
                notify_push INTEGER NOT NULL DEFAULT 0,
                notify_realtime INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_login_at TEXT,
                is_active INTEGER NOT NULL DEFAULT 1,
                review_status TEXT NOT NULL DEFAULT 'approved',
                review_note TEXT NOT NULL DEFAULT '',
                reviewed_at TEXT,
                muted_until TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS auth_tokens (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS forum_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                accent TEXT NOT NULL DEFAULT '#7b99c4',
                sort_order INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS forum_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                excerpt TEXT NOT NULL DEFAULT '',
                tags_json TEXT NOT NULL DEFAULT '[]',
                item_type TEXT NOT NULL DEFAULT '',
                item_id TEXT NOT NULL DEFAULT '',
                item_title TEXT NOT NULL DEFAULT '',
                pinned INTEGER NOT NULL DEFAULT 0,
                locked INTEGER NOT NULL DEFAULT 0,
                featured INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'published',
                view_count INTEGER NOT NULL DEFAULT 0,
                like_count INTEGER NOT NULL DEFAULT 0,
                comment_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (category_id) REFERENCES forum_categories(id)
            );

            CREATE TABLE IF NOT EXISTS forum_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                body TEXT NOT NULL,
                parent_id INTEGER,
                status TEXT NOT NULL DEFAULT 'published',
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY (post_id) REFERENCES forum_posts(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS forum_likes (
                user_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (user_id, post_id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (post_id) REFERENCES forum_posts(id)
            );

            CREATE TABLE IF NOT EXISTS forum_favorites (
                user_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (user_id, post_id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (post_id) REFERENCES forum_posts(id)
            );

            CREATE TABLE IF NOT EXISTS forum_comment_votes (
                user_id INTEGER NOT NULL,
                comment_id INTEGER NOT NULL,
                vote_value INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (user_id, comment_id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (comment_id) REFERENCES forum_comments(id)
            );

            CREATE TABLE IF NOT EXISTS news_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                base_url TEXT NOT NULL,
                parser_key TEXT NOT NULL,
                feed_url TEXT NOT NULL DEFAULT '',
                is_enabled INTEGER NOT NULL DEFAULT 1,
                priority INTEGER NOT NULL DEFAULT 0,
                note TEXT NOT NULL DEFAULT '',
                last_success_at TEXT,
                last_error TEXT
            );

            CREATE TABLE IF NOT EXISTS news_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                summary TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL UNIQUE,
                cover_url TEXT NOT NULL DEFAULT '',
                published_at TEXT NOT NULL,
                author TEXT NOT NULL DEFAULT '',
                tags_json TEXT NOT NULL DEFAULT '[]',
                content_text TEXT NOT NULL DEFAULT '',
                fetched_at TEXT NOT NULL,
                featured INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (source_id) REFERENCES news_sources(id)
            );

            CREATE TABLE IF NOT EXISTS news_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                news_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'published',
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY (news_id) REFERENCES news_items(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS internal_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                recipient_id INTEGER NOT NULL,
                subject TEXT NOT NULL DEFAULT '',
                body TEXT NOT NULL,
                related_type TEXT NOT NULL DEFAULT '',
                related_id INTEGER,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                read_at TEXT,
                FOREIGN KEY (sender_id) REFERENCES users(id),
                FOREIGN KEY (recipient_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS forum_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_id INTEGER NOT NULL,
                target_type TEXT NOT NULL,
                post_id INTEGER,
                comment_id INTEGER,
                reason TEXT NOT NULL,
                detail TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                handled_at TEXT,
                FOREIGN KEY (reporter_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS portal_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """

    def _mysql_schema_sql(self) -> str:
        return """
            CREATE TABLE IF NOT EXISTS users (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                username VARCHAR(64) NOT NULL UNIQUE,
                display_name VARCHAR(64) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(24) NOT NULL DEFAULT 'user',
                bio TEXT NOT NULL,
                avatar_seed VARCHAR(64) NOT NULL DEFAULT '',
                bangumi_user VARCHAR(64) NOT NULL DEFAULT '',
                steam_id VARCHAR(32) NOT NULL DEFAULT '',
                notify_mention TINYINT(1) NOT NULL DEFAULT 1,
                notify_reply TINYINT(1) NOT NULL DEFAULT 1,
                notify_email TINYINT(1) NOT NULL DEFAULT 0,
                notify_push TINYINT(1) NOT NULL DEFAULT 0,
                notify_realtime TINYINT(1) NOT NULL DEFAULT 1,
                created_at VARCHAR(40) NOT NULL,
                last_login_at VARCHAR(40) DEFAULT NULL,
                is_active TINYINT(1) NOT NULL DEFAULT 1,
                review_status VARCHAR(24) NOT NULL DEFAULT 'approved',
                review_note VARCHAR(255) NOT NULL DEFAULT '',
                reviewed_at VARCHAR(40) DEFAULT NULL,
                muted_until VARCHAR(40) NOT NULL DEFAULT ''
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS auth_tokens (
                token VARCHAR(128) PRIMARY KEY,
                user_id BIGINT NOT NULL,
                created_at VARCHAR(40) NOT NULL,
                expires_at VARCHAR(40) NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS forum_categories (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                slug VARCHAR(64) NOT NULL UNIQUE,
                name VARCHAR(64) NOT NULL,
                description VARCHAR(255) NOT NULL DEFAULT '',
                accent VARCHAR(24) NOT NULL DEFAULT '#7b99c4',
                sort_order INT NOT NULL DEFAULT 0
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS forum_posts (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                user_id BIGINT NOT NULL,
                category_id BIGINT NOT NULL,
                title VARCHAR(160) NOT NULL,
                body MEDIUMTEXT NOT NULL,
                excerpt VARCHAR(255) NOT NULL DEFAULT '',
                tags_json TEXT,
                item_type VARCHAR(16) NOT NULL DEFAULT '',
                item_id VARCHAR(64) NOT NULL DEFAULT '',
                item_title VARCHAR(160) NOT NULL DEFAULT '',
                pinned TINYINT(1) NOT NULL DEFAULT 0,
                locked TINYINT(1) NOT NULL DEFAULT 0,
                featured TINYINT(1) NOT NULL DEFAULT 0,
                status VARCHAR(24) NOT NULL DEFAULT 'published',
                view_count INT NOT NULL DEFAULT 0,
                like_count INT NOT NULL DEFAULT 0,
                comment_count INT NOT NULL DEFAULT 0,
                created_at VARCHAR(40) NOT NULL,
                updated_at VARCHAR(40) NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (category_id) REFERENCES forum_categories(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS forum_comments (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                post_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL,
                body TEXT NOT NULL,
                parent_id BIGINT DEFAULT NULL,
                status VARCHAR(24) NOT NULL DEFAULT 'published',
                created_at VARCHAR(40) NOT NULL,
                updated_at VARCHAR(40) DEFAULT NULL,
                FOREIGN KEY (post_id) REFERENCES forum_posts(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS forum_likes (
                user_id BIGINT NOT NULL,
                post_id BIGINT NOT NULL,
                created_at VARCHAR(40) NOT NULL,
                PRIMARY KEY (user_id, post_id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (post_id) REFERENCES forum_posts(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS forum_favorites (
                user_id BIGINT NOT NULL,
                post_id BIGINT NOT NULL,
                created_at VARCHAR(40) NOT NULL,
                PRIMARY KEY (user_id, post_id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (post_id) REFERENCES forum_posts(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS forum_comment_votes (
                user_id BIGINT NOT NULL,
                comment_id BIGINT NOT NULL,
                vote_value INT NOT NULL DEFAULT 0,
                created_at VARCHAR(40) NOT NULL,
                updated_at VARCHAR(40) NOT NULL,
                PRIMARY KEY (user_id, comment_id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (comment_id) REFERENCES forum_comments(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS news_sources (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(64) NOT NULL UNIQUE,
                base_url VARCHAR(255) NOT NULL,
                parser_key VARCHAR(48) NOT NULL,
                feed_url VARCHAR(255) NOT NULL DEFAULT '',
                is_enabled TINYINT(1) NOT NULL DEFAULT 1,
                priority INT NOT NULL DEFAULT 0,
                note VARCHAR(255) NOT NULL DEFAULT '',
                last_success_at VARCHAR(40) DEFAULT NULL,
                last_error VARCHAR(255) DEFAULT NULL
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS news_items (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                source_id BIGINT NOT NULL,
                title VARCHAR(200) NOT NULL,
                summary MEDIUMTEXT NOT NULL,
                url VARCHAR(512) NOT NULL UNIQUE,
                cover_url VARCHAR(512) NOT NULL DEFAULT '',
                published_at VARCHAR(40) NOT NULL,
                author VARCHAR(120) NOT NULL DEFAULT '',
                tags_json TEXT,
                content_text MEDIUMTEXT,
                fetched_at VARCHAR(40) NOT NULL,
                featured TINYINT(1) NOT NULL DEFAULT 0,
                FOREIGN KEY (source_id) REFERENCES news_sources(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS news_comments (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                news_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL,
                body TEXT NOT NULL,
                status VARCHAR(24) NOT NULL DEFAULT 'published',
                created_at VARCHAR(40) NOT NULL,
                updated_at VARCHAR(40) DEFAULT NULL,
                FOREIGN KEY (news_id) REFERENCES news_items(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS internal_messages (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                sender_id BIGINT NOT NULL,
                recipient_id BIGINT NOT NULL,
                subject VARCHAR(180) NOT NULL DEFAULT '',
                body MEDIUMTEXT NOT NULL,
                related_type VARCHAR(32) NOT NULL DEFAULT '',
                related_id BIGINT DEFAULT NULL,
                is_read TINYINT(1) NOT NULL DEFAULT 0,
                created_at VARCHAR(40) NOT NULL,
                read_at VARCHAR(40) DEFAULT NULL,
                FOREIGN KEY (sender_id) REFERENCES users(id),
                FOREIGN KEY (recipient_id) REFERENCES users(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS forum_reports (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                reporter_id BIGINT NOT NULL,
                target_type VARCHAR(24) NOT NULL,
                post_id BIGINT DEFAULT NULL,
                comment_id BIGINT DEFAULT NULL,
                reason VARCHAR(240) NOT NULL,
                detail TEXT NOT NULL,
                status VARCHAR(24) NOT NULL DEFAULT 'pending',
                created_at VARCHAR(40) NOT NULL,
                handled_at VARCHAR(40) DEFAULT NULL,
                FOREIGN KEY (reporter_id) REFERENCES users(id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

            CREATE TABLE IF NOT EXISTS portal_settings (
                setting_key VARCHAR(120) PRIMARY KEY,
                setting_value MEDIUMTEXT NOT NULL,
                updated_at VARCHAR(40) NOT NULL
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
        """

    def _get_table_columns(self, conn: CompatConnection, table: str) -> set[str]:
        if self.db_backend == "mysql":
            rows = conn.execute(f"SHOW COLUMNS FROM {table}").fetchall()
            return {str(row['Field']) for row in rows}
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
        return {str(row['name']) for row in rows}

    def _apply_schema_migrations(self, conn: CompatConnection) -> None:
        users_columns = self._get_table_columns(conn, "users")
        news_source_columns = self._get_table_columns(conn, "news_sources")
        news_item_columns = self._get_table_columns(conn, "news_items")
        forum_comment_columns = self._get_table_columns(conn, "forum_comments")

        user_alters = {
            "review_status": "TEXT NOT NULL DEFAULT 'approved'" if self.db_backend == "sqlite" else "VARCHAR(24) NOT NULL DEFAULT 'approved'",
            "review_note": "TEXT NOT NULL DEFAULT ''" if self.db_backend == "sqlite" else "VARCHAR(255) NOT NULL DEFAULT ''",
            "reviewed_at": "TEXT" if self.db_backend == "sqlite" else "VARCHAR(40) DEFAULT NULL",
            "muted_until": "TEXT NOT NULL DEFAULT ''" if self.db_backend == "sqlite" else "VARCHAR(40) NOT NULL DEFAULT ''",
            "bangumi_user": "TEXT NOT NULL DEFAULT ''" if self.db_backend == "sqlite" else "VARCHAR(64) NOT NULL DEFAULT ''",
            "steam_id": "TEXT NOT NULL DEFAULT ''" if self.db_backend == "sqlite" else "VARCHAR(32) NOT NULL DEFAULT ''",
            "notify_mention": "INTEGER NOT NULL DEFAULT 1" if self.db_backend == "sqlite" else "TINYINT(1) NOT NULL DEFAULT 1",
            "notify_reply": "INTEGER NOT NULL DEFAULT 1" if self.db_backend == "sqlite" else "TINYINT(1) NOT NULL DEFAULT 1",
            "notify_email": "INTEGER NOT NULL DEFAULT 0" if self.db_backend == "sqlite" else "TINYINT(1) NOT NULL DEFAULT 0",
            "notify_push": "INTEGER NOT NULL DEFAULT 0" if self.db_backend == "sqlite" else "TINYINT(1) NOT NULL DEFAULT 0",
            "notify_realtime": "INTEGER NOT NULL DEFAULT 1" if self.db_backend == "sqlite" else "TINYINT(1) NOT NULL DEFAULT 1",
        }
        for column, ddl in user_alters.items():
            if column not in users_columns:
                conn.execute(f"ALTER TABLE users ADD COLUMN {column} {ddl}")

        if "feed_url" not in news_source_columns:
            ddl = "TEXT NOT NULL DEFAULT ''" if self.db_backend == "sqlite" else "VARCHAR(255) NOT NULL DEFAULT ''"
            conn.execute(f"ALTER TABLE news_sources ADD COLUMN feed_url {ddl}")

        if "content_text" not in news_item_columns:
            ddl = "TEXT NOT NULL DEFAULT ''" if self.db_backend == "sqlite" else "MEDIUMTEXT"
            conn.execute(f"ALTER TABLE news_items ADD COLUMN content_text {ddl}")

        if "updated_at" not in forum_comment_columns:
            ddl = "TEXT" if self.db_backend == "sqlite" else "VARCHAR(40) DEFAULT NULL"
            conn.execute(f"ALTER TABLE forum_comments ADD COLUMN updated_at {ddl}")

    def _init_db(self) -> None:
        if self.db_backend == "mysql":
            ensure_mysql_database(
                host=self.mysql_host,
                port=self.mysql_port,
                user=self.mysql_user,
                password=self.mysql_password,
                database=self.mysql_name,
            )
        with self._connect() as conn:
            conn.executescript(self._mysql_schema_sql() if self.db_backend == "mysql" else self._sqlite_schema_sql())
            self._apply_schema_migrations(conn)

    def _default_news_refresh_config(self) -> Dict[str, Any]:
        return {
            "enabled": True,
            "interval_minutes": 120,
            "limit_per_source": 10,
            "last_run_at": "",
            "last_trigger": "",
            "last_result": {},
            "updated_at": "",
            "updated_by": "system",
        }

    def _normalize_news_refresh_config(self, raw: Any) -> Dict[str, Any]:
        default = self._default_news_refresh_config()
        source = raw if isinstance(raw, dict) else {}
        normalized = {**default}
        normalized["enabled"] = bool(_to_bool_int(source.get("enabled"), 1 if default["enabled"] else 0))
        try:
            interval_minutes = int(source.get("interval_minutes", default["interval_minutes"]))
        except Exception:
            interval_minutes = int(default["interval_minutes"])
        try:
            limit_per_source = int(source.get("limit_per_source", default["limit_per_source"]))
        except Exception:
            limit_per_source = int(default["limit_per_source"])
        normalized["interval_minutes"] = min(max(interval_minutes, 5), 1440)
        normalized["limit_per_source"] = min(max(limit_per_source, 1), 50)
        normalized["last_run_at"] = _normalize_whitespace(source.get("last_run_at", default["last_run_at"]))
        normalized["last_trigger"] = _normalize_whitespace(source.get("last_trigger", default["last_trigger"]))
        last_result = source.get("last_result", default["last_result"])
        normalized["last_result"] = last_result if isinstance(last_result, dict) else {}
        normalized["updated_at"] = _normalize_whitespace(source.get("updated_at", default["updated_at"]))
        normalized["updated_by"] = _normalize_whitespace(source.get("updated_by", default["updated_by"])) or "system"
        return normalized

    def _read_json_setting(self, conn: CompatConnection, setting_key: str) -> Optional[Dict[str, Any]]:
        row = conn.execute(
            "SELECT setting_value FROM portal_settings WHERE setting_key = ?",
            (str(setting_key),),
        ).fetchone()
        if not row:
            return None
        raw_value = row.get("setting_value") if hasattr(row, "get") else row["setting_value"]
        try:
            parsed = json.loads(str(raw_value or ""))
        except Exception:
            parsed = None
        return parsed if isinstance(parsed, dict) else None

    def _write_json_setting(
        self,
        conn: CompatConnection,
        setting_key: str,
        payload: Dict[str, Any],
    ) -> None:
        now_iso = _utc_now_iso()
        serialized = json.dumps(payload or {}, ensure_ascii=False)
        existing = conn.execute(
            "SELECT setting_key FROM portal_settings WHERE setting_key = ?",
            (str(setting_key),),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE portal_settings SET setting_value = ?, updated_at = ? WHERE setting_key = ?",
                (serialized, now_iso, str(setting_key)),
            )
        else:
            conn.execute(
                "INSERT INTO portal_settings (setting_key, setting_value, updated_at) VALUES (?, ?, ?)",
                (str(setting_key), serialized, now_iso),
            )

    def _get_news_refresh_config_in_conn(self, conn: CompatConnection) -> Dict[str, Any]:
        raw = self._read_json_setting(conn, "news_refresh_scheduler")
        return self._normalize_news_refresh_config(raw or {})

    def _save_news_refresh_config_in_conn(
        self,
        conn: CompatConnection,
        payload: Dict[str, Any],
        *,
        updated_by: str = "system",
    ) -> Dict[str, Any]:
        normalized = self._normalize_news_refresh_config(payload)
        normalized["updated_at"] = _utc_now_iso()
        normalized["updated_by"] = _normalize_whitespace(updated_by) or "system"
        self._write_json_setting(conn, "news_refresh_scheduler", normalized)
        return normalized

    def get_news_refresh_config(self) -> Dict[str, Any]:
        with self._connect() as conn:
            config = self._get_news_refresh_config_in_conn(conn)
            if not config.get("updated_at"):
                config = self._save_news_refresh_config_in_conn(conn, config, updated_by="system")
        return {"success": True, "config": config}

    def update_news_refresh_config(self, payload: Dict[str, Any], *, updated_by: str = "admin") -> Dict[str, Any]:
        payload = payload or {}
        with self._connect() as conn:
            current = self._get_news_refresh_config_in_conn(conn)
            merged = {**current}
            if "enabled" in payload:
                merged["enabled"] = bool(_to_bool_int(payload.get("enabled"), 1 if merged.get("enabled") else 0))
            if "interval_minutes" in payload:
                try:
                    merged["interval_minutes"] = int(payload.get("interval_minutes"))
                except Exception:
                    pass
            if "limit_per_source" in payload:
                try:
                    merged["limit_per_source"] = int(payload.get("limit_per_source"))
                except Exception:
                    pass
            saved = self._save_news_refresh_config_in_conn(conn, merged, updated_by=updated_by)
        return {"success": True, "config": saved}

    def _record_news_refresh_result(
        self,
        trigger: str,
        limit_per_source: int,
        refresh_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        with self._connect() as conn:
            current = self._get_news_refresh_config_in_conn(conn)
            current["limit_per_source"] = min(max(int(limit_per_source or 10), 1), 50)
            current["last_run_at"] = _utc_now_iso()
            current["last_trigger"] = _normalize_whitespace(trigger) or "manual"
            current["last_result"] = {
                "success": bool(refresh_result.get("success", False)),
                "inserted": int(refresh_result.get("inserted", 0) or 0),
                "updated": int(refresh_result.get("updated", 0) or 0),
                "deleted": int(refresh_result.get("deleted", 0) or 0),
                "error_count": len(refresh_result.get("errors") or []),
            }
            saved = self._save_news_refresh_config_in_conn(conn, current, updated_by=trigger or "system")
        return saved

    def refresh_news_with_record(self, limit_per_source: int | None = None, *, trigger: str = "manual") -> Dict[str, Any]:
        with self._news_refresh_lock:
            configured_limit = 10
            with self._connect() as conn:
                current = self._get_news_refresh_config_in_conn(conn)
                configured_limit = int(current.get("limit_per_source", 10) or 10)
            use_limit = int(limit_per_source) if str(limit_per_source or "").strip() else configured_limit
            use_limit = min(max(use_limit, 1), 50)
            result = self.refresh_news(limit_per_source=use_limit)
            config = self._record_news_refresh_result(trigger=trigger, limit_per_source=use_limit, refresh_result=result)
            return {**result, "trigger": trigger, "scheduler": config}

    def refresh_news_if_due(self) -> Dict[str, Any]:
        with self._news_refresh_lock:
            with self._connect() as conn:
                config = self._get_news_refresh_config_in_conn(conn)
                if not config.get("updated_at"):
                    config = self._save_news_refresh_config_in_conn(conn, config, updated_by="system")

            if not bool(config.get("enabled", True)):
                return {"success": True, "ran": False, "reason": "disabled", "config": config}

            interval_seconds = max(300, int(config.get("interval_minutes", 120) or 120) * 60)
            last_run_at = _parse_iso_datetime(config.get("last_run_at"))
            now_dt = _utc_now()
            if last_run_at is not None:
                elapsed = (now_dt - last_run_at).total_seconds()
                if elapsed < interval_seconds:
                    return {
                        "success": True,
                        "ran": False,
                        "reason": "not_due",
                        "remaining_seconds": int(max(0, interval_seconds - elapsed)),
                        "config": config,
                    }

            limit_per_source = int(config.get("limit_per_source", 10) or 10)
            result = self.refresh_news(limit_per_source=limit_per_source)
            saved = self._record_news_refresh_result(
                trigger="auto",
                limit_per_source=limit_per_source,
                refresh_result=result,
            )
            return {
                "success": True,
                "ran": True,
                "reason": "ok",
                "result": result,
                "config": saved,
            }

    def _refresh_post_counters(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            """
            UPDATE forum_posts
            SET comment_count = (
                SELECT COUNT(*)
                FROM forum_comments c
                WHERE c.post_id = forum_posts.id AND c.status = 'published'
            )
            """
        )
        conn.execute(
            """
            UPDATE forum_posts
            SET like_count = (
                SELECT COUNT(*)
                FROM forum_likes l
                WHERE l.post_id = forum_posts.id
            )
            """
        )

    def login_user(self, username: str, password: str) -> Dict[str, Any]:
        username = _normalize_whitespace(username).lower()
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ? AND is_active = 1", (username,)).fetchone()
            if not row or not check_password_hash(row["password_hash"], password or ""):
                raise ValueError("invalid_credentials")
            conn.execute(
                "UPDATE users SET last_login_at = ? WHERE id = ?",
                (_utc_now_iso(), int(row["id"])),
            )
            user_id = int(row["id"])
        token = self._create_token(user_id)
        return {"user": self._serialize_user_row(row), "token": token}

    def _normalize_user_mute_state(self, conn: CompatConnection, row: CompatRow | sqlite3.Row | None) -> tuple[bool, str]:
        if not row:
            return False, ""
        muted_until_raw = _normalize_whitespace(row.get("muted_until", "") if hasattr(row, "get") else "")
        muted_until_dt = _parse_iso_datetime(muted_until_raw)
        if muted_until_dt and muted_until_dt > _utc_now():
            return True, muted_until_dt.isoformat()
        if muted_until_raw:
            try:
                conn.execute("UPDATE users SET muted_until = '' WHERE id = ?", (int(row["id"]),))
            except Exception:
                pass
        return False, ""

    def _ensure_user_can_participate(self, conn: CompatConnection, user_id: int) -> CompatRow:
        row = conn.execute(
            "SELECT id, username, role, is_active, review_status, muted_until FROM users WHERE id = ?",
            (int(user_id),),
        ).fetchone()
        if not row or not bool(_to_bool_int(row.get("is_active", 1), 1)):
            raise PermissionError("auth_required")

        role = _normalize_whitespace(row.get("role", "")).lower() or "user"
        review_status = _normalize_whitespace(row.get("review_status", "")).lower()
        is_muted, _ = self._normalize_user_mute_state(conn, row)
        if role != "admin":
            if review_status in {"suspended", "deleted"}:
                raise PermissionError("user_suspended")
            if is_muted:
                raise PermissionError("user_muted")
        return row

    def update_user_profile(self, user_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        display_name = _normalize_whitespace(payload.get("display_name"))
        bio = str(payload.get("bio", "") or "").strip()
        bangumi_user = _normalize_whitespace(payload.get("bangumi_user"))
        steam_id = _normalize_whitespace(payload.get("steam_id"))
        current_password = str(payload.get("current_password", "") or "")
        new_password = str(payload.get("new_password", "") or "")
        notify_payload = payload.get("notifications") if isinstance(payload.get("notifications"), dict) else {}

        updates: List[str] = []
        values: List[Any] = []

        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ? AND is_active = 1", (int(user_id),)).fetchone()
            if not row:
                raise FileNotFoundError("user_not_found")

            if "display_name" in payload:
                if not display_name:
                    raise ValueError("display_name_required")
                updates.append("display_name = ?")
                values.append(display_name[:24])

            if "bio" in payload:
                updates.append("bio = ?")
                values.append(bio[:255])

            if "bangumi_user" in payload:
                if bangumi_user and len(bangumi_user) < 2:
                    raise ValueError("bangumi_user_invalid")
                updates.append("bangumi_user = ?")
                values.append(bangumi_user[:64])

            if "steam_id" in payload:
                if steam_id and not re.fullmatch(r"\d{17}", steam_id):
                    raise ValueError("steam_id_invalid")
                updates.append("steam_id = ?")
                values.append(steam_id[:32])

            notification_fields = [
                ("notify_mention", 1),
                ("notify_reply", 1),
                ("notify_email", 0),
                ("notify_push", 0),
                ("notify_realtime", 1),
            ]
            for field, default_value in notification_fields:
                if field in payload:
                    updates.append(f"{field} = ?")
                    values.append(_to_bool_int(payload.get(field), default_value))
                elif field in notify_payload:
                    updates.append(f"{field} = ?")
                    values.append(_to_bool_int(notify_payload.get(field), default_value))

            if new_password:
                if len(new_password) < 6:
                    raise ValueError("password_too_short")
                if not current_password:
                    raise ValueError("current_password_required")
                if not check_password_hash(row["password_hash"], current_password):
                    raise ValueError("current_password_invalid")
                updates.append("password_hash = ?")
                values.append(generate_password_hash(new_password))

            if not updates:
                raise ValueError("no_profile_updates")

            values.append(int(user_id))
            conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", values)
            updated_row = conn.execute("SELECT * FROM users WHERE id = ?", (int(user_id),)).fetchone()
            if not updated_row:
                raise FileNotFoundError("user_not_found")

        return {"success": True, "user": self._serialize_user_row(updated_row)}

    def get_public_user_profile(self, user_id: int) -> Dict[str, Any]:
        uid = int(user_id)
        with self._connect() as conn:
            user_row = conn.execute(
                """
                SELECT id, username, display_name, role, bio, avatar_seed, created_at, is_active, review_status
                FROM users
                WHERE id = ? AND is_active = 1
                """,
                (uid,),
            ).fetchone()
            if not user_row:
                raise FileNotFoundError("user_not_found")

            post_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM forum_posts WHERE user_id = ? AND status = 'published'",
                    (uid,),
                ).fetchone()[0]
            )
            comment_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM forum_comments WHERE user_id = ? AND status = 'published'",
                    (uid,),
                ).fetchone()[0]
            )

            recent_posts = conn.execute(
                """
                SELECT id, title, created_at, updated_at, like_count, comment_count, view_count
                FROM forum_posts
                WHERE user_id = ? AND status = 'published'
                ORDER BY created_at DESC
                LIMIT 10
                """,
                (uid,),
            ).fetchall()

            recent_comments = conn.execute(
                """
                SELECT c.id, c.post_id, c.body, c.created_at, p.title AS post_title
                FROM forum_comments c
                JOIN forum_posts p ON p.id = c.post_id
                WHERE c.user_id = ? AND c.status = 'published' AND p.status = 'published'
                ORDER BY c.created_at DESC
                LIMIT 10
                """,
                (uid,),
            ).fetchall()

        return {
            "success": True,
            "user": {
                "id": int(user_row["id"]),
                "username": user_row["username"],
                "display_name": user_row["display_name"],
                "role": user_row["role"],
                "bio": user_row["bio"] or "",
                "avatar_seed": user_row["avatar_seed"] or user_row["username"],
                "created_at": user_row["created_at"] or "",
                "is_active": bool(user_row["is_active"] if "is_active" in user_row.keys() else 1),
                "review_status": _normalize_whitespace(user_row["review_status"] if "review_status" in user_row.keys() else "") or "approved",
            },
            "stats": {
                "posts": post_count,
                "comments": comment_count,
            },
            "recent_posts": [
                {
                    "id": int(row["id"]),
                    "title": row["title"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "like_count": int(row["like_count"] or 0),
                    "comment_count": int(row["comment_count"] or 0),
                    "view_count": int(row["view_count"] or 0),
                }
                for row in recent_posts
            ],
            "recent_comments": [
                {
                    "id": int(row["id"]),
                    "post_id": int(row["post_id"]),
                    "post_title": row["post_title"] or "",
                    "body": row["body"] or "",
                    "created_at": row["created_at"],
                }
                for row in recent_comments
            ],
        }

    def _create_token(self, user_id: int) -> str:
        token = secrets.token_urlsafe(24)
        created_at = _utc_now()
        expires_at = created_at + timedelta(days=30)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO auth_tokens (token, user_id, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                """,
                (token, user_id, created_at.isoformat(), expires_at.isoformat()),
            )
        return token

    def resolve_token(self, token: str) -> Optional[Dict[str, Any]]:
        token = _normalize_whitespace(token)
        if not token:
            return None
        now = _utc_now_iso()
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT u.*
                FROM auth_tokens t
                JOIN users u ON u.id = t.user_id
                WHERE t.token = ? AND t.expires_at > ? AND u.is_active = 1
                """,
                (token, now),
            ).fetchone()
            if not row:
                return None
        return self._serialize_user_row(row)

    def logout(self, token: str) -> None:
        token = _normalize_whitespace(token)
        if not token:
            return
        with self._connect() as conn:
            conn.execute("DELETE FROM auth_tokens WHERE token = ?", (token,))

    def _serialize_post_row(self, row: sqlite3.Row) -> Dict[str, Any]:
        tags = []
        try:
            tags = json.loads(row["tags_json"] or "[]")
        except Exception:
            tags = []
        return {
            "id": int(row["id"]),
            "title": row["title"],
            "body": row["body"],
            "excerpt": row["excerpt"],
            "tags": tags,
            "pinned": bool(row["pinned"]),
            "locked": bool(row["locked"]),
            "featured": bool(row["featured"]),
            "status": row["status"],
            "view_count": int(row["view_count"] or 0),
            "like_count": int(row["like_count"] or 0),
            "comment_count": int(row["comment_count"] or 0),
            "favorite_count": int(row["favorite_count"] or 0) if "favorite_count" in row.keys() else 0,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "item_ref": {
                "type": row["item_type"] or "",
                "id": row["item_id"] or "",
                "title": row["item_title"] or "",
            },
            "category": {
                "slug": row["category_slug"],
                "name": row["category_name"],
                "accent": row["category_accent"],
            },
            "author": {
                "id": int(row["author_id"]),
                "username": row["author_username"],
                "display_name": row["author_display_name"],
                "role": row["author_role"],
                "avatar_seed": row["author_avatar_seed"] or row["author_username"],
            },
            "liked_by_me": bool(row["liked_by_me"]) if "liked_by_me" in row.keys() else False,
            "favorited_by_me": bool(row["favorited_by_me"]) if "favorited_by_me" in row.keys() else False,
        }

    def _serialize_comment_row(self, row: sqlite3.Row) -> Dict[str, Any]:
        upvote_count = int(row["upvote_count"] or 0) if "upvote_count" in row.keys() else 0
        downvote_count = int(row["downvote_count"] or 0) if "downvote_count" in row.keys() else 0
        my_vote = int(row["my_vote"] or 0) if "my_vote" in row.keys() else 0
        parent_id = int(row["parent_id"]) if ("parent_id" in row.keys() and row["parent_id"] is not None) else None
        status = str(row["status"] if "status" in row.keys() else "published")
        floor = int(row["floor"]) if "floor" in row.keys() and row["floor"] is not None else 0
        updated_at = str(row["updated_at"]) if "updated_at" in row.keys() and row["updated_at"] else ""
        body = "璇ヨ瘎璁哄凡鍒犻櫎" if status == "deleted" else str(row["body"] or "")
        return {
            "id": int(row["id"]),
            "body": body,
            "status": status,
            "created_at": row["created_at"],
            "updated_at": updated_at,
            "floor": floor,
            "parent_id": parent_id,
            "upvote_count": upvote_count,
            "downvote_count": downvote_count,
            "my_vote": my_vote,
            "author": {
                "id": int(row["author_id"]),
                "username": row["author_username"],
                "display_name": row["author_display_name"],
                "role": row["author_role"],
                "avatar_seed": row["author_avatar_seed"] or row["author_username"],
            },
        }

    def get_forum_overview(self) -> Dict[str, Any]:
        with self._connect() as conn:
            categories = conn.execute(
                """
                SELECT
                    c.*,
                    (
                        SELECT COUNT(*)
                        FROM forum_posts p
                        WHERE p.category_id = c.id AND p.status = 'published'
                    ) AS post_count
                FROM forum_categories c
                ORDER BY c.sort_order ASC, c.id ASC
                """
            ).fetchall()
            featured = conn.execute(
                """
                SELECT
                    p.*,
                    c.slug AS category_slug,
                    c.name AS category_name,
                    c.accent AS category_accent,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed
                FROM forum_posts p
                JOIN forum_categories c ON c.id = p.category_id
                JOIN users u ON u.id = p.user_id
                WHERE p.status = 'published'
                ORDER BY p.pinned DESC, p.featured DESC, p.updated_at DESC
                LIMIT 4
                """
            ).fetchall()
            stats = {
                "post_count": int(conn.execute("SELECT COUNT(*) FROM forum_posts WHERE status = 'published'").fetchone()[0]),
                "comment_count": int(conn.execute("SELECT COUNT(*) FROM forum_comments WHERE status = 'published'").fetchone()[0]),
                "user_count": int(conn.execute("SELECT COUNT(*) FROM users WHERE is_active = 1").fetchone()[0]),
                "featured_count": int(conn.execute("SELECT COUNT(*) FROM forum_posts WHERE status = 'published' AND featured = 1").fetchone()[0]),
            }
        return {
            "success": True,
            "categories": [
                {
                    "id": int(row["id"]),
                    "slug": row["slug"],
                    "name": row["name"],
                    "description": row["description"],
                    "accent": row["accent"],
                    "post_count": int(row["post_count"] or 0),
                }
                for row in categories
            ],
            "featured": [self._serialize_post_row(row) for row in featured],
            "stats": stats,
            "seed_accounts": {
                "admin": {"username": "admin", "password": self.admin_seed_password},
                "demo": {"username": "demo", "password": self.demo_seed_password},
            },
        }

    def list_forum_posts(
        self,
        category: str = "",
        sort: str = "latest",
        q: str = "",
        page: int = 1,
        page_size: int = 12,
        viewer_id: int | None = None,
    ) -> Dict[str, Any]:
        category = _normalize_whitespace(category)
        q = _normalize_whitespace(q)
        page = max(int(page or 1), 1)
        page_size = min(max(int(page_size or 12), 1), 24)
        offset = (page - 1) * page_size
        order_clause = {
            "hot": "p.pinned DESC, p.featured DESC, p.like_count DESC, p.comment_count DESC, p.updated_at DESC",
            "active": "p.pinned DESC, p.updated_at DESC, p.created_at DESC",
            "latest": "p.pinned DESC, p.created_at DESC",
            "pinned": "p.pinned DESC, p.featured DESC, p.updated_at DESC, p.created_at DESC",
            "featured": "p.featured DESC, p.pinned DESC, p.updated_at DESC, p.created_at DESC",
        }.get(sort, "p.pinned DESC, p.created_at DESC")

        filters = ["p.status = 'published'"]
        params: List[Any] = []
        if sort == "pinned":
            filters.append("p.pinned = 1")
        elif sort == "featured":
            filters.append("p.featured = 1")
        if category:
            filters.append("c.slug = ?")
            params.append(category)
        if q:
            filters.append("(p.title LIKE ? OR p.body LIKE ? OR p.tags_json LIKE ?)")
            like = f"%{q}%"
            params.extend([like, like, like])
        where_sql = " AND ".join(filters)

        query = f"""
            SELECT
                p.*,
                c.slug AS category_slug,
                c.name AS category_name,
                c.accent AS category_accent,
                u.id AS author_id,
                u.username AS author_username,
                u.display_name AS author_display_name,
                u.role AS author_role,
                u.avatar_seed AS author_avatar_seed,
                (
                    SELECT COUNT(*) FROM forum_favorites f WHERE f.post_id = p.id
                ) AS favorite_count,
                CASE
                    WHEN ? > 0 AND EXISTS(
                        SELECT 1 FROM forum_likes l WHERE l.post_id = p.id AND l.user_id = ?
                    ) THEN 1 ELSE 0
                END AS liked_by_me,
                CASE
                    WHEN ? > 0 AND EXISTS(
                        SELECT 1 FROM forum_favorites f WHERE f.post_id = p.id AND f.user_id = ?
                    ) THEN 1 ELSE 0
                END AS favorited_by_me
            FROM forum_posts p
            JOIN forum_categories c ON c.id = p.category_id
            JOIN users u ON u.id = p.user_id
            WHERE {where_sql}
            ORDER BY {order_clause}
            LIMIT ? OFFSET ?
        """
        count_query = f"""
            SELECT COUNT(*)
            FROM forum_posts p
            JOIN forum_categories c ON c.id = p.category_id
            WHERE {where_sql}
        """

        with self._connect() as conn:
            rows = conn.execute(
                query,
                [viewer_id or 0, viewer_id or 0, viewer_id or 0, viewer_id or 0, *params, page_size, offset],
            ).fetchall()
            total = int(conn.execute(count_query, params).fetchone()[0])
        return {
            "success": True,
            "items": [self._serialize_post_row(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    def get_forum_post(self, post_id: int, viewer_id: int | None = None) -> Dict[str, Any]:
        with self._connect() as conn:
            conn.execute("UPDATE forum_posts SET view_count = view_count + 1 WHERE id = ?", (post_id,))
            viewer_id_int = int(viewer_id or 0)
            viewer_is_admin = 0
            if viewer_id_int > 0:
                viewer_row = conn.execute("SELECT role FROM users WHERE id = ?", (viewer_id_int,)).fetchone()
                viewer_is_admin = 1 if viewer_row and _normalize_whitespace(viewer_row.get("role", "")).lower() == "admin" else 0
            row = conn.execute(
                """
                SELECT
                    p.*,
                    c.slug AS category_slug,
                    c.name AS category_name,
                    c.accent AS category_accent,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed,
                    (
                        SELECT COUNT(*) FROM forum_favorites f WHERE f.post_id = p.id
                    ) AS favorite_count,
                    CASE
                        WHEN ? > 0 AND EXISTS(
                            SELECT 1 FROM forum_likes l WHERE l.post_id = p.id AND l.user_id = ?
                        ) THEN 1 ELSE 0
                    END AS liked_by_me,
                    CASE
                        WHEN ? > 0 AND EXISTS(
                            SELECT 1 FROM forum_favorites f WHERE f.post_id = p.id AND f.user_id = ?
                        ) THEN 1 ELSE 0
                    END AS favorited_by_me
                FROM forum_posts p
                JOIN forum_categories c ON c.id = p.category_id
                JOIN users u ON u.id = p.user_id
                WHERE
                    p.id = ?
                    AND (
                        p.status = 'published'
                        OR (? > 0 AND (? = 1 OR p.user_id = ?))
                    )
                """,
                (
                    viewer_id_int,
                    viewer_id_int,
                    viewer_id_int,
                    viewer_id_int,
                    post_id,
                    viewer_id_int,
                    viewer_is_admin,
                    viewer_id_int,
                ),
            ).fetchone()
            if not row:
                raise FileNotFoundError("forum_post_not_found")
            comments = conn.execute(
                """
                SELECT
                    c.*,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed,
                    (
                        SELECT COUNT(*) FROM forum_comment_votes cv
                        WHERE cv.comment_id = c.id AND cv.vote_value = 1
                    ) AS upvote_count,
                    (
                        SELECT COUNT(*) FROM forum_comment_votes cv
                        WHERE cv.comment_id = c.id AND cv.vote_value = -1
                    ) AS downvote_count,
                    CASE
                        WHEN ? > 0 THEN COALESCE(
                            (
                                SELECT cv.vote_value FROM forum_comment_votes cv
                                WHERE cv.comment_id = c.id AND cv.user_id = ?
                                LIMIT 1
                            ),
                            0
                        )
                        ELSE 0
                    END AS my_vote
                FROM forum_comments c
                JOIN users u ON u.id = c.user_id
                WHERE c.post_id = ? AND c.status IN ('published', 'deleted')
                ORDER BY c.created_at ASC, c.id ASC
                """,
                (viewer_id or 0, viewer_id or 0, post_id),
            ).fetchall()
        serialized_comments: List[Dict[str, Any]] = []
        for idx, comment_row in enumerate(comments, start=1):
            payload = self._serialize_comment_row(comment_row)
            payload["floor"] = idx
            serialized_comments.append(payload)
        return {
            "success": True,
            "post": self._serialize_post_row(row),
            "comments": serialized_comments,
        }

    def add_forum_comment(self, user_id: int, post_id: int, payload: Any) -> Dict[str, Any]:
        if isinstance(payload, dict):
            body = _normalize_rich_text(payload.get("body"), max_len=6000)
            parent_id_raw = payload.get("parent_id")
        else:
            body = _normalize_rich_text(payload, max_len=6000)
            parent_id_raw = None
        parent_id = int(parent_id_raw) if str(parent_id_raw or "").isdigit() else None
        if len(body) < 2:
            raise ValueError("forum_comment_too_short")
        with self._connect() as conn:
            self._ensure_user_can_participate(conn, int(user_id))
            post = conn.execute(
                "SELECT id, title, user_id, locked FROM forum_posts WHERE id = ? AND status = 'published'",
                (post_id,),
            ).fetchone()
            if not post:
                raise FileNotFoundError("forum_post_not_found")
            if bool(post["locked"]):
                raise PermissionError("forum_post_locked")

            parent_user_id: Optional[int] = None
            if parent_id:
                parent = conn.execute(
                    "SELECT id, user_id FROM forum_comments WHERE id = ? AND post_id = ? AND status = 'published'",
                    (parent_id, post_id),
                ).fetchone()
                if not parent:
                    raise ValueError("forum_parent_comment_not_found")
                parent_user_id = int(parent["user_id"])

            now = _utc_now_iso()
            cursor = conn.execute(
                """
                INSERT INTO forum_comments (post_id, user_id, body, parent_id, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'published', ?, ?)
                """,
                (post_id, user_id, body, parent_id, now, now),
            )
            comment_id = int(cursor.lastrowid or 0)
            self._refresh_post_counters(conn)

            notified_users: set[int] = set()
            post_title = _normalize_whitespace(post.get("title", "")) or f"帖子 #{int(post_id)}"
            comment_excerpt = _safe_excerpt(_strip_tags(body), 120)
            actor_name_row = conn.execute(
                "SELECT display_name, username FROM users WHERE id = ?",
                (int(user_id),),
            ).fetchone()
            actor_name = ""
            if actor_name_row:
                actor_name = _normalize_whitespace(
                    actor_name_row.get("display_name") or actor_name_row.get("username") or ""
                )
            actor_name = actor_name or f"用户 {int(user_id)}"

            mentioned = _extract_mentions(body)
            if mentioned:
                placeholders = ",".join(["?"] * len(mentioned))
                mention_rows = conn.execute(
                    f"""
                    SELECT id, username, notify_mention, is_active
                    FROM users
                    WHERE username IN ({placeholders})
                    """,
                    tuple(mentioned),
                ).fetchall()
                for target in mention_rows:
                    target_id = int(target["id"])
                    if target_id == int(user_id):
                        continue
                    if not bool(_to_bool_int(target.get("is_active", 1), 1)):
                        continue
                    if not bool(_to_bool_int(target.get("notify_mention"), 1)):
                        continue
                    if target_id in notified_users:
                        continue
                    mention_body = (
                        f"{actor_name} 在帖子《{post_title}》的评论中提到了你。\n"
                        f"内容摘要：{comment_excerpt or '(无摘要)'}\n"
                        f"帖子 ID: {int(post_id)}，评论 ID: {int(comment_id)}"
                    )
                    self._insert_internal_message(
                        conn,
                        sender_id=int(user_id),
                        recipient_id=target_id,
                        subject=f"[提及] {actor_name} @ 你",
                        body=mention_body,
                        related_type="mention_comment",
                        related_id=int(comment_id),
                    )
                    notified_users.add(target_id)

            if parent_user_id and int(parent_user_id) != int(user_id):
                if self._is_user_notification_enabled(conn, int(parent_user_id), pref_key="notify_reply", default=1):
                    if int(parent_user_id) not in notified_users:
                        reply_body = (
                            f"{actor_name} 回复了你在帖子《{post_title}》中的评论。\n"
                            f"内容摘要：{comment_excerpt or '(无摘要)'}\n"
                            f"帖子 ID: {int(post_id)}，评论 ID: {int(comment_id)}"
                        )
                        self._insert_internal_message(
                            conn,
                            sender_id=int(user_id),
                            recipient_id=int(parent_user_id),
                            subject=f"[回复] {actor_name} 回复了你",
                            body=reply_body,
                            related_type="reply_comment",
                            related_id=int(comment_id),
                        )
                        notified_users.add(int(parent_user_id))

            post_owner_id = int(post.get("user_id") or 0)
            if post_owner_id > 0 and post_owner_id != int(user_id) and post_owner_id not in notified_users:
                if self._is_user_notification_enabled(conn, post_owner_id, pref_key="notify_reply", default=1):
                    post_body = (
                        f"{actor_name} 评论了你的帖子《{post_title}》。\n"
                        f"内容摘要：{comment_excerpt or '(无摘要)'}\n"
                        f"帖子 ID: {int(post_id)}，评论 ID: {int(comment_id)}"
                    )
                    self._insert_internal_message(
                        conn,
                        sender_id=int(user_id),
                        recipient_id=post_owner_id,
                        subject=f"[评论] {actor_name} 评论了你的帖子",
                        body=post_body,
                        related_type="post_comment",
                        related_id=int(comment_id),
                    )
        return self.get_forum_post(post_id, viewer_id=user_id)

    def vote_forum_comment(self, user_id: int, comment_id: int, vote: int) -> Dict[str, Any]:
        vote = int(vote or 0)
        if vote not in {-1, 0, 1}:
            raise ValueError("forum_comment_vote_invalid")

        with self._connect() as conn:
            comment = conn.execute(
                """
                SELECT c.id, c.post_id
                FROM forum_comments c
                JOIN forum_posts p ON p.id = c.post_id
                WHERE c.id = ? AND c.status = 'published' AND p.status = 'published'
                """,
                (comment_id,),
            ).fetchone()
            if not comment:
                raise FileNotFoundError("forum_comment_not_found")

            now = _utc_now_iso()
            if vote == 0:
                conn.execute(
                    "DELETE FROM forum_comment_votes WHERE user_id = ? AND comment_id = ?",
                    (user_id, comment_id),
                )
            elif self.db_backend == "mysql":
                conn.execute(
                    """
                    INSERT INTO forum_comment_votes (user_id, comment_id, vote_value, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON DUPLICATE KEY UPDATE vote_value = VALUES(vote_value), updated_at = VALUES(updated_at)
                    """,
                    (user_id, comment_id, vote, now, now),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO forum_comment_votes (user_id, comment_id, vote_value, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(user_id, comment_id)
                    DO UPDATE SET vote_value = excluded.vote_value, updated_at = excluded.updated_at
                    """,
                    (user_id, comment_id, vote, now, now),
                )

            upvote_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM forum_comment_votes WHERE comment_id = ? AND vote_value = 1",
                    (comment_id,),
                ).fetchone()[0]
            )
            downvote_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM forum_comment_votes WHERE comment_id = ? AND vote_value = -1",
                    (comment_id,),
                ).fetchone()[0]
            )
            vote_row = conn.execute(
                "SELECT vote_value FROM forum_comment_votes WHERE comment_id = ? AND user_id = ?",
                (comment_id, user_id),
            ).fetchone()
            my_vote = int(vote_row["vote_value"] if vote_row else 0)

        return {
            "success": True,
            "comment_id": int(comment_id),
            "upvote_count": upvote_count,
            "downvote_count": downvote_count,
            "my_vote": my_vote,
            "vote": my_vote,
        }

    def update_forum_comment(
        self,
        actor_id: int,
        comment_id: int,
        payload: Dict[str, Any],
        *,
        is_admin: bool = False,
    ) -> Dict[str, Any]:
        body = _normalize_rich_text((payload or {}).get("body"), max_len=6000)
        if len(body) < 2:
            raise ValueError("forum_comment_too_short")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, post_id, user_id, status FROM forum_comments WHERE id = ?",
                (int(comment_id),),
            ).fetchone()
            if not row:
                raise FileNotFoundError("forum_comment_not_found")
            if str(row["status"] or "") != "published":
                raise ValueError("forum_comment_not_editable")
            if (not is_admin) and int(row["user_id"]) != int(actor_id):
                raise PermissionError("forum_comment_forbidden")
            conn.execute(
                "UPDATE forum_comments SET body = ?, updated_at = ? WHERE id = ?",
                (body, _utc_now_iso(), int(comment_id)),
            )
            post_id = int(row["post_id"])
        return self.get_forum_post(post_id, viewer_id=actor_id)

    def delete_forum_comment(
        self,
        actor_id: int,
        comment_id: int,
        *,
        is_admin: bool = False,
    ) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, post_id, user_id, status FROM forum_comments WHERE id = ?",
                (int(comment_id),),
            ).fetchone()
            if not row:
                raise FileNotFoundError("forum_comment_not_found")
            if (not is_admin) and int(row["user_id"]) != int(actor_id):
                raise PermissionError("forum_comment_forbidden")

            now = _utc_now_iso()
            conn.execute(
                """
                UPDATE forum_comments
                SET status = 'deleted', body = '[deleted]', updated_at = ?
                WHERE id = ?
                """,
                (now, int(comment_id)),
            )
            self._refresh_post_counters(conn)
            post_id = int(row["post_id"])
        return self.get_forum_post(post_id, viewer_id=actor_id)

    def _resolve_message_recipient(
        self,
        conn: CompatConnection,
        *,
        recipient_id: Any = None,
        recipient_username: Any = "",
    ) -> Dict[str, Any]:
        if str(recipient_id or "").isdigit():
            row = conn.execute(
                "SELECT id, username, display_name, is_active FROM users WHERE id = ?",
                (int(recipient_id),),
            ).fetchone()
        else:
            username = _normalize_whitespace(recipient_username).lower()
            if not username:
                raise ValueError("mail_recipient_required")
            row = conn.execute(
                "SELECT id, username, display_name, is_active FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        if not row:
            raise FileNotFoundError("mail_recipient_not_found")
        if not bool(row.get("is_active", 1)):
            raise PermissionError("mail_recipient_disabled")
        return {
            "id": int(row["id"]),
            "username": row["username"],
            "display_name": row["display_name"] or row["username"],
        }

    def _insert_internal_message(
        self,
        conn: CompatConnection,
        *,
        sender_id: int,
        recipient_id: int,
        subject: str,
        body: str,
        related_type: str = "",
        related_id: int | None = None,
    ) -> int:
        cursor = conn.execute(
            """
            INSERT INTO internal_messages (
                sender_id, recipient_id, subject, body, related_type, related_id,
                is_read, created_at, read_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, NULL)
            """,
            (
                int(sender_id),
                int(recipient_id),
                _normalize_whitespace(subject)[:180],
                str(body or "")[:4000],
                _normalize_whitespace(related_type)[:32],
                int(related_id) if related_id is not None else None,
                _utc_now_iso(),
            ),
        )
        return int(cursor.lastrowid or 0)

    def _is_user_notification_enabled(
        self,
        conn: CompatConnection,
        user_id: int,
        *,
        pref_key: str,
        default: int = 1,
    ) -> bool:
        row = conn.execute(
            f"SELECT is_active, {pref_key} AS pref_value FROM users WHERE id = ?",
            (int(user_id),),
        ).fetchone()
        if not row:
            return False
        if not bool(_to_bool_int(row.get("is_active", 1), 1)):
            return False
        return bool(_to_bool_int(row.get("pref_value"), default))

    def send_internal_message(self, sender_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        subject = _normalize_whitespace((payload or {}).get("subject"))[:180]
        body = str((payload or {}).get("body") or "").strip()
        if len(body) < 1:
            raise ValueError("mail_body_required")
        with self._connect() as conn:
            recipient = self._resolve_message_recipient(
                conn,
                recipient_id=(payload or {}).get("recipient_id"),
                recipient_username=(payload or {}).get("recipient_username", ""),
            )
            if int(recipient["id"]) == int(sender_id):
                raise ValueError("mail_recipient_self")
            message_id = self._insert_internal_message(
                conn,
                sender_id=int(sender_id),
                recipient_id=int(recipient["id"]),
                subject=subject or "绔欏唴绉佷俊",
                body=body,
                related_type=_normalize_whitespace((payload or {}).get("related_type"))[:32],
                related_id=int(payload.get("related_id")) if str(payload.get("related_id", "")).isdigit() else None,
            )
        return {"success": True, "message_id": message_id}

    def _serialize_message_row(self, row: sqlite3.Row | CompatRow) -> Dict[str, Any]:
        return {
            "id": int(row["id"]),
            "subject": row["subject"] or "",
            "body": row["body"] or "",
            "related_type": row.get("related_type", "") or "",
            "related_id": int(row["related_id"]) if row.get("related_id") is not None else None,
            "is_read": bool(row.get("is_read", 0)),
            "created_at": row["created_at"],
            "read_at": row.get("read_at") or "",
            "sender": {
                "id": int(row["sender_id"]),
                "username": row.get("sender_username", "") or "",
                "display_name": row.get("sender_display_name", row.get("sender_username", "")) or "",
                "role": row.get("sender_role", "user") or "user",
            },
            "recipient": {
                "id": int(row["recipient_id"]),
                "username": row.get("recipient_username", "") or "",
                "display_name": row.get("recipient_display_name", row.get("recipient_username", "")) or "",
                "role": row.get("recipient_role", "user") or "user",
            },
        }

    def list_internal_messages(
        self,
        user_id: int,
        *,
        box: str = "inbox",
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        page = max(int(page or 1), 1)
        page_size = min(max(int(page_size or 20), 1), 50)
        offset = (page - 1) * page_size
        box_name = "sent" if str(box or "").lower() == "sent" else "inbox"
        where_sql = "m.sender_id = ?" if box_name == "sent" else "m.recipient_id = ?"
        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    m.*,
                    su.username AS sender_username,
                    su.display_name AS sender_display_name,
                    su.role AS sender_role,
                    ru.username AS recipient_username,
                    ru.display_name AS recipient_display_name,
                    ru.role AS recipient_role
                FROM internal_messages m
                JOIN users su ON su.id = m.sender_id
                JOIN users ru ON ru.id = m.recipient_id
                WHERE {where_sql}
                ORDER BY m.created_at DESC, m.id DESC
                LIMIT ? OFFSET ?
                """,
                (int(user_id), page_size, offset),
            ).fetchall()
            total = int(
                conn.execute(
                    f"SELECT COUNT(*) FROM internal_messages m WHERE {where_sql}",
                    (int(user_id),),
                ).fetchone()[0]
            )
            unread = int(
                conn.execute(
                    "SELECT COUNT(*) FROM internal_messages WHERE recipient_id = ? AND is_read = 0",
                    (int(user_id),),
                ).fetchone()[0]
            )
        return {
            "success": True,
            "box": box_name,
            "items": [self._serialize_message_row(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
            "unread_count": unread,
        }

    def mark_internal_message_read(self, user_id: int, message_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, recipient_id FROM internal_messages WHERE id = ?",
                (int(message_id),),
            ).fetchone()
            if not row:
                raise FileNotFoundError("mail_not_found")
            if int(row["recipient_id"]) != int(user_id):
                raise PermissionError("mail_forbidden")
            conn.execute(
                "UPDATE internal_messages SET is_read = 1, read_at = ? WHERE id = ?",
                (_utc_now_iso(), int(message_id)),
            )
            unread = int(
                conn.execute(
                    "SELECT COUNT(*) FROM internal_messages WHERE recipient_id = ? AND is_read = 0",
                    (int(user_id),),
                ).fetchone()[0]
            )
        return {"success": True, "id": int(message_id), "unread_count": unread}

    def mark_all_internal_messages_read(self, user_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE internal_messages
                SET is_read = 1, read_at = ?
                WHERE recipient_id = ? AND is_read = 0
                """,
                (_utc_now_iso(), int(user_id)),
            )
            updated_count = int(getattr(cursor, "rowcount", 0) or 0)
            unread = int(
                conn.execute(
                    "SELECT COUNT(*) FROM internal_messages WHERE recipient_id = ? AND is_read = 0",
                    (int(user_id),),
                ).fetchone()[0]
            )
        return {"success": True, "updated_count": updated_count, "unread_count": unread}

    def get_notification_summary(self, user_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            user_row = conn.execute(
                """
                SELECT
                    id,
                    notify_mention,
                    notify_reply,
                    notify_email,
                    notify_push,
                    notify_realtime
                FROM users
                WHERE id = ? AND is_active = 1
                """,
                (int(user_id),),
            ).fetchone()
            if not user_row:
                raise FileNotFoundError("user_not_found")

            unread_total = int(
                conn.execute(
                    "SELECT COUNT(*) FROM internal_messages WHERE recipient_id = ? AND is_read = 0",
                    (int(user_id),),
                ).fetchone()[0]
            )
            unread_mentions = int(
                conn.execute(
                    """
                    SELECT COUNT(*)
                    FROM internal_messages
                    WHERE recipient_id = ? AND is_read = 0 AND related_type = 'mention_comment'
                    """,
                    (int(user_id),),
                ).fetchone()[0]
            )
            unread_replies = int(
                conn.execute(
                    """
                    SELECT COUNT(*)
                    FROM internal_messages
                    WHERE recipient_id = ? AND is_read = 0 AND related_type IN ('reply_comment', 'post_comment')
                    """,
                    (int(user_id),),
                ).fetchone()[0]
            )
            recent_rows = conn.execute(
                """
                SELECT
                    m.*,
                    su.username AS sender_username,
                    su.display_name AS sender_display_name,
                    su.role AS sender_role,
                    ru.username AS recipient_username,
                    ru.display_name AS recipient_display_name,
                    ru.role AS recipient_role
                FROM internal_messages m
                JOIN users su ON su.id = m.sender_id
                JOIN users ru ON ru.id = m.recipient_id
                WHERE m.recipient_id = ?
                ORDER BY m.created_at DESC, m.id DESC
                LIMIT 8
                """,
                (int(user_id),),
            ).fetchall()

        realtime_enabled = bool(_to_bool_int(user_row.get("notify_realtime"), 1))
        return {
            "success": True,
            "unread_total": unread_total if realtime_enabled else 0,
            "unread_mentions": unread_mentions,
            "unread_replies": unread_replies,
            "subscriptions": {
                "notify_mention": bool(_to_bool_int(user_row.get("notify_mention"), 1)),
                "notify_reply": bool(_to_bool_int(user_row.get("notify_reply"), 1)),
                "notify_email": bool(_to_bool_int(user_row.get("notify_email"), 0)),
                "notify_push": bool(_to_bool_int(user_row.get("notify_push"), 0)),
                "notify_realtime": realtime_enabled,
            },
            "recent": [self._serialize_message_row(row) for row in recent_rows],
        }

    def _notify_admins_report(
        self,
        conn: CompatConnection,
        *,
        sender_id: int,
        subject: str,
        body: str,
        related_type: str,
        related_id: int,
    ) -> None:
        admins = conn.execute(
            "SELECT id FROM users WHERE role = 'admin' AND is_active = 1 ORDER BY id ASC"
        ).fetchall()
        for admin in admins:
            if int(admin["id"]) == int(sender_id):
                continue
            self._insert_internal_message(
                conn,
                sender_id=int(sender_id),
                recipient_id=int(admin["id"]),
                subject=subject,
                body=body,
                related_type=related_type,
                related_id=int(related_id),
            )

    def report_forum_post(self, reporter_id: int, post_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        reason = _normalize_whitespace((payload or {}).get("reason"))
        detail = _normalize_whitespace((payload or {}).get("detail"))
        if len(reason) < 2:
            raise ValueError("report_reason_too_short")
        with self._connect() as conn:
            post = conn.execute(
                """
                SELECT p.id, p.title, p.user_id, u.display_name AS reporter_name
                FROM forum_posts p
                JOIN users u ON u.id = ?
                WHERE p.id = ? AND p.status IN ('published', 'hidden', 'pending')
                """,
                (int(reporter_id), int(post_id)),
            ).fetchone()
            if not post:
                raise FileNotFoundError("forum_post_not_found")
            now = _utc_now_iso()
            cursor = conn.execute(
                """
                INSERT INTO forum_reports (
                    reporter_id, target_type, post_id, comment_id, reason, detail, status, created_at, handled_at
                )
                VALUES (?, 'post', ?, NULL, ?, ?, 'pending', ?, NULL)
                """,
                (int(reporter_id), int(post_id), reason[:240], detail[:1000], now),
            )
            report_id = int(cursor.lastrowid or 0)
            post_link = f"#/forum/post/{int(post_id)}"
            notice = (
                f"举报人：{post['reporter_name']} (ID {int(reporter_id)})\n"
                f"目标：帖子 #{int(post_id)}《{post['title']}》\n"
                f"站内链接：{post_link}\n"
                f"理由：{reason}\n"
                f"补充：{detail or '无'}\n"
                f"报告编号：{report_id}"
            )
            self._notify_admins_report(
                conn,
                sender_id=int(reporter_id),
                subject=f"[举报] 帖子 #{int(post_id)}",
                body=notice,
                related_type="post_report",
                related_id=int(post_id),
            )
        return {"success": True, "report_id": report_id}

    def report_forum_comment(self, reporter_id: int, comment_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        reason = _normalize_whitespace((payload or {}).get("reason"))
        detail = _normalize_whitespace((payload or {}).get("detail"))
        if len(reason) < 2:
            raise ValueError("report_reason_too_short")
        with self._connect() as conn:
            comment = conn.execute(
                """
                SELECT c.id, c.post_id, c.body, u.display_name AS reporter_name
                FROM forum_comments c
                JOIN users u ON u.id = ?
                WHERE c.id = ? AND c.status IN ('published', 'deleted')
                """,
                (int(reporter_id), int(comment_id)),
            ).fetchone()
            if not comment:
                raise FileNotFoundError("forum_comment_not_found")
            now = _utc_now_iso()
            cursor = conn.execute(
                """
                INSERT INTO forum_reports (
                    reporter_id, target_type, post_id, comment_id, reason, detail, status, created_at, handled_at
                )
                VALUES (?, 'comment', ?, ?, ?, ?, 'pending', ?, NULL)
                """,
                (
                    int(reporter_id),
                    int(comment["post_id"]),
                    int(comment_id),
                    reason[:240],
                    detail[:1000],
                    now,
                ),
            )
            report_id = int(cursor.lastrowid or 0)
            comment_preview = _safe_excerpt(comment["body"] or "", 80)
            post_id = int(comment["post_id"])
            post_link = f"#/forum/post/{post_id}"
            comment_link = f"#/forum/post/{post_id}?comment={int(comment_id)}"
            notice = (
                f"举报人：{comment['reporter_name']} (ID {int(reporter_id)})\n"
                f"目标：评论 #{int(comment_id)}（帖子 #{post_id}）\n"
                f"评论链接：{comment_link}\n"
                f"帖子链接：{post_link}\n"
                f"内容：{comment_preview or '无'}\n"
                f"理由：{reason}\n"
                f"补充：{detail or '无'}\n"
                f"报告编号：{report_id}"
            )
            self._notify_admins_report(
                conn,
                sender_id=int(reporter_id),
                subject=f"[举报] 评论 #{int(comment_id)}",
                body=notice,
                related_type="comment_report",
                related_id=int(comment_id),
            )
        return {"success": True, "report_id": report_id}

    def _translate_news_payload(
        self,
        item: Dict[str, Any],
        include_content: bool = False,
        enable_translate: bool = False,
        target_lang: str = "zh",
    ) -> Dict[str, Any]:
        payload = dict(item or {})
        target = _normalize_target_lang(target_lang)
        title_raw = str(payload.get("title", "") or "")
        summary_raw = str(payload.get("summary", "") or "")
        content_raw = _normalize_article_text(payload.get("content_text", ""), max_len=20000)
        content_blocks_raw = payload.get("content_blocks") if isinstance(payload.get("content_blocks"), list) else []

        title_display = title_raw
        summary_display = summary_raw
        content_display = content_raw
        content_plain_for_translate = _normalize_article_text(_strip_tags_preserve_breaks(content_raw), max_len=6000)
        content_blocks_display: List[Dict[str, Any]] = []
        for block in content_blocks_raw:
            if not isinstance(block, dict):
                continue
            kind = _normalize_whitespace(block.get("type", "")).lower()
            if kind == "text":
                text_val = _normalize_article_text(block.get("text", ""), max_len=1200)
                if text_val:
                    content_blocks_display.append({"type": "text", "text": text_val})
                continue
            if kind in {"image", "video"}:
                url_val = _normalize_whitespace(block.get("url", ""))
                if url_val:
                    content_blocks_display.append({"type": kind, "url": url_val[:512]})

        source_lang = _detect_text_lang(f"{title_raw}\n{summary_raw}\n{content_plain_for_translate[:300]}")
        translated_any = False
        provider = str(getattr(self.translation, "provider", "none") or "none").lower()
        can_translate = provider in {"baidu", "tencent"}
        if can_translate and enable_translate:
            if _needs_translation_to_target(title_raw, target):
                try:
                    title_translated = _normalize_whitespace(self.translation.translate_text(title_raw[:180], target_lang=target))
                    if title_translated and title_translated != title_raw:
                        title_display = title_translated
                        translated_any = True
                except Exception:
                    pass
            if _needs_translation_to_target(summary_raw, target):
                try:
                    summary_translated = _normalize_whitespace(self.translation.translate_text(summary_raw[:600], target_lang=target))
                    if summary_translated and summary_translated != summary_raw:
                        summary_display = summary_translated
                        translated_any = True
                except Exception:
                    pass
            if include_content and _needs_translation_to_target(content_plain_for_translate, target):
                try:
                    content_translated = _normalize_article_text(
                        self.translation.translate_text(content_plain_for_translate[:3000], target_lang=target),
                        max_len=6000,
                    )
                    if content_translated and content_translated != content_plain_for_translate:
                        content_display = content_translated
                        translated_any = True
                except Exception:
                    pass
            if include_content and content_blocks_display:
                translated_blocks = 0
                for block in content_blocks_display:
                    if block.get("type") != "text":
                        continue
                    raw_text = _normalize_article_text(block.get("text", ""), max_len=300)
                    if not raw_text or not _needs_translation_to_target(raw_text, target):
                        continue
                    try:
                        text_translated = _normalize_article_text(
                            self.translation.translate_text(raw_text[:300], target_lang=target),
                            max_len=360,
                        )
                        if text_translated and text_translated != raw_text:
                            block["text"] = text_translated
                            translated_blocks += 1
                            translated_any = True
                    except Exception:
                        continue
                    if translated_blocks >= 16:
                        break

        payload["title_display"] = title_display
        payload["summary_display"] = summary_display
        payload["content_display"] = content_display
        payload["content_blocks_display"] = content_blocks_display
        payload["source_lang"] = source_lang
        payload["target_lang"] = target
        payload["translated"] = bool(
            translated_any
            or (title_display != title_raw)
            or (summary_display != summary_raw)
            or (include_content and content_display != content_raw)
        )
        payload["translation_provider"] = provider
        payload["translation_enabled"] = bool(enable_translate)
        return payload

    def _schedule_news_translation_prewarm(self, seed_rows: List[Dict[str, Any]]) -> None:
        if not self.news_translation_prewarm_enabled:
            return
        provider = str(getattr(self.translation, "provider", "none") or "none").lower()
        if provider not in {"baidu", "tencent"}:
            return
        if not seed_rows:
            return
        target_limit = int(self.news_translation_prewarm_limit or 0)
        if target_limit <= 0:
            return

        thread = threading.Thread(
            target=self._run_news_translation_prewarm,
            args=(seed_rows[:], target_limit),
            daemon=True,
            name="news-translation-prewarm",
        )
        thread.start()

    def _run_news_translation_prewarm(self, seed_rows: List[Dict[str, Any]], target_limit: int) -> None:
        acquired = self._news_translation_prewarm_lock.acquire(blocking=False)
        if not acquired:
            return
        try:
            targets = [lang for lang in self.news_translation_prewarm_targets if lang in {"zh", "en", "ja"}]
            if not targets:
                targets = ["zh", "en", "ja"]
            limit = max(int(target_limit or 0), 0)
            if limit <= 0:
                return

            seen: set[str] = set()
            attempts = 0

            for row in seed_rows or []:
                if attempts >= limit:
                    break
                title = _normalize_article_text((row or {}).get("title", ""), max_len=240)
                summary = _normalize_article_text((row or {}).get("summary", ""), max_len=520)
                content = _normalize_article_text((row or {}).get("content", ""), max_len=1200)
                source_lang = _normalize_target_lang((row or {}).get("lang", ""))
                if not source_lang or source_lang == "zh":
                    source_lang = _detect_text_lang(f"{title}\n{summary}\n{content[:180]}")
                    if source_lang not in {"zh", "en", "ja"}:
                        source_lang = "zh"
                for text in (title, summary, content):
                    if not text:
                        continue
                    for target in targets:
                        if target == source_lang:
                            continue
                        key = f"{target}|{text}"
                        if key in seen:
                            continue
                        seen.add(key)
                        try:
                            self.translation.translate_text(text, target_lang=target)
                        except Exception:
                            pass
                        attempts += 1
                        if attempts >= limit:
                            break
                    if attempts >= limit:
                        break
        finally:
            self._news_translation_prewarm_lock.release()

    def _trim_news_items(self, conn: CompatConnection, max_items: int = 200) -> int:
        max_items = max(int(max_items or 200), 10)
        keep_rows = conn.execute(
            "SELECT id FROM news_items ORDER BY fetched_at DESC, id DESC LIMIT ?",
            (max_items,),
        ).fetchall()
        keep_ids = [int(row["id"]) for row in keep_rows]
        if not keep_ids:
            return 0

        total = int(conn.execute("SELECT COUNT(*) FROM news_items").fetchone()[0])
        if total <= max_items:
            return 0

        placeholders = ", ".join(["?"] * len(keep_ids))
        cursor = conn.execute(f"DELETE FROM news_items WHERE id NOT IN ({placeholders})", keep_ids)
        return int(cursor.rowcount or 0)

    def get_news_item(self, news_id: int, translate: bool = False, target_lang: str = "zh") -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    n.*,
                    s.name AS source_name,
                    s.base_url AS base_url,
                    (
                        SELECT COUNT(*)
                        FROM news_comments nc
                        WHERE nc.news_id = n.id AND nc.status = 'published'
                    ) AS comment_count
                FROM news_items n
                JOIN news_sources s ON s.id = n.source_id
                WHERE n.id = ?
                """,
                (int(news_id),),
            ).fetchone()
            if not row:
                raise FileNotFoundError("news_item_not_found")

            item = self._serialize_news_row(row)
            content_text = _normalize_article_text(item.get("content_text", ""), max_len=16000)
            cover_url = _normalize_whitespace(item.get("cover_url", ""))
            if cover_url and _is_unwanted_image_url(cover_url):
                cover_url = ""
            source_url = _normalize_whitespace(item.get("url", ""))
            cover_backfilled = False
            fetched_at = _parse_iso_datetime(row.get("fetched_at", "") if hasattr(row, "get") else row["fetched_at"])
            age_seconds = None
            if fetched_at:
                age_seconds = (_utc_now() - fetched_at).total_seconds()
            if not cover_url:
                content_images = _extract_image_urls_from_text(content_text, base_url=source_url, limit=1)
                if content_images:
                    cover_url = content_images[0]
                    item["cover_url"] = cover_url
                    cover_backfilled = True

            cached_image_urls = _extract_image_urls_from_text(content_text, base_url=source_url, limit=24)
            cached_video_urls = _extract_video_urls_from_text(content_text, base_url=source_url, limit=8)
            summary_video_urls = _extract_video_urls_from_text(item.get("summary", ""), base_url=source_url, limit=2)
            source_domain = _domain_of(source_url)
            media_probe_domains = (
                "hotacg.com",
                "cxacg.com",
                "yimoe.cc",
                "news.qoo-app.com",
                "chuapp.com",
                "youxichaguan.com",
                "animeanime.jp",
                "comicbook.com",
                "animenewsnetwork.com",
                "gnn.gamer.com.tw",
                "pashplus.jp",
                "mantan-web.jp",
                "animatetimes.com",
                "crunchyroll.com",
            )
            need_media_probe = bool((not cached_video_urls) and (summary_video_urls or any(key in source_domain for key in media_probe_domains)))
            need_image_probe = bool(any(key in source_domain for key in media_probe_domains) and len(cached_image_urls) < 3)
            need_snapshot_domains = (
                "animenewsnetwork.com",
                "gnn.gamer.com.tw",
                "pashplus.jp",
                "comicbook.com",
                "animeanime.jp",
                "mantan-web.jp",
                "myanimelist.net",
            )
            need_snapshot = bool(
                (not content_text)
                or (len(content_text) < 220)
                or (not cover_url)
                or need_media_probe
                or need_image_probe
                or (any(key in source_domain for key in need_snapshot_domains) and "<" in str(content_text or ""))
                or ("myanimelist.net" in source_domain)
                or ("mantan-web.jp" in source_domain)
            )
            if age_seconds is None or age_seconds > 45 * 60:
                need_snapshot = True

            snapshot_images: List[str] = []
            snapshot_videos: List[str] = []
            snapshot_blocks: List[Dict[str, Any]] = []
            should_persist = bool(cover_backfilled)
            if need_snapshot:
                snapshot = self._fetch_article_snapshot(item.get("url", ""))
                snapshot_content = _normalize_article_text(snapshot.get("content_text", ""), max_len=16000)
                snapshot_cover = _normalize_whitespace(snapshot.get("cover_url", ""))
                snapshot_images = [str(x).strip() for x in (snapshot.get("image_urls") or []) if str(x).strip()]
                snapshot_videos = [str(x).strip() for x in (snapshot.get("video_urls") or []) if str(x).strip()]
                snapshot_blocks = [x for x in (snapshot.get("content_blocks") or []) if isinstance(x, dict)]
                if snapshot_content:
                    is_snapshot_quality_ok = _is_snapshot_text_better(
                        content_text,
                        snapshot_content,
                        source_domain,
                    )
                    if is_snapshot_quality_ok and snapshot_content != content_text:
                        content_text = snapshot_content
                        item["content_text"] = content_text
                        should_persist = True
                if (not cover_url) and snapshot_cover:
                    cover_url = snapshot_cover
                    item["cover_url"] = cover_url
                    should_persist = True

                if should_persist or snapshot_images or snapshot_videos:
                    conn.execute(
                        "UPDATE news_items SET content_text = ?, cover_url = ?, fetched_at = ? WHERE id = ?",
                        (
                            content_text,
                            cover_url,
                            _utc_now_iso(),
                            int(news_id),
                        ),
                    )
            elif cover_backfilled:
                conn.execute(
                    "UPDATE news_items SET cover_url = ?, fetched_at = ? WHERE id = ?",
                    (
                        cover_url,
                        _utc_now_iso(),
                        int(news_id),
                    ),
                )

            if not snapshot_images:
                snapshot_images = _extract_image_urls_from_text(content_text, base_url=source_url, limit=12)
            if not snapshot_images and item.get("summary"):
                snapshot_images = _extract_image_urls_from_text(item.get("summary", ""), base_url=source_url, limit=12)
            if (not cover_url) and snapshot_images:
                cover_url = snapshot_images[0]
                item["cover_url"] = cover_url

            if not snapshot_videos:
                snapshot_videos = (
                    cached_video_urls
                    or summary_video_urls
                    or _extract_video_urls_from_text(content_text, base_url=source_url, limit=8)
                )
            if (not snapshot_videos) and ("animenewsnetwork.com" in source_domain) and source_url:
                try:
                    ann_html = self._request_text(source_url, timeout=10)
                    ann_video_candidates: List[str] = []
                    ann_video_candidates.extend(
                        re.findall(r"https?://www\.youtube\.com/embed/[A-Za-z0-9_-]{6,}[^\s\"'<>]*", ann_html, flags=re.I)
                    )
                    for iframe_tag in re.findall(r"<iframe[^>]*>", ann_html, flags=re.I):
                        src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', iframe_tag, flags=re.I)
                        if src_match:
                            ann_video_candidates.append(src_match.group(1))
                    for candidate in ann_video_candidates:
                        normalized = _normalize_media_url(candidate, base_url=source_url)
                        if normalized and _looks_like_video_url(normalized) and normalized not in snapshot_videos:
                            snapshot_videos.append(normalized)
                        if len(snapshot_videos) >= 8:
                            break
                except Exception:
                    pass

            if (not snapshot_blocks) and ("<" in str(content_text or "")):
                snapshot_blocks = _build_content_blocks_from_html(
                    content_text,
                    base_url=source_url,
                    max_blocks=220,
                )

            if (not snapshot_blocks) and (content_text or snapshot_images):
                fallback_blocks: List[Dict[str, Any]] = []
                for paragraph in content_text.split("\n"):
                    text_line = _normalize_whitespace(paragraph)
                    if not text_line:
                        continue
                    fallback_blocks.append({"type": "text", "text": text_line})
                for image_url in snapshot_images:
                    fallback_blocks.append({"type": "image", "url": image_url})
                if snapshot_videos:
                    insert_at = 0
                    for idx, block in enumerate(fallback_blocks):
                        if str(block.get("type", "")).lower() == "text":
                            insert_at = idx + 1
                            break
                    for offset, video_url in enumerate(snapshot_videos):
                        fallback_blocks.insert(insert_at + offset, {"type": "video", "url": video_url})
                snapshot_blocks = fallback_blocks
            elif snapshot_videos:
                has_video_block = any(str(block.get("type", "")).lower() == "video" for block in snapshot_blocks if isinstance(block, dict))
                if not has_video_block:
                    insert_at = 0
                    for idx, block in enumerate(snapshot_blocks):
                        if str((block or {}).get("type", "")).lower() == "text":
                            insert_at = idx + 1
                            break
                    for offset, video_url in enumerate(snapshot_videos):
                        snapshot_blocks.insert(insert_at + offset, {"type": "video", "url": video_url})

            if (not snapshot_videos) and snapshot_blocks:
                snapshot_videos = [
                    str(block.get("url", "")).strip()
                    for block in snapshot_blocks
                    if isinstance(block, dict) and str(block.get("type", "")).lower() == "video" and str(block.get("url", "")).strip()
                ][:8]

            item["content_text"] = content_text
            item["cover_url"] = cover_url
            item["image_urls"] = snapshot_images or ([cover_url] if cover_url else [])
            item["video_urls"] = snapshot_videos
            item["content_blocks"] = snapshot_blocks

        item = self._translate_news_payload(
            item,
            include_content=True,
            enable_translate=bool(translate),
            target_lang=target_lang,
        )
        return {"success": True, "item": item, "translate": bool(translate)}

    def _serialize_news_comment_row(self, row: sqlite3.Row | CompatRow) -> Dict[str, Any]:
        return {
            "id": int(row["id"]),
            "news_id": int(row["news_id"]),
            "body": str(row["body"] or ""),
            "status": str(row["status"] or "published"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"] or "",
            "author": {
                "id": int(row["author_id"]),
                "username": row["author_username"],
                "display_name": row["author_display_name"] or row["author_username"],
                "role": row["author_role"] or "user",
                "avatar_seed": row["author_avatar_seed"] or row["author_username"],
            },
        }

    def list_news_comments(
        self,
        news_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        page = max(int(page or 1), 1)
        page_size = min(max(int(page_size or 20), 1), 80)
        offset = (page - 1) * page_size
        with self._connect() as conn:
            exists = conn.execute("SELECT id FROM news_items WHERE id = ?", (int(news_id),)).fetchone()
            if not exists:
                raise FileNotFoundError("news_item_not_found")
            rows = conn.execute(
                """
                SELECT
                    c.*,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed
                FROM news_comments c
                JOIN users u ON u.id = c.user_id
                WHERE c.news_id = ? AND c.status = 'published'
                ORDER BY c.created_at ASC, c.id ASC
                LIMIT ? OFFSET ?
                """,
                (int(news_id), int(page_size), int(offset)),
            ).fetchall()
            total = int(
                conn.execute(
                    "SELECT COUNT(*) FROM news_comments WHERE news_id = ? AND status = 'published'",
                    (int(news_id),),
                ).fetchone()[0]
            )
        return {
            "success": True,
            "items": [self._serialize_news_comment_row(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    def add_news_comment(self, user_id: int, news_id: int, payload: Any) -> Dict[str, Any]:
        body_raw = payload.get("body") if isinstance(payload, dict) else payload
        body = _normalize_rich_text(body_raw, max_len=1600)
        if len(body) < 2:
            raise ValueError("comment_too_short")
        now_iso = _utc_now_iso()
        with self._connect() as conn:
            self._ensure_user_can_participate(conn, int(user_id))

            news_row = conn.execute("SELECT id FROM news_items WHERE id = ?", (int(news_id),)).fetchone()
            if not news_row:
                raise FileNotFoundError("news_item_not_found")

            cursor = conn.execute(
                """
                INSERT INTO news_comments (news_id, user_id, body, status, created_at, updated_at)
                VALUES (?, ?, ?, 'published', ?, ?)
                """,
                (int(news_id), int(user_id), body, now_iso, now_iso),
            )
            comment_id = int(cursor.lastrowid or 0)
            row = conn.execute(
                """
                SELECT
                    c.*,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed
                FROM news_comments c
                JOIN users u ON u.id = c.user_id
                WHERE c.id = ?
                """,
                (int(comment_id),),
            ).fetchone()
            total = int(
                conn.execute(
                    "SELECT COUNT(*) FROM news_comments WHERE news_id = ? AND status = 'published'",
                    (int(news_id),),
                ).fetchone()[0]
            )
        return {
            "success": True,
            "item": self._serialize_news_comment_row(row),
            "total": total,
        }

    def _seed_defaults(self) -> None:
        categories = [
            {"slug": "anime", "name": "动画讨论", "description": "讨论动画推荐、剧情与角色。", "accent": "#6f8fbd", "sort_order": 1},
            {"slug": "manga", "name": "漫画讨论", "description": "讨论漫画分镜、作者与题材。", "accent": "#83a5c8", "sort_order": 2},
            {"slug": "game", "name": "游戏讨论", "description": "讨论游戏口碑、评论与地区差异。", "accent": "#7292b3", "sort_order": 3},
            {"slug": "cross_region", "name": "跨地域观察", "description": "讨论中日英不同社区的观点差异。", "accent": "#90a9cb", "sort_order": 4},
            {"slug": "paper", "name": "论文与系统", "description": "记录实验与系统迭代。", "accent": "#5c82b4", "sort_order": 5},
        ]
        news_sources = [
            {
                "name": "翼萌动漫网",
                "base_url": "https://www.yimoe.cc/",
                "parser_key": "rss_wordpress_html",
                "feed_url": "https://www.yimoe.cc/feed",
                "is_enabled": 1,
                "priority": 1,
                "note": "综合 ACG 门户，适合承接专题与资讯更新。",
            },
            {
                "name": "橙心社",
                "base_url": "https://www.cxacg.com/",
                "parser_key": "rss_wordpress_html",
                "feed_url": "https://www.cxacg.com/feed|https://cxacg.com/feed|http://www.cxacg.com/feed",
                "is_enabled": 1,
                "priority": 2,
                "note": "专题内容较多，适合补充社区讨论素材。",
            },
            {
                "name": "HotACG",
                "base_url": "https://www.hotacg.com/",
                "parser_key": "rss_wordpress_html",
                "feed_url": "https://www.hotacg.com/feed",
                "is_enabled": 1,
                "priority": 3,
                "note": "热点类 ACG 资讯源，适合每日热讯补充。",
            },
            {
                "name": "Anime News Network",
                "base_url": "https://www.animenewsnetwork.com/",
                "parser_key": "rss",
                "feed_url": "https://www.animenewsnetwork.com/all/rss.xml",
                "is_enabled": 1,
                "priority": 4,
                "note": "高质量英文 ACG 新闻站。",
            },
            {
                "name": "MyAnimeList News",
                "base_url": "https://myanimelist.net/news",
                "parser_key": "rss",
                "feed_url": "https://myanimelist.net/rss/news.xml",
                "is_enabled": 1,
                "priority": 5,
                "note": "英文动画资讯源，可作稳定备份。",
            },
            {
                "name": "Tokyo Otaku Mode",
                "base_url": "https://otakumode.com/news",
                "parser_key": "rss_auto",
                "feed_url": "https://otakumode.com/news/feed",
                "is_enabled": 1,
                "priority": 6,
                "note": "国际向 ACG 资讯流。",
            },
            {
                "name": "巴哈姆特 GNN",
                "base_url": "https://gnn.gamer.com.tw/",
                "parser_key": "rss_auto",
                "feed_url": "https://gnn.gamer.com.tw/rss_utf8.xml",
                "is_enabled": 1,
                "priority": 7,
                "note": "中文(繁体)高活跃游戏动漫资讯，待线上环境验证 RSS 地址后启用。",
            },
            {
                "name": "动漫之家新闻站",
                "base_url": "https://news.idmzj.com/",
                "parser_key": "rss_auto",
                "feed_url": "",
                "is_enabled": 1,
                "priority": 8,
                "note": "中文动漫门户，待线上环境验证可用 feed 后启用。",
            },
            {
                "name": "AnimeAnime.jp",
                "base_url": "https://animeanime.jp/",
                "parser_key": "rss_auto",
                "feed_url": "https://animeanime.jp/rss/index.rdf",
                "is_enabled": 1,
                "priority": 9,
                "note": "日文动画新闻站，待线上环境验证 feed 后启用。",
            },
            {
                "name": "机核 GCORES",
                "base_url": "https://www.gcores.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.gcores.com/rss",
                "is_enabled": 1,
                "priority": 14,
                "note": "中文游戏与泛 ACG 资讯站，建议按需筛选。",
            },
            {
                "name": "QooApp News",
                "base_url": "https://news.qoo-app.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://news.qoo-app.com/en/feed",
                "is_enabled": 1,
                "priority": 15,
                "note": "二次元手游与动画资讯。",
            },
            {
                "name": "Siliconera",
                "base_url": "https://www.siliconera.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.siliconera.com/feed/",
                "is_enabled": 1,
                "priority": 16,
                "note": "英文 ACG/JRPG 新闻源。",
            },
            {
                "name": "Anime Corner",
                "base_url": "https://animecorner.me/",
                "parser_key": "rss_auto",
                "feed_url": "https://animecorner.me/feed/",
                "is_enabled": 1,
                "priority": 17,
                "note": "英文动漫资讯与榜单。",
            },
            {
                "name": "Anime UK News",
                "base_url": "https://animeuknews.net/",
                "parser_key": "rss_auto",
                "feed_url": "https://animeuknews.net/feed/",
                "is_enabled": 1,
                "priority": 18,
                "note": "英文动漫新闻与评论。",
            },
            {
                "name": "Otaku USA Magazine",
                "base_url": "https://otakuusamagazine.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://otakuusamagazine.com/feed/",
                "is_enabled": 1,
                "priority": 19,
                "note": "英文动漫资讯站。",
            },
            {
                "name": "CBR Anime News",
                "base_url": "https://www.cbr.com/category/anime-news/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.cbr.com/category/anime-news/feed/",
                "is_enabled": 1,
                "priority": 20,
                "note": "英文动漫新闻分类流。",
            },
            {
                "name": "ComicBook Anime",
                "base_url": "https://comicbook.com/anime/",
                "parser_key": "rss_auto",
                "feed_url": "https://comicbook.com/anime/feed/",
                "is_enabled": 1,
                "priority": 21,
                "note": "英文动漫娱乐新闻流。",
            },
            {
                "name": "Niche Gamer",
                "base_url": "https://nichegamer.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://nichegamer.com/feed/",
                "is_enabled": 1,
                "priority": 22,
                "note": "英文游戏/ACG 资讯站。",
            },
            {
                "name": "Noisy Pixel",
                "base_url": "https://noisypixel.net/",
                "parser_key": "rss_auto",
                "feed_url": "https://noisypixel.net/feed/",
                "is_enabled": 1,
                "priority": 23,
                "note": "英文日系游戏与动漫资讯。",
            },
            {
                "name": "RPG Site",
                "base_url": "https://www.rpgsite.net/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.rpgsite.net/feed",
                "is_enabled": 1,
                "priority": 24,
                "note": "英文 JRPG / 动漫改编相关资讯。",
            },
            {
                "name": "Anime Feminist",
                "base_url": "https://www.animefeminist.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.animefeminist.com/feed/",
                "is_enabled": 1,
                "priority": 25,
                "note": "英文动漫评论与行业观察。",
            },
            {
                "name": "Anime Trending",
                "base_url": "https://anitrendz.net/",
                "parser_key": "rss_auto",
                "feed_url": "https://anitrendz.net/news/feed/",
                "is_enabled": 1,
                "priority": 26,
                "note": "英文动漫资讯与趋势榜单。",
            },
            {
                "name": "Gematsu",
                "base_url": "https://www.gematsu.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.gematsu.com/feed",
                "is_enabled": 1,
                "priority": 27,
                "note": "英文一手日系游戏/动漫关联资讯站，页面简洁、转载比例较低。",
            },
            {
                "name": "PASH! PLUS",
                "base_url": "https://www.pashplus.jp/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.pashplus.jp/feed/",
                "is_enabled": 1,
                "priority": 28,
                "note": "日文动画与声优资讯站。",
            },
            {
                "name": "Anime Recorder",
                "base_url": "https://www.anime-recorder.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.anime-recorder.com/feed/",
                "is_enabled": 1,
                "priority": 29,
                "note": "日文动画新闻站。",
            },
            {
                "name": "Akiba Souken Anime",
                "base_url": "https://akiba-souken.com/anime/",
                "parser_key": "rss_auto",
                "feed_url": "",
                "is_enabled": 1,
                "priority": 30,
                "note": "日文动画资讯站，待验证 feed 地址。",
            },
            {
                "name": "Dengeki Online Anime",
                "base_url": "https://dengekionline.com/category/anime/",
                "parser_key": "rss_auto",
                "feed_url": "",
                "is_enabled": 1,
                "priority": 31,
                "note": "日文动漫新闻栏目，待验证 feed 地址。",
            },
            {
                "name": "animate Times",
                "base_url": "https://www.animatetimes.com/",
                "parser_key": "rss_auto",
                "feed_url": "",
                "is_enabled": 1,
                "priority": 32,
                "note": "日文动画/声优资讯站，待验证 feed 地址。",
            },
            {
                "name": "MANTANWEB Anime",
                "base_url": "https://mantan-web.jp/anime/",
                "parser_key": "rss_auto",
                "feed_url": "",
                "is_enabled": 1,
                "priority": 33,
                "note": "日文动画/影视资讯站，使用页面解析抓取。",
            },
            {
                "name": "触乐",
                "base_url": "https://www.chuapp.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.chuapp.com/feed",
                "is_enabled": 1,
                "priority": 34,
                "note": "简体中文游戏与ACG文化报道。",
            },
            {
                "name": "游戏葡萄",
                "base_url": "https://youxiputao.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://youxiputao.com/feed",
                "is_enabled": 1,
                "priority": 35,
                "note": "简体中文游戏产业与二次元相关资讯。",
            },
            {
                "name": "游戏茶馆",
                "base_url": "https://youxichaguan.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://youxichaguan.com/feed",
                "is_enabled": 1,
                "priority": 36,
                "note": "简体中文游戏行业资讯。",
            },
            {
                "name": "游民星空",
                "base_url": "https://www.gamersky.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.gamersky.com/rss/",
                "is_enabled": 1,
                "priority": 37,
                "note": "简体中文游戏与动漫向新闻门户。",
            },
            {
                "name": "3DM 游戏",
                "base_url": "https://www.3dmgame.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.3dmgame.com/feed/",
                "is_enabled": 1,
                "priority": 38,
                "note": "简体中文游戏新闻门户，含二次元相关报道。",
            },
            {
                "name": "ACGx",
                "base_url": "https://www.acgx.com/",
                "parser_key": "rss_auto",
                "feed_url": "https://www.acgx.com/feed",
                "is_enabled": 1,
                "priority": 39,
                "note": "简体中文动漫产业观察与新闻站。",
            },
            {
                "name": "动漫星空",
                "base_url": "https://dongman.gamersky.com/",
                "parser_key": "rss_auto",
                "feed_url": "",
                "is_enabled": 1,
                "priority": 40,
                "note": "简体中文动漫资讯站，默认使用页面解析抓取。",
            },
            {
                "name": "游侠动漫",
                "base_url": "https://comic.ali213.net/",
                "parser_key": "rss_auto",
                "feed_url": "",
                "is_enabled": 1,
                "priority": 41,
                "note": "简体中文动漫与游戏跨媒体资讯站。",
            },
        ]

        with self._connect() as conn:
            for category in categories:
                exists = conn.execute(
                    "SELECT id FROM forum_categories WHERE slug = ?",
                    (category["slug"],),
                ).fetchone()
                params = (
                    category["name"],
                    category["description"],
                    category["accent"],
                    category["sort_order"],
                    category["slug"],
                )
                if exists:
                    conn.execute(
                        """
                        UPDATE forum_categories
                        SET name = ?, description = ?, accent = ?, sort_order = ?
                        WHERE slug = ?
                        """,
                        params,
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO forum_categories (slug, name, description, accent, sort_order)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            category["slug"],
                            category["name"],
                            category["description"],
                            category["accent"],
                            category["sort_order"],
                        ),
                    )

            self._seed_user_if_missing(
                conn,
                username="admin",
                password="admin123456",
                display_name="系统管理员",
                role="admin",
                bio="负责审核论坛内容、用户资料和新闻精选。",
                review_status="approved",
                review_note="系统默认管理员",
            )
            self._seed_user_if_missing(
                conn,
                username="demo",
                password="demo123456",
                display_name="演示用户",
                role="user",
                bio="用于展示发帖、评论与点赞流程。",
                review_status="approved",
                review_note="系统默认演示账号",
            )
            self._seed_user_if_missing(
                conn,
                username="lumi",
                password="demo123456",
                display_name="Lumi",
                role="user",
                bio="偏好剧情向与角色成长线，常参与动画和漫画话题。",
                review_status="approved",
                review_note="系统演示扩展账号",
            )
            self._seed_user_if_missing(
                conn,
                username="kaito",
                password="demo123456",
                display_name="海斗",
                role="user",
                bio="偏好 JRPG 和策略讨论，常分享跨平台体验。",
                review_status="approved",
                review_note="系统演示扩展账号",
            )
            self._seed_user_if_missing(
                conn,
                username="mika",
                password="demo123456",
                display_name="Mika",
                role="user",
                bio="关注跨地域评价差异，活跃于数据实验贴。",
                review_status="approved",
                review_note="系统演示扩展账号",
            )

            for source in news_sources:
                exists = conn.execute(
                    "SELECT id FROM news_sources WHERE name = ?",
                    (source["name"],),
                ).fetchone()
                params = (
                    source["base_url"],
                    source["parser_key"],
                    source["feed_url"],
                    int(source.get("is_enabled", 1)),
                    source["priority"],
                    source["note"],
                    source["name"],
                )
                if exists:
                    conn.execute(
                        """
                        UPDATE news_sources
                        SET base_url = ?, parser_key = ?, feed_url = ?, is_enabled = ?, priority = ?, note = ?
                        WHERE name = ?
                        """,
                        params,
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO news_sources (name, base_url, parser_key, feed_url, is_enabled, priority, note)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            source["name"],
                            source["base_url"],
                            source["parser_key"],
                            source["feed_url"],
                            int(source.get("is_enabled", 1)),
                            source["priority"],
                            source["note"],
                        ),
                    )

            self._cleanup_removed_news_sources(conn)
            self._apply_en_jp_source_filter(conn)

            if int(conn.execute("SELECT COUNT(*) FROM forum_posts").fetchone()[0]) == 0:
                self._seed_forum_posts(conn)
            self._ensure_demo_forum_showcase(conn)
            if int(conn.execute("SELECT COUNT(*) FROM news_items").fetchone()[0]) == 0:
                self._seed_news_items(conn)
            self._refresh_post_counters(conn)
            current_refresh_config = self._get_news_refresh_config_in_conn(conn)
            if not current_refresh_config.get("updated_at"):
                self._save_news_refresh_config_in_conn(conn, current_refresh_config, updated_by="seed")

    def _cleanup_removed_news_sources(self, conn: CompatConnection) -> None:
        # Keep only the long-term stable sources requested by the user.
        keep_sources = {
            "翼萌动漫网",
            "橙心社",
            "HotACG",
            "Anime News Network",
            "MyAnimeList News",
            "巴哈姆特 GNN",
            "AnimeAnime.jp",
            "ComicBook Anime",
            "Gematsu",
            "PASH! PLUS",
            "触乐",
            "游戏茶馆",
            "animate Times",
            "MANTANWEB Anime",
        }
        rows = conn.execute("SELECT id, name FROM news_sources").fetchall()
        for row in rows:
            source_name = str(row["name"] or "")
            if source_name in keep_sources:
                continue
            source_id = int(row["id"])
            conn.execute("DELETE FROM news_items WHERE source_id = ?", (source_id,))
            conn.execute("DELETE FROM news_sources WHERE id = ?", (source_id,))

    def _apply_en_jp_source_filter(self, conn: CompatConnection) -> None:
        english_sources = [
            "Anime News Network",
            "MyAnimeList News",
            "Tokyo Otaku Mode",
            "QooApp News",
            "Siliconera",
            "Anime Corner",
            "Anime UK News",
            "Otaku USA Magazine",
            "CBR Anime News",
            "ComicBook Anime",
            "Niche Gamer",
            "Noisy Pixel",
            "RPG Site",
            "Anime Feminist",
            "Anime Trending",
            "Gematsu",
        ]
        japanese_sources = [
            "AnimeAnime.jp",
            "PASH! PLUS",
            "Anime Recorder",
            "Akiba Souken Anime",
            "Dengeki Online Anime",
            "animate Times",
            "MANTANWEB Anime",
        ]

        def choose_top_two(pool: List[str], fallback: List[str]) -> List[str]:
            picked: List[str] = []
            stats: List[Dict[str, Any]] = []
            for name in pool:
                row = conn.execute(
                    """
                    SELECT
                        s.name AS source_name,
                        s.priority AS priority,
                        COALESCE(COUNT(n.id), 0) AS item_count,
                        COALESCE(SUM(CASE WHEN COALESCE(TRIM(n.cover_url), '') <> '' THEN 1 ELSE 0 END), 0) AS cover_count,
                        COALESCE(AVG(LENGTH(COALESCE(n.content_text, ''))), 0) AS avg_len
                    FROM news_sources s
                    LEFT JOIN news_items n ON n.source_id = s.id
                    WHERE s.name = ?
                    GROUP BY s.id, s.name, s.priority
                    """,
                    (name,),
                ).fetchone()
                if not row:
                    continue
                item_count = int(row["item_count"] or 0)
                cover_count = int(row["cover_count"] or 0)
                avg_len = float(row["avg_len"] or 0.0)
                cover_ratio = (cover_count / item_count) if item_count > 0 else 0.0
                score = (item_count * 1.2) + (cover_ratio * 18.0) + min(avg_len / 650.0, 8.0)
                stats.append(
                    {
                        "name": str(row["source_name"]),
                        "score": float(score),
                        "item_count": item_count,
                        "priority": int(row["priority"] or 0),
                    }
                )
            stats.sort(
                key=lambda x: (x["item_count"] > 0, x["score"], -x["priority"]),
                reverse=True,
            )
            for record in stats:
                if len(picked) >= 2:
                    break
                picked.append(record["name"])
            for name in fallback:
                if len(picked) >= 2:
                    break
                if name in pool and name not in picked:
                    picked.append(name)
            return picked[:2]

        keep_english = choose_top_two(
            english_sources,
            fallback=["Anime News Network", "MyAnimeList News"],
        )
        keep_japanese = choose_top_two(
            japanese_sources,
            fallback=["AnimeAnime.jp", "PASH! PLUS"],
        )
        # Keep explicitly requested English backup source and active JP trial source enabled.
        always_keep = {
            "MyAnimeList News",
            "animate Times",
            "MANTANWEB Anime",
            "Gematsu",
        }
        keep_set = set(keep_english + keep_japanese) | always_keep
        optimize_pool = set(english_sources + japanese_sources) | always_keep
        for name in optimize_pool:
            conn.execute(
                "UPDATE news_sources SET is_enabled = ? WHERE name = ?",
                (1 if name in keep_set else 0, name),
            )

    def _seed_user_if_missing(
        self,
        conn: CompatConnection,
        username: str,
        password: str,
        display_name: str,
        role: str,
        bio: str,
        review_status: str = "approved",
        review_note: str = "",
    ) -> None:
        exists = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if exists:
            conn.execute(
                """
                UPDATE users
                SET display_name = ?, role = ?, bio = ?, review_status = ?, review_note = ?, reviewed_at = ?, is_active = 1, muted_until = ''
                WHERE username = ?
                """,
                (
                    display_name,
                    role,
                    bio,
                    review_status,
                    review_note,
                    _utc_now_iso(),
                    username,
                ),
            )
            return
        conn.execute(
            """
            INSERT INTO users (
                username, display_name, password_hash, role, bio, avatar_seed, created_at,
                last_login_at, is_active, review_status, review_note, reviewed_at, muted_until
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 1, ?, ?, ?, '')
            """,
            (
                username,
                display_name,
                generate_password_hash(password),
                role,
                bio,
                username,
                _utc_now_iso(),
                review_status,
                review_note,
                _utc_now_iso(),
            ),
        )

    def _seed_forum_posts(self, conn: CompatConnection) -> None:
        category_rows = conn.execute("SELECT id, slug FROM forum_categories").fetchall()
        category_map = {str(row["slug"]): int(row["id"]) for row in category_rows}
        user_rows = conn.execute("SELECT id, username FROM users").fetchall()
        user_map = {str(row["username"]): int(row["id"]) for row in user_rows}
        now = _utc_now()
        posts = [
            {
                "username": "admin",
                "category": "paper",
                "title": "如何把 SVD / LightGCN / 融合重排做成统一对照实验？",
                "body": "建议拆成两层：第一层比较基础模型 RMSE/MAE；第二层在同候选集合下做消融，比较 meta/NLP/region/guardrail 的贡献。",
                "tags": ["SVD", "LightGCN", "娑堣瀺瀹為獙", "NDCG"],
                "item_type": "",
                "item_title": "论文实验",
                "pinned": 1,
                "featured": 1,
                "locked": 0,
                "status": "published",
                "offset_hours": 28,
            },
            {
                "username": "demo",
                "category": "anime",
                "title": "你会把《CLANNAD》归到哪类相似作品里？",
                "body": "我更在意情绪曲线和家庭主题，不只是校园恋爱标签。希望系统能稳定给到 AFTER STORY 相关内容。",
                "tags": ["CLANNAD", "催泪", "Key社", "动画"],
                "item_type": "anime",
                "item_title": "CLANNAD",
                "pinned": 0,
                "featured": 1,
                "locked": 0,
                "status": "published",
                "offset_hours": 17,
            },
            {
                "username": "admin",
                "category": "cross_region",
                "title": "同一作品在中日英社区的评价差异，值得单独做讨论墙吗？",
                "body": "很值得。比如中文区更看剧情，日文区更看声优与原作关联。建议把来源站点和地区标签在帖子里展示。",
                "tags": ["跨地域", "评价差异", "讨论墙"],
                "item_type": "",
                "item_title": "跨区实验",
                "pinned": 0,
                "featured": 0,
                "locked": 0,
                "status": "published",
                "offset_hours": 9,
            },
        ]
        for post in posts:
            created_at = (now - timedelta(hours=post["offset_hours"])).isoformat()
            excerpt = _safe_excerpt(post["body"], 120)
            conn.execute(
                """
                INSERT INTO forum_posts (
                    user_id, category_id, title, body, excerpt, tags_json, item_type, item_id, item_title,
                    pinned, locked, featured, status, view_count, like_count, comment_count, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                """,
                (
                    user_map[post["username"]],
                    category_map[post["category"]],
                    post["title"],
                    post["body"],
                    excerpt,
                    json.dumps(post["tags"], ensure_ascii=False),
                    post["item_type"],
                    post["item_title"],
                    int(post["pinned"]),
                    int(post["locked"]),
                    int(post["featured"]),
                    post["status"],
                    3 if post["featured"] else 1,
                    created_at,
                    created_at,
                ),
            )

        post_rows = conn.execute("SELECT id, title FROM forum_posts ORDER BY id ASC").fetchall()
        post_map = {str(row["title"]): int(row["id"]) for row in post_rows}
        comments = [
            {
                "post_title": "如何把 SVD / LightGCN / 融合重排做成统一对照实验？",
                "username": "demo",
                "body": "同意，人工评测 0/1/2 分可以直接转成相关性均值和高相关占比，展示会更直观。",
                "offset_hours": 22,
            },
            {
                "post_title": "如何把 SVD / LightGCN / 融合重排做成统一对照实验？",
                "username": "admin",
                "body": "后续如果补齐 MySQL 版用户与论坛数据，也可以顺带展示系统工程层面的完整度。",
                "offset_hours": 18,
            },
            {
                "post_title": "你会把《CLANNAD》归到哪类相似作品里？",
                "username": "admin",
                "body": "如果把论坛热词和别名映射打通，像 Key 社、催泪系这类词就能直接反馈匹配质量。",
                "offset_hours": 12,
            },
        ]
        for comment in comments:
            created_at = (now - timedelta(hours=comment["offset_hours"])).isoformat()
            conn.execute(
                """
                INSERT INTO forum_comments (post_id, user_id, body, parent_id, status, created_at)
                VALUES (?, ?, ?, NULL, 'published', ?)
                """,
                (
                    post_map[comment["post_title"]],
                    user_map[comment["username"]],
                    comment["body"],
                    created_at,
                ),
            )

    def _ensure_demo_forum_showcase(self, conn: CompatConnection) -> None:
        category_rows = conn.execute("SELECT id, slug FROM forum_categories").fetchall()
        category_map = {str(row["slug"]): int(row["id"]) for row in category_rows}
        user_rows = conn.execute("SELECT id, username FROM users").fetchall()
        user_map = {str(row["username"]): int(row["id"]) for row in user_rows}
        now = _utc_now()

        showcase_posts = [
            {
                "username": "admin",
                "category": "paper",
                "title": "[实验复现] LightGCN 在动画冷启动上的召回对照",
                "body": (
                    "我们把候选集固定为 600 部动画，比较 SVD / LightGCN / 融合重排三组配置。\n"
                    "[b]当前结论[/b]：\n"
                    "1) LightGCN 在 cold-start 用户上 Recall@20 更稳；\n"
                    "2) 融合重排能改善热门头部偏置；\n"
                    "3) 人工评测建议按 0/1/2 相关度记录。\n"
                    "[code]metric = {'Recall@20': 0.412, 'NDCG@10': 0.287}[/code]"
                ),
                "tags": ["LightGCN", "冷启动", "Ablation", "Recall@20"],
                "item_type": "anime",
                "item_title": "实验样本池",
                "pinned": 1,
                "featured": 1,
                "locked": 0,
                "status": "published",
                "offset_hours": 68,
            },
            {
                "username": "lumi",
                "category": "anime",
                "title": "[求片单] 看完《孤独摇滚！》后想补乐队题材",
                "body": (
                    "偏好：女性主角、成长线、演出现场氛围，不要太沉重。\n"
                    "如果是 12~24 集优先，剧场版也可以。"
                ),
                "tags": ["孤独摇滚", "乐队", "校园", "求推荐"],
                "item_type": "anime",
                "item_title": "孤独摇滚！",
                "pinned": 0,
                "featured": 1,
                "locked": 0,
                "status": "published",
                "offset_hours": 56,
            },
            {
                "username": "mika",
                "category": "cross_region",
                "title": "[跨地域观察] 同一部番在中/日/英评论区为何分歧明显？",
                "body": (
                    "同一作品在三个语种社区里，评分差异能到 1.3 分以上。\n"
                    "大家更认可按“剧情 / 作画 / 声优 / 文化语境”四维拆分，还是按站点拆分？"
                ),
                "tags": ["跨地域", "语义差异", "评分分歧", "舆情"],
                "item_type": "",
                "item_title": "多语种社区对照",
                "pinned": 0,
                "featured": 0,
                "locked": 0,
                "status": "published",
                "offset_hours": 43,
            },
            {
                "username": "kaito",
                "category": "game",
                "title": "[游戏讨论] JRPG 剧情向推荐，评分和评测权重该怎么配？",
                "body": (
                    "我现在是用户评分 60%、编辑评测 25%、论坛讨论热度 15%。\n"
                    "想听听大家有没有更稳的配法，尤其是防止“首发冲分”影响。"
                ),
                "tags": ["JRPG", "权重配置", "评分系统", "抗噪声"],
                "item_type": "game",
                "item_title": "JRPG 推荐实验",
                "pinned": 0,
                "featured": 0,
                "locked": 0,
                "status": "published",
                "offset_hours": 36,
            },
            {
                "username": "demo",
                "category": "manga",
                "title": "[漫画安利] 近三年你最想二刷的完结作品是哪部？",
                "body": (
                    "我先提名《迷宫饭》和《电锯人 第一部》。\n"
                    "欢迎按“剧情节奏 / 分镜设计 / 情绪后劲”三个维度来安利。"
                ),
                "tags": ["漫画", "完结作品", "二刷", "安利"],
                "item_type": "manga",
                "item_title": "完结漫画讨论",
                "pinned": 0,
                "featured": 1,
                "locked": 0,
                "status": "published",
                "offset_hours": 30,
            },
            {
                "username": "admin",
                "category": "paper",
                "title": "[系统反馈] 论坛 BBCode 与富文本展示测试贴",
                "body": (
                    "用于验证 [b]粗体[/b]、[i]斜体[/i]、[u]下划线[/u]、[s]删除线[/s]、"
                    "[quote]引用[/quote]、[code]代码块[/code]、[url=https://example.com]链接[/url]、"
                    "[img]https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=800&q=60[/img]。\n"
                    "请在评论里继续补充移动端显示与换行测试结果。"
                ),
                "tags": ["BBCode", "UI测试", "格式兼容", "调试"],
                "item_type": "",
                "item_title": "编辑器兼容测试",
                "pinned": 0,
                "featured": 0,
                "locked": 0,
                "status": "published",
                "offset_hours": 14,
            },
        ]

        post_id_map: Dict[str, int] = {}
        for post in showcase_posts:
            category_id = category_map.get(str(post["category"]))
            user_id = user_map.get(str(post["username"]))
            if not category_id or not user_id:
                continue
            title = str(post["title"]).strip()
            existing = conn.execute("SELECT id FROM forum_posts WHERE title = ?", (title,)).fetchone()
            if existing:
                post_id_map[title] = int(existing["id"])
                continue
            created_at = (now - timedelta(hours=int(post["offset_hours"]))).isoformat()
            excerpt = _safe_excerpt(post["body"], 120)
            cursor = conn.execute(
                """
                INSERT INTO forum_posts (
                    user_id, category_id, title, body, excerpt, tags_json, item_type, item_id, item_title,
                    pinned, locked, featured, status, view_count, like_count, comment_count, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                """,
                (
                    user_id,
                    category_id,
                    title,
                    post["body"],
                    excerpt,
                    json.dumps(post["tags"], ensure_ascii=False),
                    post["item_type"],
                    post["item_title"],
                    int(post["pinned"]),
                    int(post["locked"]),
                    int(post["featured"]),
                    post["status"],
                    5 if post["featured"] else 2,
                    created_at,
                    created_at,
                ),
            )
            post_id = int(cursor.lastrowid or 0)
            if post_id > 0:
                post_id_map[title] = post_id

        showcase_comments = [
            {
                "key": "p1-c1",
                "post_title": "[实验复现] LightGCN 在动画冷启动上的召回对照",
                "username": "demo",
                "body": "这个实验结构很清晰，建议补一列 [b]Coverage@20[/b]，防止只看命中率。",
                "offset_hours": 51,
            },
            {
                "key": "p1-c2",
                "post_title": "[实验复现] LightGCN 在动画冷启动上的召回对照",
                "username": "mika",
                "body": "[quote]建议补一列 Coverage@20[/quote]同意，再加按地区拆分的热度惩罚会更完整。",
                "parent_key": "p1-c1",
                "offset_hours": 48,
            },
            {
                "key": "p1-c3",
                "post_title": "[实验复现] LightGCN 在动画冷启动上的召回对照",
                "username": "admin",
                "body": "[code]ablation = ['meta', 'region', 'nlp', 'guardrail'][/code]下一版我会把各模块单独开关。",
                "offset_hours": 46,
            },
            {
                "key": "p2-c1",
                "post_title": "[求片单] 看完《孤独摇滚！》后想补乐队题材",
                "username": "kaito",
                "body": "[b]先补《轻音少女》[/b]，再看《吹响！上低音号》，风格跨度刚好。",
                "offset_hours": 40,
            },
            {
                "key": "p2-c2",
                "post_title": "[求片单] 看完《孤独摇滚！》后想补乐队题材",
                "username": "demo",
                "body": "如果想要偏 live 演出感，可以试试 [url=https://myanimelist.net/anime/36296]BanG Dream![/url]。",
                "offset_hours": 39,
            },
            {
                "key": "p2-c3",
                "post_title": "[求片单] 看完《孤独摇滚！》后想补乐队题材",
                "username": "lumi",
                "body": "[quote]先补《轻音少女》[/quote]收到！我今晚就开看。",
                "parent_key": "p2-c1",
                "offset_hours": 38,
            },
            {
                "key": "p3-c1",
                "post_title": "[跨地域观察] 同一部番在中/日/英评论区为何分歧明显？",
                "username": "admin",
                "body": "中文区更看剧情闭环，日文区更看角色经营，英文区讨论制作公司与改编忠实度更多。",
                "offset_hours": 30,
            },
            {
                "key": "p3-c2",
                "post_title": "[跨地域观察] 同一部番在中/日/英评论区为何分歧明显？",
                "username": "mika",
                "body": "[color=#5a7fb0]我把样本做成了三语词云[/color]，晚点贴图和原始表格。",
                "offset_hours": 29,
            },
            {
                "key": "p3-c3",
                "post_title": "[跨地域观察] 同一部番在中/日/英评论区为何分歧明显？",
                "username": "demo",
                "body": "[img]https://images.unsplash.com/photo-1515378791036-0648a3ef77b2?auto=format&fit=crop&w=800&q=60[/img]",
                "offset_hours": 28,
            },
            {
                "key": "p4-c1",
                "post_title": "[游戏讨论] JRPG 剧情向推荐，评分和评测权重该怎么配？",
                "username": "demo",
                "body": "我会给用户评分 60%，媒体评测 25%，社区热帖 15%。",
                "offset_hours": 24,
            },
            {
                "key": "p4-c2",
                "post_title": "[游戏讨论] JRPG 剧情向推荐，评分和评测权重该怎么配？",
                "username": "kaito",
                "body": "[center]我更偏向 50/30/20[/center]，因为社区热帖在首发阶段波动太大。",
                "parent_key": "p4-c1",
                "offset_hours": 23,
            },
            {
                "key": "p5-c1",
                "post_title": "[漫画安利] 近三年你最想二刷的完结作品是哪部？",
                "username": "lumi",
                "body": "《葬送的芙莉莲》每次二刷都能看到新细节，台词回收特别密。",
                "offset_hours": 19,
            },
            {
                "key": "p5-c2",
                "post_title": "[漫画安利] 近三年你最想二刷的完结作品是哪部？",
                "username": "admin",
                "body": "我补一个《迷宫饭》，设定埋线和叙事节奏都很耐看。",
                "offset_hours": 18,
            },
            {
                "key": "p6-c1",
                "post_title": "[系统反馈] 论坛 BBCode 与富文本展示测试贴",
                "username": "mika",
                "body": "[i]斜体[/i] + [u]下划线[/u] + [s]删除线[/s] 都正常，移动端折行也没问题。",
                "offset_hours": 9,
            },
            {
                "key": "p6-c2",
                "post_title": "[系统反馈] 论坛 BBCode 与富文本展示测试贴",
                "username": "demo",
                "body": "[url=https://example.com]外链测试[/url] 通过，准备继续测深色背景和长链接截断。",
                "offset_hours": 8,
            },
        ]

        comment_id_map: Dict[str, int] = {}
        for comment in showcase_comments:
            post_id = post_id_map.get(str(comment["post_title"]))
            user_id = user_map.get(str(comment["username"]))
            if not post_id or not user_id:
                continue
            body = str(comment["body"] or "").strip()
            if not body:
                continue
            existing = conn.execute(
                "SELECT id FROM forum_comments WHERE post_id = ? AND user_id = ? AND body = ? LIMIT 1",
                (int(post_id), int(user_id), body),
            ).fetchone()
            if existing:
                comment_id_map[str(comment["key"])] = int(existing["id"])
                continue
            parent_id = None
            parent_key = str(comment.get("parent_key") or "").strip()
            if parent_key:
                parent_id = comment_id_map.get(parent_key)
            created_at = (now - timedelta(hours=int(comment.get("offset_hours", 6)))).isoformat()
            cursor = conn.execute(
                """
                INSERT INTO forum_comments (post_id, user_id, body, parent_id, status, created_at)
                VALUES (?, ?, ?, ?, 'published', ?)
                """,
                (int(post_id), int(user_id), body, parent_id, created_at),
            )
            inserted_id = int(cursor.lastrowid or 0)
            if inserted_id > 0:
                comment_id_map[str(comment["key"])] = inserted_id

    def _seed_news_items(self, conn: CompatConnection) -> None:
        source_rows = conn.execute("SELECT id, name FROM news_sources").fetchall()
        source_map = {str(row["name"]): int(row["id"]) for row in source_rows}
        now = _utc_now()
        items = [
            {
                "source": "翼萌动漫网",
                "title": "推荐系统新增论坛模块，支持围绕作品结果直接发帖讨论",
                "summary": "论坛将推荐结果、口碑与地区差异讨论连在一起，帮助把推荐命中感沉淀为用户反馈。",
                "url": "https://www.yimoe.cc/",
                "tags": ["系统更新", "论坛", "ACG"],
                "featured": 1,
                "offset_hours": 20,
            },
            {
                "source": "橙心社",
                "title": "多源新闻流补齐“正在发生”的内容，让讨论不止停留在静态条目",
                "summary": "新闻模块适合承接新番开播、联动活动、剧场版上映与作者动态等时效内容。",
                "url": "https://www.cxacg.com/",
                "tags": ["新闻流", "新番", "联动"],
                "featured": 1,
                "offset_hours": 11,
            },
            {
                "source": "HotACG",
                "title": "热点资讯可作为论坛热帖入口，帮助用户从推荐页跳到社区讨论",
                "summary": "当新闻、作品卡片和论坛话题互相可跳转时，系统会更像完整门户。",
                "url": "https://www.hotacg.com/",
                "tags": ["热点", "门户化", "社区"],
                "featured": 0,
                "offset_hours": 7,
            },
        ]
        for item in items:
            if item["source"] not in source_map:
                continue
            published_at = (now - timedelta(hours=item["offset_hours"])).isoformat()
            conn.execute(
                """
                INSERT INTO news_items (
                    source_id, title, summary, url, cover_url, published_at,
                    author, tags_json, fetched_at, featured
                )
                VALUES (?, ?, ?, ?, '', ?, '', ?, ?, ?)
                """,
                (
                    source_map[item["source"]],
                    item["title"],
                    item["summary"],
                    item["url"],
                    published_at,
                    json.dumps(item["tags"], ensure_ascii=False),
                    _utc_now_iso(),
                    int(item["featured"]),
                ),
            )

    def _serialize_user_row(self, row: sqlite3.Row | CompatRow | _AuthUser | None) -> Optional[Dict[str, Any]]:
        if not row:
            return None
        if isinstance(row, _AuthUser):
            payload = row.__dict__
        else:
            payload = dict(row)
        username = str(payload.get("username") or "")
        muted_until = _normalize_whitespace(payload.get("muted_until", ""))
        muted_until_dt = _parse_iso_datetime(muted_until)
        if muted_until_dt and muted_until_dt <= _utc_now():
            muted_until = ""
            muted_until_dt = None
        return {
            "id": int(payload["id"]),
            "username": username,
            "display_name": payload.get("display_name") or username,
            "role": payload.get("role") or "user",
            "bio": payload.get("bio") or "",
            "avatar_seed": payload.get("avatar_seed") or username,
            "bangumi_user": payload.get("bangumi_user") or "",
            "steam_id": payload.get("steam_id") or "",
            "notify_mention": bool(_to_bool_int(payload.get("notify_mention"), 1)),
            "notify_reply": bool(_to_bool_int(payload.get("notify_reply"), 1)),
            "notify_email": bool(_to_bool_int(payload.get("notify_email"), 0)),
            "notify_push": bool(_to_bool_int(payload.get("notify_push"), 0)),
            "notify_realtime": bool(_to_bool_int(payload.get("notify_realtime"), 1)),
            "created_at": payload.get("created_at") or "",
            "last_login_at": payload.get("last_login_at") or "",
            "is_active": bool(payload.get("is_active", 1)),
            "review_status": payload.get("review_status") or "approved",
            "review_note": payload.get("review_note") or "",
            "reviewed_at": payload.get("reviewed_at") or "",
            "muted_until": muted_until_dt.isoformat() if muted_until_dt else "",
            "is_muted": bool(muted_until_dt),
        }

    def _parse_auth_user(self, row: sqlite3.Row | CompatRow | None) -> Optional[_AuthUser]:
        if not row:
            return None
        payload = dict(row)
        username = str(payload.get("username") or "")
        return _AuthUser(
            id=int(payload["id"]),
            username=username,
            display_name=payload.get("display_name") or username,
            role=payload.get("role") or "user",
            bio=payload.get("bio") or "",
            avatar_seed=payload.get("avatar_seed") or username,
            created_at=payload.get("created_at") or "",
        )

    def register_user(self, username: str, password: str, display_name: str = "") -> Dict[str, Any]:
        username = _normalize_whitespace(username).lower()
        display_name = _normalize_whitespace(display_name) or username
        if not re.fullmatch(r"[a-z0-9_]{3,24}", username):
            raise ValueError("username_invalid")
        if len(password or "") < 6:
            raise ValueError("password_too_short")

        now = _utc_now_iso()
        with self._connect() as conn:
            exists = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            if exists:
                raise ValueError("username_exists")
            cursor = conn.execute(
                """
                INSERT INTO users (
                    username, display_name, password_hash, role, bio, avatar_seed, created_at,
                    last_login_at, is_active, review_status, review_note, reviewed_at, muted_until
                )
                VALUES (?, ?, ?, 'user', '', ?, ?, NULL, 1, 'approved', '自动通过注册', ?, '')
                """,
                (username, display_name[:24], generate_password_hash(password), username, now, now),
            )
            user_id = int(cursor.lastrowid)
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        token = self._create_token(user_id)
        return {"user": self._serialize_user_row(row), "token": token}

    def create_forum_post(self, user_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        title = _normalize_whitespace(payload.get("title"))
        body = _normalize_rich_text(payload.get("body"), max_len=20000)
        category_slug = _normalize_whitespace(payload.get("category")) or "paper"
        tags = _safe_tags(payload.get("tags"))
        # 论坛发帖面板仅保留“分类 + 标签”，关联字段保持为空以兼容旧库结构。
        item_type = ""
        item_id = ""
        item_title = ""

        title_min_len = max(2, _safe_int(os.environ.get("FORUM_POST_TITLE_MIN_LEN", "2"), 2))
        body_min_len = max(2, _safe_int(os.environ.get("FORUM_POST_BODY_MIN_LEN", "2"), 2))
        if len(title) < title_min_len:
            raise ValueError("title_too_short")
        if len(body) < body_min_len:
            raise ValueError("body_too_short")

        now = _utc_now_iso()
        with self._connect() as conn:
            actor_row = self._ensure_user_can_participate(conn, int(user_id))
            category_row = conn.execute(
                "SELECT id FROM forum_categories WHERE slug = ?",
                (category_slug,),
            ).fetchone()
            if not category_row:
                raise ValueError("category_not_found")
            role = _normalize_whitespace(actor_row.get("role", "")).lower() if hasattr(actor_row, "get") else "user"
            initial_status = "published" if role == "admin" else "pending"
            cursor = conn.execute(
                """
                INSERT INTO forum_posts (
                    user_id, category_id, title, body, excerpt, tags_json, item_type, item_id, item_title,
                    pinned, locked, featured, status, view_count, like_count, comment_count, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, 0, 0, 0, ?, ?)
                """,
                (
                    user_id,
                    int(category_row["id"]),
                    title[:120],
                    body,
                    _safe_excerpt(body, 140),
                    json.dumps(tags, ensure_ascii=False),
                    item_type,
                    item_id,
                    item_title,
                    initial_status,
                    now,
                    now,
                ),
            )
            post_id = int(cursor.lastrowid)
            post_row = conn.execute(
                """
                SELECT
                    p.*,
                    c.slug AS category_slug,
                    c.name AS category_name,
                    c.accent AS category_accent,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed,
                    0 AS favorite_count,
                    0 AS liked_by_me,
                    0 AS favorited_by_me
                FROM forum_posts p
                JOIN forum_categories c ON c.id = p.category_id
                JOIN users u ON u.id = p.user_id
                WHERE p.id = ?
                """,
                (post_id,),
            ).fetchone()
        return {"success": True, "post": self._serialize_post_row(post_row), "status": initial_status}

    def toggle_forum_like(self, user_id: int, post_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            self._ensure_user_can_participate(conn, int(user_id))
            existing = conn.execute(
                "SELECT 1 FROM forum_likes WHERE user_id = ? AND post_id = ?",
                (user_id, post_id),
            ).fetchone()
            if existing:
                conn.execute(
                    "DELETE FROM forum_likes WHERE user_id = ? AND post_id = ?",
                    (user_id, post_id),
                )
                liked = False
            else:
                conn.execute(
                    "INSERT INTO forum_likes (user_id, post_id, created_at) VALUES (?, ?, ?)",
                    (user_id, post_id, _utc_now_iso()),
                )
                liked = True

            like_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM forum_likes WHERE post_id = ?",
                    (post_id,),
                ).fetchone()[0]
            )
            conn.execute(
                "UPDATE forum_posts SET like_count = ?, updated_at = ? WHERE id = ?",
                (like_count, _utc_now_iso(), post_id),
            )
        return {"success": True, "liked": liked, "like_count": like_count}

    def toggle_forum_favorite(self, user_id: int, post_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            self._ensure_user_can_participate(conn, int(user_id))
            post_row = conn.execute(
                "SELECT id FROM forum_posts WHERE id = ? AND status = 'published'",
                (int(post_id),),
            ).fetchone()
            if not post_row:
                raise FileNotFoundError("forum_post_not_found")
            existing = conn.execute(
                "SELECT 1 FROM forum_favorites WHERE user_id = ? AND post_id = ?",
                (int(user_id), int(post_id)),
            ).fetchone()
            if existing:
                conn.execute(
                    "DELETE FROM forum_favorites WHERE user_id = ? AND post_id = ?",
                    (int(user_id), int(post_id)),
                )
                favorited = False
            else:
                conn.execute(
                    "INSERT INTO forum_favorites (user_id, post_id, created_at) VALUES (?, ?, ?)",
                    (int(user_id), int(post_id), _utc_now_iso()),
                )
                favorited = True
            favorite_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM forum_favorites WHERE post_id = ?",
                    (int(post_id),),
                ).fetchone()[0]
            )
        return {
            "success": True,
            "favorited": favorited,
            "favorite_count": favorite_count,
            "post_id": int(post_id),
        }

    def list_user_favorite_posts(self, user_id: int, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        page = max(int(page or 1), 1)
        page_size = min(max(int(page_size or 20), 1), 50)
        offset = (page - 1) * page_size
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    p.*,
                    c.slug AS category_slug,
                    c.name AS category_name,
                    c.accent AS category_accent,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed,
                    (
                        SELECT COUNT(*) FROM forum_favorites f2 WHERE f2.post_id = p.id
                    ) AS favorite_count,
                    CASE
                        WHEN EXISTS(
                            SELECT 1 FROM forum_likes l WHERE l.post_id = p.id AND l.user_id = ?
                        ) THEN 1 ELSE 0
                    END AS liked_by_me,
                    1 AS favorited_by_me,
                    f.created_at AS favorited_at
                FROM forum_favorites f
                JOIN forum_posts p ON p.id = f.post_id
                JOIN forum_categories c ON c.id = p.category_id
                JOIN users u ON u.id = p.user_id
                WHERE f.user_id = ? AND p.status = 'published'
                ORDER BY f.created_at DESC, f.post_id DESC
                LIMIT ? OFFSET ?
                """,
                (int(user_id), int(user_id), page_size, offset),
            ).fetchall()
            total = int(
                conn.execute(
                    """
                    SELECT COUNT(*)
                    FROM forum_favorites f
                    JOIN forum_posts p ON p.id = f.post_id
                    WHERE f.user_id = ? AND p.status = 'published'
                    """,
                    (int(user_id),),
                ).fetchone()[0]
            )
        items = []
        for row in rows:
            payload = self._serialize_post_row(row)
            payload["favorited_at"] = row.get("favorited_at", "") if hasattr(row, "get") else row["favorited_at"]
            items.append(payload)
        return {
            "success": True,
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    def _serialize_source_row(self, row: sqlite3.Row | CompatRow) -> Dict[str, Any]:
        lang = _infer_source_lang(row["name"], row["base_url"])
        return {
            "id": int(row["id"]),
            "name": row["name"],
            "base_url": row["base_url"],
            "parser_key": row["parser_key"],
            "feed_url": row.get("feed_url", "") or "",
            "lang": lang,
            "lang_label": _source_lang_label(lang),
            "priority": int(row["priority"] or 0),
            "note": row["note"] or "",
            "last_success_at": row["last_success_at"],
            "last_error": row["last_error"],
            "is_enabled": bool(row["is_enabled"]),
        }

    def _serialize_news_row(self, row: sqlite3.Row | CompatRow) -> Dict[str, Any]:
        tags: List[str] = []
        try:
            tags = json.loads(row["tags_json"] or "[]")
        except Exception:
            tags = []
        try:
            content_text = row["content_text"] or ""
        except Exception:
            content_text = ""
        summary_text = row["summary"] or ""
        if not _normalize_whitespace(summary_text) and _normalize_whitespace(content_text):
            first_line = ""
            for line in str(content_text).split("\n"):
                line_text = _normalize_whitespace(_strip_tags_preserve_breaks(line))
                if len(line_text) >= 10:
                    first_line = line_text
                    break
            summary_text = _safe_excerpt(first_line or _strip_tags_preserve_breaks(content_text), 180)
        source_lang = _infer_source_lang(row["source_name"], row["base_url"])
        return {
            "id": int(row["id"]),
            "title": row["title"],
            "summary": summary_text,
            "content_text": content_text,
            "url": row["url"],
            "cover_url": row["cover_url"] or "",
            "image_urls": [],
            "video_urls": [],
            "published_at": row["published_at"],
            "author": row["author"] or "",
            "tags": tags,
            "featured": bool(row["featured"]),
            "comment_count": int(row["comment_count"] or 0) if "comment_count" in row.keys() else 0,
            "source": {
                "id": int(row["source_id"]),
                "name": row["source_name"],
                "base_url": row["base_url"],
                "lang": source_lang,
                "lang_label": _source_lang_label(source_lang),
            },
        }

    def get_news_overview(self) -> Dict[str, Any]:
        with self._connect() as conn:
            sources = conn.execute(
                """
                SELECT
                    s.*,
                    (
                        SELECT COUNT(*) FROM news_items n WHERE n.source_id = s.id
                    ) AS item_count
                FROM news_sources s
                WHERE s.is_enabled = 1
                ORDER BY s.priority ASC, s.id ASC
                """
            ).fetchall()
            featured = conn.execute(
                """
                SELECT
                    n.*,
                    s.name AS source_name,
                    s.base_url AS base_url,
                    (
                        SELECT COUNT(*)
                        FROM news_comments nc
                        WHERE nc.news_id = n.id AND nc.status = 'published'
                    ) AS comment_count
                FROM news_items n
                JOIN news_sources s ON s.id = n.source_id
                ORDER BY n.featured DESC, n.published_at DESC
                LIMIT 6
                """
            ).fetchall()
        visible_sources: List[Dict[str, Any]] = []
        for row in sources:
            item_count = int(row["item_count"] or 0)
            visible_sources.append({**self._serialize_source_row(row), "item_count": item_count})
        return {
            "success": True,
            "sources": visible_sources,
            "featured": [self._serialize_news_row(row) for row in featured],
            "strategy": {
                "primary": "优先 RSS，其次 WordPress JSON，再回退到首页 HTML 抓取",
                "fallback": "HTML 列表页 / 文章锚点回退",
                "cache": f"{self.db_backend.upper()} 路 {self.db_path.name if self.db_backend == 'sqlite' else self.mysql_name}",
                "rss_supported": True,
            },
        }

    def list_news_items(
        self,
        source_name: str = "",
        source_names: Optional[List[str]] = None,
        q: str = "",
        page: int = 1,
        page_size: int = 12,
        featured_only: bool = False,
        translate: bool = False,
        target_lang: str = "zh",
        translate_limit: int = 10,
    ) -> Dict[str, Any]:
        source_name = _normalize_whitespace(source_name)
        source_names = source_names or []
        normalized_sources = [_normalize_whitespace(name) for name in source_names if _normalize_whitespace(name)]
        if source_name and source_name not in normalized_sources:
            normalized_sources.append(source_name)
        q = _normalize_whitespace(q)
        page = max(int(page or 1), 1)
        page_size = min(max(int(page_size or 12), 1), 30)
        offset = (page - 1) * page_size
        filters = ["1 = 1"]
        params: List[Any] = []
        if normalized_sources:
            placeholders = ", ".join(["?"] * len(normalized_sources))
            filters.append(f"s.name IN ({placeholders})")
            params.extend(normalized_sources)
        if q:
            like = f"%{q}%"
            filters.append("(n.title LIKE ? OR n.summary LIKE ? OR n.tags_json LIKE ?)")
            params.extend([like, like, like])
        if featured_only:
            filters.append("n.featured = 1")
        where_sql = " AND ".join(filters)

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    n.*,
                    s.name AS source_name,
                    s.base_url AS base_url,
                    (
                        SELECT COUNT(*)
                        FROM news_comments nc
                        WHERE nc.news_id = n.id AND nc.status = 'published'
                    ) AS comment_count
                FROM news_items n
                JOIN news_sources s ON s.id = n.source_id
                WHERE {where_sql}
                ORDER BY n.id DESC
                """,
                params,
            ).fetchall()
        all_items = [self._serialize_news_row(row) for row in rows]
        all_items.sort(
            key=lambda item: (
                _parse_news_datetime(item.get("published_at")) or datetime(1970, 1, 1, tzinfo=timezone.utc),
                int(item.get("id", 0) or 0),
            ),
            reverse=True,
        )
        total = len(all_items)
        page_items = all_items[offset : offset + page_size]
        translate_limit = min(max(int(translate_limit or 0), 0), 60)
        items: List[Dict[str, Any]] = []
        for idx, item in enumerate(page_items):
            items.append(
                self._translate_news_payload(
                    item,
                    include_content=False,
                    enable_translate=bool(translate and idx < translate_limit),
                    target_lang=target_lang,
                )
            )
        return {
            "success": True,
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
            "selected_sources": normalized_sources,
            "featured_only": bool(featured_only),
            "translate": bool(translate),
            "translate_limit": int(translate_limit),
            "target_lang": _normalize_target_lang(target_lang),
            "translation_provider": str(getattr(self.translation, "provider", "none") or "none").lower(),
        }

    def refresh_news(self, limit_per_source: int = 6) -> Dict[str, Any]:
        inserted = 0
        updated = 0
        errors: List[str] = []
        translation_seed_rows: List[Dict[str, Any]] = []
        with self._connect() as conn:
            sources = conn.execute(
                "SELECT * FROM news_sources WHERE is_enabled = 1 ORDER BY priority ASC, id ASC"
            ).fetchall()
            for source in sources:
                try:
                    source_lang = _normalize_target_lang(source["lang"])
                except Exception:
                    source_lang = "zh"
                try:
                    items = self._fetch_source_items(source, int(limit_per_source or 6))
                    if not items:
                        raise RuntimeError("no_items_fetched")
                    for item in items:
                        cover_url = _normalize_whitespace(item.get("cover_url", ""))
                        if cover_url and _is_unwanted_image_url(cover_url):
                            cover_url = ""
                        content_text = _normalize_article_text(item.get("content_text", ""), max_len=24000)
                        summary_text = _normalize_whitespace(item.get("summary", ""))
                        item_url = _normalize_whitespace(item.get("url", ""))
                        item_title = _normalize_whitespace(item.get("title", ""))
                        if _looks_like_utility_page(item_title, item_url):
                            continue
                        source_name = _normalize_whitespace(source.get("name", "") if hasattr(source, "get") else source["name"]).lower()
                        item_domain = _domain_of(item_url)
                        snapshot_priority_domains = (
                            "animenewsnetwork.com",
                            "animeanime.jp",
                            "comicbook.com",
                            "gnn.gamer.com.tw",
                            "pashplus.jp",
                            "mantan-web.jp",
                            "animatetimes.com",
                            "myanimelist.net",
                            "crunchyroll.com",
                        )
                        is_snapshot_priority = any(key in item_domain for key in snapshot_priority_domains)
                        has_rich_media_hint = bool(
                            ("<" in str(content_text or ""))
                            or _extract_video_urls_from_text(content_text, base_url=item_url, limit=1)
                            or len(_extract_image_urls_from_text(content_text, base_url=item_url, limit=2)) >= 2
                        )
                        if not cover_url:
                            summary_images = _extract_image_urls_from_text(item.get("summary", ""), base_url=item_url, limit=2)
                            content_images = _extract_image_urls_from_text(content_text, base_url=item_url, limit=2)
                            if summary_images:
                                cover_url = summary_images[0]
                            elif content_images:
                                cover_url = content_images[0]
                        need_snapshot = bool(
                            (not cover_url)
                            or (not content_text)
                            or (is_snapshot_priority and (not summary_text))
                            or (is_snapshot_priority and (not has_rich_media_hint))
                            or (is_snapshot_priority and len(content_text) < 260)
                        )
                        if need_snapshot and item_url:
                            snapshot = self._fetch_article_snapshot(item_url, max_length=12000)
                            snapshot_cover = _normalize_whitespace(snapshot.get("cover_url", ""))
                            snapshot_text = _normalize_article_text(snapshot.get("content_text", ""), max_len=24000)
                            snapshot_summary = _normalize_article_text(snapshot.get("summary_text", ""), max_len=380)
                            snapshot_images = [
                                _normalize_whitespace(x)
                                for x in (snapshot.get("image_urls") or [])
                                if _normalize_whitespace(x)
                            ]
                            if snapshot_cover:
                                cover_url = snapshot_cover
                            elif snapshot_images:
                                cover_url = snapshot_images[0]
                            if snapshot_text and _is_snapshot_text_better(content_text, snapshot_text, item_domain):
                                content_text = snapshot_text
                            if (not summary_text) and (snapshot_summary or snapshot_text):
                                first_line = ""
                                for line in snapshot_text.split("\n"):
                                    line_text = _normalize_whitespace(line)
                                    if len(line_text) >= 10:
                                        first_line = line_text
                                        break
                                summary_text = _safe_excerpt(snapshot_summary or first_line or snapshot_text, 180)
                                item["summary"] = summary_text

                        existed = conn.execute(
                            "SELECT id, featured FROM news_items WHERE url = ?",
                            (item["url"],),
                        ).fetchone()
                        payload = (
                            int(source["id"]),
                            item["title"][:200],
                            item.get("summary", ""),
                            item["url"][:512],
                            cover_url[:512],
                            item.get("published_at") or _utc_now_iso(),
                            item.get("author", "")[:120],
                            json.dumps(item.get("tags", []), ensure_ascii=False),
                            content_text[:24000],
                            _utc_now_iso(),
                        )
                        if existed:
                            conn.execute(
                                """
                                UPDATE news_items
                                SET source_id = ?, title = ?, summary = ?, cover_url = ?, published_at = ?,
                                    author = ?, tags_json = ?, content_text = ?, fetched_at = ?
                                WHERE id = ?
                                """,
                                (
                                    payload[0],
                                    payload[1],
                                    payload[2],
                                    payload[4],
                                    payload[5],
                                    payload[6],
                                    payload[7],
                                    payload[8],
                                    payload[9],
                                    int(existed["id"]),
                                ),
                            )
                            updated += 1
                        else:
                            conn.execute(
                                """
                                INSERT INTO news_items (
                                    source_id, title, summary, url, cover_url, published_at,
                                    author, tags_json, content_text, fetched_at, featured
                                )
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                                """,
                                payload,
                            )
                            inserted += 1
                        if item.get("title") or item.get("summary") or content_text:
                            translation_seed_rows.append(
                                {
                                    "lang": source_lang,
                                    "title": item.get("title", ""),
                                    "summary": item.get("summary", ""),
                                    "content": content_text,
                                }
                            )
                    conn.execute(
                        "UPDATE news_sources SET last_success_at = ?, last_error = ? WHERE id = ?",
                        (_utc_now_iso(), None, int(source["id"])),
                    )
                except Exception as exc:
                    message = f"{source['name']}: {exc}"
                    errors.append(message)
                    conn.execute(
                        "UPDATE news_sources SET last_error = ? WHERE id = ?",
                        (message[:240], int(source["id"])),
                    )
            deleted = self._trim_news_items(conn, max_items=800)
        self._schedule_news_translation_prewarm(translation_seed_rows)
        return {
            "success": True,
            "inserted": inserted,
            "updated": updated,
            "deleted": deleted,
            "errors": errors,
            "limit_per_source": int(limit_per_source or 0),
        }

    def warmup_news_media(self, limit_items: int = 60) -> Dict[str, Any]:
        limit_items = min(max(int(limit_items or 60), 1), 300)
        processed = 0
        updated = 0
        image_enriched = 0
        video_enriched = 0
        errors: List[str] = []
        media_domains = (
            "hotacg.com",
            "cxacg.com",
            "yimoe.cc",
            "news.qoo-app.com",
            "chuapp.com",
            "youxichaguan.com",
            "animeanime.jp",
            "comicbook.com",
            "animenewsnetwork.com",
            "gnn.gamer.com.tw",
            "pashplus.jp",
            "mantan-web.jp",
            "animatetimes.com",
            "crunchyroll.com",
        )
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    n.id,
                    n.url,
                    n.cover_url,
                    n.content_text,
                    s.name AS source_name
                FROM news_items n
                JOIN news_sources s ON s.id = n.source_id
                WHERE s.is_enabled = 1
                ORDER BY n.published_at DESC, n.id DESC
                LIMIT ?
                """,
                (limit_items,),
            ).fetchall()
            for row in rows:
                processed += 1
                news_id = int(row["id"])
                source_name = _normalize_whitespace(row["source_name"] or "")
                item_url = _normalize_whitespace(row["url"] or "")
                if not item_url:
                    continue
                domain = _domain_of(item_url)
                content_text = _normalize_article_text(row["content_text"] or "", max_len=24000)
                cover_url = _normalize_whitespace(row["cover_url"] or "")
                if cover_url and _is_unwanted_image_url(cover_url):
                    cover_url = ""
                cached_images = _extract_image_urls_from_text(content_text, base_url=item_url, limit=8)
                cached_videos = _extract_video_urls_from_text(content_text, base_url=item_url, limit=4)
                needs_probe = (
                    (not cover_url)
                    or (len(cached_images) < 2)
                    or (any(key in domain for key in media_domains) and len(cached_images) < 4)
                    or (any(key in domain for key in media_domains) and not cached_videos)
                )
                if not needs_probe:
                    continue
                try:
                    snapshot = self._fetch_article_snapshot(item_url, max_length=12000)
                except Exception as exc:
                    errors.append(f"{source_name or news_id}: {exc}")
                    continue
                snapshot_content = _normalize_article_text(snapshot.get("content_text", ""), max_len=24000)
                snapshot_cover = _normalize_whitespace(snapshot.get("cover_url", ""))
                snapshot_images = [str(x).strip() for x in (snapshot.get("image_urls") or []) if str(x).strip()]
                snapshot_videos = [str(x).strip() for x in (snapshot.get("video_urls") or []) if str(x).strip()]
                if snapshot_cover and _is_unwanted_image_url(snapshot_cover):
                    snapshot_cover = ""
                new_cover = cover_url
                if not new_cover:
                    if snapshot_cover:
                        new_cover = snapshot_cover
                    elif snapshot_images:
                        new_cover = snapshot_images[0]
                changed = False
                is_snapshot_quality_ok = _is_snapshot_text_better(
                    content_text,
                    snapshot_content,
                    domain,
                )
                if is_snapshot_quality_ok and snapshot_content and snapshot_content != content_text:
                    content_text = snapshot_content
                    changed = True
                if new_cover != cover_url:
                    cover_url = new_cover
                    changed = True
                if changed:
                    conn.execute(
                        "UPDATE news_items SET content_text = ?, cover_url = ?, fetched_at = ? WHERE id = ?",
                        (content_text, cover_url, _utc_now_iso(), news_id),
                    )
                    updated += 1
                if snapshot_images:
                    image_enriched += 1
                if snapshot_videos:
                    video_enriched += 1
        return {
            "success": True,
            "processed": processed,
            "updated": updated,
            "image_enriched": image_enriched,
            "video_enriched": video_enriched,
            "errors": errors,
            "limit_items": limit_items,
        }

    def _fetch_article_snapshot(self, url: str, max_length: int = 16000) -> Dict[str, Any]:
        link = _normalize_whitespace(url)
        if not link:
            return {"content_text": "", "cover_url": "", "image_urls": [], "video_urls": [], "content_blocks": []}
        try:
            html = self._request_text(link, timeout=10)
        except Exception:
            return {"content_text": "", "cover_url": "", "image_urls": [], "video_urls": [], "content_blocks": []}

        cover_url = ""
        og_match = re.search(
            r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)["\']',
            html,
            flags=re.I,
        )
        if og_match:
            cover_url = urllib.parse.urljoin(link, _normalize_whitespace(og_match.group(1)))
            if _is_unwanted_image_url(cover_url):
                cover_url = ""

        body_match = re.search(r"<body[^>]*>([\s\S]*?)</body>", html, flags=re.I)
        main_html = body_match.group(1) if body_match else html
        domain = _domain_of(link)
        summary_hint = ""
        if "animeanime.jp" in domain:
            summary_match = re.search(
                r'<p[^>]+class=["\'][^"\']*arti-summary[^"\']*["\'][^>]*>([\s\S]*?)</p>',
                html,
                flags=re.I,
            )
            if summary_match:
                summary_hint = _normalize_article_text(_strip_tags_preserve_breaks(summary_match.group(1)), max_len=380)
        elif "gematsu.com" in domain:
            tagline_match = re.search(
                r'<span[^>]+class=["\'][^"\']*gematsu-tagline[^"\']*["\'][^>]*>([\s\S]*?)</span>',
                html,
                flags=re.I,
            )
            if tagline_match:
                summary_hint = _normalize_article_text(_strip_tags_preserve_breaks(tagline_match.group(1)), max_len=380)
        candidate_patterns: List[str] = []
        if "animeanime.jp" in domain:
            candidate_patterns.extend([
                r'<article[^>]+class=["\'][^"\']*arti-body[^"\']*["\'][^>]*>([\s\S]*?)</article>',
                r'<div[^>]+class=["\'][^"\']*arti-content[^"\']*["\'][^>]*>([\s\S]*?)</div>',
            ])
        if "comicbook.com" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*wp-block-post-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*entry-footer)',
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*entry-footer)',
            ])
        if "animenewsnetwork.com" in domain:
            candidate_patterns.extend([
                r"<!--INFOLINKS_ON-->([\s\S]*?)<!--INFOLINKS_OFF-->",
                r'<div[^>]+class=["\'][^"\']*KonaBody[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<!--\s*INFOLINKS_OFF\s*-->|<!--source:)',
            ])
        if "gnn.gamer.com.tw" in domain:
            candidate_patterns.extend([
                r"<!--\s*新聞內容\s*-->([\s\S]*?)<!--\s*新聞內容結束\s*-->",
                r'<div[^>]+class=["\'][^"\']*GN-lbox3B[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*<!--\s*標籤區塊',
                r'<div[^>]+class=["\'][^"\']*gnn-detail-cont[^"\']*["\'][^>]*>([\s\S]*?)<!--\s*區塊1\s*結束\s*-->',
            ])
        if "pashplus.jp" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*article_wrap[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*(?:article_pagination_up_pc|nav-below|tag_area|sns_wrap_foot|single_bnr_wrap))',
                r'<div[^>]+class=["\'][^"\']*article_content_wrap[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*single_bnr_wrap)',
            ])
        if "yimoe.cc" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*multi-single-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*</div>\s*</div>',
                r'<article[^>]+class=["\'][^"\']*post-countent-data[^"\']*["\'][^>]*>([\s\S]*?)</article>',
                r'<div[^>]+class=["\'][^"\']*multi-single-main[^"\']*["\'][^>]*>([\s\S]*?)</div>',
            ])
        if "hotacg.com" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*<!--\s*\.entry-content\s*-->',
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'](?:single-credit|entry-footer))',
                r'<article[^>]+id=["\']post-\d+["\'][^>]*>([\s\S]*?)</article>',
                r'<article[^>]+class=["\'][^"\']*post[^"\']*["\'][^>]*>([\s\S]*?)</article>',
            ])
        if "cxacg.com" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*(?:entry-content[^"\']*text-indent|text-indent[^"\']*entry-content)[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*entry-tag)',
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*(?:entry-tag|entry-action|entry-bar))',
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*<!--\s*\.entry-content\s*-->',
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'](?:single-credit|entry-footer))',
                r'<article[^>]+id=["\']post-\d+["\'][^>]*>([\s\S]*?)</article>',
            ])
        if "news.qoo-app.com" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*itemprop=["\']text["\'][^>]*>([\s\S]*?)</div>\s*(?=<footer[^>]+class=["\'][^"\']*entry-meta)',
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<footer[^>]+class=["\'][^"\']*entry-meta)',
                r'<div[^>]+class=["\'][^"\']*inside-article[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<footer[^>]+class=["\'][^"\']*entry-meta)',
            ])
        if "myanimelist.net" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*news-container[^"\']*["\'][^>]*>[\s\S]*?<div[^>]+class=["\'][^"\']*content\s+clearfix[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?:<div[^>]+class=["\'][^"\']*tags[^"\']*["\'][^>]*>[\s\S]*?</div>)?',
                r'<div[^>]+class=["\'][^"\']*content\s+clearfix[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?:<div[^>]+class=["\'][^"\']*tags[^"\']*["\'][^>]*>[\s\S]*?</div>)?',
                r'<div[^>]+class=["\'][^"\']*news-container[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*</div>\s*<h2[^>]*>[\s\S]*?Recent Comments',
                r'<div[^>]+class=["\'][^"\']*news-container[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*</div>\s*<div[^>]+class=["\']clearfix',
                r'<div[^>]+id=["\']content["\'][^>]+class=["\'][^"\']*news-content-block[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*</div>\s*</div>',
            ])
        if "animatetimes.com" in domain:
            candidate_patterns.extend([
                r'<article[^>]+class=["\'][^"\']*(?:l-article|news-content)[^"\']*["\'][^>]*>([\s\S]*?)</article>',
                r'<div[^>]+class=["\'][^"\']*(?:l-article|news-content)[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*(?:c-pagination|l-aside|article-footer|footer))',
            ])
        if "mantan-web.jp" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*article_text__wrap[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*(?:article__photolist|article__photo-more|article__tag|related__wrap|nextpost__wrap|article-list_horizontal__wrap|movie-list__wrap))',
                r'<div[^>]+class=["\'][^"\']*article__wrap[^"\']*["\'][^>]*>([\s\S]*?)<div[^>]+class=["\'][^"\']*(?:related__wrap|nextpost__wrap|article-list_horizontal__wrap|movie-list__wrap)[^"\']*["\']',
                r'<div[^>]+class=["\'][^"\']*article-body[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*(?:article-bottom|articleTag|articleFooter|share|related))',
                r'<article[^>]+class=["\'][^"\']*article[^"\']*["\'][^>]*>([\s\S]*?)</article>',
            ])
        if "gematsu.com" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*post__content-body[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*</div>\s*</div>\s*<footer[^>]+class=["\'][^"\']*post__footer',
                r'<div[^>]+class=["\'][^"\']*post__content-main[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*</div>\s*</div>\s*<footer[^>]+class=["\'][^"\']*post__footer',
                r'<article[^>]+class=["\'][^"\']*post-[^"\']*["\'][^>]*>([\s\S]*?)</article>',
            ])
        if "chuapp.com" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*the-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<ul[^>]+class=["\'][^"\']*catalogue)',
                r'<div[^>]+class=["\'][^"\']*the-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*agree)',
            ])
        if "youxichaguan.com" in domain:
            candidate_patterns.extend([
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*text-justify[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*entry-tag)',
                r'<div[^>]+class=["\'][^"\']*entry-content[^"\']*["\'][^>]*>([\s\S]*?)</div>\s*(?=<div[^>]+class=["\'][^"\']*entry-tag)',
            ])
        candidate_patterns.extend([
            r"<article[^>]*>([\s\S]*?)</article>",
            r"<main[^>]*>([\s\S]*?)</main>",
        ])
        main_scope_selected = False
        for pattern in candidate_patterns:
            found = re.search(pattern, main_html, flags=re.I)
            if found and _normalize_whitespace(found.group(1)):
                main_html = found.group(1)
                main_scope_selected = True
                break

        if "news.qoo-app.com" in domain:
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:qoo-post-ad|qoo-post-ad__top|qoo-post-ad__bottom|qoo-post-ad__wrap|qpa-block)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*post-navigation-link-[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
        elif "cxacg.com" in domain:
            split_parts = re.split(
                r"<div[^>]+class=[\"'][^\"']*(?:entry-tag|entry-action|entry-bar)[^\"']*[\"'][^>]*>",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:entry-copyright|single-credit|entry-footer|entry-meta-right|social-share|wechat-qrcode|entry-action|entry-bar)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<span[^>]+class=[\"'][^\"']*(?:social-share|custom-share)[^\"']*[\"'][^>]*>[\s\S]*?</span>",
                " ",
                main_html,
                flags=re.I,
            )
        elif "hotacg.com" in domain:
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:single-credit|entry-footer|entry-meta-right|social-share|wechat-qrcode)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<span[^>]+class=[\"'][^\"']*(?:social-share|custom-share)[^\"']*[\"'][^>]*>[\s\S]*?</span>",
                " ",
                main_html,
                flags=re.I,
            )
        elif "youxichaguan.com" in domain:
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*entry-copyright[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
        elif "gematsu.com" in domain:
            split_parts = re.split(
                r"<footer[^>]+class=[\"'][^\"']*post__footer[^\"']*[\"'][^>]*>",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            main_html = re.sub(
                r"<(?:div|aside|section)[^>]+class=[\"'][^\"']*(?:post__header-extras|post__footer-extras|gematsu-socialshare|post-comments|gematsu-listing|adcontainer|advert__content|vm-placement)[^\"']*[\"'][^>]*>[\s\S]*?</(?:div|aside|section)>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<ul[^>]+class=[\"'][^\"']*(?:gematsu-platforms|post__tags)[^\"']*[\"'][^>]*>[\s\S]*?</ul>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:post__featured-image|post__header-main)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(r"<script[\s\S]*?</script>", " ", main_html, flags=re.I)
        elif "comicbook.com" in domain:
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:lngtd-dynamic-inarticle|wp-block-savage-platform-primis-video)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            split_parts = re.split(
                r"<p[^>]*>\s*What do you think\?[\s\S]*",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
        elif "animenewsnetwork.com" in domain:
            main_html = re.sub(r"<instaread-player[\s\S]*?</instaread-player>", " ", main_html, flags=re.I)
            main_html = re.sub(
                r"<script[^>]*>\s*J\.[\s\S]*?</script>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<div[^>]+id=[\"']social-bookmarks[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            split_parts = re.split(
                r"<a[^>]+href=[\"']/cms/discuss/",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            main_html = re.sub(
                r"<p[^>]*>\s*<br\s*/?>\s*</p>",
                " ",
                main_html,
                flags=re.I,
            )
        elif "gnn.gamer.com.tw" in domain:
            split_parts = re.split(
                r"<div[^>]+class=[\"'][^\"']*article_gamercard[^\"']*[\"'][^>]*>",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            split_parts = re.split(
                r"(本站所刊載之圖文內容|延伸報導)",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            main_html = re.sub(
                r"<ul[^>]+class=[\"'][^\"']*platform-tag[^\"']*[\"'][^>]*>[\s\S]*?</ul>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<p[^>]+class=[\"'][^\"']*GN-lbox3A[^\"']*[\"'][^>]*>[\s\S]*?</p>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*gnn-label[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<section[^>]+id=[\"']comment[\"'][\s\S]*?</section>",
                " ",
                main_html,
                flags=re.I,
            )
        elif "myanimelist.net" in domain:
            split_parts = re.split(
                r"<h2[^>]*>\s*(?:<span[^>]*>[\s\S]*?</span>\s*)?Recent Comments",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            split_parts = re.split(
                r"<div[^>]+class=[\"'][^\"']*content-right[^\"']*[\"'][^>]*>",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:news-breadcrumbs|news-info-block|sns-unit|tags|news-side-block|tag-side-block|featured-side-block)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*information[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(r"<script[\s\S]*?</script>", " ", main_html, flags=re.I)
        elif "animatetimes.com" in domain:
            split_parts = re.split(
                r"<div[^>]+class=[\"'][^\"']*(?:c-pagination|article-pagination|l-aside|article-footer|sns_wrap_foot)[^\"']*[\"'][^>]*>",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:ranking|recommend|related|ad-|advert|banner|sns|share|pager)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(r"<script[\s\S]*?</script>", " ", main_html, flags=re.I)
        elif "mantan-web.jp" in domain:
            split_parts = re.split(
                r"<div[^>]+class=[\"'][^\"']*(?:article__photolist|article__photo-more|article__tag|articleTag|articleFooter|related|related__wrap|share|share__wrap|recommend|nextpost__wrap|article-list_horizontal__wrap|movie-list__wrap)[^\"']*[\"'][^>]*>",
                main_html,
                maxsplit=1,
                flags=re.I,
            )
            if split_parts:
                main_html = split_parts[0]
            main_html = re.sub(
                r"<(?:a|div|section)[^>]+class=[\"'][^\"']*hebirote[^\"']*[\"'][^>]*>[\s\S]*?</(?:a|div|section)>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<a[^>]+class=[\"'][^\"']*hebirote__wrap[^\"']*[\"'][^>]*>[\s\S]*?</a>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<aside[^>]*>[\s\S]*?</aside>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:ad-wrap|share__wrap|label__wrap|article__photo-more|article__tag|moshimo__main)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<div[^>]+id=[\"']gmo_rw_[^\"']+[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(r"<script[\s\S]*?</script>", " ", main_html, flags=re.I)
        elif "pashplus.jp" in domain:
            main_html = re.sub(
                r"<div[^>]+class=[\"'][^\"']*(?:article_pagination_up_pc|nav-below|tag_area|sns_wrap_foot|single_bnr_wrap|textwidget)[^\"']*[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(r"<script[\s\S]*?</script>", " ", main_html, flags=re.I)
        elif "animeanime.jp" in domain:
            main_html = re.sub(
                r"<div[^>]+id=[\"']cxj_feed[^\"']+[\"'][^>]*>[\s\S]*?</div>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<section[^>]+class=[\"'][^\"']*(?:share-block|main-pickup|main-feature|main-relation-link)[^\"']*[\"'][^>]*>[\s\S]*?</section>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<aside[^>]*>[\s\S]*?</aside>",
                " ",
                main_html,
                flags=re.I,
            )
            main_html = re.sub(
                r"<script[\s\S]*?</script>",
                " ",
                main_html,
                flags=re.I,
            )

        image_urls: List[str] = []
        seen_images: set[str] = set()
        video_urls: List[str] = []
        seen_videos: set[str] = set()

        def append_image(raw: Any) -> None:
            value = _normalize_media_url(raw, base_url=link)
            if not value or value.lower().startswith("data:"):
                return
            if value in seen_images:
                return
            if not _looks_like_image_url(value):
                return
            seen_images.add(value)
            image_urls.append(value[:512])

        def append_video(raw: Any) -> None:
            value = _normalize_media_url(raw, base_url=link)
            if not value:
                return
            bilibili_embed = _to_bilibili_embed_url(value)
            if bilibili_embed:
                value = bilibili_embed
            if not _looks_like_video_url(value):
                return
            if value in seen_videos:
                return
            seen_videos.add(value)
            video_urls.append(value[:512])

        for match in re.finditer(r"<img[^>]*>", main_html, flags=re.I):
            tag = match.group(0)
            source = ""
            bigpic_match = re.search(r"showbigpic\([^,]+,\s*['\"]([^'\"]+)['\"]\)", tag, flags=re.I)
            if bigpic_match:
                source = bigpic_match.group(1)
            for attr in (
                "src",
                "data-src",
                "data-original",
                "data-lazy-src",
                "data-url",
                "data-image",
                "data-orig-file",
                "data-large-file",
                "data-medium-file",
                "data-ks-lazyload",
                "data-thumb",
            ):
                if source:
                    break
                attr_match = re.search(rf"{attr}\s*=\s*[\"']([^\"']+)[\"']", tag, flags=re.I)
                if attr_match:
                    source = attr_match.group(1)
                    break
            if not source:
                for srcset_attr in ("srcset", "data-srcset"):
                    srcset_match = re.search(rf'{srcset_attr}\s*=\s*["\']([^"\']+)["\']', tag, flags=re.I)
                    if srcset_match:
                        srcset_items = [x.strip() for x in srcset_match.group(1).split(",") if x.strip()]
                        if srcset_items:
                            source = srcset_items[-1].split(" ")[0]
                            break
            append_image(source)
            if len(image_urls) >= 12:
                break

        for match in re.finditer(r"<source[^>]*>", main_html, flags=re.I):
            tag = match.group(0)
            srcset_match = re.search(r'srcset\s*=\s*["\']([^"\']+)["\']', tag, flags=re.I)
            if srcset_match:
                srcset_items = [x.strip() for x in srcset_match.group(1).split(",") if x.strip()]
                if srcset_items:
                    append_image(srcset_items[-1].split(" ")[0])

        for match in re.finditer(r"background-image\s*:\s*url\(([^)]+)\)", main_html, flags=re.I):
            append_image(match.group(1))

        for script_match in re.finditer(
            r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>',
            html,
            flags=re.I,
        ):
            payload = script_match.group(1)
            if not payload:
                continue
            for image_match in re.finditer(r'"(?:image|thumbnailUrl)"\s*:\s*"(https?://[^"]+)"', payload, flags=re.I):
                append_image(image_match.group(1))

        for iframe in re.finditer(r"<iframe[^>]*>", main_html, flags=re.I):
            tag = iframe.group(0)
            src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', tag, flags=re.I)
            if src_match:
                append_video(src_match.group(1))

        for media_match in re.finditer(r"https?://[^\s\"')]+", main_html, flags=re.I):
            candidate = media_match.group(0)
            append_video(candidate)
            if re.search(r"\.(png|jpe?g|webp|gif|bmp|avif)(\?|$)", candidate, flags=re.I) or re.search(
                r"(wp-content/uploads|/images/|/img/|image/)",
                candidate,
                flags=re.I,
            ):
                append_image(candidate)

        for anchor in re.finditer(r"<a[^>]*>", main_html, flags=re.I):
            tag = anchor.group(0)
            href_match = re.search(r'href\s*=\s*["\']([^"\']+)["\']', tag, flags=re.I)
            if href_match:
                href_value = href_match.group(1)
                append_video(href_value)
                append_image(href_value)

        for parsed_image in _extract_image_urls_from_text(main_html, base_url=link, limit=24):
            append_image(parsed_image)
            if len(image_urls) >= 16:
                break
        if ("mantan-web.jp" in domain) and len(image_urls) < 1:
            article_id = ""
            try:
                parsed_link = urllib.parse.urlparse(link)
                article_match = re.search(r"/article/([^/?#]+)", parsed_link.path or "", flags=re.I)
                if article_match:
                    article_id = str(article_match.group(1) or "").lower()
                    article_id = re.sub(r"\.html$", "", article_id, flags=re.I)
            except Exception:
                article_id = ""
            for parsed_image in _extract_image_urls_from_text(html, base_url=link, limit=80):
                normalized = str(parsed_image or "").strip()
                if not normalized:
                    continue
                if article_id and article_id not in normalized.lower():
                    continue
                append_image(normalized)
                if len(image_urls) >= 6:
                    break
        if len(image_urls) < 4 and not main_scope_selected:
            for parsed_image in _extract_image_urls_from_text(html, base_url=link, limit=40):
                append_image(parsed_image)
                if len(image_urls) >= 20:
                    break
        for parsed_video in _extract_video_urls_from_text(main_html, base_url=link, limit=16):
            append_video(parsed_video)
            if len(video_urls) >= 12:
                break
        if len(video_urls) < 2 and not main_scope_selected:
            for parsed_video in _extract_video_urls_from_text(html, base_url=link, limit=16):
                append_video(parsed_video)
                if len(video_urls) >= 12:
                    break

        if not cover_url:
            cover_url = image_urls[0] if image_urls else ""
        if cover_url and _is_unwanted_image_url(cover_url):
            cover_url = ""
        if (not cover_url) and image_urls:
            cover_url = image_urls[0]

        cleaned_html = re.sub(r"<script[\s\S]*?</script>", " ", main_html, flags=re.I)
        cleaned_html = re.sub(r"<style[\s\S]*?</style>", " ", cleaned_html, flags=re.I)

        content_blocks: List[Dict[str, str]] = []
        seen_block_media: set[str] = set()

        def append_text_block(raw: str, *, bullet: bool = False, min_len: int = 2) -> None:
            text_value = _normalize_article_text(_strip_tags_preserve_breaks(raw), max_len=1200)
            if len(text_value) < int(min_len):
                return
            if bullet:
                text_value = re.sub(r"^(?:[-•·・]\s*)+", "", text_value).strip()
                if not text_value:
                    return
                text_value = f"• {text_value}"
            if re.fullmatch(r"(?:[-•·・]\s*)+", text_value):
                return
            content_blocks.append({"type": "text", "text": text_value})

        def append_image_block(raw: Any) -> None:
            candidate = _normalize_media_url(raw, base_url=link)
            if not candidate or _is_unwanted_image_url(candidate) or not _looks_like_image_url(candidate):
                return
            append_image(candidate)
            key = f"image::{candidate}"
            if key in seen_block_media:
                return
            seen_block_media.add(key)
            content_blocks.append({"type": "image", "url": candidate[:512]})

        def append_video_block(raw: Any) -> None:
            candidate = _normalize_media_url(raw, base_url=link)
            if not candidate:
                return
            bilibili_embed = _to_bilibili_embed_url(candidate)
            if bilibili_embed:
                candidate = bilibili_embed
            if not _looks_like_video_url(candidate):
                return
            append_video(candidate)
            key = f"video::{candidate}"
            if key in seen_block_media:
                return
            seen_block_media.add(key)
            content_blocks.append({"type": "video", "url": candidate[:512]})

        def extract_image_source(tag_html: str) -> str:
            for attr in (
                "src",
                "data-src",
                "data-original",
                "data-lazy-src",
                "data-url",
                "data-image",
                "data-orig-file",
                "data-large-file",
                "data-medium-file",
                "data-ks-lazyload",
                "data-thumb",
            ):
                attr_match = re.search(rf"{attr}\s*=\s*[\"']([^\"']+)[\"']", tag_html, flags=re.I)
                if attr_match:
                    return attr_match.group(1)
            for srcset_attr in ("srcset", "data-srcset"):
                srcset_match = re.search(rf'{srcset_attr}\s*=\s*["\']([^"\']+)["\']', tag_html, flags=re.I)
                if srcset_match:
                    srcset_items = [x.strip() for x in srcset_match.group(1).split(",") if x.strip()]
                    if srcset_items:
                        return srcset_items[-1].split(" ")[0]
            return ""

        stream_pattern_parts = [
            r"<h[1-6][^>]*>[\s\S]*?</h[1-6]>",
            r"<p[^>]*>[\s\S]*?</p>",
            r"<li[^>]*>[\s\S]*?</li>",
            r"<figure[^>]*>[\s\S]*?</figure>",
            r"<noscript[^>]*>[\s\S]*?</noscript>",
            r"<img[^>]*>",
            r"<iframe[^>]*>[\s\S]*?</iframe>",
            r"<video[^>]*>[\s\S]*?</video>",
        ]
        if ("gnn.gamer.com.tw" in domain) or ("mantan-web.jp" in domain):
            stream_pattern_parts.insert(2, r"<div[^>]*>[\s\S]*?</div>")
        stream_pattern = re.compile(r"(" + r"|".join(stream_pattern_parts) + r")", flags=re.I)
        for matched in stream_pattern.finditer(cleaned_html):
            node = matched.group(1)
            node_lower = node.lower()
            if node_lower.startswith("<h"):
                append_text_block(node, min_len=2)
                continue
            if node_lower.startswith("<p"):
                paragraph_inner = re.sub(r"^<p[^>]*>", "", node, flags=re.I)
                paragraph_inner = re.sub(r"</p>\s*$", "", paragraph_inner, flags=re.I)
                media_pattern = re.compile(
                    r"(<img[^>]*>|<iframe[^>]*>[\s\S]*?</iframe>|<video[^>]*>[\s\S]*?</video>)",
                    flags=re.I,
                )
                media_cursor = 0
                media_found = False
                for media_match in media_pattern.finditer(paragraph_inner):
                    media_found = True
                    before_text = paragraph_inner[media_cursor: media_match.start()]
                    append_text_block(before_text, min_len=2)
                    media_node = media_match.group(1)
                    media_lower = media_node.lower()
                    if media_lower.startswith("<img"):
                        append_image_block(extract_image_source(media_node))
                    elif media_lower.startswith("<iframe"):
                        src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', media_node, flags=re.I)
                        if src_match:
                            append_video_block(src_match.group(1))
                    elif media_lower.startswith("<video"):
                        src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', media_node, flags=re.I)
                        if src_match:
                            append_video_block(src_match.group(1))
                        for source_tag in re.finditer(r"<source[^>]*>", media_node, flags=re.I):
                            src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', source_tag.group(0), flags=re.I)
                            if src_match:
                                append_video_block(src_match.group(1))
                    media_cursor = media_match.end()
                if media_found:
                    tail_text = paragraph_inner[media_cursor:]
                    append_text_block(tail_text, min_len=2)
                else:
                    append_text_block(node, min_len=2)
                continue
            if node_lower.startswith("<li"):
                append_text_block(node, bullet=True, min_len=1)
                continue
            if node_lower.startswith("<div"):
                if re.search(
                    r"class\s*=\s*[\"'][^\"']*(?:share|comment|related|footer|header|sidebar|advert|ad-|sns|pagination|nav-|tag_area|single_bnr|dynamic-reply|promotenews|gamecard|article_gamercard|shareandmore|gnn-label)[^\"']*[\"']",
                    node,
                    flags=re.I,
                ):
                    continue
                div_inner = re.sub(r"^<div[^>]*>", "", node, flags=re.I)
                div_inner = re.sub(r"</div>\s*$", "", div_inner, flags=re.I)
                div_inner = re.sub(r"^(?:\s|&nbsp;|&#160;)+$", "", div_inner, flags=re.I)
                if not _normalize_whitespace(_strip_tags_preserve_breaks(div_inner)):
                    continue
                media_pattern = re.compile(
                    r"(<img[^>]*>|<iframe[^>]*>[\s\S]*?</iframe>|<video[^>]*>[\s\S]*?</video>)",
                    flags=re.I,
                )
                media_cursor = 0
                media_found = False
                for media_match in media_pattern.finditer(div_inner):
                    media_found = True
                    before_text = div_inner[media_cursor: media_match.start()]
                    append_text_block(before_text, min_len=2)
                    media_node = media_match.group(1)
                    media_lower = media_node.lower()
                    if media_lower.startswith("<img"):
                        append_image_block(extract_image_source(media_node))
                    elif media_lower.startswith("<iframe"):
                        src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', media_node, flags=re.I)
                        if src_match:
                            append_video_block(src_match.group(1))
                    elif media_lower.startswith("<video"):
                        src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', media_node, flags=re.I)
                        if src_match:
                            append_video_block(src_match.group(1))
                        for source_tag in re.finditer(r"<source[^>]*>", media_node, flags=re.I):
                            src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', source_tag.group(0), flags=re.I)
                            if src_match:
                                append_video_block(src_match.group(1))
                    media_cursor = media_match.end()
                if media_found:
                    tail_text = div_inner[media_cursor:]
                    append_text_block(tail_text, min_len=2)
                else:
                    append_text_block(div_inner, min_len=2)
                continue
            if node_lower.startswith("<img"):
                append_image_block(extract_image_source(node))
                continue
            if node_lower.startswith("<figure"):
                figure_img = re.search(r"<img[^>]*>", node, flags=re.I)
                if figure_img:
                    append_image_block(extract_image_source(figure_img.group(0)))
                else:
                    figure_link = re.search(r'<a[^>]+href\s*=\s*["\']([^"\']+)["\']', node, flags=re.I)
                    if figure_link:
                        append_image_block(figure_link.group(1))
                caption_match = re.search(r"<figcaption[^>]*>([\s\S]*?)</figcaption>", node, flags=re.I)
                if caption_match:
                    append_text_block(caption_match.group(1), min_len=2)
                continue
            if node_lower.startswith("<noscript"):
                for img_tag in re.finditer(r"<img[^>]*>", node, flags=re.I):
                    append_image_block(extract_image_source(img_tag.group(0)))
                continue
            if node_lower.startswith("<iframe"):
                src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', node, flags=re.I)
                if src_match:
                    append_video_block(src_match.group(1))
                continue
            if node_lower.startswith("<video"):
                src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', node, flags=re.I)
                if src_match:
                    append_video_block(src_match.group(1))
                for source_tag in re.finditer(r"<source[^>]*>", node, flags=re.I):
                    src_match = re.search(r'src\s*=\s*["\']([^"\']+)["\']', source_tag.group(0), flags=re.I)
                    if src_match:
                        append_video_block(src_match.group(1))
                continue

        ordered_blocks = _build_content_blocks_from_html(
            cleaned_html,
            base_url=link,
            max_blocks=260,
            include_div_blocks=("gnn.gamer.com.tw" in domain) or ("mantan-web.jp" in domain),
        )
        def block_quality_score(blocks: List[Dict[str, str]]) -> float:
            text_count = 0
            media_count = 0
            text_len = 0
            for row in blocks or []:
                kind = str((row or {}).get("type", "")).lower()
                if kind == "text":
                    text_count += 1
                    text_len += len(_normalize_whitespace((row or {}).get("text", "")))
                elif kind in {"image", "video", "video_embed", "video_file", "social_embed"}:
                    media_count += 1
            return (media_count * 8.0) + (text_count * 1.0) + min(text_len / 600.0, 10.0)

        if block_quality_score(ordered_blocks) >= block_quality_score(content_blocks):
            content_blocks = ordered_blocks
        for block in ordered_blocks:
            kind = str(block.get("type", "")).lower()
            if kind == "image":
                append_image(block.get("url", ""))
            elif kind == "video":
                append_video(block.get("url", ""))

        ordered_text_pieces = [
            _normalize_article_text(block.get("text", ""), max_len=1200)
            for block in ordered_blocks
            if isinstance(block, dict) and str(block.get("type", "")).lower() == "text"
        ]
        ordered_text_pieces = [x for x in ordered_text_pieces if len(x) >= 2]

        paragraphs: List[str] = []
        if "mantan-web.jp" in domain:
            paragraphs = re.findall(
                r"<p[^>]+class=[\"'][^\"']*article__text[^\"']*[\"'][^>]*>([\s\S]*?)</p>",
                cleaned_html,
                flags=re.I,
            )
        if not paragraphs:
            paragraphs = re.findall(r"<p[^>]*>([\s\S]*?)</p>", cleaned_html, flags=re.I)
        if paragraphs:
            pieces = []
            for chunk in paragraphs:
                piece = _normalize_article_text(_strip_tags_preserve_breaks(chunk), max_len=1000)
                if len(piece) >= 6:
                    pieces.append(piece)
            list_items = re.findall(r"<li[^>]*>([\s\S]*?)</li>", cleaned_html, flags=re.I)
            for li in list_items:
                piece = _normalize_article_text(_strip_tags_preserve_breaks(li), max_len=400)
                if len(piece) >= 2:
                    bullet_text = re.sub(r"^(?:[-•·・]\s*)+", "", piece).strip()
                    if not bullet_text:
                        continue
                    bullet = f"• {bullet_text}"
                    if bullet not in pieces:
                        pieces.append(bullet)
            text = _normalize_article_text("\n\n".join(pieces), max_len=max_length)
        elif ordered_text_pieces:
            text = _normalize_article_text("\n\n".join(ordered_text_pieces), max_len=max_length)
        else:
            text = _normalize_article_text(_strip_tags_preserve_breaks(cleaned_html), max_len=max_length)
        if not text and summary_hint:
            text = summary_hint
        if "gnn.gamer.com.tw" in domain:
            gnn_fallback_text = _normalize_article_text(_strip_tags_preserve_breaks(main_html), max_len=max_length)
            if len(gnn_fallback_text) >= max(500, int(len(text or "") * 1.35)):
                text = gnn_fallback_text
            has_media_block = any(
                str((block or {}).get("type", "")).lower() in {"image", "video", "video_embed", "video_file", "social_embed"}
                for block in (content_blocks or [])
            )
            if (not has_media_block) and image_urls:
                rebuilt_blocks: List[Dict[str, str]] = []
                for para in text.split("\n\n"):
                    para_text = _normalize_article_text(para, max_len=900)
                    if len(para_text) >= 2:
                        rebuilt_blocks.append({"type": "text", "text": para_text})
                for url in image_urls[:12]:
                    rebuilt_blocks.append({"type": "image", "url": url[:512]})
                if rebuilt_blocks:
                    content_blocks = rebuilt_blocks[:260]

        return {
            "content_text": text[:max_length],
            "cover_url": cover_url[:512],
            "image_urls": image_urls,
            "video_urls": video_urls,
            "content_blocks": content_blocks,
            "summary_text": summary_hint,
        }

    def _fetch_source_items(self, source: sqlite3.Row | CompatRow, limit_per_source: int) -> List[Dict[str, Any]]:
        parser_key = str(source.get("parser_key", "") or "").strip().lower()
        base_url = str(source.get("base_url", "") or "").strip()
        feed_url = str(source.get("feed_url", "") or "").strip()

        if parser_key in {"rss", "rss_auto", "rss_wordpress_html", "wordpress_rss"}:
            rss_candidates: List[str] = []
            if feed_url:
                rss_candidates.extend([_normalize_whitespace(x) for x in re.split(r"[|,;\n\r]+", feed_url) if _normalize_whitespace(x)])
            discovered = self._discover_feed_url(base_url)
            if discovered:
                rss_candidates.append(_normalize_whitespace(discovered))
            seen_rss: set[str] = set()
            last_rss_error: Optional[Exception] = None
            for rss_url in rss_candidates:
                if (not rss_url) or (rss_url in seen_rss):
                    continue
                seen_rss.add(rss_url)
                try:
                    items = self._fetch_rss(rss_url, limit_per_source)
                except Exception as exc:
                    last_rss_error = exc
                    items = []
                if items:
                    return items
            # `rss_auto` and mixed modes should degrade gracefully to other fetchers.
            # Keep strict `rss`/`wordpress_rss` behavior (raise) for explicit feed-only sources.
            if (parser_key in {"rss", "wordpress_rss"}) and last_rss_error:
                raise last_rss_error

        if parser_key in {"wordpress", "wordpress_or_html", "rss_wordpress_html", "rss_auto"}:
            try:
                items = self._fetch_wordpress_json(base_url, limit_per_source)
            except Exception:
                items = []
            if items:
                return items

        return self._fetch_generic_html(base_url, limit_per_source)

    def _http_get_with_fallback(
        self,
        url: str,
        *,
        headers: Optional[Dict[str, str]] = None,
        timeout: int = 8,
        allow_http_fallback: bool = True,
    ) -> requests.Response:
        target = _normalize_whitespace(url)
        if not target:
            raise ValueError("empty_url")
        req_headers = dict(headers or {})
        if "User-Agent" not in req_headers:
            req_headers["User-Agent"] = (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
            )
        proxy = _request_proxies()
        proxy_modes: List[Optional[Dict[str, str]]] = [proxy] if proxy else []
        proxy_modes.append(None)

        url_candidates = [target]
        if allow_http_fallback and target.lower().startswith("https://"):
            url_candidates.append(f"http://{target[8:]}")

        last_exc: Optional[Exception] = None
        for candidate in url_candidates:
            for use_proxy in proxy_modes:
                try:
                    return requests.get(
                        candidate,
                        headers=req_headers,
                        proxies=use_proxy,
                        timeout=timeout,
                    )
                except Exception as exc:
                    last_exc = exc
                    if use_proxy and _looks_like_proxy_failure(exc):
                        # Retry same URL without proxy.
                        continue
                    if isinstance(exc, requests.exceptions.SSLError):
                        # Retry via plain HTTP candidate.
                        break
                    continue
        if last_exc:
            raise last_exc
        raise RuntimeError("http_request_failed")

    def _request_text(self, url: str, timeout: int = 8) -> str:
        os.environ.pop("SSLKEYLOGFILE", None)
        response = self._http_get_with_fallback(
            url,
            headers={
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            },
            timeout=timeout,
            allow_http_fallback=True,
        )
        response.raise_for_status()
        response.encoding = response.encoding or response.apparent_encoding or "utf-8"
        return response.text

    def _discover_feed_url(self, base_url: str) -> str:
        base_url = _normalize_whitespace(base_url)
        if not base_url:
            return ""
        try:
            html = self._request_text(base_url, timeout=8)
        except Exception:
            return urllib.parse.urljoin(base_url, "/feed")
        match = re.search(
            r'<link[^>]+rel=["\'][^"\']*alternate[^"\']*["\'][^>]+type=["\'](?:application|text)/(?:rss|atom)\+xml["\'][^>]+href=["\']([^"\']+)["\']',
            html,
            flags=re.I,
        )
        if match:
            return urllib.parse.urljoin(base_url, _normalize_whitespace(match.group(1)))
        return urllib.parse.urljoin(base_url, "/feed")

    def _fetch_rss(self, feed_url: str, limit_per_source: int) -> List[Dict[str, Any]]:
        feed_url = _normalize_whitespace(feed_url)
        if not feed_url:
            return []
        os.environ.pop("SSLKEYLOGFILE", None)
        response = self._http_get_with_fallback(
            feed_url,
            headers={
                "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.7",
            },
            timeout=8,
            allow_http_fallback=True,
        )
        response.raise_for_status()
        parsed = feedparser.parse(response.content)
        items: List[Dict[str, Any]] = []
        for entry in list(parsed.entries or [])[:limit_per_source]:
            title = _strip_tags(getattr(entry, "title", "") or entry.get("title"))
            link = _normalize_whitespace(getattr(entry, "link", "") or entry.get("link"))
            if not title or not link:
                continue
            tags = []
            for tag in entry.get("tags", []) or []:
                term = _normalize_whitespace(getattr(tag, "term", "") or tag.get("term"))
                if term:
                    tags.append(term)
            media = entry.get("media_content") or entry.get("media_thumbnail") or []
            cover_url = ""
            if media:
                first_media = media[0]
                if isinstance(first_media, dict):
                    cover_url = _normalize_media_url(first_media.get("url"), base_url=link)
            if not cover_url:
                enclosures = entry.get("enclosures") or []
                if enclosures:
                    cover_url = _normalize_media_url((enclosures[0] or {}).get("href"), base_url=link)
            if not cover_url:
                for entry_link in (entry.get("links") or []):
                    if not isinstance(entry_link, dict):
                        continue
                    href = _normalize_media_url(entry_link.get("href") or "", base_url=link)
                    mime_type = _normalize_whitespace(entry_link.get("type") or "")
                    if href and (mime_type.startswith("image/") or _looks_like_image_url(href)):
                        cover_url = href
                        break
            entry_content = ""
            content_list = entry.get("content") or []
            if isinstance(content_list, list) and content_list:
                first = content_list[0]
                if isinstance(first, dict):
                    entry_content = first.get("value") or first.get("content") or ""
            if not entry_content:
                entry_content = entry.get("summary") or entry.get("description") or ""
            if not cover_url:
                feed_images = _extract_image_urls_from_text(entry_content, base_url=link, limit=3)
                if feed_images:
                    cover_url = feed_images[0]
            if cover_url and _is_unwanted_image_url(cover_url):
                cover_url = ""
            content_plain = _normalize_article_text(_strip_tags_preserve_breaks(entry_content), max_len=16000)
            content_text = _normalize_rich_text(entry_content, max_len=16000) if "<" in str(entry_content or "") else content_plain
            summary_text = _safe_excerpt(content_plain, 180)
            source_domain = _domain_of(link)
            needs_snapshot_backfill = (
                ((not summary_text) and ("animeanime.jp" in source_domain))
                or (
                    ("gematsu.com" in source_domain)
                    and (
                        (not summary_text)
                        or (len(summary_text) < 40)
                        or (len(content_plain) < 120)
                    )
                )
            )
            if needs_snapshot_backfill:
                snapshot = self._fetch_article_snapshot(link, max_length=12000)
                snapshot_text = _normalize_article_text(snapshot.get("content_text", ""), max_len=12000)
                snapshot_summary = _normalize_article_text(snapshot.get("summary_text", ""), max_len=380)
                snapshot_cover = _normalize_whitespace(snapshot.get("cover_url", ""))
                if (not content_text) and snapshot_text:
                    content_text = snapshot_text
                if (not cover_url) and snapshot_cover and (not _is_unwanted_image_url(snapshot_cover)):
                    cover_url = snapshot_cover
                first_line = ""
                for line in snapshot_text.split("\n"):
                    line_text = _normalize_whitespace(line)
                    if len(line_text) >= 10:
                        first_line = line_text
                        break
                summary_text = _safe_excerpt(snapshot_summary or first_line or snapshot_text, 180)
            items.append(
                {
                    "title": title[:160],
                    "summary": summary_text,
                    "url": link,
                    "cover_url": cover_url[:512],
                    "published_at": _normalize_published_at(entry.get("published") or entry.get("updated")),
                    "author": _normalize_whitespace(entry.get("author") or ""),
                    "tags": _safe_tags(tags),
                    "content_text": content_text,
                }
            )
        return items

    def _fetch_wordpress_json(self, base_url: str, limit_per_source: int) -> List[Dict[str, Any]]:
        url = urllib.parse.urljoin(
            base_url,
            f"/wp-json/wp/v2/posts?per_page={int(limit_per_source)}&_embed=1",
        )
        try:
            os.environ.pop("SSLKEYLOGFILE", None)
            response = self._http_get_with_fallback(
                url,
                headers={
                    "Accept": "application/json,text/plain,*/*",
                },
                timeout=8,
                allow_http_fallback=True,
            )
            response.raise_for_status()
            data = response.json()
        except Exception:
            return []
        if not isinstance(data, list):
            return []
        items: List[Dict[str, Any]] = []
        for post in data[:limit_per_source]:
            title = _strip_tags(((post or {}).get("title") or {}).get("rendered"))
            link = _normalize_whitespace((post or {}).get("link"))
            if not title or not link:
                continue
            excerpt = _strip_tags(((post or {}).get("excerpt") or {}).get("rendered"))
            rendered_content = ((post or {}).get("content") or {}).get("rendered") or ""
            content_plain = _normalize_article_text(_strip_tags_preserve_breaks(rendered_content), max_len=16000)
            content_text = _normalize_rich_text(rendered_content, max_len=16000) if "<" in str(rendered_content or "") else content_plain
            cover_url = ""
            try:
                cover_url = _normalize_whitespace(
                    ((((post or {}).get("_embedded") or {}).get("wp:featuredmedia") or [{}])[0].get("source_url", ""))
                )
            except Exception:
                cover_url = ""
            if cover_url and _is_unwanted_image_url(cover_url):
                cover_url = ""
            items.append(
                {
                    "title": title[:160],
                    "summary": _safe_excerpt(excerpt or content_plain, 180),
                    "url": link[:512],
                    "cover_url": cover_url[:512],
                    "published_at": _normalize_published_at((post or {}).get("date_gmt") or (post or {}).get("date")),
                    "author": "",
                    "tags": [],
                    "content_text": content_text,
                }
            )
        return items

    def _fetch_generic_html(self, base_url: str, limit_per_source: int) -> List[Dict[str, Any]]:
        text = self._request_text(base_url, timeout=8)
        base_domain = _domain_of(base_url)
        block_pattern = re.compile(r"<article[\s\S]*?</article>|<li[\s\S]*?</li>", re.I)
        anchor_pattern = re.compile(r'(<a[^>]+href=["\']([^"\']+)["\'][^>]*>)([\s\S]*?)</a>', re.I)
        image_pattern = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)
        items: List[Dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()

        def push_item(href: str, title_html: str, block_html: str = "", anchor_open: str = "") -> None:
            abs_url = urllib.parse.urljoin(base_url, _normalize_whitespace(href))
            if (not abs_url) or abs_url.lower().startswith(("javascript:", "mailto:")):
                return
            if "#" in abs_url and abs_url.rstrip().endswith("#"):
                return
            title = _derive_anchor_title(title_html, anchor_open=anchor_open, block_html=block_html)
            if not title or len(title) < 6:
                return
            path_lower = ""
            query_lower = ""
            abs_domain = _domain_of(abs_url)
            try:
                parsed_abs = urllib.parse.urlparse(abs_url)
                path_lower = (parsed_abs.path or "").lower()
                query_lower = (parsed_abs.query or "").lower()
            except Exception:
                parsed_abs = None

            # Drop utility/policy links that are commonly mixed into nav blocks.
            if _looks_like_utility_page(title, abs_url):
                return

            # animate Times: keep only real article pages.
            if ("animatetimes.com" in base_domain) or ("animatetimes.com" in abs_domain):
                if not re.search(r"/news/details\.php\?id=\d+", abs_url, flags=re.I):
                    return
                try:
                    parsed = urllib.parse.urlsplit(abs_url)
                    qs = urllib.parse.parse_qs(parsed.query or "", keep_blank_values=True)
                    news_id = (qs.get("id") or [""])[0]
                    if not re.fullmatch(r"\d+", str(news_id or "")):
                        return
                    abs_url = urllib.parse.urlunsplit(
                        (parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode({"id": str(news_id)}), "")
                    )
                except Exception:
                    pass

            # MANTAN anime: keep canonical article pages only.
            if ("mantan-web.jp" in base_domain) or ("mantan-web.jp" in abs_domain):
                if not re.search(r"/article/\d{8}dog00m[^/]+\.html$", path_lower, flags=re.I):
                    return

            # MAL list occasionally includes forum links in title anchors.
            if ("myanimelist.net" in base_domain) or ("myanimelist.net" in abs_domain):
                if path_lower.startswith("/forum/"):
                    return

            key = (abs_url, title.casefold())
            if key in seen:
                return
            seen.add(key)
            cover_url = ""
            img_match = image_pattern.search(block_html or title_html)
            if img_match:
                cover_url = urllib.parse.urljoin(base_url, _normalize_whitespace(img_match.group(1)))
            items.append(
                {
                    "title": title[:160],
                    "summary": "",
                    "url": abs_url[:512],
                    "cover_url": cover_url[:512],
                    "published_at": _utc_now_iso(),
                    "author": "",
                    "tags": [],
                    "content_text": "",
                }
            )

        for block in block_pattern.findall(text):
            for anchor_open, href, title_html in anchor_pattern.findall(block):
                push_item(href, title_html, block, anchor_open)
                if len(items) >= limit_per_source:
                    return items
        if len(items) < limit_per_source:
            for anchor_open, href, title_html in anchor_pattern.findall(text):
                push_item(href, title_html, "", anchor_open)
                if len(items) >= limit_per_source:
                    break
        if len(items) < limit_per_source:
            for script_match in re.finditer(
                r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>',
                text,
                flags=re.I,
            ):
                payload = script_match.group(1) or ""
                for node_match in re.finditer(
                    r'"headline"\s*:\s*"([^"]{6,220})"[\s\S]{0,1200}?"url"\s*:\s*"([^"]+)"',
                    payload,
                    flags=re.I,
                ):
                    push_item(node_match.group(2), node_match.group(1))
                    if len(items) >= limit_per_source:
                        break
                if len(items) >= limit_per_source:
                    break
        return items

    def get_admin_overview(self) -> Dict[str, Any]:
        with self._connect() as conn:
            now_iso = _utc_now_iso()
            stats = {
                "users": int(conn.execute("SELECT COUNT(*) FROM users WHERE is_active = 1").fetchone()[0]),
                "muted_users": int(
                    conn.execute(
                        "SELECT COUNT(*) FROM users WHERE muted_until IS NOT NULL AND TRIM(muted_until) != '' AND muted_until > ?",
                        (now_iso,),
                    ).fetchone()[0]
                ),
                "posts": int(
                    conn.execute("SELECT COUNT(*) FROM forum_posts WHERE status IN ('published', 'pending', 'deleted')").fetchone()[0]
                ),
                "pending_posts": int(
                    conn.execute("SELECT COUNT(*) FROM forum_posts WHERE status = 'pending'").fetchone()[0]
                ),
                "deleted_posts": int(
                    conn.execute("SELECT COUNT(*) FROM forum_posts WHERE status = 'deleted'").fetchone()[0]
                ),
                "comments": int(conn.execute("SELECT COUNT(*) FROM forum_comments WHERE status = 'published'").fetchone()[0]),
                "news_items": int(conn.execute("SELECT COUNT(*) FROM news_items").fetchone()[0]),
                "news_comments": int(conn.execute("SELECT COUNT(*) FROM news_comments WHERE status = 'published'").fetchone()[0]),
                "reports_pending": int(
                    conn.execute("SELECT COUNT(*) FROM forum_reports WHERE status = 'pending'").fetchone()[0]
                ),
                "reports_total": int(conn.execute("SELECT COUNT(*) FROM forum_reports").fetchone()[0]),
            }
            refresh_config = self._get_news_refresh_config_in_conn(conn)
            users = conn.execute(
                """
                SELECT id, username, display_name, role, bio, avatar_seed, created_at,
                       last_login_at, is_active, review_status, review_note, reviewed_at, muted_until
                FROM users
                ORDER BY
                    CASE WHEN role = 'admin' THEN 0 ELSE 1 END,
                    CASE WHEN review_status = 'suspended' THEN 0 ELSE 1 END,
                    CASE WHEN muted_until IS NOT NULL AND TRIM(muted_until) != '' THEN 0 ELSE 1 END,
                    created_at DESC
                LIMIT 20
                """
            ).fetchall()
            posts = conn.execute(
                """
                SELECT
                    p.id,
                    p.title,
                    p.status,
                    p.pinned,
                    p.locked,
                    p.featured,
                    p.created_at,
                    p.updated_at,
                    p.view_count,
                    p.comment_count,
                    p.like_count,
                    u.username,
                    u.display_name,
                    c.name AS category_name,
                    c.slug AS category_slug
                FROM forum_posts p
                JOIN users u ON u.id = p.user_id
                JOIN forum_categories c ON c.id = p.category_id
                ORDER BY
                    CASE WHEN p.status = 'pending' THEN 0 ELSE 1 END,
                    CASE WHEN p.pinned = 1 THEN 0 ELSE 1 END,
                    CASE WHEN p.featured = 1 THEN 0 ELSE 1 END,
                    p.updated_at DESC,
                    p.created_at DESC
                LIMIT 20
                """
            ).fetchall()
        return {
            "success": True,
            "stats": stats,
            "news_refresh_config": refresh_config,
            "recent_users": [self._serialize_user_row(row) for row in users],
            "recent_posts": [
                {
                    "id": int(row["id"]),
                    "title": row["title"],
                    "status": row["status"],
                    "pinned": bool(row["pinned"]),
                    "locked": bool(row["locked"]),
                    "featured": bool(row["featured"]),
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "view_count": int(row["view_count"] or 0),
                    "comment_count": int(row["comment_count"] or 0),
                    "like_count": int(row["like_count"] or 0),
                    "author": {
                        "username": row["username"],
                        "display_name": row["display_name"],
                    },
                    "category": {
                        "slug": row["category_slug"],
                        "name": row["category_name"],
                    },
                }
                for row in posts
            ],
        }

    def update_post_admin(self, post_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        allowed_status = {"published", "hidden", "deleted", "pending", "rejected"}
        allowed_fields = {
            "pinned": "INTEGER",
            "locked": "INTEGER",
            "featured": "INTEGER",
            "status": "TEXT",
        }
        updates = []
        values: List[Any] = []
        for field, field_type in allowed_fields.items():
            if field not in payload:
                continue
            value = payload[field]
            if field_type == "INTEGER":
                value = 1 if bool(value) else 0
            else:
                value = _normalize_whitespace(value) or "published"
                if value not in allowed_status:
                    raise ValueError("invalid_post_status")
            updates.append(f"{field} = ?")
            values.append(value)
        if not updates:
            raise ValueError("no_admin_updates")
        updates.append("updated_at = ?")
        values.append(_utc_now_iso())
        values.append(post_id)
        with self._connect() as conn:
            cursor = conn.execute(f"UPDATE forum_posts SET {', '.join(updates)} WHERE id = ?", values)
            if cursor.rowcount == 0:
                raise FileNotFoundError("post_not_found")
            row = conn.execute(
                """
                SELECT
                    p.*,
                    c.slug AS category_slug,
                    c.name AS category_name,
                    c.accent AS category_accent,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed,
                    0 AS liked_by_me
                FROM forum_posts p
                JOIN forum_categories c ON c.id = p.category_id
                JOIN users u ON u.id = p.user_id
                WHERE p.id = ?
                """,
                (post_id,),
            ).fetchone()
            comments = conn.execute(
                """
                SELECT
                    c.*,
                    u.id AS author_id,
                    u.username AS author_username,
                    u.display_name AS author_display_name,
                    u.role AS author_role,
                    u.avatar_seed AS author_avatar_seed
                FROM forum_comments c
                JOIN users u ON u.id = c.user_id
                WHERE c.post_id = ? AND c.status = 'published'
                ORDER BY c.created_at ASC
                """,
                (post_id,),
            ).fetchall()
        return {
            "success": True,
            "post": self._serialize_post_row(row),
            "comments": [self._serialize_comment_row(row) for row in comments],
        }

    def update_user_admin(self, user_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        updates = []
        values: List[Any] = []
        now_iso = _utc_now_iso()
        user_id_int = int(user_id)

        with self._connect() as conn:
            current_row = conn.execute("SELECT id, role, is_active FROM users WHERE id = ?", (user_id_int,)).fetchone()
            if not current_row:
                raise FileNotFoundError("user_not_found")
            current_role = _normalize_whitespace(current_row.get("role", "")).lower() or "user"
            is_disabling = "is_active" in payload and (not bool(payload.get("is_active")))
            touching_mute = ("mute_days" in payload) or ("muted_until" in payload)
            if current_role == "admin" and (is_disabling or touching_mute):
                raise PermissionError("admin_account_protected")

        if "role" in payload:
            role = _normalize_whitespace(payload.get("role")) or "user"
            if role not in {"user", "admin"}:
                raise ValueError("invalid_role")
            updates.append("role = ?")
            values.append(role)

        if "mute_days" in payload:
            mute_days = _safe_int(payload.get("mute_days"), 0)
            mute_days = max(0, min(mute_days, 3650))
            if mute_days <= 0:
                updates.append("muted_until = ?")
                values.append("")
            else:
                muted_until = (_utc_now() + timedelta(days=mute_days)).isoformat()
                updates.append("muted_until = ?")
                values.append(muted_until)
            updates.append("reviewed_at = ?")
            values.append(now_iso)

        if "muted_until" in payload and "mute_days" not in payload:
            muted_until_raw = _normalize_whitespace(payload.get("muted_until"))
            muted_until = _parse_iso_datetime(muted_until_raw)
            updates.append("muted_until = ?")
            values.append(muted_until.isoformat() if muted_until else "")
            updates.append("reviewed_at = ?")
            values.append(now_iso)

        if "review_note" in payload:
            updates.append("review_note = ?")
            values.append(_normalize_whitespace(payload.get("review_note"))[:255])

        if "review_status" in payload:
            # Backward compatibility: keep accepting old payloads but normalize to non-review flow.
            review_status = _normalize_whitespace(payload.get("review_status")) or "approved"
            if review_status in {"deleted"}:
                updates.append("is_active = ?")
                values.append(0)
            elif review_status in {"suspended"}:
                updates.append("muted_until = ?")
                values.append((_utc_now() + timedelta(days=3650)).isoformat())
            else:
                updates.append("review_status = ?")
                values.append("approved")
            updates.append("reviewed_at = ?")
            values.append(now_iso)

        if "is_active" in payload:
            updates.append("is_active = ?")
            values.append(1 if bool(payload.get("is_active")) else 0)
            updates.append("reviewed_at = ?")
            values.append(now_iso)

        if updates and not any(s.startswith("review_status") for s in updates):
            updates.append("review_status = ?")
            values.append("approved")

        if not updates:
            raise ValueError("no_admin_updates")

        values.append(user_id_int)
        with self._connect() as conn:
            cursor = conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", values)
            if cursor.rowcount == 0:
                raise FileNotFoundError("user_not_found")
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row:
                raise FileNotFoundError("user_not_found")
            review_status = _normalize_whitespace(row.get("review_status", ""))
            is_active = bool(row.get("is_active", 1))
            is_muted, _ = self._normalize_user_mute_state(conn, row)
            if (not is_active) or review_status in {"suspended", "deleted"} or is_muted:
                conn.execute("DELETE FROM auth_tokens WHERE user_id = ?", (user_id,))
        return {"success": True, "user": self._serialize_user_row(row)}

    def update_news_admin(self, news_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        featured = 1 if bool(payload.get("featured")) else 0
        with self._connect() as conn:
            conn.execute("UPDATE news_items SET featured = ? WHERE id = ?", (featured, int(news_id)))
            row = conn.execute(
                """
                SELECT
                    n.*,
                    s.name AS source_name,
                    s.base_url AS base_url,
                    (
                        SELECT COUNT(*)
                        FROM news_comments nc
                        WHERE nc.news_id = n.id AND nc.status = 'published'
                    ) AS comment_count
                FROM news_items n
                JOIN news_sources s ON s.id = n.source_id
                WHERE n.id = ?
                """,
                (int(news_id),),
            ).fetchone()
            if not row:
                raise FileNotFoundError("news_not_found")
        return {"success": True, "item": self._serialize_news_row(row)}
