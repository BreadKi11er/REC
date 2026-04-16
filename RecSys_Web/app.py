import os
import traceback
import threading
import urllib.parse
import mimetypes
import hashlib
import json
import time
import re
import random
from difflib import SequenceMatcher

from flask import Flask, Response, jsonify, request
from flask_cors import CORS
import requests

from bangumi_personalization import BangumiPersonalizationService
from chat_agent import RecommendationChatAgent
from config import (
    ANIME_RECOMMEND_FILES,
    BASE_DIR,
    BANGUMI_TOPN_DEFAULT,
    GAME_RECOMMEND_FILES,
    MANGA_RECOMMEND_FILES,
    STEAM_TOPN_DEFAULT,
)
from content_service import ACGContentService
from openai_agent_service import OpenAIRecommendationAgent
from portal_routes import register_portal_routes
from portal_service import PortalService
from research_service import ResearchService
from session_service import SessionService
from steam_personalization import SteamPersonalizationService
from utils import clamp_limit, normalize_anime_uid, normalize_app_id, normalize_manga_uid

app = Flask(__name__)
CORS(app)
APP_BOOT_TS = int(time.time())

content = ACGContentService()


def _agent_search_fast(content_type: str, q: str, limit: int):
    # Agent routing only needs id/title candidates; use lightweight suggest for lower latency.
    return content.suggest(content_type, q, limit)


def _safe_title(item: dict) -> str:
    return str(
        item.get("title")
        or item.get("title_display")
        or item.get("name")
        or item.get("item_title")
        or ""
    ).strip()


def _safe_excerpt(item: dict) -> str:
    return str(
        item.get("excerpt")
        or item.get("summary")
        or item.get("summary_display")
        or item.get("desc")
        or item.get("description")
        or item.get("short_description_zh")
        or item.get("short_description")
        or ""
    ).strip()


def _sim_ratio(a: str, b: str) -> float:
    x = str(a or "").strip().lower()
    y = str(b or "").strip().lower()
    if not x or not y:
        return 0.0
    return float(SequenceMatcher(None, x, y).ratio())


def _calc_site_score(kind: str, query: str, title: str, excerpt: str, extra: dict | None = None) -> float:
    q = str(query or "").strip().lower()
    t = str(title or "").strip().lower()
    e = str(excerpt or "").strip().lower()
    score = 0.0
    if q and t == q:
        score += 140.0
    if q and q in t:
        score += 95.0
    if q and q in e:
        score += 45.0
    score += _sim_ratio(q, t) * 40.0
    ext = extra or {}
    if kind == "forum_post":
        score += float(ext.get("like_count", 0)) * 1.1
        score += float(ext.get("comment_count", 0)) * 1.4
        score += float(ext.get("featured", 0)) * 18.0
        score += float(ext.get("pinned", 0)) * 12.0
    elif kind == "news_item":
        score += float(ext.get("featured", 0)) * 16.0
    elif kind == "content_item":
        score += float(ext.get("score_hint", 0))
    return round(score, 4)


def _best_query_correction(query: str, title_pool: list[str]) -> str:
    q = str(query or "").strip()
    if len(q) < 2:
        return ""
    lowered = q.lower()
    uniq: dict[str, str] = {}
    for raw in title_pool:
        title = str(raw or "").strip()
        key = title.lower()
        if not title or key in uniq:
            continue
        uniq[key] = title
    if not uniq:
        return ""
    candidates = [
        key for key in uniq.keys()
        if abs(len(key) - len(lowered)) <= max(3, int(len(lowered) * 0.8))
    ]
    if not candidates:
        return ""
    best_key = ""
    best_ratio = 0.0
    for cand in candidates:
        ratio = _sim_ratio(lowered, cand)
        if ratio > best_ratio:
            best_ratio = ratio
            best_key = cand
    if best_ratio < 0.72 or best_key == lowered:
        return ""
    return uniq.get(best_key, "")


def _first_env_proxy(*env_keys: str) -> tuple[str, str]:
    for key in env_keys:
        value = (os.environ.get(key, "") or "").strip()
        if value:
            return key, value
    return "", ""


def _mask_proxy_url(proxy_url: str) -> str:
    value = str(proxy_url or "").strip()
    if not value:
        return ""
    try:
        parsed = urllib.parse.urlsplit(value)
        if not parsed.netloc:
            return value
        host = parsed.hostname or ""
        if not host:
            return value
        port = f":{parsed.port}" if parsed.port else ""
        scheme = f"{parsed.scheme}://" if parsed.scheme else ""
        return f"{scheme}{host}{port}"
    except Exception:
        return value


def _proxy_snapshot(*env_keys: str) -> dict:
    source, value = _first_env_proxy(*env_keys)
    return {
        "enabled": bool(value),
        "source": source,
        "value_masked": _mask_proxy_url(value),
    }


def _mask_secret(raw: str, keep: int = 4) -> str:
    val = str(raw or "").strip()
    if not val:
        return ""
    if len(val) <= keep * 2:
        return "*" * len(val)
    return f"{val[:keep]}***{val[-keep:]}"


steam_service = SteamPersonalizationService(
    build_game_meta=content.build_game_meta,
    build_game_card=content.build_game_card_by_app_id,
    build_game_rec_item=content.build_game_rec_item,
    has_game_record=content.has_game_record,
    meta_by_app=content.meta_by_app,
    profile_by_app=content.profile_by_app,
    graph_builder=content.build_game_region_graph,
)
bangumi_service = BangumiPersonalizationService(
    ensure_loaded=content.ensure_loaded,
    anime_recommend_cache=content.anime_recommend_cache,
    manga_recommend_cache=content.manga_recommend_cache,
    anime_final_by_uid=content.anime_final_by_uid,
    manga_final_by_uid=content.manga_final_by_uid,
    build_anime_meta=content.build_anime_meta,
    build_anime_rec_item=content.build_anime_rec_item,
    build_manga_meta=content.build_manga_meta,
    build_manga_rec_item=content.build_manga_rec_item,
)
chat_agent = RecommendationChatAgent(
    search_fn=_agent_search_fast,
    get_game_item_fn=content.get_game_item,
    get_anime_item_fn=content.get_anime_item,
    get_manga_item_fn=content.get_manga_item,
    get_game_recs_fn=content.get_game_recommendations,
    get_anime_recs_fn=content.get_anime_recommendations,
    get_manga_recs_fn=content.get_manga_recommendations,
    steam_personal_fn=steam_service.build_personal_response,
    bangumi_personal_fn=bangumi_service.build_personal_response,
)
session_service = SessionService(BASE_DIR)
portal_service = PortalService(BASE_DIR)
research_service = ResearchService(BASE_DIR)
openai_agent = OpenAIRecommendationAgent(
    search_fn=_agent_search_fast,
    get_game_item_fn=content.get_game_item,
    get_anime_item_fn=content.get_anime_item,
    get_manga_item_fn=content.get_manga_item,
    get_game_recs_fn=content.get_game_recommendations,
    get_anime_recs_fn=content.get_anime_recommendations,
    get_manga_recs_fn=content.get_manga_recommendations,
    steam_personal_fn=steam_service.build_personal_response,
    bangumi_personal_fn=bangumi_service.build_personal_response,
)

_initial_news_refresh_lock = threading.Lock()
_initial_news_refresh_started = False
_news_scheduler_lock = threading.Lock()
_news_scheduler_started = False
_taste_review_cache_lock = threading.Lock()
_taste_review_cache: dict[str, dict] = {}
_personal_prewarm_lock = threading.Lock()
_personal_prewarm_inflight: set[str] = set()
_content_warmup_lock = threading.Lock()
_content_warmup_started = False
_about_probe_lock = threading.Lock()
_about_probe_cache: dict[str, object] = {"ts": 0.0, "data": None}


