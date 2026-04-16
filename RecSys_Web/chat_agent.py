from __future__ import annotations

import re
import time
from difflib import SequenceMatcher
from typing import Callable, Optional

from utils import safe_str


class RecommendationChatAgent:
    def __init__(
        self,
        search_fn: Callable[[str, str, int], list],
        get_game_item_fn: Callable[[str], dict],
        get_anime_item_fn: Callable[[str], dict],
        get_manga_item_fn: Callable[[str], dict],
        get_game_recs_fn: Callable[[str, str, int], dict],
        get_anime_recs_fn: Callable[[str, str, int], dict],
        get_manga_recs_fn: Callable[[str, str, int], dict],
        steam_personal_fn: Callable[[str, str, int], dict],
        bangumi_personal_fn: Callable[[str, str, int], dict],
    ):
        self.search_fn = search_fn
        self.get_game_item_fn = get_game_item_fn
        self.get_anime_item_fn = get_anime_item_fn
        self.get_manga_item_fn = get_manga_item_fn
        self.get_game_recs_fn = get_game_recs_fn
        self.get_anime_recs_fn = get_anime_recs_fn
        self.get_manga_recs_fn = get_manga_recs_fn
        self.steam_personal_fn = steam_personal_fn
        self.bangumi_personal_fn = bangumi_personal_fn
        self._chat_cache: dict[str, dict] = {}
        self._chat_cache_ts: dict[str, float] = {}
        self._chat_cache_ttl_sec = 300.0

    @staticmethod
    def _infer_type(text: str) -> str:
        lower = safe_str(text).lower()
        if any(k in lower for k in ("manga", "comic", "manhua", "manhwa")) or ("漫画" in text):
            return "manga"
        if any(k in lower for k in ("steam", "game", "pc game")) or ("游戏" in text):
            return "game"
        return "anime"

    @staticmethod
    def _extract_steamid(text: str) -> str:
        m = re.search(r"\b\d{17}\b", text)
        return m.group(0) if m else ""

    @staticmethod
    def _extract_bangumi_user(text: str) -> str:
        m = re.search(r"(?:bangumi|bgm|用户|uid|id)[:：\s]*([a-zA-Z0-9_\-]{3,32})", text, flags=re.I)
        if m:
            return m.group(1)
        candidate = safe_str(text).strip()
        if re.fullmatch(r"[a-zA-Z0-9_\-]{3,32}", candidate):
            return candidate
        return ""

    @staticmethod
    def _extract_keyword(text: str) -> str:
        t = safe_str(text).strip()
        if not t:
            return ""

        quote = re.search(r"[\"'“”‘’《》「」『』](.+?)[\"'“”‘’《》「」『』]", t)
        if quote:
            return quote.group(1).strip()

        m1 = re.search(r"(?:和|与)\s*《?([^》\s，。！？?!]{1,80})》?\s*(?:相似|类似)", t)
        if m1:
            return m1.group(1).strip()

        m2 = re.search(r"(?:recommend|similar to|like)\s+([a-zA-Z0-9\s:!?.'&\-]{2,80})", t, flags=re.I)
        if m2:
            return m2.group(1).strip(" .,!?:;")

        m3 = re.search(r"(?:推荐|相似|类似|想看|搜索|关于)\s*《?([^》\s，。！？?!]{1,80})》?", t)
        if m3:
            return m3.group(1).strip()

        return t[:80]

    @staticmethod
    def _pick_best(results: list, q: str) -> Optional[dict]:
        if not results:
            return None
        target = safe_str(q).lower().strip()

        def item_name(it: dict) -> str:
            return safe_str(it.get("name") or it.get("title_display")).lower().strip()

        exact = next((x for x in results if item_name(x) == target), None)
        if exact:
            return exact

        include = next((x for x in results if target and target in item_name(x)), None)
        if include:
            return include

        scored = sorted(
            results,
            key=lambda x: SequenceMatcher(None, target, item_name(x)).ratio(),
            reverse=True,
        )
        return scored[0] if scored else results[0]

    @staticmethod
    def _pick_region_items(regions: dict, take: int = 6) -> list[dict]:
        for key in ("cn", "jp", "en"):
            items = (regions or {}).get(key) or []
            if items:
                return items[:take]
        return []

    def _build_similar_payload(self, content_type: str, source_id: str) -> dict:
        if content_type == "game":
            source_item = self.get_game_item_fn(source_id)
            rec_data = self.get_game_recs_fn(source_id, "final", 6)
            title = safe_str(source_item.get("name"))
            label = "游戏"
        elif content_type == "manga":
            source_item = self.get_manga_item_fn(source_id)
            rec_data = self.get_manga_recs_fn(source_id, "final", 6)
            title = safe_str(source_item.get("title_display"))
            label = "漫画"
        else:
            source_item = self.get_anime_item_fn(source_id)
            rec_data = self.get_anime_recs_fn(source_id, "final", 6)
            title = safe_str(source_item.get("title_display"))
            label = "动画"

        preview = self._pick_region_items(rec_data.get("regions", {}), 6)
        return {
            "reply": f"已找到《{title}》，先给你 Top {len(preview)} 条{label}推荐。",
            "actions": [
                {
                    "kind": "load_similar",
                    "content_type": content_type,
                    "source_id": source_id,
                    "source_title": title,
                }
            ],
            "recommendations": preview,
            "source_item": source_item,
        }

    def _mood_seed(self, text: str):
        lower = safe_str(text).lower()
        target_type = self._infer_type(text)
        mood_map = [
            (("不开心", "心情不好", "难过", "低落", "emo", "伤心"), {"anime": "日常", "manga": "银魂", "game": "Stardew Valley"}),
            (("放松", "治愈", "轻松", "chill"), {"anime": "夏目友人帐", "manga": "日常", "game": "Stardew Valley"}),
            (("热血", "燃", "激情"), {"anime": "进击的巨人", "manga": "进击的巨人", "game": "Hades"}),
            (("悬疑", "推理", "烧脑"), {"anime": "命运石之门", "manga": "死亡笔记", "game": "Return of the Obra Dinn"}),
            (("恋爱", "爱情", "青春"), {"anime": "CLANNAD", "manga": "四月是你的谎言", "game": "To the Moon"}),
            (("搞笑", "欢乐", "幽默"), {"anime": "银魂", "manga": "齐木楠雄的灾难", "game": "Untitled Goose Game"}),
        ]
        for keys, seed_map in mood_map:
            if any((k in lower) or (k in text) for k in keys):
                seed = safe_str(seed_map.get(target_type) or seed_map.get("anime"))
                if seed:
                    return target_type, seed
        return None

    def chat(self, message: str) -> dict:
        text = safe_str(message)
        if not text:
            return {
                "success": True,
                "reply": "请输入需求，例如：推荐和《CLANNAD》相似的动画。",
                "actions": [],
                "recommendations": [],
            }

        cache_key = text.strip().lower()
        now = time.time()
        cached = self._chat_cache.get(cache_key)
        cached_at = float(self._chat_cache_ts.get(cache_key, 0.0))
        if cached and (now - cached_at) <= self._chat_cache_ttl_sec:
            out = dict(cached)
            out["engine"] = "rule_cache"
            return out

        lower = text.lower()
        wants_personal = (
            any(k in text for k in ("个性", "个人", "按我", "给我"))
            or any(k in lower for k in ("for me", "personal", "personalized", "recommend me"))
        )

        if wants_personal and (("steam" in lower) or ("游戏" in text)):
            steamid = self._extract_steamid(text)
            if not steamid:
                return {"success": True, "reply": "请提供 17 位 Steam64 ID。", "actions": [], "recommendations": []}
            try:
                data = self.steam_personal_fn(steamid, "final", 6)
            except Exception as e:
                return {
                    "success": True,
                    "reply": f"Steam 个性推荐暂不可用：{safe_str(e)}",
                    "actions": [],
                    "recommendations": [],
                }
            block = (data.get("personalized") or {}).get("game") or {}
            preview = self._pick_region_items(block.get("regions", {}), 6)
            return {
                "success": True,
                "reply": f"已为 Steam 用户 {steamid} 生成个性推荐。",
                "actions": [],
                "recommendations": preview,
                "payload": data,
            }

        if wants_personal and any(k in lower for k in ("bangumi", "bgm")):
            user = self._extract_bangumi_user(text)
            if not user:
                return {"success": True, "reply": "请提供 Bangumi 用户名或 ID。", "actions": [], "recommendations": []}
            content_type = "manga" if "漫画" in text else "anime"
            try:
                data = self.bangumi_personal_fn(user, "final", 6)
            except Exception as e:
                return {
                    "success": True,
                    "reply": f"Bangumi 个性推荐暂不可用：{safe_str(e)}",
                    "actions": [],
                    "recommendations": [],
                }
            block = ((data.get("personalized") or {}).get(content_type) or {})
            preview = self._pick_region_items(block.get("regions", {}), 6)
            return {
                "success": True,
                "reply": f"已为 Bangumi 用户 {user} 生成个性推荐。",
                "actions": [],
                "recommendations": preview,
                "payload": data,
            }

        mood = self._mood_seed(text)
        if mood:
            content_type, seed = mood
            hits = self.search_fn(content_type, seed, 5)
            chosen = self._pick_best(hits, seed)
            if chosen:
                source_id = safe_str(chosen.get("anime_uid") or chosen.get("manga_uid") or chosen.get("app_id"))
                payload = self._build_similar_payload(content_type, source_id)
                payload["success"] = True
                self._chat_cache[cache_key] = dict(payload)
                self._chat_cache_ts[cache_key] = now
                return payload

        content_type = self._infer_type(text)
        keyword = self._extract_keyword(text)
        results = self.search_fn(content_type, keyword, 8)
        chosen = self._pick_best(results, keyword)
        if not chosen:
            return {
                "success": True,
                "reply": f"没有找到与“{keyword}”匹配的条目。你可以试试中文名、英文名或更具体关键词。",
                "actions": [],
                "recommendations": [],
            }

        if content_type == "game":
            source_id = safe_str(chosen.get("app_id"))
        elif content_type == "manga":
            source_id = safe_str(chosen.get("manga_uid"))
        else:
            source_id = safe_str(chosen.get("anime_uid"))

        payload = self._build_similar_payload(content_type, source_id)
        payload["success"] = True
        self._chat_cache[cache_key] = dict(payload)
        self._chat_cache_ts[cache_key] = now
        return payload
