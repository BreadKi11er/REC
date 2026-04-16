from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from difflib import SequenceMatcher
from typing import Callable, Optional

from utils import safe_str


class OpenAIRecommendationAgent:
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

        self.api_key = safe_str(os.getenv("OPENAI_API_KEY", "")).strip()
        self.base_url = safe_str(os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.model = safe_str(os.getenv("OPENAI_CHAT_MODEL", "gpt-4.1-mini")).strip()
        self.request_timeout = max(6, int(os.getenv("OPENAI_TIMEOUT_SEC", "12")))
        self._chat_cache: dict[str, dict] = {}

    def _refresh_runtime_config(self):
        api_key = safe_str(os.getenv("OPENAI_API_KEY", "")).strip()
        base_url = safe_str(os.getenv("OPENAI_BASE_URL", self.base_url)).strip()
        model = safe_str(os.getenv("OPENAI_CHAT_MODEL", self.model)).strip()
        timeout_raw = safe_str(os.getenv("OPENAI_TIMEOUT_SEC", str(self.request_timeout))).strip()
        if api_key:
            self.api_key = api_key
        if base_url:
            self.base_url = base_url.rstrip("/")
        if model:
            self.model = model
        try:
            self.request_timeout = max(6, int(timeout_raw))
        except Exception:
            pass

    @property
    def is_enabled(self) -> bool:
        self._refresh_runtime_config()
        return bool(self.api_key)

    @staticmethod
    def _item_id(item: dict) -> str:
        return safe_str(item.get("anime_uid") or item.get("manga_uid") or item.get("app_id"))

    @staticmethod
    def _item_name(item: dict) -> str:
        return safe_str(item.get("name") or item.get("title_display"))

    @staticmethod
    def _item_priority(item: dict) -> tuple[float, float, float, str]:
        return (
            float(item.get("quality_score") or item.get("global_approval_rate") or item.get("score_hint") or 0.0),
            float(item.get("site_coverage_count") or 0.0),
            float(item.get("rank") or 0.0),
            OpenAIRecommendationAgent._item_name(item).lower(),
        )

    @staticmethod
    def _pick_best(results: list, query: str) -> Optional[dict]:
        if not results:
            return None
        q = safe_str(query).lower()
        exacts = [x for x in results if OpenAIRecommendationAgent._item_name(x).lower() == q]
        if exacts:
            return sorted(exacts, key=OpenAIRecommendationAgent._item_priority, reverse=True)[0]
        includes = [x for x in results if q and q in OpenAIRecommendationAgent._item_name(x).lower()]
        if includes:
            return sorted(includes, key=OpenAIRecommendationAgent._item_priority, reverse=True)[0]
        scored = sorted(
            results,
            key=lambda x: SequenceMatcher(None, q, OpenAIRecommendationAgent._item_name(x).lower()).ratio(),
            reverse=True,
        )
        return scored[0] if scored else results[0]

    @staticmethod
    def _infer_content_type(text: str) -> str:
        return OpenAIRecommendationAgent._infer_content_type_v2(text)

    @staticmethod
    def _is_direct_recommend_intent(text: str) -> bool:
        return OpenAIRecommendationAgent._is_direct_recommend_intent_v2(text)

    @staticmethod
    def _extract_keyword(text: str) -> str:
        return OpenAIRecommendationAgent._extract_keyword_v2(text)

    @staticmethod
    def _infer_content_type_safe(text: str) -> str:
        return OpenAIRecommendationAgent._infer_content_type_v2(text)

    @staticmethod
    def _is_direct_recommend_intent_safe(text: str) -> bool:
        return OpenAIRecommendationAgent._is_direct_recommend_intent_v2(text)

    @staticmethod
    def _extract_keyword_safe(text: str) -> str:
        return OpenAIRecommendationAgent._extract_keyword_v2(text)

    @staticmethod
    def _infer_content_type_v2(text: str) -> str:
        t = safe_str(text)
        lower = t.lower()
        if any(k in lower for k in ("manga", "comic", "manhua", "manhwa")) or any(
            k in t for k in ("\u6f2b\u753b", "\u6f2b\u6539")
        ):
            return "manga"
        if any(k in lower for k in ("steam", "game", "pc game")) or any(
            k in t for k in ("\u6e38\u620f", "steam")
        ):
            return "game"
        return "anime"

    @staticmethod
    def _is_direct_recommend_intent_v2(text: str) -> bool:
        t = safe_str(text)
        lower = t.lower()
        zh_keys = (
            "\u63a8\u8350",
            "\u76f8\u4f3c",
            "\u7c7b\u4f3c",
            "\u60f3\u770b",
            "\u641c\u7d22",
            "\u627e\u4e00\u90e8",
            "\u770b\u4ec0\u4e48",
        )
        en_keys = ("recommend", "similar", "like", "suggest")
        return any(k in t for k in zh_keys) or any(k in lower for k in en_keys)

    @staticmethod
    def _extract_keyword_v2(text: str) -> str:
        t = safe_str(text).strip()
        if not t:
            return ""

        quote = re.search(
            r"[\"'\u201c\u201d\u2018\u2019\u300a\u300b\u300c\u300d\u300e\u300f](.+?)[\"'\u201c\u201d\u2018\u2019\u300a\u300b\u300c\u300d\u300e\u300f]",
            t,
        )
        if quote:
            return safe_str(quote.group(1)).strip()

        similar_zh = re.search(
            r"(?:\u548c|\u4e0e)\s*\u300a?([^\u300b\s\uff0c\u3002\uff01\uff1f?!]{1,80})\u300b?\s*(?:\u76f8\u4f3c|\u7c7b\u4f3c)",
            t,
        )
        if similar_zh:
            return safe_str(similar_zh.group(1)).strip()

        intent_zh = re.search(
            r"(?:\u63a8\u8350|\u76f8\u4f3c|\u7c7b\u4f3c|\u60f3\u770b|\u641c\u7d22|\u5173\u4e8e)\s*\u300a?([^\u300b\s\uff0c\u3002\uff01\uff1f?!]{1,80})\u300b?",
            t,
        )
        if intent_zh:
            return safe_str(intent_zh.group(1)).strip()

        intent_en = re.search(r"(?:recommend|similar to|like)\s+([a-zA-Z0-9\s:!?.'&\-]{2,80})", t, flags=re.I)
        if intent_en:
            return safe_str(intent_en.group(1)).strip(" .,!?:;")

        return t[:80]

    @staticmethod
    def _pick_region_items(regions: dict, take: int = 6) -> list[dict]:
        for key in ("cn", "jp", "en"):
            items = (regions or {}).get(key) or []
            if items:
                return items[:take]
        return []

    @staticmethod
    def _to_cards(rows: list[dict], start_rank: int = 1, take: int = 6) -> list[dict]:
        cards = []
        for idx, row in enumerate(rows[:take], start=start_rank):
            item = dict(row or {})
            item["rank"] = idx
            cards.append(item)
        return cards

    @staticmethod
    def _merge_cards(primary: list[dict], backup: list[dict], limit: int = 6) -> list[dict]:
        out: list[dict] = []
        seen: set[str] = set()
        for row in (primary or []) + (backup or []):
            key = OpenAIRecommendationAgent._item_id(row) or OpenAIRecommendationAgent._item_name(row)
            if not key or key in seen:
                continue
            seen.add(key)
            out.append(dict(row))
            if len(out) >= limit:
                break
        for i, row in enumerate(out, start=1):
            row["rank"] = i
        return out

    def _tool_search_items(self, content_type: str, query: str, limit: int = 12) -> dict:
        n = max(1, min(int(limit), 20))
        ctype = safe_str(content_type).lower()
        rows = self.search_fn(ctype, safe_str(query), n)
        enriched = []
        for row in rows or []:
            item = dict(row or {})
            try:
                if ctype == "game" and item.get("app_id"):
                    if "header_image" not in item:
                        item = self.get_game_item_fn(safe_str(item.get("app_id")))
                elif ctype == "manga" and item.get("manga_uid"):
                    if "poster_url" not in item and "cover_image_url" not in item:
                        item = self.get_manga_item_fn(safe_str(item.get("manga_uid")))
                elif ctype == "anime" and item.get("anime_uid"):
                    if "poster_url" not in item and "image_url" not in item:
                        item = self.get_anime_item_fn(safe_str(item.get("anime_uid")))
            except Exception:
                item = dict(row or {})
            enriched.append(item)
        return {"success": True, "content_type": content_type, "query": query, "results": enriched}

    def _tool_recommend_by_name(self, content_type: str, query: str, topn: int = 6) -> dict:
        ctype = safe_str(content_type).lower()
        n = max(1, min(int(topn), 8))
        rows = self.search_fn(ctype, safe_str(query), 8)
        chosen = self._pick_best(rows, query)
        if not chosen:
            return {"success": False, "message": "not_found"}

        if ctype == "game":
            sid = safe_str(chosen.get("app_id"))
            source_item = self.get_game_item_fn(sid)
            rec = self.get_game_recs_fn(sid, "final", n)
        elif ctype == "manga":
            sid = safe_str(chosen.get("manga_uid"))
            source_item = self.get_manga_item_fn(sid)
            rec = self.get_manga_recs_fn(sid, "final", n)
        else:
            sid = safe_str(chosen.get("anime_uid"))
            source_item = self.get_anime_item_fn(sid)
            rec = self.get_anime_recs_fn(sid, "final", n)

        return {
            "success": True,
            "content_type": ctype,
            "source_id": sid,
            "source_item": source_item,
            "regions": rec.get("regions", {}),
            "query": safe_str(query),
        }

    def _dispatch_tool(self, fn: str, args: dict) -> dict:
        if fn == "recommend_by_name":
            return self._tool_recommend_by_name(
                content_type=args.get("content_type", "anime"),
                query=args.get("query", ""),
                topn=args.get("topn", 6),
            )
        if fn == "search_items":
            return self._tool_search_items(
                content_type=args.get("content_type", "anime"),
                query=args.get("query", ""),
                limit=args.get("limit", 12),
            )
        if fn == "personal_steam":
            return self.steam_personal_fn(
                safe_str(args.get("steam_id", "")),
                "final",
                max(1, min(int(args.get("topn", 12)), 20)),
            )
        if fn == "personal_bangumi":
            data = self.bangumi_personal_fn(
                safe_str(args.get("user", "")),
                "final",
                max(1, min(int(args.get("topn", 12)), 20)),
            )
            return {"success": True, "content_type": safe_str(args.get("content_type", "anime")), "data": data}
        return {"success": False, "message": "unknown_tool"}

    def _build_tools(self) -> list[dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "recommend_by_name",
                    "description": "Find a matched item in local DB and return similar recommendations.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "content_type": {"type": "string", "enum": ["anime", "manga", "game"]},
                            "query": {"type": "string"},
                            "topn": {"type": "integer"},
                        },
                        "required": ["content_type", "query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search_items",
                    "description": "Search candidate items in local DB.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "content_type": {"type": "string", "enum": ["anime", "manga", "game"]},
                            "query": {"type": "string"},
                            "limit": {"type": "integer"},
                        },
                        "required": ["content_type", "query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "personal_steam",
                    "description": "Get personalized game recommendations by Steam64 ID.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "steam_id": {"type": "string"},
                            "topn": {"type": "integer"},
                        },
                        "required": ["steam_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "personal_bangumi",
                    "description": "Get personalized anime or manga recommendations by Bangumi user.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user": {"type": "string"},
                            "content_type": {"type": "string", "enum": ["anime", "manga"]},
                            "topn": {"type": "integer"},
                        },
                        "required": ["user"],
                    },
                },
            },
        ]

    def _call_openai(self, messages: list[dict], tools: list[dict]) -> dict:
        req = urllib.request.Request(
            url=f"{self.base_url}/chat/completions",
            data=json.dumps(
                {
                    "model": self.model,
                    "messages": messages,
                    "tools": tools,
                    "tool_choice": "auto",
                    "temperature": 0.1,
                }
            ).encode("utf-8"),
            method="POST",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.request_timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")
            raise RuntimeError(f"openai_http_{e.code}: {body[:240]}")
        except Exception as e:
            raise RuntimeError(f"openai_request_failed: {safe_str(e)}")

    def _extract_cards_actions(self, tool_result: dict) -> tuple[list[dict], list[dict]]:
        if not isinstance(tool_result, dict):
            return [], []
        if "regions" in tool_result:
            recs = self._pick_region_items(tool_result.get("regions", {}), 6)
            actions = []
            source_id = safe_str(tool_result.get("source_id"))
            ctype = safe_str(tool_result.get("content_type"))
            source_item = tool_result.get("source_item") or {}
            if source_id and ctype:
                actions.append(
                    {
                        "kind": "load_similar",
                        "content_type": ctype,
                        "source_id": source_id,
                        "source_title": safe_str(source_item.get("name") or source_item.get("title_display")),
                    }
                )
            return recs, actions
        if "personalized" in tool_result:
            block = (tool_result.get("personalized") or {}).get("game") or {}
            return self._pick_region_items(block.get("regions", {}), 6), []
        if "data" in tool_result:
            ctype = safe_str(tool_result.get("content_type", "anime"))
            block = (((tool_result.get("data") or {}).get("personalized") or {}).get(ctype) or {})
            return self._pick_region_items(block.get("regions", {}), 6), []
        if "results" in tool_result:
            return self._to_cards(tool_result.get("results") or [], 1, 6), []
        return [], []

    def _fill_to_six(self, content_type: str, query: str, current: list[dict]) -> list[dict]:
        if len(current) >= 6:
            return current[:6]
        backup = self._tool_search_items(content_type, query, 8).get("results") or []
        merged = self._merge_cards(current, backup, 6)
        if len(merged) >= 6:
            return merged
        broad_q = "anime" if content_type == "anime" else ("manga" if content_type == "manga" else "game")
        backup2 = self._tool_search_items(content_type, broad_q, 8).get("results") or []
        return self._merge_cards(merged, backup2, 6)

    def _local_fallback(self, user_text: str) -> tuple[list[dict], list[dict]]:
        ctype = self._infer_content_type_v2(user_text)
        query = self._extract_keyword_v2(user_text)
        if not query:
            return [], []
        rec_result = self._tool_recommend_by_name(ctype, query, 6)
        recs, actions = self._extract_cards_actions(rec_result)
        recs = self._fill_to_six(ctype, query, recs)
        if recs:
            return recs, actions
        search_cards = self._to_cards(self._tool_search_items(ctype, query, 12).get("results") or [], 1, 6)
        search_cards = self._fill_to_six(ctype, query, search_cards)
        return search_cards, []

    @staticmethod
    def _build_local_reply(actions: list[dict], query: str, rec_count: int) -> str:
        title = safe_str(((actions or [{}])[0] or {}).get("source_title"))
        if title:
            return f"已找到《{title}》，先给你 Top {rec_count} 条推荐。"
        if query:
            return f"已根据“{query}”在本地库完成匹配。"
        return ""

    @staticmethod
    def _should_use_local_fastpath(user_text: str) -> bool:
        text = safe_str(user_text).strip()
        if not text:
            return False
        lower = text.lower()
        if any(k in text for k in ("为什么", "原理", "分析", "解释", "对比", "流程", "步骤", "如何实现")) \
            or any(k in lower for k in ("why", "how", "explain", "analysis", "compare", "principle", "workflow")):
            return False
        if OpenAIRecommendationAgent._is_direct_recommend_intent_v2(text):
            return True
        fast_markers = (
            "想看",
            "想玩",
            "推荐",
            "类似",
            "相似",
            "心情",
            "轻松",
            "治愈",
            "随机",
            "个性推荐",
            "steam",
            "bangumi",
            "anime",
            "manga",
            "game",
        )
        return len(text) <= 100 and any(k in lower or k in text for k in fast_markers)

    def chat(self, message: str) -> dict:
        if not self.is_enabled:
            return {
                "success": False,
                "message": "openai_api_key_missing",
                "reply": "",
                "recommendations": [],
                "actions": [],
                "engine": "openai",
            }

        user_text = safe_str(message).strip()
        if not user_text:
            return {"success": True, "reply": "", "recommendations": [], "actions": [], "engine": "openai"}

        cache_key = user_text.lower()
        cached = self._chat_cache.get(cache_key)
        if cached:
            return {**cached, "engine": "openai_cache"}

        if self._should_use_local_fastpath(user_text):
            recs, actions = self._local_fallback(user_text)
            if recs:
                out = {
                    "success": True,
                    "reply": self._build_local_reply(actions, self._extract_keyword_v2(user_text), len(recs)),
                    "recommendations": recs,
                    "actions": actions,
                    "engine": "openai_fastpath",
                }
                self._chat_cache[cache_key] = out
                return out

        tools = self._build_tools()
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an ACG recommender assistant. You must use tools for retrieval. "
                    "For recommendation intent, call recommend_by_name or search_items at least once. "
                    "Keep output concise."
                ),
            },
            {"role": "user", "content": user_text},
        ]

        last_tool: dict = {}
        inferred_type = self._infer_content_type_v2(user_text)
        inferred_query = self._extract_keyword_v2(user_text)

        try:
            for _ in range(2):
                response = self._call_openai(messages, tools)
                choice = ((response.get("choices") or [{}])[0] or {}).get("message") or {}
                tool_calls = choice.get("tool_calls") or []
                assistant_msg = {"role": "assistant"}
                content = safe_str(choice.get("content"))
                if content:
                    assistant_msg["content"] = content
                if tool_calls:
                    assistant_msg["tool_calls"] = tool_calls
                messages.append(assistant_msg)
                if not tool_calls:
                    break
                for call in tool_calls:
                    fn = ((call or {}).get("function") or {}).get("name")
                    raw_args = ((call or {}).get("function") or {}).get("arguments") or "{}"
                    try:
                        args = json.loads(raw_args)
                    except Exception:
                        args = {}
                    result = self._dispatch_tool(fn, args)
                    if result.get("success"):
                        last_tool = result
                    if fn in ("recommend_by_name", "search_items"):
                        inferred_type = safe_str(args.get("content_type", inferred_type)).lower() or inferred_type
                        inferred_query = safe_str(args.get("query", inferred_query)) or inferred_query
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": safe_str(call.get("id")),
                            "content": json.dumps(result, ensure_ascii=False),
                        }
                    )
        except Exception:
            recs, actions = self._local_fallback(user_text)
            out = {
                "success": True,
                "reply": self._build_local_reply(actions, inferred_query, len(recs)),
                "recommendations": recs,
                "actions": actions,
                "engine": "openai",
            }
            self._chat_cache[cache_key] = out
            return out

        recs, actions = self._extract_cards_actions(last_tool)
        recs = self._fill_to_six(inferred_type, inferred_query, recs)
        if not recs:
            recs, actions = self._local_fallback(user_text)
        out = {
            "success": True,
            "reply": self._build_local_reply(actions, inferred_query, len(recs)),
            "recommendations": recs,
            "actions": actions,
            "engine": "openai",
        }
        self._chat_cache[cache_key] = out
        return out