def _run_initial_news_refresh() -> None:
    try:
        portal_service.refresh_news_with_record(limit_per_source=8, trigger="startup")
        if os.environ.get("NEWS_MEDIA_WARMUP_ON_START", "1").strip().lower() in {"1", "true", "yes", "on"}:
            try:
                warm_limit = int(os.environ.get("NEWS_MEDIA_WARMUP_LIMIT", "40"))
            except Exception:
                warm_limit = 40
            portal_service.warmup_news_media(limit_items=warm_limit)
    except Exception:
        traceback.print_exc()


def _run_news_scheduler_loop() -> None:
    while True:
        try:
            result = portal_service.refresh_news_if_due()
            if result.get("ran"):
                refresh = result.get("result") or {}
                print(
                    "[ACG] scheduled news refresh done: "
                    f"inserted={refresh.get('inserted', 0)}, "
                    f"updated={refresh.get('updated', 0)}, "
                    f"deleted={refresh.get('deleted', 0)}, "
                    f"errors={len(refresh.get('errors') or [])}",
                    flush=True,
                )
        except Exception:
            traceback.print_exc()
        try:
            tick = int(os.environ.get("NEWS_REFRESH_SCHEDULER_TICK_SEC", "30"))
        except Exception:
            tick = 30
        time.sleep(min(max(tick, 10), 300))


def _run_content_warmup() -> None:
    try:
        content.ensure_loaded()
        if os.environ.get("STEAM_GRAPH_PREWARM", "1").strip().lower() in {"1", "true", "yes", "on"}:
            for rg in ("cn", "jp", "en"):
                try:
                    content.build_game_region_graph("final", rg)
                except Exception as ge:
                    print(f"[ACG] steam graph prewarm failed ({rg}): {ge}", flush=True)
    except Exception:
        traceback.print_exc()


def _start_content_warmup_once() -> None:
    global _content_warmup_started
    with _content_warmup_lock:
        if _content_warmup_started:
            return
        _content_warmup_started = True
    worker = threading.Thread(
        target=_run_content_warmup,
        name="content-warmup",
        daemon=True,
    )
    worker.start()


def _start_initial_news_refresh_once() -> None:
    global _initial_news_refresh_started
    with _initial_news_refresh_lock:
        if _initial_news_refresh_started:
            return
        _initial_news_refresh_started = True
    worker = threading.Thread(
        target=_run_initial_news_refresh,
        name="news-initial-refresh",
        daemon=True,
    )
    worker.start()


def _start_news_scheduler_once() -> None:
    global _news_scheduler_started
    with _news_scheduler_lock:
        if _news_scheduler_started:
            return
        _news_scheduler_started = True
    worker = threading.Thread(
        target=_run_news_scheduler_loop,
        name="news-refresh-scheduler",
        daemon=True,
    )
    worker.start()


def _should_start_initial_refresh() -> bool:
    if __name__ == "__main__":
        return False
    # When Flask debug reloader is enabled, parent process should skip startup jobs.
    if os.environ.get("FLASK_RUN_FROM_CLI", "").lower() == "true":
        return os.environ.get("WERKZEUG_RUN_MAIN", "").lower() == "true"
    return True


def _on_user_profile_updated(user: dict, payload: dict | None = None):
    user_obj = dict(user or {})
    uid = int(user_obj.get("id", 0) or 0)
    steam_id = str(user_obj.get("steam_id", "") or "").strip()
    bangumi_user = str(user_obj.get("bangumi_user", "") or "").strip()
    if not uid and not steam_id and not bangumi_user:
        return

    cache_key = f"{uid}|{steam_id}|{bangumi_user}"
    with _personal_prewarm_lock:
        if cache_key in _personal_prewarm_inflight:
            return
        _personal_prewarm_inflight.add(cache_key)

    def _worker():
        started = time.perf_counter()
        try:
            if steam_id:
                try:
                    steam_service.build_personal_response(steam_id, "final", STEAM_TOPN_DEFAULT)
                except Exception as exc:
                    print(f"[ACG] profile prewarm steam failed: uid={uid} err={exc}", flush=True)
            if bangumi_user:
                try:
                    bangumi_service.build_personal_response(bangumi_user, "final", BANGUMI_TOPN_DEFAULT)
                except Exception as exc:
                    print(f"[ACG] profile prewarm bangumi failed: uid={uid} err={exc}", flush=True)
            print(
                f"[ACG] profile prewarm done: uid={uid} steam={'1' if steam_id else '0'} bangumi={'1' if bangumi_user else '0'} sec={time.perf_counter() - started:.2f}",
                flush=True,
            )
        finally:
            with _personal_prewarm_lock:
                _personal_prewarm_inflight.discard(cache_key)

    threading.Thread(target=_worker, name=f"profile-prewarm-{uid or 'anon'}", daemon=True).start()


register_portal_routes(
    app,
    portal_service,
    research_service,
    content_service=content,
    dataset_base_dir=BASE_DIR,
    on_user_profile_updated=_on_user_profile_updated,
)
if _should_start_initial_refresh():
    _start_content_warmup_once()
    _start_initial_news_refresh_once()
    _start_news_scheduler_once()


@app.get("/")
def root():
    return jsonify({"success": True, "message": "ACG modular backend ready"})


@app.get("/api/health")
def health():
    openai_enabled = openai_agent.is_enabled
    translator_provider = str(content.translation.provider or "").strip().lower() or "none"
    if translator_provider == "tencent":
        translator_configured = bool(content.translation.tencent_secret_id and content.translation.tencent_secret_key)
    elif translator_provider == "baidu":
        translator_configured = bool(content.translation.baidu_app_id and content.translation.baidu_secret)
    else:
        translator_configured = False
    return jsonify(
        {
            "success": True,
            "game_models": list(GAME_RECOMMEND_FILES.keys()),
            "anime_models": list(ANIME_RECOMMEND_FILES.keys()),
            "manga_models": list(MANGA_RECOMMEND_FILES.keys()),
            "translator": {
                "provider": translator_provider,
                "configured": translator_configured,
                "free": content.translation.has_free_translator,
                "llm": content.translation.has_llm_translator,
            },
            "lazy_mode": True,
            "process": {
                "pid": os.getpid(),
                "boot_ts": APP_BOOT_TS,
            },
            "agent": {
                "rule_engine": True,
                "openai_enabled": openai_enabled,
                "openai_reason": "ok" if openai_enabled else "openai_api_key_missing",
                "openai_model": openai_agent.model,
            },
        }
    )


