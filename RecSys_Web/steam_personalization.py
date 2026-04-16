from __future__ import annotations

import copy
import os
import math
import re
import time
from typing import Callable, Dict

from concurrent.futures import Future, ThreadPoolExecutor
import threading

import requests

from config import (
    REGION_ORDER,
    STEAM_API_BASE,
    STEAM_PPR_ALPHA,
    STEAM_PPR_MAX_ACTIVE,
    STEAM_PPR_STEPS,
    STEAM_RECENT_COUNT,
    STEAM_SOURCE_LIMIT,
    STEAM_TOPN_MAX,
    STEAM_WEB_API_KEY,
)
from utils import clamp_limit, normalize_app_id, normalize_text, safe_float, safe_int, safe_str


class SteamPersonalizationService:
    def __init__(
        self,
        build_game_meta: Callable[[str], dict],
        build_game_card: Callable[[str], dict | None],
        build_game_rec_item: Callable[[dict], dict],
        has_game_record: Callable[[str], bool],
        meta_by_app: Dict[str, dict],
        profile_by_app: Dict[str, dict],
        graph_builder: Callable[[str, str], Dict[str, list]],
    ):
        self.build_game_meta = build_game_meta
        self.build_game_card = build_game_card
        self.build_game_rec_item = build_game_rec_item
        self.has_game_record = has_game_record
        self.meta_by_app = meta_by_app
        self.profile_by_app = profile_by_app
        self.graph_builder = graph_builder
        self._graph_cache: Dict[tuple[str, str], Dict[str, list]] = {}
        self._graph_lock = threading.Lock()
        self._api_cache: Dict[str, tuple[float, dict]] = {}
        self._response_cache: Dict[str, tuple[float, dict]] = {}
        self._response_cache_lock = threading.Lock()
        self._response_inflight: Dict[str, Future] = {}
        self._response_inflight_lock = threading.Lock()
        self._api_cache_ttl = max(0, safe_int(os.environ.get("STEAM_API_CACHE_TTL_SEC", "180"), 180))
        self._response_cache_ttl = max(0, safe_int(os.environ.get("STEAM_PERSONAL_CACHE_TTL_SEC", "300"), 300))
        self._api_timeout_sec = max(5, safe_int(os.environ.get("STEAM_API_TIMEOUT_SEC", "10"), 10))
        proxy = (
            os.environ.get("STEAM_PROXY", "").strip()
            or os.environ.get("CLASH_HTTP_PROXY", "").strip()
            or os.environ.get("HTTPS_PROXY", "").strip()
            or os.environ.get("HTTP_PROXY", "").strip()
        )
        self._proxies = {"http": proxy, "https": proxy} if proxy else None

    def normalize_steamid(self, value: str) -> str:
        s = normalize_text(value)
        if re.fullmatch(r"\d{17}", s):
            return s

        m = re.search(r"steamcommunity\.com/profiles/(\d{17})", s, flags=re.I)
        if m:
            return m.group(1)

        return ""

    def api_get(self, interface: str, method: str, version: str, params: dict):
        if not STEAM_WEB_API_KEY:
            raise RuntimeError("missing_steam_api_key")

        url = f"{STEAM_API_BASE.rstrip('/')}/{interface}/{method}/{version}/"
        query = {"key": STEAM_WEB_API_KEY, **params}
        cache_key = f"{interface}|{method}|{version}|{sorted(query.items(), key=lambda kv: kv[0])}"
        if self._api_cache_ttl > 0:
            cached = self._api_cache.get(cache_key)
            if cached and (time.time() - cached[0]) <= self._api_cache_ttl:
                return cached[1]

        resp = requests.get(url, params=query, timeout=self._api_timeout_sec, proxies=self._proxies)
        resp.raise_for_status()
        data = resp.json()
        if self._api_cache_ttl > 0:
            self._api_cache[cache_key] = (time.time(), data)
        return data

    def get_profile(self, steamid: str) -> dict:
        data = self.api_get("ISteamUser", "GetPlayerSummaries", "v2", {"steamids": steamid})
        players = data.get("response", {}).get("players", []) or []
        if not players:
            raise ValueError("steam_profile_not_found")
        return players[0]

    def get_owned_games(self, steamid: str) -> dict:
        data = self.api_get(
            "IPlayerService",
            "GetOwnedGames",
            "v1",
            {
                "steamid": steamid,
                "include_appinfo": 1,
                "include_played_free_games": 1,
                "language": "schinese",
            },
        )
        return data.get("response", {}) or {}

    def get_recently_played_games(self, steamid: str) -> dict:
        data = self.api_get(
            "IPlayerService",
            "GetRecentlyPlayedGames",
            "v1",
            {
                "steamid": steamid,
                "count": STEAM_RECENT_COUNT,
            },
        )
        return data.get("response", {}) or {}

    def build_seed_games(self, owned_games_response: dict, recent_games_response: dict) -> list[dict]:
        recent_map = {}
        for g in recent_games_response.get("games", []) or []:
            appid = normalize_app_id(g.get("appid"))
            if appid:
                recent_map[appid] = safe_int(g.get("playtime_2weeks", 0))

        owned_games = owned_games_response.get("games", []) or []
        seeds = []

        for g in owned_games:
            app_id = normalize_app_id(g.get("appid"))
            if not app_id:
                continue
            if not self.has_game_record(app_id):
                continue

            playtime_forever = safe_int(g.get("playtime_forever", 0))
            playtime_recent = safe_int(recent_map.get(app_id, g.get("playtime_2weeks", 0)))

            recent_score = 0.0
            total_score = 0.0

            if playtime_recent > 0:
                recent_score = min(math.log1p(playtime_recent) / math.log1p(2400), 1.0)
            if playtime_forever > 0:
                total_score = min(math.log1p(playtime_forever) / math.log1p(30000), 1.0)

            profile = self.profile_by_app.get(app_id, {})
            quality_score = safe_float(profile.get("global_wilson_lb", 0.0))

            source_weight = round(
                0.50 * recent_score
                + 0.35 * total_score
                + 0.15 * quality_score,
                6,
            )

            if source_weight <= 0 and playtime_forever <= 0:
                continue

            meta = self.build_game_meta(app_id)
            seeds.append(
                {
                    "app_id": app_id,
                    "name": meta.get("name") or safe_str(g.get("name")),
                    "header_image": meta.get("header_image", ""),
                    "playtime_forever": playtime_forever,
                    "playtime_2weeks": playtime_recent,
                    "source_weight": source_weight,
                    "global_approval_rate": meta.get("global_approval_rate", 0.0),
                    "is_in_db": True,
                }
            )

        seeds = sorted(
            seeds,
            key=lambda x: (-x["source_weight"], -x["playtime_2weeks"], -x["playtime_forever"], x.get("name", "")),
        )
        return seeds[:STEAM_SOURCE_LIMIT]

    def build_seed_cards(self, seeds: list[dict]) -> list[dict]:
        cards = []
        for seed in seeds:
            card = self.build_game_card(seed["app_id"])
            if not card:
                continue

            cards.append(
                {
                    **card,
                    "playtime_forever": seed["playtime_forever"],
                    "playtime_2weeks": seed["playtime_2weeks"],
                    "source_weight": seed["source_weight"],
                    "source_type": "steam_seed",
                }
            )
        return cards

    def _get_graph(self, model_name: str, region: str) -> Dict[str, list]:
        key = (model_name, region)
        with self._graph_lock:
            graph = self._graph_cache.get(key)
            if graph is not None:
                return graph

        t0 = time.perf_counter()
        graph = self.graph_builder(model_name, region)
        with self._graph_lock:
            existing = self._graph_cache.get(key)
            if existing is not None:
                return existing
            self._graph_cache[key] = graph
        print(
            f"[SteamPersonalization] graph cached model={model_name} region={region} nodes={len(graph)} sec={time.perf_counter() - t0:.2f}",
            flush=True,
        )
        return graph

    def _get_cached_response(self, steamid: str, model_name: str, topn: int) -> dict | None:
        if self._response_cache_ttl <= 0:
            return None
        cache_key = f"{steamid}|{model_name}|{int(topn)}"
        with self._response_cache_lock:
            cached = self._response_cache.get(cache_key)
            if not cached:
                return None
            cached_at, payload = cached
            if (time.time() - cached_at) > self._response_cache_ttl:
                self._response_cache.pop(cache_key, None)
                return None
            cloned = copy.deepcopy(payload)
            runtime = dict(cloned.get("runtime") or {})
            runtime["cache_age_sec"] = round(max(0.0, time.time() - float(cached_at)), 3)
            cloned["runtime"] = runtime
            return cloned

    def _store_cached_response(self, steamid: str, model_name: str, topn: int, payload: dict):
        if self._response_cache_ttl <= 0:
            return
        cache_key = f"{steamid}|{model_name}|{int(topn)}"
        with self._response_cache_lock:
            self._response_cache[cache_key] = (time.time(), copy.deepcopy(payload))

    @staticmethod
    def _attach_runtime(payload: dict, source: str, request_elapsed_ms: int) -> dict:
        out = copy.deepcopy(payload or {})
        runtime = dict(out.get("runtime") or {})
        request_ms = max(1, int(request_elapsed_ms))
        compute_ms = max(1, int(runtime.get("compute_elapsed_ms", request_ms) or request_ms))
        cache_age = safe_float(runtime.get("cache_age_sec", 0.0), 0.0)
        runtime.update(
            {
                "source": safe_str(source) or "computed",
                "served_from_cache": safe_str(source).lower() == "cache",
                "request_elapsed_ms": request_ms,
                "compute_elapsed_ms": compute_ms,
                "cache_age_sec": round(max(0.0, cache_age), 3),
            }
        )
        out["runtime"] = runtime
        return out

    def run_personalized_pagerank(self, model_name: str, region: str, seeds: list, topn: int):
        graph = self._get_graph(model_name, region)
        owned_ids = {seed["app_id"] for seed in seeds}

        personalization = {seed["app_id"]: seed["source_weight"] for seed in seeds}
        total_seed = sum(personalization.values())
        if total_seed <= 0:
            return []

        personalization = {k: v / total_seed for k, v in personalization.items()}
        scores = dict(personalization)
        source_contrib = {}
        best_row = {}

        for _ in range(STEAM_PPR_STEPS):
            new_scores = {k: STEAM_PPR_ALPHA * v for k, v in personalization.items()}
            new_source_contrib = {}
            best_delta = {}

            for src, src_score in scores.items():
                for dst, ew, row_dict in graph.get(src, []):
                    delta = (1.0 - STEAM_PPR_ALPHA) * src_score * ew
                    new_scores[dst] = new_scores.get(dst, 0.0) + delta

                    bucket = new_source_contrib.setdefault(dst, {})
                    bucket[src] = bucket.get(src, 0.0) + delta

                    if delta > best_delta.get(dst, -1):
                        best_delta[dst] = delta
                        best_row[dst] = row_dict

            if len(new_scores) > STEAM_PPR_MAX_ACTIVE:
                top_nodes = sorted(new_scores.items(), key=lambda kv: kv[1], reverse=True)[:STEAM_PPR_MAX_ACTIVE]
                scores = dict(top_nodes)
                source_contrib = {k: new_source_contrib.get(k, {}) for k, _ in top_nodes}
            else:
                scores = new_scores
                source_contrib = new_source_contrib

        ranked = []
        for app_id, score in scores.items():
            if app_id in owned_ids:
                continue
            if not self.has_game_record(app_id):
                continue

            row_dict = best_row.get(app_id)
            if not row_dict:
                continue

            item = self.build_game_rec_item(row_dict)
            if not item.get("name"):
                continue

            contrib_map = source_contrib.get(app_id, {})
            supports = []
            for seed in seeds:
                val = contrib_map.get(seed["app_id"], 0.0)
                if val > 0:
                    supports.append(
                        {
                            "app_id": seed["app_id"],
                            "name": seed["name"],
                            "playtime_forever": seed["playtime_forever"],
                            "playtime_2weeks": seed["playtime_2weeks"],
                            "source_weight": seed["source_weight"],
                            "contribution": round(val, 6),
                        }
                    )

            supports = sorted(
                supports,
                key=lambda x: (-x["contribution"], -x["playtime_2weeks"], -x["playtime_forever"]),
            )

            item["aggregate_score"] = round(score, 6)
            item["support_count"] = len(supports)
            item["support_games"] = supports[:3]
            item["is_in_db"] = True
            ranked.append(item)

        ranked = sorted(
            ranked,
            key=lambda x: (
                -x["aggregate_score"],
                -x["support_count"],
                -x.get("global_approval_rate", 0),
                x.get("name", ""),
            ),
        )[:topn]

        for idx, item in enumerate(ranked, start=1):
            item["rank"] = idx

        return ranked

    def aggregate_personal_game_recommendations(self, model_name: str, seeds: list, topn: int):
        with ThreadPoolExecutor(max_workers=max(1, len(REGION_ORDER))) as executor:
            futures = {
                region: executor.submit(self.run_personalized_pagerank, model_name, region, seeds, topn)
                for region in REGION_ORDER
            }
            return {region: futures[region].result() for region in REGION_ORDER}

    def _build_personal_response_uncached(self, steamid: str, model_name: str, topn: int) -> dict:
        t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=max(4, len(REGION_ORDER) + 3)) as executor:
            profile_future = executor.submit(self.get_profile, steamid)
            owned_future = executor.submit(self.get_owned_games, steamid)
            recent_future = executor.submit(self.get_recently_played_games, steamid)
            graph_futures = {region: executor.submit(self._get_graph, model_name, region) for region in REGION_ORDER}

            profile = profile_future.result()
            owned_resp = owned_future.result()
            recent_resp = recent_future.result()

            # Overlap graph prewarm with Steam API calls so first uncached request is shorter.
            for region in REGION_ORDER:
                graph_futures[region].result()

        seeds = self.build_seed_games(owned_resp, recent_resp)

        if not seeds:
            raise ValueError("steam_owned_games_not_visible_or_not_mapped")

        results_by_region = self.aggregate_personal_game_recommendations(model_name, seeds, topn)
        seed_cards = self.build_seed_cards(seeds)
        recent_local_count = sum(1 for s in seeds if s["playtime_2weeks"] > 0)
        empty_regions = {region: [] for region in REGION_ORDER}

        print(
            f"[SteamPersonalization] done steamid={steamid} seeds={len(seeds)} sec={time.perf_counter() - t0:.2f}",
            flush=True,
        )
        compute_elapsed_ms = int(max(0.0, (time.perf_counter() - t0) * 1000.0))

        payload = {
            "success": True,
            "model": model_name,
            "profile": {
                "steamid": steamid,
                "personaname": safe_str(profile.get("personaname", "")),
                "avatarfull": safe_str(profile.get("avatarfull", "")),
                "profileurl": safe_str(profile.get("profileurl", f"https://steamcommunity.com/profiles/{steamid}/")),
                "communityvisibilitystate": safe_int(profile.get("communityvisibilitystate", 0)),
                "matched_owned_count": len(seeds),
                "recent_local_count": recent_local_count,
                "input": steamid,
            },
            "database_check": {
                "checked_scope": "steam_seed_games",
                "seed_count": len(seeds),
                "card_count": len(seed_cards),
                "all_seed_games_in_db": len(seed_cards) == len(seeds),
            },
            "seed_games": seeds[:12],
            "seed_cards": seed_cards[:12],
            "personalized": {
                "game": {
                    "enabled": True,
                    "label": "游戏",
                    "regions": results_by_region,
                },
                "anime": {
                    "enabled": False,
                    "label": "动画",
                    "regions": empty_regions,
                    "message": "待接入 Bangumi 用户画像后启用。",
                },
                "manga": {
                    "enabled": False,
                    "label": "漫画",
                    "regions": empty_regions,
                    "message": "待接入 Bangumi 用户画像后启用。",
                },
            },
            "regions": results_by_region,
            "algorithm": {
                "name": "personalized_pagerank",
                "alpha": STEAM_PPR_ALPHA,
                "steps": STEAM_PPR_STEPS,
                "max_active": STEAM_PPR_MAX_ACTIVE,
                "steam_api_mode": True,
            },
            "runtime": {
                "source": "computed",
                "served_from_cache": False,
                "request_elapsed_ms": compute_elapsed_ms,
                "compute_elapsed_ms": compute_elapsed_ms,
                "cache_age_sec": 0.0,
            },
        }
        return payload

    def build_personal_response(self, steam_input: str, model_name: str, topn: int):
        request_t0 = time.perf_counter()
        topn = clamp_limit(topn, 12, STEAM_TOPN_MAX)

        steamid = self.normalize_steamid(steam_input)
        if not steamid:
            raise ValueError("invalid_steam_input")

        cached = self._get_cached_response(steamid, model_name, topn)
        if cached is not None:
            request_elapsed_ms = int(max(0.0, (time.perf_counter() - request_t0) * 1000.0))
            return self._attach_runtime(cached, "cache", request_elapsed_ms)

        inflight_key = f"{steamid}|{model_name}|{int(topn)}"
        with self._response_inflight_lock:
            inflight_future = self._response_inflight.get(inflight_key)
            if inflight_future is None:
                inflight_future = Future()
                self._response_inflight[inflight_key] = inflight_future
                is_owner = True
            else:
                is_owner = False

        if not is_owner:
            wait_timeout_sec = max(20, self._api_timeout_sec * 6)
            try:
                joined_payload = inflight_future.result(timeout=wait_timeout_sec)
            except Exception:
                cached_retry = self._get_cached_response(steamid, model_name, topn)
                if cached_retry is not None:
                    request_elapsed_ms = int(max(0.0, (time.perf_counter() - request_t0) * 1000.0))
                    return self._attach_runtime(cached_retry, "cache", request_elapsed_ms)
                raise
            request_elapsed_ms = int(max(0.0, (time.perf_counter() - request_t0) * 1000.0))
            return self._attach_runtime(joined_payload, "inflight_join", request_elapsed_ms)

        try:
            payload = self._build_personal_response_uncached(steamid, model_name, topn)
            self._store_cached_response(steamid, model_name, topn, payload)
            if not inflight_future.done():
                inflight_future.set_result(payload)
            request_elapsed_ms = int(max(0.0, (time.perf_counter() - request_t0) * 1000.0))
            return self._attach_runtime(payload, "computed", request_elapsed_ms)
        except Exception as exc:
            if not inflight_future.done():
                inflight_future.set_exception(exc)
            raise
        finally:
            with self._response_inflight_lock:
                current = self._response_inflight.get(inflight_key)
                if current is inflight_future:
                    self._response_inflight.pop(inflight_key, None)
