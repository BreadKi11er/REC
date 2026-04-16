from __future__ import annotations

import json
import math
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Callable, Dict

import requests

from config import (
    BANGUMI_ACCESS_TOKEN,
    BANGUMI_API_BASE,
    BANGUMI_COLLECTION_PAGE_SIZE,
    BANGUMI_LOCAL_USERS_DIR,
    BANGUMI_REQUEST_TIMEOUT,
    BANGUMI_SOURCE_LIMIT,
    BANGUMI_TOPN_MAX,
    REGION_ORDER,
)
from utils import (
    clamp_limit,
    first_nonempty,
    normalize_anime_uid,
    normalize_manga_uid,
    prefixed_manga_uid,
    safe_float,
    safe_int,
    safe_str,
)


class BangumiPersonalizationService:
    def __init__(
        self,
        ensure_loaded: Callable[[], None],
        anime_recommend_cache: Dict[str, object],
        manga_recommend_cache: Dict[str, object],
        anime_final_by_uid: Dict[str, dict],
        manga_final_by_uid: Dict[str, dict],
        build_anime_meta: Callable[[str], dict],
        build_anime_rec_item: Callable[[dict], dict],
        build_manga_meta: Callable[[str], dict],
        build_manga_rec_item: Callable[[dict], dict],
    ):
        self.ensure_loaded = ensure_loaded
        self.anime_recommend_cache = anime_recommend_cache
        self.manga_recommend_cache = manga_recommend_cache
        self.anime_final_by_uid = anime_final_by_uid
        self.manga_final_by_uid = manga_final_by_uid
        self.build_anime_meta = build_anime_meta
        self.build_anime_rec_item = build_anime_rec_item
        self.build_manga_meta = build_manga_meta
        self.build_manga_rec_item = build_manga_rec_item
        self._collections_cache: Dict[str, tuple[float, tuple[dict, list[dict], list[dict], str]]] = {}
        self._collections_cache_ttl_sec = max(60, safe_int(os.environ.get("BANGUMI_COLLECTION_CACHE_TTL_SEC", "900"), 900))
        self._response_cache: Dict[str, tuple[float, dict]] = {}
        self._response_cache_lock = threading.Lock()
        self._response_cache_ttl_sec = max(60, safe_int(os.environ.get("BANGUMI_PERSONAL_CACHE_TTL_SEC", "300"), 300))
        self._anime_source_uid_cache: Dict[str, set[str]] = {}
        self._manga_source_uid_cache: Dict[str, set[str]] = {}
        self._request_timeout_sec = max(4, safe_int(os.environ.get("BANGUMI_REQUEST_TIMEOUT_SEC", str(BANGUMI_REQUEST_TIMEOUT)), BANGUMI_REQUEST_TIMEOUT))
        self._collection_fetch_max = max(
            BANGUMI_SOURCE_LIMIT,
            safe_int(os.environ.get("BANGUMI_COLLECTION_FETCH_MAX_ROWS", "240"), 240),
        )
        self._fetch_workers = max(1, min(6, safe_int(os.environ.get("BANGUMI_FETCH_WORKERS", "4"), 4)))
        proxy = (
            os.environ.get("BANGUMI_PROXY", "").strip()
            or os.environ.get("CLASH_HTTP_PROXY", "").strip()
            or os.environ.get("HTTPS_PROXY", "").strip()
            or os.environ.get("HTTP_PROXY", "").strip()
        )
        self._proxies = {"http": proxy, "https": proxy} if proxy else None
        self._session = requests.Session()

    @staticmethod
    def _mask_proxy_value(raw_proxy: str) -> str:
        text = safe_str(raw_proxy).strip()
        if not text:
            return ""
        try:
            parsed = requests.utils.urlparse(text)
            host = safe_str(parsed.hostname)
            if not host:
                return text
            port = f":{parsed.port}" if parsed.port else ""
            scheme = f"{parsed.scheme}://" if parsed.scheme else ""
            return f"{scheme}{host}{port}"
        except Exception:
            return text

    @staticmethod
    def normalize_bangumi_user_input(value: str) -> str:
        text = safe_str(value)
        if not text:
            return ""
        m = re.search(r"bgm\.tv/user/([^/?#]+)|bangumi\.tv/user/([^/?#]+)|chii\.in/user/([^/?#]+)", text, flags=re.I)
        if m:
            return safe_str(m.group(1) or m.group(2) or m.group(3))
        return text

    @staticmethod
    def _parse_updated_at(value: str) -> datetime | None:
        text = safe_str(value)
        if not text:
            return None
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00"))
        except Exception:
            return None

    @staticmethod
    def _normalize_media_url(url: str) -> str:
        text = safe_str(url)
        if text.startswith("//"):
            return f"https:{text}"
        if text.startswith("http://"):
            return "https://" + text[len("http://") :]
        return text

    def _extract_subject_image_url(self, row: dict) -> str:
        subject = (row or {}).get("subject") or {}
        images = subject.get("images") if isinstance(subject, dict) else {}
        if not isinstance(images, dict):
            images = {}
        return self._normalize_media_url(
            first_nonempty(
                images.get("large"),
                images.get("common"),
                images.get("medium"),
                images.get("small"),
                subject.get("image"),
            )
        )

    def _map_bangumi_subject_to_anime_uid(self, bangumi_subject_id: str) -> str:
        bangumi_uid = normalize_anime_uid(bangumi_subject_id)
        if not bangumi_uid:
            return ""

        row = self.anime_final_by_uid.get(bangumi_uid, {})
        preferred_uid = normalize_anime_uid(
            first_nonempty(
                row.get("myanimelist_id"),
                row.get("mal_id"),
                row.get("anime_uid"),
                row.get("bangumi_id"),
                bangumi_uid,
            )
        )
        return preferred_uid

    def _map_bangumi_subject_to_manga_uid(self, bangumi_subject_id: str) -> str:
        bangumi_uid = normalize_manga_uid(bangumi_subject_id)
        if not bangumi_uid:
            return ""

        bgm_key = prefixed_manga_uid("bgm", bangumi_uid)
        # manga recommendation source id uses bgm_* as primary key in current dataset.
        # Do not require a strict match in manga_final_by_uid here; otherwise many valid
        # Bangumi subjects present in recommendation files cannot be used as seeds.
        return bgm_key

    def _request_bangumi_collections(self, user_id_or_name: str, collection_type: int, subject_type: int) -> list[dict]:
        headers = {"User-Agent": "RecSys-Web/1.0"}
        if BANGUMI_ACCESS_TOKEN:
            headers["Authorization"] = f"Bearer {BANGUMI_ACCESS_TOKEN}"

        all_rows = []
        offset = 0
        limit = max(10, min(BANGUMI_COLLECTION_PAGE_SIZE, 100))
        base_url = f"{BANGUMI_API_BASE.rstrip('/')}/v0/users/{user_id_or_name}/collections"

        while True:
            resp = self._session.get(
                base_url,
                params={
                    "subject_type": subject_type,
                    "type": collection_type,
                    "limit": limit,
                    "offset": offset,
                },
                headers=headers,
                timeout=self._request_timeout_sec,
                proxies=self._proxies,
            )
            resp.raise_for_status()
            payload = resp.json() or {}
            rows = payload.get("data", []) or []
            all_rows.extend(rows)

            if len(all_rows) >= self._collection_fetch_max:
                all_rows = all_rows[: self._collection_fetch_max]
                break
            if len(rows) < limit:
                break
            offset += limit

        return all_rows

    def _load_local_collections(self, user_id_or_name: str) -> list[dict]:
        if not BANGUMI_LOCAL_USERS_DIR:
            return []

        filename = f"{safe_str(user_id_or_name)}.json"
        path = os.path.join(BANGUMI_LOCAL_USERS_DIR, filename)
        if not os.path.exists(path):
            return []

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f) or {}
        except Exception:
            return []

        rows = []
        type_mapping = {
            "collect": 2,
            "doing": 3,
            "wish": 1,
            "on_hold": 4,
            "dropped": 5,
        }
        for key, coll_type in type_mapping.items():
            for item in (data.get(key, []) or []):
                subject_id = safe_str(item.get("subject_id"))
                if not subject_id:
                    continue
                rows.append(
                    {
                        "subject_id": safe_int(subject_id, 0),
                        "type": coll_type,
                        "rate": safe_int(item.get("rate", 0), 0),
                        "updated_at": safe_str(item.get("updated_at")),
                    }
                )
        return rows

    def _fetch_user_collections_by_type(self, user_id_or_name: str, subject_type: int) -> list[dict]:
        rows = []
        worker_count = max(1, min(2, self._fetch_workers))
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = [
                executor.submit(self._request_bangumi_collections, user_id_or_name, collection_type, subject_type)
                for collection_type in (2, 3)  # 看过/在看
            ]
            for fut in as_completed(futures):
                rows.extend(fut.result() or [])
        return rows

    def _fetch_user_collections(self, user_id_or_name: str) -> tuple[dict, list[dict], list[dict], str]:
        key = safe_str(user_id_or_name).strip().lower()
        now_ts = time.time()
        cached = self._collections_cache.get(key)
        if cached and (now_ts - cached[0]) <= self._collections_cache_ttl_sec:
            return cached[1]

        anime_rows = []
        manga_rows = []
        api_error = None

        try:
            worker_count = max(1, min(2, self._fetch_workers))
            with ThreadPoolExecutor(max_workers=worker_count) as executor:
                anime_future = executor.submit(self._fetch_user_collections_by_type, user_id_or_name, 2)
                manga_future = executor.submit(self._fetch_user_collections_by_type, user_id_or_name, 1)
                anime_rows = anime_future.result() or []
                manga_rows = manga_future.result() or []
        except Exception as exc:
            api_error = exc

        if anime_rows or manga_rows:
            payload = (
                {"bangumi_user": user_id_or_name},
                anime_rows,
                manga_rows,
                "bangumi_api",
            )
            self._collections_cache[key] = (now_ts, payload)
            return payload

        local_rows = self._load_local_collections(user_id_or_name)
        if local_rows:
            # local crawler cache does not strictly separate anime/manga;
            # we pass full rows to both pipelines and let id mapping filter them.
            payload = (
                {"bangumi_user": user_id_or_name},
                local_rows,
                local_rows,
                "local_crawler_cache",
            )
            self._collections_cache[key] = (now_ts, payload)
            return payload

        if api_error is not None:
            raise RuntimeError(f"bangumi_fetch_failed: {api_error}")
        raise RuntimeError("bangumi_user_not_found_or_no_collection")

    def _read_cached_response(self, user_id_or_name: str, model_name: str, topn: int) -> dict | None:
        if self._response_cache_ttl_sec <= 0:
            return None
        cache_key = f"{safe_str(user_id_or_name).strip().lower()}|{safe_str(model_name).lower()}|{int(topn)}"
        with self._response_cache_lock:
            cached = self._response_cache.get(cache_key)
            if not cached:
                return None
            cached_at, payload = cached
            if (time.time() - float(cached_at)) > self._response_cache_ttl_sec:
                self._response_cache.pop(cache_key, None)
                return None
            return payload

    def _store_cached_response(self, user_id_or_name: str, model_name: str, topn: int, payload: dict):
        if self._response_cache_ttl_sec <= 0:
            return
        cache_key = f"{safe_str(user_id_or_name).strip().lower()}|{safe_str(model_name).lower()}|{int(topn)}"
        with self._response_cache_lock:
            self._response_cache[cache_key] = (time.time(), payload)

    def probe_connectivity(self) -> dict:
        base_url = BANGUMI_API_BASE.rstrip("/")
        probe_url = f"{base_url}/v0/subjects/1"
        started = time.perf_counter()
        try:
            resp = self._session.get(
                probe_url,
                headers={"User-Agent": "RecSys-Web/1.0"},
                timeout=max(3, min(self._request_timeout_sec, 12)),
                proxies=self._proxies,
            )
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            status_code = int(resp.status_code or 0)
            # 2xx~4xx means target is reachable; 5xx is reachable but degraded.
            reachable = 200 <= status_code < 500
            message = "ok" if reachable else f"http_{status_code}"
            return {
                "reachable": reachable,
                "status_code": status_code,
                "latency_ms": elapsed_ms,
                "message": message,
                "base_url": base_url,
                "probe_url": probe_url,
                "proxy_enabled": bool(self._proxies),
                "proxy_masked": self._mask_proxy_value((self._proxies or {}).get("https", "")),
            }
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "reachable": False,
                "status_code": 0,
                "latency_ms": elapsed_ms,
                "message": f"{exc}",
                "base_url": base_url,
                "probe_url": probe_url,
                "proxy_enabled": bool(self._proxies),
                "proxy_masked": self._mask_proxy_value((self._proxies or {}).get("https", "")),
            }

    @staticmethod
    def _collection_type_base_weight(collection_type: int) -> float:
        if collection_type == 2:
            return 1.0
        if collection_type == 3:
            return 0.55
        if collection_type == 4:
            return 0.35
        if collection_type == 1:
            return 0.25
        if collection_type == 5:
            return 0.05
        return 0.30

    def _build_seed_anime(self, raw_rows: list[dict], available_source_uids: set[str]) -> list[dict]:
        now = datetime.now(timezone.utc)
        bucket = {}

        for row in raw_rows:
            collection_type = safe_int(row.get("type", 0), 0)
            if collection_type not in {1, 2, 3, 4, 5}:
                continue

            subject_id = first_nonempty(row.get("subject_id"), row.get("subject", {}).get("id"))
            bangumi_subject_id = normalize_anime_uid(subject_id)
            if not bangumi_subject_id:
                continue

            anime_uid = self._map_bangumi_subject_to_anime_uid(bangumi_subject_id)
            if not anime_uid:
                continue

            rate = safe_int(row.get("rate", 0), 0)
            updated_at = safe_str(row.get("updated_at"))
            dt = self._parse_updated_at(updated_at)
            months_ago = 60.0
            if dt is not None:
                dt_utc = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
                months_ago = max(0.0, (now - dt_utc).days / 30.0)

            rating_factor = 0.6 if rate <= 0 else max(0.2, min(rate / 10.0, 1.0))
            recency_factor = max(0.2, math.exp(-months_ago / 36.0))
            base = self._collection_type_base_weight(collection_type)
            source_weight = base * (0.55 + 0.30 * rating_factor + 0.15 * recency_factor)
            subject_image_url = self._extract_subject_image_url(row)

            item = bucket.get(anime_uid)
            if not item:
                item = {
                    "anime_uid": anime_uid,
                    "bangumi_subject_id": bangumi_subject_id,
                    "best_rate": rate,
                    "latest_updated_at": updated_at,
                    "source_weight": 0.0,
                    "collection_types": set(),
                    "has_recommend_source": anime_uid in available_source_uids,
                    "subject_image_url": "",
                }
                bucket[anime_uid] = item

            item["source_weight"] += source_weight
            item["collection_types"].add(collection_type)
            if rate > item["best_rate"]:
                item["best_rate"] = rate
            if updated_at and (not item["latest_updated_at"] or updated_at > item["latest_updated_at"]):
                item["latest_updated_at"] = updated_at
            if subject_image_url and not item.get("subject_image_url"):
                item["subject_image_url"] = subject_image_url

        out = []
        for anime_uid, item in bucket.items():
            meta = self.build_anime_meta(anime_uid)
            item["title_display"] = meta.get("title_display", "")
            item["poster_url"] = first_nonempty(meta.get("poster_url"), meta.get("image_url"), item.get("subject_image_url"))
            item["image_url"] = first_nonempty(meta.get("image_url"), meta.get("poster_url"), item.get("subject_image_url"))
            item["source_weight"] = round(item["source_weight"], 6)
            item["collection_types"] = sorted(item["collection_types"])
            item.pop("subject_image_url", None)
            out.append(item)

        out.sort(key=lambda x: (-x["source_weight"], -x["best_rate"], x.get("title_display", "")))
        return out[:BANGUMI_SOURCE_LIMIT]

    def _build_seed_manga(self, raw_rows: list[dict], available_source_uids: set[str]) -> list[dict]:
        now = datetime.now(timezone.utc)
        bucket = {}

        for row in raw_rows:
            collection_type = safe_int(row.get("type", 0), 0)
            if collection_type not in {1, 2, 3, 4, 5}:
                continue

            subject_id = first_nonempty(row.get("subject_id"), row.get("subject", {}).get("id"))
            bangumi_subject_id = normalize_manga_uid(subject_id)
            if not bangumi_subject_id:
                continue

            manga_uid = self._map_bangumi_subject_to_manga_uid(bangumi_subject_id)
            if not manga_uid:
                continue

            rate = safe_int(row.get("rate", 0), 0)
            updated_at = safe_str(row.get("updated_at"))
            dt = self._parse_updated_at(updated_at)
            months_ago = 60.0
            if dt is not None:
                dt_utc = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
                months_ago = max(0.0, (now - dt_utc).days / 30.0)

            rating_factor = 0.6 if rate <= 0 else max(0.2, min(rate / 10.0, 1.0))
            recency_factor = max(0.2, math.exp(-months_ago / 36.0))
            base = self._collection_type_base_weight(collection_type)
            source_weight = base * (0.55 + 0.30 * rating_factor + 0.15 * recency_factor)
            subject_image_url = self._extract_subject_image_url(row)

            item = bucket.get(manga_uid)
            if not item:
                item = {
                    "manga_uid": manga_uid,
                    "bangumi_subject_id": bangumi_subject_id,
                    "best_rate": rate,
                    "latest_updated_at": updated_at,
                    "source_weight": 0.0,
                    "collection_types": set(),
                    "has_recommend_source": manga_uid in available_source_uids,
                    "subject_image_url": "",
                }
                bucket[manga_uid] = item

            item["source_weight"] += source_weight
            item["collection_types"].add(collection_type)
            if rate > item["best_rate"]:
                item["best_rate"] = rate
            if updated_at and (not item["latest_updated_at"] or updated_at > item["latest_updated_at"]):
                item["latest_updated_at"] = updated_at
            if subject_image_url and not item.get("subject_image_url"):
                item["subject_image_url"] = subject_image_url

        out = []
        for manga_uid, item in bucket.items():
            meta = self.build_manga_meta(manga_uid)
            item["title_display"] = meta.get("title_display", "")
            item["poster_url"] = first_nonempty(meta.get("poster_url"), meta.get("image_url"), item.get("subject_image_url"))
            item["image_url"] = first_nonempty(meta.get("image_url"), meta.get("poster_url"), item.get("subject_image_url"))
            item["source_weight"] = round(item["source_weight"], 6)
            item["collection_types"] = sorted(item["collection_types"])
            item.pop("subject_image_url", None)
            out.append(item)

        out.sort(key=lambda x: (-x["source_weight"], -x["best_rate"], x.get("title_display", "")))
        return out[:BANGUMI_SOURCE_LIMIT]

    @staticmethod
    def _tokenize_for_diversity(item: dict) -> set[str]:
        text = " ".join(
            [
                safe_str(item.get("title_display")),
                safe_str(item.get("theme_text")),
                safe_str(item.get("theme_text_zh")),
                safe_str(item.get("tags_text")),
                safe_str(item.get("tags_text_zh")),
                safe_str(item.get("genres_text")),
                safe_str(item.get("genres_text_zh")),
                safe_str(item.get("description")),
                safe_str(item.get("description_zh")),
            ]
        ).lower()
        return set(re.findall(r"[a-z0-9]{2,}|[\u4e00-\u9fff]{1,3}", text))

    @staticmethod
    def _jaccard(a: set[str], b: set[str]) -> float:
        if not a or not b:
            return 0.0
        inter = len(a & b)
        union = len(a | b)
        return 0.0 if union == 0 else inter / union

    def _final_rank_with_rrf_mmr(self, raw_items: list[dict], topn: int) -> list[dict]:
        if not raw_items:
            return []

        k = 30.0
        rel_rank = {x["_uid"]: i + 1 for i, x in enumerate(sorted(raw_items, key=lambda t: (-t["_relevance"], t["title_display"])))}
        quality_rank = {x["_uid"]: i + 1 for i, x in enumerate(sorted(raw_items, key=lambda t: (-t["_quality"], t["title_display"])))}
        cov_rank = {x["_uid"]: i + 1 for i, x in enumerate(sorted(raw_items, key=lambda t: (-t["_coverage"], t["title_display"])))}

        for item in raw_items:
            uid = item["_uid"]
            fused = (
                0.62 / (k + rel_rank.get(uid, 9999))
                + 0.28 / (k + quality_rank.get(uid, 9999))
                + 0.10 / (k + cov_rank.get(uid, 9999))
            )
            item["_fused"] = fused
            item["_tokens"] = self._tokenize_for_diversity(item)

        pool = sorted(raw_items, key=lambda x: (-x["_fused"], -x["_relevance"], x.get("title_display", "")))[:200]
        if not pool:
            return []

        max_fused = max((x["_fused"] for x in pool), default=1.0) or 1.0
        lambda_mmr = 0.82
        selected = []

        while pool and len(selected) < topn:
            best_idx = 0
            best_score = -10**9
            for idx, cand in enumerate(pool):
                rel = cand["_fused"] / max_fused
                if not selected:
                    mmr = rel
                else:
                    max_sim = max(self._jaccard(cand["_tokens"], s["_tokens"]) for s in selected)
                    mmr = lambda_mmr * rel - (1.0 - lambda_mmr) * max_sim
                if mmr > best_score:
                    best_score = mmr
                    best_idx = idx
            selected.append(pool.pop(best_idx))

        for rank, item in enumerate(selected, start=1):
            item["rank"] = rank
            item.pop("_uid", None)
            item.pop("_relevance", None)
            item.pop("_quality", None)
            item.pop("_coverage", None)
            item.pop("_fused", None)
            item.pop("_tokens", None)

        return selected

    def _build_region_anime(self, rec_df, region: str, seeds: list[dict], topn: int) -> list[dict]:
        seed_by_uid = {s["anime_uid"]: s for s in seeds if s.get("has_recommend_source")}
        if not seed_by_uid:
            return []

        seed_uids = set(seed_by_uid.keys())
        owned_uids = {s["anime_uid"] for s in seeds}
        try:
            seed_idx = [uid for uid in seed_uids if uid in rec_df.index]
            if not seed_idx:
                return []
            sub = rec_df.loc[seed_idx]
            if hasattr(sub, "ndim") and sub.ndim == 1:
                sub = sub.to_frame().T
            sub = sub[sub["region"] == region].copy()
        except Exception:
            sub = rec_df[(rec_df["source_anime_uid"].isin(seed_uids)) & (rec_df["region"] == region)].copy()
        if "rank" in sub.columns:
            rank_series = sub["rank"]
            try:
                rank_series = rank_series.astype(int)
            except Exception:
                rank_series = rank_series.apply(lambda x: safe_int(x, 9999))
            sub = sub[rank_series <= 72]
        if len(sub) == 0:
            return []

        score_map = {}
        source_contrib = {}
        best_row = {}
        best_signal = {}

        for _, row in sub.iterrows():
            source_uid = normalize_anime_uid(row.get("source_anime_uid"))
            rec_uid = normalize_anime_uid(row.get("rec_anime_uid"))
            if not source_uid or not rec_uid or rec_uid in owned_uids:
                continue

            seed_weight = safe_float(seed_by_uid.get(source_uid, {}).get("source_weight", 0.0), 0.0)
            if seed_weight <= 0:
                continue

            final_score = max(0.0, safe_float(row.get("final_score", 0.0), 0.0))
            meta_score = max(0.0, safe_float(first_nonempty(row.get("meta_similarity_norm"), row.get("meta_similarity")), 0.0))
            theme_score = max(0.0, safe_float(first_nonempty(row.get("theme_similarity_norm"), row.get("theme_similarity"), row.get("theme_similarity_score")), 0.0))
            nlp_score = max(0.0, safe_float(first_nonempty(row.get("effective_nlp_similarity_norm"), row.get("review_nlp_similarity")), 0.0))
            row_signal = 0.55 * final_score + 0.20 * meta_score + 0.20 * theme_score + 0.05 * nlp_score
            if row_signal <= 0:
                row_signal = 0.01

            contribution = seed_weight * row_signal
            score_map[rec_uid] = score_map.get(rec_uid, 0.0) + contribution

            bucket = source_contrib.setdefault(rec_uid, {})
            bucket[source_uid] = bucket.get(source_uid, 0.0) + contribution

            if contribution > best_signal.get(rec_uid, -1.0):
                best_signal[rec_uid] = contribution
                best_row[rec_uid] = row.to_dict()

        raw_items = []
        for rec_uid, relevance in score_map.items():
            row_dict = best_row.get(rec_uid)
            if not row_dict:
                continue

            item = self.build_anime_rec_item(row_dict)
            if not item.get("title_display"):
                continue

            supports = []
            for seed_uid, val in source_contrib.get(rec_uid, {}).items():
                seed = seed_by_uid.get(seed_uid)
                if not seed or val <= 0:
                    continue
                supports.append(
                    {
                        "anime_uid": seed_uid,
                        "title_display": seed.get("title_display", ""),
                        "source_weight": seed.get("source_weight", 0.0),
                        "rate": seed.get("best_rate", 0),
                        "contribution": round(val, 6),
                    }
                )
            supports.sort(key=lambda x: (-x["contribution"], -safe_float(x["source_weight"], 0.0), x.get("title_display", "")))

            item["aggregate_score"] = round(relevance, 6)
            item["support_count"] = len(supports)
            item["support_anime"] = supports[:3]
            item["_uid"] = rec_uid
            item["_relevance"] = relevance
            item["_quality"] = max(0.0, safe_float(item.get("quality_score", 0.0), 0.0))
            item["_coverage"] = max(0.0, safe_float(item.get("site_coverage_count", 0.0), 0.0))
            raw_items.append(item)

        return self._final_rank_with_rrf_mmr(raw_items, topn)

    def _build_region_manga(self, rec_df, region: str, seeds: list[dict], topn: int) -> list[dict]:
        seed_by_uid = {s["manga_uid"]: s for s in seeds if s.get("has_recommend_source")}
        if not seed_by_uid:
            return []

        seed_uids = set(seed_by_uid.keys())
        owned_uids = {s["manga_uid"] for s in seeds}
        try:
            seed_idx = [uid for uid in seed_uids if uid in rec_df.index]
            if not seed_idx:
                return []
            sub = rec_df.loc[seed_idx]
            if hasattr(sub, "ndim") and sub.ndim == 1:
                sub = sub.to_frame().T
            sub = sub[sub["region"] == region].copy()
        except Exception:
            sub = rec_df[(rec_df["source_manga_uid"].isin(seed_uids)) & (rec_df["region"] == region)].copy()
        if "rank" in sub.columns:
            rank_series = sub["rank"]
            try:
                rank_series = rank_series.astype(int)
            except Exception:
                rank_series = rank_series.apply(lambda x: safe_int(x, 9999))
            sub = sub[rank_series <= 72]
        if len(sub) == 0:
            return []

        score_map = {}
        source_contrib = {}
        best_row = {}
        best_signal = {}

        for _, row in sub.iterrows():
            source_uid = normalize_manga_uid(row.get("source_manga_uid"))
            rec_uid = normalize_manga_uid(row.get("rec_manga_uid"))
            if not source_uid or not rec_uid or rec_uid in owned_uids:
                continue

            seed_weight = safe_float(seed_by_uid.get(source_uid, {}).get("source_weight", 0.0), 0.0)
            if seed_weight <= 0:
                continue

            final_score = max(0.0, safe_float(row.get("final_score", 0.0), 0.0))
            meta_score = max(0.0, safe_float(first_nonempty(row.get("meta_similarity_norm"), row.get("meta_similarity")), 0.0))
            content_score = max(0.0, safe_float(first_nonempty(row.get("content_similarity_norm"), row.get("content_similarity")), 0.0))
            nlp_score = max(0.0, safe_float(first_nonempty(row.get("review_nlp_similarity_norm"), row.get("review_nlp_similarity")), 0.0))
            align_score = max(0.0, safe_float(first_nonempty(row.get("region_stat_alignment"), row.get("avg_sentiment_alignment")), 0.0))
            row_signal = 0.50 * final_score + 0.20 * meta_score + 0.20 * content_score + 0.07 * nlp_score + 0.03 * align_score
            if row_signal <= 0:
                row_signal = 0.01

            contribution = seed_weight * row_signal
            score_map[rec_uid] = score_map.get(rec_uid, 0.0) + contribution

            bucket = source_contrib.setdefault(rec_uid, {})
            bucket[source_uid] = bucket.get(source_uid, 0.0) + contribution

            if contribution > best_signal.get(rec_uid, -1.0):
                best_signal[rec_uid] = contribution
                best_row[rec_uid] = row.to_dict()

        raw_items = []
        for rec_uid, relevance in score_map.items():
            row_dict = best_row.get(rec_uid)
            if not row_dict:
                continue

            item = self.build_manga_rec_item(row_dict)
            if not item.get("title_display"):
                continue

            supports = []
            for seed_uid, val in source_contrib.get(rec_uid, {}).items():
                seed = seed_by_uid.get(seed_uid)
                if not seed or val <= 0:
                    continue
                supports.append(
                    {
                        "manga_uid": seed_uid,
                        "title_display": seed.get("title_display", ""),
                        "source_weight": seed.get("source_weight", 0.0),
                        "rate": seed.get("best_rate", 0),
                        "contribution": round(val, 6),
                    }
                )
            supports.sort(key=lambda x: (-x["contribution"], -safe_float(x["source_weight"], 0.0), x.get("title_display", "")))

            item["aggregate_score"] = round(relevance, 6)
            item["support_count"] = len(supports)
            item["support_manga"] = supports[:3]
            item["_uid"] = rec_uid
            item["_relevance"] = relevance
            item["_quality"] = max(0.0, safe_float(item.get("quality_score", 0.0), 0.0))
            item["_coverage"] = max(0.0, safe_float(item.get("site_coverage_count", 0.0), 0.0))
            raw_items.append(item)

        return self._final_rank_with_rrf_mmr(raw_items, topn)

    def build_personal_response(self, bangumi_input: str, model_name: str, topn: int):
        self.ensure_loaded()
        user_id_or_name = self.normalize_bangumi_user_input(bangumi_input)
        if not user_id_or_name:
            raise ValueError("invalid_bangumi_input")

        anime_model = model_name if model_name in self.anime_recommend_cache else "final"
        manga_model = model_name if model_name in self.manga_recommend_cache else "final"
        topn = clamp_limit(topn, 12, BANGUMI_TOPN_MAX)
        cache_key_model = f"{anime_model}+{manga_model}"
        cached_payload = self._read_cached_response(user_id_or_name, cache_key_model, topn)
        if cached_payload is not None:
            return cached_payload

        profile, anime_rows, manga_rows, data_source = self._fetch_user_collections(user_id_or_name)

        anime_rec_df = self.anime_recommend_cache[anime_model]
        manga_rec_df = self.manga_recommend_cache[manga_model]

        anime_sources = self._anime_source_uid_cache.get(anime_model)
        if anime_sources is None:
            anime_sources = set(anime_rec_df["source_anime_uid"].astype(str).apply(normalize_anime_uid))
            self._anime_source_uid_cache[anime_model] = anime_sources
        manga_sources = self._manga_source_uid_cache.get(manga_model)
        if manga_sources is None:
            manga_sources = set(manga_rec_df["source_manga_uid"].astype(str).apply(normalize_manga_uid))
            self._manga_source_uid_cache[manga_model] = manga_sources

        anime_seeds = self._build_seed_anime(anime_rows, anime_sources)
        manga_seeds = self._build_seed_manga(manga_rows, manga_sources)

        if not anime_seeds and not manga_seeds:
            raise ValueError("bangumi_no_mapped_seed")

        anime_results_by_region = {
            region: self._build_region_anime(anime_rec_df, region, anime_seeds, topn)
            for region in REGION_ORDER
        } if anime_seeds else {region: [] for region in REGION_ORDER}

        manga_results_by_region = {
            region: self._build_region_manga(manga_rec_df, region, manga_seeds, topn)
            for region in REGION_ORDER
        } if manga_seeds else {region: [] for region in REGION_ORDER}

        empty_regions = {region: [] for region in REGION_ORDER}
        anime_matched_count = sum(1 for s in anime_seeds if s.get("has_recommend_source"))
        manga_matched_count = sum(1 for s in manga_seeds if s.get("has_recommend_source"))

        payload = {
            "success": True,
            "model": model_name,
            "profile": {
                "bangumi_user": profile.get("bangumi_user", user_id_or_name),
                "input": user_id_or_name,
                "data_source": data_source,
                "anime_seed_total_count": len(anime_seeds),
                "anime_matched_seed_count": anime_matched_count,
                "manga_seed_total_count": len(manga_seeds),
                "manga_matched_seed_count": manga_matched_count,
                "seed_total_count": len(anime_seeds) + len(manga_seeds),
                "matched_seed_count": anime_matched_count + manga_matched_count,
            },
            "database_check": {
                "checked_scope": "bangumi_anime_manga_seeds",
                "anime_seed_count": len(anime_seeds),
                "anime_mapped_seed_count": anime_matched_count,
                "manga_seed_count": len(manga_seeds),
                "manga_mapped_seed_count": manga_matched_count,
                "all_seed_in_db": (anime_matched_count == len(anime_seeds)) and (manga_matched_count == len(manga_seeds)),
            },
            "seed_anime": anime_seeds[:20],
            "seed_manga": manga_seeds[:20],
            "personalized": {
                "anime": {
                    "enabled": bool(anime_seeds),
                    "label": "动画",
                    "regions": anime_results_by_region,
                    "message": "已启用动画个性推荐" if anime_seeds else "未找到可用的动画种子",
                },
                "manga": {
                    "enabled": bool(manga_seeds),
                    "label": "漫画",
                    "regions": manga_results_by_region,
                    "message": "已启用漫画个性推荐" if manga_seeds else "未找到可用的漫画种子",
                },
                "game": {
                    "enabled": False,
                    "label": "游戏",
                    "regions": empty_regions,
                    "message": "游戏个性推荐请使用 Steam64 ID 模式",
                },
            },
            "regions": anime_results_by_region,
            "algorithm": {
                "name": "weighted_rrf_mmr",
                "description": "种子加权贡献 + 加权RRF融合 + MMR多样化",
                "seed_types": [2, 3],
                "data_source": data_source,
                "anime_seed_count": len(anime_seeds),
                "manga_seed_count": len(manga_seeds),
            },
        }
        self._store_cached_response(user_id_or_name, cache_key_model, topn, payload)
        return payload