@app.get("/api/about/connectivity")
def about_connectivity():
    try:
        translation_runtime = content.translation.get_runtime_stats(include_cache=False)
        provider = str(translation_runtime.get("provider", "") or "").strip().lower() or "none"
        stats = translation_runtime.get("stats") or {}
        online_ok = int(stats.get("online_ok", 0) or 0)
        online_fail = int(stats.get("online_fail", 0) or 0)
        inflight = int(translation_runtime.get("inflight", 0) or 0)
        cache_size = int(translation_runtime.get("cache_size", 0) or 0)
        cache_loaded = bool(translation_runtime.get("cache_loaded"))

        if provider == "tencent":
            configured = bool(content.translation.tencent_secret_id and content.translation.tencent_secret_key)
        elif provider == "baidu":
            configured = bool(content.translation.baidu_app_id and content.translation.baidu_secret)
        else:
            configured = False

        translation_status = "unconfigured"
        if configured:
            if online_ok > 0:
                translation_status = "ok"
            elif online_fail > 0 and online_ok <= 0:
                translation_status = "warn"
            else:
                translation_status = "ready"

        proxy_info = {
            "clash": _proxy_snapshot("CLASH_HTTP_PROXY"),
            "translation": _proxy_snapshot("TRANSLATION_PROXY", "CLASH_HTTP_PROXY", "HTTPS_PROXY", "HTTP_PROXY"),
            "bangumi": _proxy_snapshot("BANGUMI_PROXY", "CLASH_HTTP_PROXY", "HTTPS_PROXY", "HTTP_PROXY"),
            "image_proxy": _proxy_snapshot("IMAGE_PROXY_HTTP_PROXY", "CLASH_HTTP_PROXY", "HTTPS_PROXY", "HTTP_PROXY"),
        }
        now = time.time()
        with _about_probe_lock:
            cached = _about_probe_cache.get("data")
            cached_ts = float(_about_probe_cache.get("ts", 0.0) or 0.0)
            if cached and (now - cached_ts) <= 30.0:
                bangumi_probe = cached
            else:
                bangumi_probe = None
        if bangumi_probe is None:
            bangumi_probe = bangumi_service.probe_connectivity()
            with _about_probe_lock:
                _about_probe_cache["ts"] = now
                _about_probe_cache["data"] = bangumi_probe

        return jsonify(
            {
                "success": True,
                "generated_at": int(time.time()),
                "process": {
                    "pid": os.getpid(),
                    "boot_ts": APP_BOOT_TS,
                },
                "translation": {
                    "provider": provider,
                    "configured": configured,
                    "status": translation_status,
                    "online_ok": online_ok,
                    "online_fail": online_fail,
                    "inflight": inflight,
                    "cache_size": cache_size,
                    "cache_loaded": cache_loaded,
                    "proxy": proxy_info["translation"],
                    "provider_env": os.environ.get("TRANSLATION_PROVIDER", ""),
                    "tencent_secret_id_masked": _mask_secret(content.translation.tencent_secret_id),
                    "tencent_secret_key_set": bool(content.translation.tencent_secret_key),
                    "tencent_region": content.translation.tencent_region,
                },
                "proxy": proxy_info,
                "bangumi": bangumi_probe,
            }
        )
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 500


@app.get("/api/translation/coverage")
def translation_coverage():
    try:
        return jsonify(content.get_translation_coverage())
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 500


@app.get("/api/translation/runtime")
def translation_runtime():
    try:
        return jsonify(content.get_translation_runtime_status())
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 500


@app.get("/api/image/proxy")
def image_proxy():
    raw = (request.args.get("url", "") or "").strip()
    if not raw:
        return jsonify({"success": False, "message": "missing_url"}), 400
    try:
        def _requote_url(url: str) -> str:
            parsed_url = urllib.parse.urlsplit(url)
            safe_path = urllib.parse.quote(urllib.parse.unquote(parsed_url.path or ""), safe="/:@!$&'()*+,;=-._~")
            safe_query = urllib.parse.quote(urllib.parse.unquote(parsed_url.query or ""), safe="=&/:?@!$'()*+,;%-._~")
            return urllib.parse.urlunsplit(
                (parsed_url.scheme, parsed_url.netloc, safe_path, safe_query, parsed_url.fragment or "")
            )

        parsed = urllib.parse.urlparse(raw)
        if parsed.scheme not in {"http", "https"}:
            return jsonify({"success": False, "message": "invalid_scheme"}), 400
        host = (parsed.netloc or "").split(":", 1)[0].lower()
        safe_raw = _requote_url(raw)
        referer_arg = (request.args.get("referer", "") or "").strip()
        referer_candidates = []
        if referer_arg:
            parsed_referer = urllib.parse.urlparse(referer_arg)
            if parsed_referer.scheme in {"http", "https"}:
                referer_candidates.append(referer_arg)
        referer_candidates.append(f"{parsed.scheme}://{parsed.netloc}/")
        referer_candidates.append("")

        insecure_host_allowlist = {"cxacg.com", "www.cxacg.com"}
        verify_options = [True, False] if host in insecure_host_allowlist else [True]
        proxy = (
            os.environ.get("IMAGE_PROXY_HTTP_PROXY", "").strip()
            or os.environ.get("CLASH_HTTP_PROXY", "").strip()
            or os.environ.get("HTTPS_PROXY", "").strip()
            or os.environ.get("HTTP_PROXY", "").strip()
        )
        proxy_map = {"http": proxy, "https": proxy} if proxy else None
        last_error = "unknown"

        for referer in referer_candidates:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
                ),
                "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Connection": "keep-alive",
            }
            if referer:
                headers["Referer"] = referer
                parsed_origin = urllib.parse.urlparse(referer)
                if parsed_origin.scheme in {"http", "https"}:
                    headers["Origin"] = f"{parsed_origin.scheme}://{parsed_origin.netloc}"

            for verify_ssl in verify_options:
                try:
                    resp = requests.get(
                        safe_raw,
                        headers=headers,
                        timeout=20,
                        allow_redirects=True,
                        stream=True,
                        verify=verify_ssl,
                        proxies=proxy_map,
                    )
                    resp.raise_for_status()
                    body = resp.content
                    ctype = (resp.headers.get("Content-Type", "") or "").split(";", 1)[0].strip().lower()
                    if not ctype.startswith("image/"):
                        guessed, _ = mimetypes.guess_type(safe_raw)
                        if guessed and guessed.startswith("image/"):
                            ctype = guessed
                    if not ctype.startswith("image/"):
                        snippet = (body[:32] or b"").strip().lower()
                        if snippet.startswith(b"<") or b"<html" in snippet:
                            raise ValueError("non_image_response")
                        ctype = "image/jpeg"
                    return Response(body, status=200, mimetype=ctype, headers={"Cache-Control": "public, max-age=86400"})
                except Exception as inner:
                    last_error = str(inner)
                    continue

        return jsonify({"success": False, "message": f"image_proxy_failed: {last_error}"}), 502
    except Exception as e:
        return jsonify({"success": False, "message": f"image_proxy_failed: {e}"}), 502


@app.get("/api/search")
def search():
    content_type = request.args.get("type", "game").strip().lower()
    q = request.args.get("q", "")
    limit = request.args.get("limit", 12)

    try:
        results = content.search(content_type, q, limit)
        return jsonify({"success": True, "results": results})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e), "results": []}), 500


@app.get("/api/search/site")
def search_site():
    q = str(request.args.get("q", "") or "").strip()
    page_size = clamp_limit(request.args.get("page_size", 18), 18, 60)
    if not q:
        return jsonify({"success": False, "message": "missing_query", "results": []}), 400

    query_used = q
    corrected_query = ""
    title_pool: list[str] = []
    raw_results: list[dict] = []

    def collect_once(term: str):
        local_results: list[dict] = []
        try:
            forum_data = portal_service.list_forum_posts(
                category="",
                sort="active",
                q=term,
                page=1,
                page_size=min(page_size * 3, 90),
                viewer_id=None,
            )
            for item in forum_data.get("items") or []:
                title = _safe_title(item)
                excerpt = _safe_excerpt(item) or str(item.get("body", "") or "").strip()
                if title:
                    title_pool.append(title)
                local_results.append(
                    {
                        "entity_type": "forum_post",
                        "id": int(item.get("id", 0) or 0),
                        "title": title,
                        "excerpt": excerpt,
                        "meta": f"{(item.get('category') or {}).get('name', '论坛')} · {(item.get('author') or {}).get('display_name', '--')}",
                        "jump_to": f"#/forum/post/{int(item.get('id', 0) or 0)}",
                        "score": _calc_site_score(
                            "forum_post",
                            term,
                            title,
                            excerpt,
                            {
                                "like_count": item.get("like_count", 0),
                                "comment_count": item.get("comment_count", 0),
                                "featured": 1 if item.get("featured") else 0,
                                "pinned": 1 if item.get("pinned") else 0,
                            },
                        ),
                    }
                )
        except Exception:
            traceback.print_exc()

        try:
            news_data = portal_service.list_news_items(
                source_name="",
                source_names=[],
                q=term,
                page=1,
                page_size=min(page_size * 3, 90),
                translate=False,
            )
            for item in news_data.get("items") or []:
                title = _safe_title(item)
                excerpt = _safe_excerpt(item) or str(item.get("content_display", "") or "").strip()
                if title:
                    title_pool.append(title)
                local_results.append(
                    {
                        "entity_type": "news_item",
                        "id": int(item.get("id", 0) or 0),
                        "title": title,
                        "excerpt": excerpt,
                        "meta": f"{item.get('source_name', '新闻')} · {str(item.get('published_at', '') or '')[:10]}",
                        "jump_to": f"#/news/item/{int(item.get('id', 0) or 0)}",
                        "score": _calc_site_score(
                            "news_item",
                            term,
                            title,
                            excerpt,
                            {"featured": 1 if item.get("featured") else 0},
                        ),
                    }
                )
        except Exception:
            traceback.print_exc()

        for ctype in ("anime", "manga", "game"):
            try:
                hits = content.search(ctype, term, 8) or []
            except Exception:
                hits = []
            for item in hits:
                title = _safe_title(item)
                excerpt = _safe_excerpt(item)
                if title:
                    title_pool.append(title)
                local_results.append(
                    {
                        "entity_type": "content_item",
                        "content_type": ctype,
                        "source_id": str(
                            item.get("app_id")
                            or item.get("anime_uid")
                            or item.get("manga_uid")
                            or ""
                        ),
                        "title": title,
                        "excerpt": excerpt,
                        "meta": f"推荐库 · {'游戏' if ctype == 'game' else ('动画' if ctype == 'anime' else '漫画')}",
                        "jump_to": "",
                        "score": _calc_site_score(
                            "content_item",
                            term,
                            title,
                            excerpt,
                            {"score_hint": 6 if ctype == "game" else 5},
                        ),
                    }
                )
        return local_results

    raw_results = collect_once(query_used)
    q_lower = query_used.lower()
    has_direct_match = any(q_lower and q_lower in str(t or "").lower() for t in title_pool)
    corrected_query = "" if has_direct_match else _best_query_correction(query_used, title_pool)
    if not raw_results and corrected_query and corrected_query.lower() != query_used.lower():
        query_used = corrected_query
        title_pool = []
        raw_results = collect_once(query_used)

    merged: list[dict] = []
    seen = set()
    for item in sorted(raw_results, key=lambda x: (-float(x.get("score", 0.0)), str(x.get("title", "")))):
        normalized_title = str(item.get("title", "")).strip().lower()
        if not normalized_title:
            continue
        key = (
            item.get("entity_type", ""),
            normalized_title,
        )
        if key in seen:
            continue
        seen.add(key)
        merged.append(item)

    suggestions: list[str] = []
    for item in merged:
        title = _safe_title(item)
        if not title:
            continue
        if title not in suggestions:
            suggestions.append(title)
        if len(suggestions) >= 10:
            break

    return jsonify(
        {
            "success": True,
            "query": q,
            "query_used": query_used,
            "corrected_query": corrected_query if corrected_query and corrected_query.lower() != q.lower() else "",
            "suggestions": suggestions,
            "total": len(merged),
            "results": merged[:page_size],
        }
    )


@app.get("/api/search/suggest")
def search_suggest():
    q = str(request.args.get("q", "") or "").strip()
    limit = clamp_limit(request.args.get("limit", 10), 10, 30)
    if not q:
        return jsonify({"success": True, "q": "", "suggestions": [], "corrected_query": ""})
    title_pool: list[str] = []
    suggestions: list[str] = []

    try:
        forum_data = portal_service.list_forum_posts(
            category="",
            sort="active",
            q=q,
            page=1,
            page_size=min(limit * 2, 60),
            viewer_id=None,
        )
        for item in forum_data.get("items") or []:
            title = _safe_title(item)
            if title:
                title_pool.append(title)
    except Exception:
        traceback.print_exc()

    try:
        news_data = portal_service.list_news_items(
            source_name="",
            source_names=[],
            q=q,
            page=1,
            page_size=min(limit * 2, 60),
            translate=False,
        )
        for item in news_data.get("items") or []:
            title = _safe_title(item)
            if title:
                title_pool.append(title)
    except Exception:
        traceback.print_exc()

    for ctype in ("anime", "manga", "game"):
        try:
            hits = content.suggest(ctype, q, 6) or []
        except Exception:
            hits = []
        for item in hits:
            title = _safe_title(item)
            if title:
                title_pool.append(title)

    q_lower = q.lower()
    has_direct_match = any(q_lower and q_lower in str(t or "").lower() for t in title_pool)
    corrected_query = "" if has_direct_match else _best_query_correction(q, title_pool)
    for title in title_pool:
        if title not in suggestions:
            suggestions.append(title)
        if len(suggestions) >= limit:
            break

    return jsonify(
        {
            "success": True,
            "q": q,
            "corrected_query": corrected_query if corrected_query and corrected_query.lower() != q.lower() else "",
            "suggestions": suggestions,
        }
    )


@app.get("/api/game/<app_id>")
def game_item(app_id):
    try:
        return jsonify({"success": True, "game": content.get_game_item(app_id)})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 404


@app.get("/api/recommend/<app_id>")
def game_recommend(app_id):
    model = request.args.get("model", "final")
    topn = request.args.get("topn", 12)

    try:
        return jsonify(content.get_game_recommendations(app_id, model, topn))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 404


@app.get("/api/anime/item/<anime_uid>")
def anime_item(anime_uid):
    try:
        return jsonify({"success": True, "anime": content.get_anime_item(anime_uid)})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 404


@app.get("/api/anime/recommend/<anime_uid>")
def anime_recommend(anime_uid):
    model = request.args.get("model", "final")
    topn = request.args.get("topn", 12)

    try:
        return jsonify(content.get_anime_recommendations(anime_uid, model, topn))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 404


@app.get("/api/manga/item/<manga_uid>")
def manga_item(manga_uid):
    try:
        return jsonify({"success": True, "manga": content.get_manga_item(manga_uid)})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 404


@app.get("/api/manga/recommend/<manga_uid>")
def manga_recommend(manga_uid):
    model = request.args.get("model", "final")
    topn = request.args.get("topn", 12)

    try:
        return jsonify(content.get_manga_recommendations(manga_uid, model, topn))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 404


def _extract_auth_token() -> str:
    auth_raw = (request.headers.get("Authorization", "") or "").strip()
    if auth_raw.lower().startswith("bearer "):
        return auth_raw[7:].strip()
    return (request.headers.get("X-Auth-Token", "") or "").strip()


def _resolve_auth_user():
    token = _extract_auth_token()
    if not token:
        return None
    return portal_service.resolve_token(token)


def _collect_bound_seed_snapshot(user: dict, seed_limit: int = 8):
    snapshot = {"game": [], "anime": [], "manga": []}
    warnings = []
    seed_limit = min(max(int(seed_limit or 8), 4), 20)

    steam_id = str(user.get("steam_id", "") or "").strip()
    if steam_id:
        try:
            steam_data = steam_service.build_personal_response(steam_id, "final", min(12, seed_limit))
            for seed in (steam_data.get("seed_games") or [])[:seed_limit]:
                snapshot["game"].append(
                    {
                        "id": str(seed.get("app_id", "")),
                        "title": str(seed.get("name", "")).strip(),
                        "weight": float(seed.get("source_weight", 0.0) or 0.0),
                    }
                )
        except Exception as exc:
            warnings.append(f"steam: {exc}")

    bangumi_user = str(user.get("bangumi_user", "") or "").strip()
    if bangumi_user:
        try:
            bangumi_data = bangumi_service.build_personal_response(bangumi_user, "final", min(12, seed_limit))
            for seed in (bangumi_data.get("seed_anime") or [])[:seed_limit]:
                snapshot["anime"].append(
                    {
                        "id": str(seed.get("anime_uid", "")),
                        "title": str(seed.get("title_display", "")).strip(),
                        "weight": float(seed.get("source_weight", 0.0) or 0.0),
                    }
                )
            for seed in (bangumi_data.get("seed_manga") or [])[:seed_limit]:
                snapshot["manga"].append(
                    {
                        "id": str(seed.get("manga_uid", "")),
                        "title": str(seed.get("title_display", "")).strip(),
                        "weight": float(seed.get("source_weight", 0.0) or 0.0),
                    }
                )
        except Exception as exc:
            warnings.append(f"bangumi: {exc}")

    for domain in ("game", "anime", "manga"):
        cleaned = [x for x in snapshot[domain] if x.get("title")]
        snapshot[domain] = cleaned[:seed_limit]

    return snapshot, warnings


def _build_local_taste_review(profile: dict, snapshot: dict) -> str:
    game_titles = [x["title"] for x in (snapshot.get("game") or [])[:5]]
    anime_titles = [x["title"] for x in (snapshot.get("anime") or [])[:5]]
    manga_titles = [x["title"] for x in (snapshot.get("manga") or [])[:5]]
    total = len(game_titles) + len(anime_titles) + len(manga_titles)
    if total <= 0:
        return "当前未获取到可用的种子条目，建议先绑定 Steam64 或 Bangumi 账号后再生成品味分析。"

    dominant = sorted(
        [
            ("游戏", len(game_titles)),
            ("动画", len(anime_titles)),
            ("漫画", len(manga_titles)),
        ],
        key=lambda x: x[1],
        reverse=True,
    )[0][0]

    lines = [
        f"你当前的跨域画像以{dominant}偏好最明显，整体风格偏向“先锁定题材，再按口碑与相似度扩展”。",
        "从已接入账号的种子看，你的兴趣并不是只看热门，而是倾向同主题下的系列化探索。",
    ]
    if game_titles:
        lines.append(f"游戏侧代表种子：{', '.join(game_titles)}。")
    if anime_titles:
        lines.append(f"动画侧代表种子：{', '.join(anime_titles)}。")
    if manga_titles:
        lines.append(f"漫画侧代表种子：{', '.join(manga_titles)}。")
    lines.append(
        f"综合判断：你的推荐口味可概括为“题材一致性优先 + 适度新作探索”，这与当前系统的跨地域推荐策略是匹配的。"
    )
    display_name = str(profile.get("display_name", "") or profile.get("username", "用户")).strip()
    return f"{display_name}，{''.join(lines)}"


def _build_llm_taste_review(profile: dict, snapshot: dict) -> str:
    if not openai_agent.is_enabled:
        raise ValueError("openai_api_key_missing")
    base_url = str(openai_agent.base_url or "").rstrip("/")
    api_key = str(openai_agent.api_key or "").strip()
    if not base_url or not api_key:
        raise ValueError("openai_api_key_missing")

    payload = {
        "profile": {
            "username": profile.get("username", ""),
            "display_name": profile.get("display_name", ""),
        },
        "seeds": snapshot,
    }
    messages = [
        {
            "role": "system",
            "content": (
                "你是“年度听歌AI锐评”风格的中文文案师，擅长一针见血但不冒犯的综合点评。"
                "请基于用户的ACG种子条目输出一段单段落中文锐评。"
                "风格要求：犀利、具体、有记忆点；像朋友吐槽但保持善意；禁止空话。"
                "内容要求：必须同时覆盖“核心偏好画像 + 可能的口味盲区 + 下一步探索建议”。"
                "格式要求：只输出一段，160-240字，不要标题，不要分点，不要emoji，不要引号套娃。"
            ),
        },
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]
    body = {
        "model": openai_agent.model,
        "messages": messages,
        "temperature": 0.65,
        "max_tokens": 360,
    }
    response = requests.post(
        f"{base_url}/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        timeout=max(8, int(openai_agent.request_timeout or 20)),
    )
    response.raise_for_status()
    data = response.json() or {}
    choices = data.get("choices") or []
    content_text = ""
    if choices:
        content_text = str(((choices[0] or {}).get("message") or {}).get("content") or "").strip()
    if not content_text:
        raise ValueError("openai_empty_response")
    # Keep output as a single paragraph and strip emoji-like chars for thesis-safe copy.
    content_text = re.sub(r"[\U00010000-\U0010FFFF]", "", content_text)
    content_text = re.sub(r"\s+", " ", content_text).strip()
    return content_text


@app.get("/api/user/taste/review")
def user_taste_review():
    try:
        user = _resolve_auth_user()
        if not user:
            return jsonify({"success": False, "message": "auth_required"}), 401

        use_llm = str(request.args.get("use_llm", "0") or "0").strip().lower() in {"1", "true", "yes", "on"}
        llm_feature_enabled = str(os.environ.get("TASTE_REVIEW_ENABLE_LLM", "1") or "1").strip().lower() in {"1", "true", "yes", "on"}
        if (not llm_feature_enabled) and use_llm:
            use_llm = False
        seed_limit = clamp_limit(request.args.get("seed_limit", 8), 8, 20)
        snapshot, warnings = _collect_bound_seed_snapshot(user, seed_limit=seed_limit)
        seed_total = len(snapshot["game"]) + len(snapshot["anime"]) + len(snapshot["manga"])
        if seed_total <= 0:
            return jsonify(
                {
                    "success": False,
                    "message": "no_bound_seed_items",
                    "profile": {
                        "username": user.get("username", ""),
                        "display_name": user.get("display_name", ""),
                        "steam_id_bound": bool(str(user.get("steam_id", "") or "").strip()),
                        "bangumi_user_bound": bool(str(user.get("bangumi_user", "") or "").strip()),
                    },
                    "warnings": warnings,
                }
            ), 400

        profile = {
            "id": int(user.get("id", 0) or 0),
            "username": str(user.get("username", "") or ""),
            "display_name": str(user.get("display_name", "") or user.get("username", "") or ""),
            "steam_id_bound": bool(str(user.get("steam_id", "") or "").strip()),
            "bangumi_user_bound": bool(str(user.get("bangumi_user", "") or "").strip()),
        }
        local_text = _build_local_taste_review(profile, snapshot)
        engine = "local"
        review_text = local_text
        llm_error = ""
        if (not llm_feature_enabled) and str(request.args.get("use_llm", "0") or "0").strip().lower() in {"1", "true", "yes", "on"}:
            llm_error = "llm_disabled_by_env"

        if use_llm:
            cache_payload = {
                "uid": profile["id"],
                "snapshot": snapshot,
                "model": openai_agent.model,
            }
            cache_key = hashlib.sha1(json.dumps(cache_payload, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
            now_ts = time.time()
            with _taste_review_cache_lock:
                cached = _taste_review_cache.get(cache_key)
                if cached and (now_ts - float(cached.get("ts", 0.0))) <= 1800:
                    review_text = str(cached.get("text", local_text))
                    engine = "llm_cache"
                else:
                    try:
                        review_text = _build_llm_taste_review(profile, snapshot)
                        engine = "llm"
                        _taste_review_cache[cache_key] = {"ts": now_ts, "text": review_text}
                    except Exception as exc:
                        llm_error = str(exc)
                        review_text = local_text
                        engine = "local_fallback"

        return jsonify(
            {
                "success": True,
                "engine": engine,
                "profile": profile,
                "seed_counts": {
                    "game": len(snapshot["game"]),
                    "anime": len(snapshot["anime"]),
                    "manga": len(snapshot["manga"]),
                    "total": seed_total,
                },
                "seed_snapshot": snapshot,
                "review_text": review_text,
                "warnings": warnings,
                "llm_error": llm_error,
            }
        )
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.get("/api/game/personal/steam")
def steam_personal():
    steam_input = (request.args.get("steam_input", "") or "").strip()
    if not steam_input:
        auth_raw = (request.headers.get("Authorization", "") or "").strip()
        token = auth_raw[7:].strip() if auth_raw.lower().startswith("bearer ") else (request.headers.get("X-Auth-Token", "") or "").strip()
        user = portal_service.resolve_token(token)
        if user and str(user.get("steam_id", "")).strip():
            steam_input = str(user.get("steam_id", "")).strip()
    if not steam_input:
        return jsonify({"success": False, "message": "missing_steam_input"}), 400
    model = request.args.get("model", "final")
    topn = clamp_limit(request.args.get("topn", STEAM_TOPN_DEFAULT), STEAM_TOPN_DEFAULT, 20)

    try:
        return jsonify(steam_service.build_personal_response(steam_input, model, topn))
    except Exception as e:
        traceback.print_exc()
        code = 400
        if str(e) == "missing_steam_api_key":
            code = 500
        return jsonify({"success": False, "message": str(e)}), code


@app.get("/api/personal/bangumi")
def personal_bangumi():
    bangumi_user = request.args.get("bangumi_user", "").strip()
    if not bangumi_user:
        auth_raw = (request.headers.get("Authorization", "") or "").strip()
        token = auth_raw[7:].strip() if auth_raw.lower().startswith("bearer ") else (request.headers.get("X-Auth-Token", "") or "").strip()
        user = portal_service.resolve_token(token)
        if user and str(user.get("bangumi_user", "")).strip():
            bangumi_user = str(user.get("bangumi_user", "")).strip()
    if not bangumi_user:
        return jsonify({"success": False, "message": "missing_bangumi_user"}), 400

    model = request.args.get("model", "final")
    topn = clamp_limit(request.args.get("topn", BANGUMI_TOPN_DEFAULT), BANGUMI_TOPN_DEFAULT, 20)

    try:
        return jsonify(bangumi_service.build_personal_response(bangumi_user, model, topn))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.get("/api/distribution")
def distribution():
    content_type = request.args.get("type", "anime").strip().lower()
    target_id = request.args.get("target_id", "").strip()
    score_min = request.args.get("score_min")
    score_max = request.args.get("score_max")
    pop_min = request.args.get("pop_min")
    pop_max = request.args.get("pop_max")
    year_min = request.args.get("year_min")
    year_max = request.args.get("year_max")
    max_points = request.args.get("max_points", 2500)

    try:
        return jsonify(
            content.get_distribution(
                content_type=content_type,
                target_id=target_id,
                score_min=score_min,
                score_max=score_max,
                pop_min=pop_min,
                pop_max=pop_max,
                year_min=year_min,
                year_max=year_max,
                max_points=max_points,
            )
        )
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.post("/api/agent/chat")
def agent_chat():
    try:
        body = request.get_json(silent=True) or {}
        message = str(body.get("message", "")).strip()
        data = chat_agent.chat(message)
        return jsonify(data)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.post("/api/agent/chat/openai")
def agent_chat_openai():
    try:
        body = request.get_json(silent=True) or {}
        message = str(body.get("message", "")).strip()
        data = openai_agent.chat(message)
        return jsonify(data)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.get("/api/distribution/map")
def distribution_map():
    content_type = request.args.get("type", "anime").strip().lower()
    target_id = request.args.get("target_id", "")
    score_min = request.args.get("score_min")
    score_max = request.args.get("score_max")
    pop_min = request.args.get("pop_min")
    pop_max = request.args.get("pop_max")
    year_min = request.args.get("year_min")
    year_max = request.args.get("year_max")
    max_points = request.args.get("max_points", 2500)
    cluster_k = request.args.get("cluster_k", 8)

    try:
        return jsonify(
            content.get_distribution_map(
                content_type=content_type,
                target_id=target_id,
                score_min=score_min,
                score_max=score_max,
                pop_min=pop_min,
                pop_max=pop_max,
                year_min=year_min,
                year_max=year_max,
                max_points=max_points,
                cluster_k=cluster_k,
            )
        )
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.get("/api/random/tag-options")
def random_tag_options():
    content_type = request.args.get("type", "anime").strip().lower()
    limit = clamp_limit(request.args.get("limit", 80), 80, 240)
    if not bool(getattr(content, "_loaded", False)):
        _start_content_warmup_once()
        fallback = {
            "anime": ["校园", "恋爱", "科幻", "悬疑", "奇幻", "日常", "冒险", "战斗"],
            "manga": ["热血", "校园", "恋爱", "悬疑", "奇幻", "日常", "冒险", "剧情"],
            "game": ["动作", "冒险", "休闲", "策略", "模拟", "RPG", "独立", "解谜"],
        }.get(content_type, [])
        options = [{"value": tag, "label": tag, "count": 0} for tag in fallback[:limit]]
        return jsonify(
            {
                "success": True,
                "type": content_type,
                "options": options,
                "total": len(options),
                "warming_up": True,
            }
        )
    try:
        return jsonify(content.get_flow_tag_options(content_type=content_type, limit=limit))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.get("/api/random/recommend")
def random_recommend():
    content_type = request.args.get("type", "anime").strip().lower()
    keyword = request.args.get("keyword", "")
    mode = str(request.args.get("mode", "guided") or "guided").strip().lower()
    exclude_id = request.args.get("exclude_id", "").strip()
    score_min = request.args.get("score_min")
    score_max = request.args.get("score_max")
    pop_min = request.args.get("pop_min")
    pop_max = request.args.get("pop_max")
    year_min = request.args.get("year_min")
    year_max = request.args.get("year_max")
    topn = clamp_limit(request.args.get("topn", 12), 12, 20)
    model = request.args.get("model", "final")

    if not bool(getattr(content, "_loaded", False)):
        _start_content_warmup_once()
        return (
            jsonify(
                {
                    "success": False,
                    "message": "content_warming_up",
                    "warming_up": True,
                    "type": content_type,
                }
            ),
            202,
        )

    def _to_float(value, default=None):
        try:
            return float(str(value).strip())
        except Exception:
            return default

    def _to_int(value, default=None):
        num = _to_float(value, None)
        if num is None:
            return default
        try:
            return int(num)
        except Exception:
            return default

    def _extract_year(value) -> int:
        direct = _to_int(value, None)
        if direct is not None and 1800 <= direct <= 2100:
            return direct
        text = str(value or "").strip()
        if not text:
            return 0
        m = re.search(r"(19|20)\d{2}", text)
        if not m:
            return 0
        return _to_int(m.group(0), 0) or 0

    score_min_raw = _to_float(score_min, None)
    score_max_raw = _to_float(score_max, None)
    if score_min_raw is not None and score_max_raw is not None and score_min_raw > score_max_raw:
        score_min_raw, score_max_raw = score_max_raw, score_min_raw

    pop_min_val = _to_int(pop_min, None)
    pop_max_val = _to_int(pop_max, None)
    if pop_min_val is not None and pop_max_val is not None and pop_min_val > pop_max_val:
        pop_min_val, pop_max_val = pop_max_val, pop_min_val

    year_min_val = _to_int(year_min, None)
    year_max_val = _to_int(year_max, None)
    if year_min_val is not None and year_max_val is not None and year_min_val > year_max_val:
        year_min_val, year_max_val = year_max_val, year_min_val

    # Full-random mode: ignore interactive filters and sample from global candidate pool.
    if mode in {"random", "full", "all"}:
        keyword = ""
        score_min_raw = 0.0
        score_max_raw = 10.0
        pop_min_val = 0
        pop_max_val = 10000000
        year_min_val = 0
        year_max_val = 2100

    has_keyword_filter = bool(str(keyword or "").strip())
    has_score_filter = (
        (score_min_raw is not None and score_min_raw > 0.0)
        or (score_max_raw is not None and score_max_raw < 10.0)
    )
    has_pop_filter = (
        (pop_min_val is not None and pop_min_val > 0)
        or (pop_max_val is not None and pop_max_val < 10000000)
    )
    has_year_filter = (
        (year_min_val is not None and year_min_val > 0)
        or (year_max_val is not None and year_max_val < 2100)
    )
    has_active_filters = has_keyword_filter or has_score_filter or has_pop_filter or has_year_filter

    def _item_score(item: dict) -> float | None:
        for key in ("quality_score", "score", "global_approval_rate", "final_score"):
            val = _to_float((item or {}).get(key), None)
            if val is not None:
                return val
        return None

    def _score_bounds_for_item(score_val: float) -> tuple[float | None, float | None]:
        lower = score_min_raw
        upper = score_max_raw
        if lower is None and upper is None:
            return None, None
        # Support mixed scales:
        # - Anime/Manga commonly use 0~10
        # - Some game quality fields use 0~1
        if score_val <= 1.2 and (
            (lower is not None and lower > 1.2)
            or (upper is not None and upper > 1.2)
        ):
            return (
                (lower / 10.0) if lower is not None else None,
                (upper / 10.0) if upper is not None else None,
            )
        if score_val > 1.2 and (
            (lower is not None and lower <= 1.2)
            and (upper is not None and upper <= 1.2)
        ):
            return (
                (lower * 10.0) if lower is not None else None,
                (upper * 10.0) if upper is not None else None,
            )
        return lower, upper

    def _item_popularity(item: dict) -> int | None:
        for key in ("popularity", "total_review_count", "site_coverage_count"):
            val = _to_int((item or {}).get(key), None)
            if val is not None:
                return val
        return None

    def _item_year(item: dict) -> int:
        return _extract_year(
            (item or {}).get("year")
            or (item or {}).get("date")
            or (item or {}).get("release_date")
            or (item or {}).get("release")
        )

    def _passes_filters(item: dict) -> bool:
        if not isinstance(item, dict):
            return False

        if score_min_raw is not None or score_max_raw is not None:
            score_val = _item_score(item)
            if score_val is None:
                return True
            score_lower, score_upper = _score_bounds_for_item(score_val)
            if score_lower is not None and score_val < score_lower:
                return False
            if score_upper is not None and score_val > score_upper:
                return False

        if pop_min_val is not None or pop_max_val is not None:
            pop_val = _item_popularity(item)
            if pop_val is None:
                return False
            if pop_min_val is not None and pop_val < pop_min_val:
                return False
            if pop_max_val is not None and pop_val > pop_max_val:
                return False

        if (year_min_val and year_min_val > 0) or (year_max_val and year_max_val > 0):
            year_val = _item_year(item)
            if year_val <= 0:
                return False
            if year_min_val is not None and year_min_val > 0 and year_val < year_min_val:
                return False
            if year_max_val is not None and year_max_val > 0 and year_val > year_max_val:
                return False

        return True

    def _passes_rec_filters(item: dict) -> bool:
        if not isinstance(item, dict):
            return False
        # Recommendations are soft-filtered by year to avoid returning empty panels.
        if (year_min_val and year_min_val > 0) or (year_max_val and year_max_val > 0):
            year_val = _item_year(item)
            if year_val <= 0:
                return False
            if year_min_val is not None and year_min_val > 0 and year_val < year_min_val:
                return False
            if year_max_val is not None and year_max_val > 0 and year_val > year_max_val:
                return False
        return True

    def _filter_rec_payload(payload: dict) -> tuple[dict, int]:
        if not isinstance(payload, dict):
            return payload, 0
        regions = payload.get("regions")
        if not isinstance(regions, dict):
            return payload, 0
        original_total = sum(len(list(items or [])) for items in regions.values())
        if not has_year_filter:
            out = dict(payload)
            out["filtered_item_count"] = original_total
            return out, original_total

        kept_total = 0
        next_regions = {}
        for region, items in regions.items():
            rows = list(items or [])
            rows = [row for row in rows if _passes_rec_filters(row)]
            kept_total += len(rows)
            next_regions[region] = rows
        if kept_total <= 0:
            out = dict(payload)
            out["filtered_item_count"] = 0
            return out, original_total
        out = dict(payload)
        out["regions"] = next_regions
        out["filtered_item_count"] = kept_total
        return out, kept_total

    def _normalize_seed_id(raw_id: str) -> str:
        sid = str(raw_id or "").strip()
        if not sid:
            return ""
        if content_type == "game":
            return normalize_app_id(sid)
        if content_type == "manga":
            return normalize_manga_uid(sid)
        return normalize_anime_uid(sid)

    def _collect_model_source_ids(limit: int = 24) -> list[str]:
        out: list[str] = []
        seen: set[str] = set()
        try:
            if content_type == "game":
                rec_df = content.game_recommend_cache.get(model) or content.game_recommend_cache.get("final")
                source_col = "source_app_id"
            elif content_type == "manga":
                rec_df = content.manga_recommend_cache.get(model) or content.manga_recommend_cache.get("final")
                source_col = "source_manga_uid"
            else:
                rec_df = content.anime_recommend_cache.get(model) or content.anime_recommend_cache.get("final")
                source_col = "source_anime_uid"

            if rec_df is None or source_col not in rec_df.columns:
                return out

            for raw in rec_df[source_col].astype(str).tolist():
                sid = _normalize_seed_id(raw)
                if not sid or sid in seen:
                    continue
                seen.add(sid)
                out.append(sid)
            if not out:
                return out
            random.shuffle(out)
            take = max(6, int(limit))
            if len(out) > take:
                out = out[:take]
        except Exception:
            return out
        return out

    try:
        picked = None
        detail = None
        rec = None
        seed = None
        fallback_used = False
        fallback_candidates: list[str] = []
        for _ in range(6):
            try:
                picked = content.pick_random_seed(
                    content_type=content_type,
                    keyword=keyword,
                    score_min=score_min_raw if score_min_raw is not None else 0,
                    score_max=score_max_raw if score_max_raw is not None else 10,
                    pop_min=pop_min_val if pop_min_val is not None else 0,
                    pop_max=pop_max_val if pop_max_val is not None else 10000000,
                    year_min=year_min_val if year_min_val is not None else 0,
                    year_max=year_max_val if year_max_val is not None else 2100,
                    exclude_id=exclude_id,
                    model=model,
                )
                seed = picked["seed"]
                sid = str(seed.get("id", ""))
            except Exception:
                continue
            try:
                if content_type == "game":
                    detail = content.get_game_item(sid)
                    rec = content.get_game_recommendations(sid, model, topn)
                elif content_type == "manga":
                    detail = content.get_manga_item(sid)
                    rec = content.get_manga_recommendations(sid, model, topn)
                else:
                    detail = content.get_anime_item(sid)
                    rec = content.get_anime_recommendations(sid, model, topn)
                if has_active_filters and not bool((picked or {}).get("filter_relaxed")) and not _passes_filters(detail):
                    detail = None
                    rec = None
                    continue
                rec, kept_count = _filter_rec_payload(rec)
                break
            except Exception:
                detail = None
                rec = None
                continue

        if not detail or not rec:
            fallback_ids = {
                "anime": ["1", "2167", "16498"],
                "manga": ["bgm_42435", "bgm_3002", "bgm_1675"],
                "game": [],
            }
            raw_fallback = list(fallback_ids.get(content_type, [])) + _collect_model_source_ids(limit=120)
            dedup_fallback = []
            seen_fallback = set()
            for sid in raw_fallback:
                normalized = _normalize_seed_id(sid)
                if not normalized or normalized in seen_fallback:
                    continue
                seen_fallback.add(normalized)
                dedup_fallback.append(normalized)
            fallback_candidates = dedup_fallback
            random.shuffle(fallback_candidates)
            for sid in fallback_candidates:
                try:
                    if content_type == "game":
                        detail = content.get_game_item(sid)
                        rec = content.get_game_recommendations(sid, model, topn)
                    elif content_type == "manga":
                        detail = content.get_manga_item(sid)
                        rec = content.get_manga_recommendations(sid, model, topn)
                    else:
                        detail = content.get_anime_item(sid)
                        rec = content.get_anime_recommendations(sid, model, topn)
                    rec, _ = _filter_rec_payload(rec)
                    seed = {"id": sid, "title": detail.get("name") or detail.get("title_display")}
                    fallback_used = True
                    break
                except Exception:
                    detail = None
                    rec = None
                    continue

        if not detail or not rec:
            raise ValueError("random_no_candidate")

        candidate_count = picked.get("candidate_count", 0) if isinstance(picked, dict) else 0
        if fallback_used and candidate_count <= 0:
            candidate_count = 1
        filter_relaxed = bool(picked.get("filter_relaxed")) if isinstance(picked, dict) else False
        if fallback_used and has_active_filters:
            filter_relaxed = True
        return jsonify(
            {
                "success": True,
                "type": content_type,
                "seed": seed,
                "detail": detail,
                "recommendations": rec,
                "candidate_count": candidate_count,
                "filter_relaxed": filter_relaxed,
            }
        )
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.post("/api/session/save")
def save_session():
    try:
        body = request.get_json(silent=True) or {}
        saved = session_service.save_session(body)
        return jsonify({"success": True, **saved})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 400


@app.get("/api/session/<session_id>")
def load_session(session_id):
    try:
        data = session_service.load_session(session_id)
        return jsonify({"success": True, **data})
    except Exception as e:
        traceback.print_exc()
        code = 404 if str(e) == "session_not_found" else 400
        return jsonify({"success": False, "message": str(e)}), code

if __name__ == "__main__":
    def _warmup_background():
        try:
            content.ensure_loaded()
            if os.environ.get("STEAM_GRAPH_PREWARM", "1").strip().lower() in {"1", "true", "yes", "on"}:
                for rg in ("cn", "jp", "en"):
                    try:
                        content.build_game_region_graph("final", rg)
                    except Exception as ge:
                        print(f"[ACG] steam graph prewarm failed ({rg}): {ge}", flush=True)
            if os.environ.get("TRANSLATION_PREWARM_ON_START", "0").strip().lower() in {"1", "true", "yes", "on"}:
                ctype = os.environ.get("TRANSLATION_PREWARM_CONTENT_TYPE", "all").strip().lower() or "all"
                per_type_limit = int(os.environ.get("TRANSLATION_PREWARM_PER_TYPE_LIMIT", "240"))
                prewarm = content.warmup_translation_cache(content_type=ctype, per_type_limit=per_type_limit)
                print(
                    f"[ACG] translation prewarm done: type={ctype}, candidates={prewarm.get('candidate_texts', 0)}, ok={((prewarm.get('prewarm') or {}).get('ok', 0))}",
                    flush=True,
                )
            if os.environ.get("NEWS_REFRESH_ON_START", "1").strip().lower() in {"1", "true", "yes", "on"}:
                try:
                    limit_per_source = int(os.environ.get("NEWS_REFRESH_LIMIT_PER_SOURCE", "25"))
                except Exception:
                    limit_per_source = 25
                news_result = portal_service.refresh_news_with_record(limit_per_source=limit_per_source, trigger="startup")
                print(
                    "[ACG] news refresh done: "
                    f"inserted={news_result.get('inserted', 0)}, "
                    f"updated={news_result.get('updated', 0)}, "
                    f"deleted={news_result.get('deleted', 0)}, "
                    f"errors={len(news_result.get('errors') or [])}",
                    flush=True,
                )
                if os.environ.get("NEWS_MEDIA_WARMUP_ON_START", "1").strip().lower() in {"1", "true", "yes", "on"}:
                    try:
                        media_limit = int(os.environ.get("NEWS_MEDIA_WARMUP_LIMIT", "80"))
                    except Exception:
                        media_limit = 80
                    media_result = portal_service.warmup_news_media(limit_items=media_limit)
                    print(
                        "[ACG] news media warmup done: "
                        f"processed={media_result.get('processed', 0)}, "
                        f"updated={media_result.get('updated', 0)}, "
                        f"image_enriched={media_result.get('image_enriched', 0)}, "
                        f"video_enriched={media_result.get('video_enriched', 0)}, "
                        f"errors={len(media_result.get('errors') or [])}",
                        flush=True,
                    )
            print("[ACG] background warmup done.", flush=True)
        except Exception as e:
            print(f"[ACG] background warmup failed: {e}", flush=True)

    debug_mode = os.environ.get("ACG_DEBUG", "0").strip().lower() in {"1", "true", "yes", "on"}
    is_reloader_child = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    should_warmup = (not debug_mode) or is_reloader_child
    if should_warmup:
        print("[ACG] Flask app booting... lazy data mode enabled", flush=True)
        print("[ACG] datasets are loaded lazily on first request", flush=True)
        print("[ACG] endpoints: /api/search /api/recommend /api/game/personal/steam /api/personal/bangumi", flush=True)
        _start_news_scheduler_once()

        preload_sync = os.environ.get("ACG_PRELOAD_SYNC", "1").strip().lower() in {"1", "true", "yes", "on"}
        if preload_sync:
            _warmup_background()
        else:
            threading.Thread(target=_warmup_background, daemon=True).start()

    app.run(host="0.0.0.0", port=5000, debug=debug_mode, use_reloader=False)
