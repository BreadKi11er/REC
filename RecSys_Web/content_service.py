from __future__ import annotations

import copy
import math
import os
import random
import re
import threading
import unicodedata
from difflib import SequenceMatcher
from typing import Any, Dict, List

import pandas as pd

from config import (
    ANIME_ASSETS_PATH,
    ANIME_CREATOR_PATH,
    ANIME_MASTER_PATH,
    ANIME_RECOMMEND_FILES,
    ANIME_SCORE_PATH,
    BASE_DIR,
    GAME_META_PATH,
    GAME_PROFILE_PATH,
    GAME_RECOMMEND_FILES,
    MANGA_ASSETS_PATH,
    MANGA_BASE_PATH,
    MANGA_MASTER_PATH,
    MANGA_RECOMMEND_FILES,
    MANGA_SCORE_PATH,
    REGION_ORDER,
    SEARCH_LIMIT_DEFAULT,
    SEARCH_LIMIT_MAX,
    SUGGEST_LIMIT_DEFAULT,
    SUGGEST_LIMIT_MAX,
    TOPN_DEFAULT,
    TOPN_MAX,
)
from translation_service import TranslationService
from utils import (
    clean_description,
    clamp_limit,
    extract_year,
    first_nonempty,
    normalize_anime_uid,
    normalize_app_id,
    normalize_df_columns,
    normalize_list_text,
    normalize_manga_uid,
    normalize_query,
    prefixed_manga_uid,
    read_csv_local,
    safe_float,
    safe_int,
    safe_str,
)


class ACGContentService:
    def __init__(self):
        self.translation = TranslationService()
        self.search_roots = [BASE_DIR, ".", "./data"]

        self._loaded = False
        self._load_lock = threading.Lock()

        # game
        self.game_recommend_cache: Dict[str, pd.DataFrame] = {}
        self.meta_by_app: Dict[str, dict] = {}
        self.profile_by_app: Dict[str, dict] = {}
        self.game_search_entries: List[dict] = []
        self.game_entry_map: Dict[str, dict] = {}
        self.game_alias_index: Dict[str, List[str]] = {}

        # anime
        self.anime_recommend_cache: Dict[str, pd.DataFrame] = {}
        self.anime_by_uid: Dict[str, dict] = {}
        self.anime_assets_by_uid: Dict[str, dict] = {}
        self.anime_final_by_uid: Dict[str, dict] = {}
        self.anime_search_entries: List[dict] = []
        self.anime_entry_map: Dict[str, dict] = {}
        self.anime_alias_index: Dict[str, List[str]] = {}

        # manga
        self.manga_recommend_cache: Dict[str, pd.DataFrame] = {}
        self.manga_by_uid: Dict[str, dict] = {}
        self.manga_assets_by_uid: Dict[str, dict] = {}
        self.manga_final_by_uid: Dict[str, dict] = {}
        self.manga_search_entries: List[dict] = []
        self.manga_entry_map: Dict[str, dict] = {}
        self.manga_alias_index: Dict[str, List[str]] = {}

        # translated meta cache锛堥伩鍏嶉噸澶嶇炕璇戯級
        self._game_meta_cache: Dict[str, dict] = {}
        self._anime_meta_cache: Dict[str, dict] = {}
        self._manga_meta_cache: Dict[str, dict] = {}
        self._recommend_result_cache_lock = threading.Lock()
        self._game_recommend_result_cache: Dict[tuple, dict] = {}
        self._anime_recommend_result_cache: Dict[tuple, dict] = {}
        self._manga_recommend_result_cache: Dict[tuple, dict] = {}
        self.distribution_cache: Dict[str, List[dict]] = {"anime": [], "manga": [], "game": []}
        self.flow_tag_option_cache: Dict[str, List[dict]] = {"anime": [], "manga": [], "game": []}
        self.game_recommend_source_ids: set[str] = set()
        self.anime_recommend_source_ids: set[str] = set()
        self.manga_recommend_source_ids: set[str] = set()
        self.game_recommend_source_ids_by_model: Dict[str, set[str]] = {}
        self.anime_recommend_source_ids_by_model: Dict[str, set[str]] = {}
        self.manga_recommend_source_ids_by_model: Dict[str, set[str]] = {}
        self.translation_short_chars = max(120, safe_int(os.environ.get("TRANSLATION_SHORT_MAX_CHARS", "220"), 220))
        self.translation_long_chars = max(self.translation_short_chars, safe_int(os.environ.get("TRANSLATION_LONG_MAX_CHARS", "520"), 520))

    @staticmethod
    def _normalize_image_url(*candidates) -> str:
        url = first_nonempty(*candidates)
        if url.startswith("//"):
            return f"https:{url}"
        return url

    @staticmethod
    def _contains_japanese_kana(text: str) -> bool:
        s = safe_str(text).strip()
        if not s:
            return False
        return bool(re.search(r"[\u3040-\u30ff\u31f0-\u31ff]", s))

    @staticmethod
    def _is_mostly_chinese_text(text: str) -> bool:
        s = safe_str(text).strip()
        if not s:
            return False
        if ACGContentService._contains_japanese_kana(s):
            return False
        cjk = len(re.findall(r"[\u4e00-\u9fff]", s))
        compact_len = len(re.sub(r"\s+", "", s))
        return cjk >= max(1, compact_len // 8)

    def _prefer_local_zh_or_translate(self, zh_candidate: str, raw_text: str, max_translate_chars: int | None = None) -> str:
        if max_translate_chars is None:
            max_translate_chars = self.translation_short_chars
        zh_val = safe_str(zh_candidate).strip()
        if zh_val and self._is_mostly_chinese_text(zh_val):
            return zh_val
        raw_val = safe_str(raw_text).strip()
        if not raw_val:
            raw_val = zh_val
            if not raw_val:
                return ""
        if self._is_mostly_chinese_text(raw_val):
            return raw_val
        if len(raw_val) > max_translate_chars:
            raw_val = raw_val[:max_translate_chars].rstrip() + " ..."
        translated = safe_str(self.translate_field(raw_val)).strip()
        if translated and translated != raw_val and self._is_mostly_chinese_text(translated):
            return translated
        return zh_val or translated or raw_val

    @staticmethod
    def _merge_zh_source(*sources: str) -> str:
        normalized = [safe_str(x).strip().lower() for x in sources if safe_str(x).strip()]
        if not normalized:
            return "raw"
        has_api = any(x == "translation_api" for x in normalized)
        has_partial = any(x == "translation_partial" for x in normalized)
        has_failed = any(x == "translation_failed" for x in normalized)
        has_raw = any(x == "raw" for x in normalized)

        if has_partial:
            return "translation_partial"
        if has_api and not has_failed and not has_raw:
            return "translation_api"
        if has_api:
            return "translation_partial"
        if has_failed:
            return "translation_failed"
        return "raw"

    def _normalize_zh_source_by_text(self, text: str, source: str) -> str:
        src = safe_str(source).strip().lower() or "raw"
        if src not in {"raw", "translation_api", "translation_partial", "translation_failed"}:
            src = "raw"
        if src == "raw":
            return "raw"

        content = safe_str(text).strip()
        if not content:
            return "translation_failed"
        if self._is_mostly_chinese_text(content):
            return "translation_api" if src == "translation_api" else "translation_partial"
        if re.search(r"[\u4e00-\u9fff]", content):
            return "translation_partial"
        return "translation_failed"

    @staticmethod
    def _extract_numeric_subject_id(*values) -> str:
        for raw in values:
            text = safe_str(raw).strip()
            if not text:
                continue
            m = re.search(r"(\d+)", text)
            if m:
                return m.group(1)
        return ""

    def _bangumi_subject_url(self, *subject_id_values) -> str:
        sid = self._extract_numeric_subject_id(*subject_id_values)
        if not sid:
            return ""
        return f"https://bgm.tv/subject/{sid}"

    @staticmethod
    def _should_refresh_meta(cache_item: dict | None) -> bool:
        if not isinstance(cache_item, dict):
            return True
        src = safe_str(cache_item.get("zh_display_source", "")).strip().lower()
        return src in {"translation_failed", "translation_partial"}

    def _prefer_local_zh_or_translate_with_source(
        self, zh_candidate: str, raw_text: str, max_translate_chars: int | None = None
    ) -> tuple[str, str]:
        if max_translate_chars is None:
            max_translate_chars = self.translation_short_chars
        zh_val = safe_str(zh_candidate).strip()
        if zh_val and self._is_mostly_chinese_text(zh_val):
            return zh_val, "raw"
        raw_val = safe_str(raw_text).strip()
        if not raw_val:
            raw_val = zh_val
            if not raw_val:
                return "", "raw"
        if self._is_mostly_chinese_text(raw_val):
            return raw_val, "raw"
        if len(raw_val) > max_translate_chars:
            raw_val = raw_val[:max_translate_chars].rstrip() + " ..."

        translated = safe_str(self.translate_field(raw_val)).strip()
        if translated and translated != raw_val and self._is_mostly_chinese_text(translated):
            return translated, "translation_api"
        if zh_val:
            return zh_val, "raw"
        if translated and translated != raw_val:
            return translated, self._normalize_zh_source_by_text(translated, "translation_api")
        return raw_val, "translation_failed"

    def _translate_tag_like_text(self, text: str) -> str:
        """
        Translate pipe-delimited tag text item-by-item so tokens like
        'action | adventure | comedy' can be translated to Chinese.
        """
        src = safe_str(text).strip()
        if not src:
            return ""
        parts = [safe_str(x).strip() for x in src.split("|")]
        if len(parts) <= 1:
            return self._prefer_local_zh_or_translate("", src, max_translate_chars=200)
        out = []
        for p in parts:
            if not p:
                continue
            if self._is_mostly_chinese_text(p):
                out.append(p)
            else:
                local_mapped = safe_str(self.translation.translate_tag_token(p)).strip()
                if local_mapped and local_mapped != p and self._is_mostly_chinese_text(local_mapped):
                    out.append(local_mapped)
                else:
                    out.append(self.translate_field(p))
        return " | ".join([x for x in out if safe_str(x).strip()])

    def _translate_tag_like_text_with_source(self, text: str) -> tuple[str, str]:
        src = safe_str(text).strip()
        if not src:
            return "", "raw"
        parts = [safe_str(x).strip() for x in src.split("|")]
        if len(parts) <= 1:
            return self._prefer_local_zh_or_translate_with_source("", src, max_translate_chars=200)

        out = []
        has_api = False
        for p in parts:
            if not p:
                continue
            if self._is_mostly_chinese_text(p):
                out.append(p)
                continue
            local_mapped = safe_str(self.translation.translate_tag_token(p)).strip()
            if local_mapped and local_mapped != p and self._is_mostly_chinese_text(local_mapped):
                out.append(local_mapped)
                continue

            translated = safe_str(self.translate_field(p)).strip()
            if translated and translated != p and self._is_mostly_chinese_text(translated):
                has_api = True
                out.append(translated)
            else:
                out.append(p)

        text_out = " | ".join([x for x in out if safe_str(x).strip()])
        source = "translation_api" if has_api else "raw"
        return text_out, self._normalize_zh_source_by_text(text_out, source)

    # -------------------- lazy load --------------------
    def ensure_loaded(self):
        if self._loaded:
            return

        with self._load_lock:
            if self._loaded:
                return

            print("[ACG] 开始加载游戏/动画/漫画数据...", flush=True)
            self._load_data()
            self._loaded = True
            print("[ACG] 数据加载完成。", flush=True)

    def reload_data(self) -> dict:
        """
        Force reload all recommendation datasets from disk.
        This method is admin-facing and intended for runtime dataset refresh.
        """
        with self._load_lock:
            print("[ACG] 管理端触发数据重载...", flush=True)
            self._loaded = False

            # Clear derived caches so later reads always see fresh data.
            self._game_meta_cache.clear()
            self._anime_meta_cache.clear()
            self._manga_meta_cache.clear()
            with self._recommend_result_cache_lock:
                self._game_recommend_result_cache.clear()
                self._anime_recommend_result_cache.clear()
                self._manga_recommend_result_cache.clear()
            self.distribution_cache = {"anime": [], "manga": [], "game": []}
            self.flow_tag_option_cache = {"anime": [], "manga": [], "game": []}
            self.game_recommend_source_ids_by_model = {}
            self.anime_recommend_source_ids_by_model = {}
            self.manga_recommend_source_ids_by_model = {}

            self._load_data()
            self._loaded = True
            print("[ACG] 管理端数据重载完成。", flush=True)

            return {
                "success": True,
                "game_items": len(self.meta_by_app),
                "anime_items": len(self.anime_by_uid),
                "manga_items": len(self.manga_by_uid),
                "game_models": list(self.game_recommend_cache.keys()),
                "anime_models": list(self.anime_recommend_cache.keys()),
                "manga_models": list(self.manga_recommend_cache.keys()),
            }

    # -------------------- loaders --------------------
    def _load_recommend_file(
        self,
        cache: Dict[str, pd.DataFrame],
        model_name: str,
        path: str,
        source_col: str,
        rec_col: str,
        normalizer,
    ):
        df = read_csv_local(path, self.search_roots, required=True)

        if source_col not in df.columns or rec_col not in df.columns:
            raise KeyError(f"{path} 缺少必要列: {source_col} / {rec_col}")

        df[source_col] = df[source_col].astype(str).apply(normalizer)
        df[rec_col] = df[rec_col].astype(str).apply(normalizer)

        if "region" in df.columns:
            df["region"] = df["region"].astype(str).str.lower().str.strip()

        # Speed up repeated recommendation lookup by source id
        df.set_index(source_col, drop=False, inplace=True)
        cache[model_name] = df

    def _load_data(self):
        def prefer_local_zh_enriched(path: str) -> str:
            raw_path = str(path or "").strip()
            if not raw_path:
                return raw_path
            stem, ext = os.path.splitext(raw_path)
            if ext.lower() != ".csv":
                return raw_path
            enriched_path = f"{stem}_zh_enriched{ext}"
            if os.path.isfile(enriched_path):
                return enriched_path
            return raw_path

        # -------------------- game --------------------
        print("[ACG] 加载游戏推荐文件...", flush=True)
        self.game_recommend_cache.clear()
        for model_name, path in GAME_RECOMMEND_FILES.items():
            self._load_recommend_file(
                self.game_recommend_cache,
                model_name,
                path,
                "source_app_id",
                "rec_app_id",
                normalize_app_id,
            )
        self.game_recommend_source_ids = set()
        self.game_recommend_source_ids_by_model = {}
        for model_name, df in self.game_recommend_cache.items():
            model_ids: set[str] = set()
            if "source_app_id" in df.columns:
                model_ids = {normalize_app_id(x) for x in df["source_app_id"].astype(str).tolist()}
                model_ids = {x for x in model_ids if x}
            self.game_recommend_source_ids_by_model[str(model_name)] = model_ids
            self.game_recommend_source_ids.update(model_ids)

        print("[ACG] 加载游戏元数据...", flush=True)
        meta_df = read_csv_local(GAME_META_PATH, self.search_roots, required=True)
        profile_df = read_csv_local(GAME_PROFILE_PATH, self.search_roots, required=True)

        meta_df["app_id"] = meta_df["app_id"].astype(str).apply(normalize_app_id)
        profile_df["app_id"] = profile_df["app_id"].astype(str).apply(normalize_app_id)

        # Optional local Chinese enrichment table (preferred over runtime translation when available).
        game_zh_path = os.path.join(BASE_DIR, "steam_games_meta_zh_enriched.csv")
        zh_df = read_csv_local(game_zh_path, self.search_roots, required=False)
        if zh_df is not None and len(zh_df) > 0 and "app_id" in zh_df.columns:
            zh_df["app_id"] = zh_df["app_id"].astype(str).apply(normalize_app_id)
            zh_df.drop_duplicates(subset=["app_id"], keep="last", inplace=True)
            keep_cols = [
                "app_id",
                "name_zh",
                "short_description_zh",
                "about_the_game_zh",
                "genres_zh",
                "categories_zh",
                "developers_zh",
                "publishers_zh",
            ]
            keep_cols = [c for c in keep_cols if c in zh_df.columns]
            if len(keep_cols) > 1:
                meta_df = meta_df.merge(zh_df[keep_cols], on="app_id", how="left")

        meta_df.drop_duplicates(subset=["app_id"], keep="last", inplace=True)
        profile_df.drop_duplicates(subset=["app_id"], keep="last", inplace=True)

        # 娉ㄦ剰锛氬師鍦版洿鏂帮紝閬垮厤澶栭儴寮曠敤澶辨晥
        self.meta_by_app.clear()
        self.meta_by_app.update({row["app_id"]: row.to_dict() for _, row in meta_df.iterrows()})

        self.profile_by_app.clear()
        self.profile_by_app.update({row["app_id"]: row.to_dict() for _, row in profile_df.iterrows()})

        # -------------------- anime --------------------
        print("[ACG] 加载动画推荐文件...", flush=True)
        self.anime_recommend_cache.clear()
        for model_name, path in ANIME_RECOMMEND_FILES.items():
            self._load_recommend_file(
                self.anime_recommend_cache,
                model_name,
                path,
                "source_anime_uid",
                "rec_anime_uid",
                normalize_anime_uid,
            )
        self.anime_recommend_source_ids = set()
        self.anime_recommend_source_ids_by_model = {}
        for model_name, df in self.anime_recommend_cache.items():
            model_ids: set[str] = set()
            if "source_anime_uid" in df.columns:
                model_ids = {normalize_anime_uid(x) for x in df["source_anime_uid"].astype(str).tolist()}
                model_ids = {x for x in model_ids if x}
            self.anime_recommend_source_ids_by_model[str(model_name)] = model_ids
            self.anime_recommend_source_ids.update(model_ids)

        print("[ACG] 加载动画元数据...", flush=True)
        anime_score_df = read_csv_local(ANIME_SCORE_PATH, self.search_roots, required=True)
        anime_creator_df = read_csv_local(ANIME_CREATOR_PATH, self.search_roots, required=True)
        anime_assets_path = prefer_local_zh_enriched(ANIME_ASSETS_PATH)
        anime_master_path = prefer_local_zh_enriched(ANIME_MASTER_PATH)
        anime_assets_df = read_csv_local(anime_assets_path, self.search_roots, required=True)
        anime_final_df = read_csv_local(anime_master_path, self.search_roots, required=False)

        anime_score_df["anime_uid"] = anime_score_df["anime_uid"].astype(str).apply(normalize_anime_uid)
        anime_creator_df["anime_uid"] = anime_creator_df["anime_uid"].astype(str).apply(normalize_anime_uid)
        anime_assets_df["anime_uid"] = anime_assets_df["anime_uid"].astype(str).apply(normalize_anime_uid)

        anime_score_df.drop_duplicates(subset=["anime_uid"], keep="last", inplace=True)
        anime_creator_df.drop_duplicates(subset=["anime_uid"], keep="last", inplace=True)
        anime_assets_df.drop_duplicates(subset=["anime_uid"], keep="last", inplace=True)

        self.anime_assets_by_uid.clear()
        self.anime_assets_by_uid.update({
            row["anime_uid"]: row.to_dict() for _, row in anime_assets_df.iterrows()
        })

        anime_merged = anime_score_df.merge(
            anime_creator_df,
            on="anime_uid",
            how="outer",
            suffixes=("_score", "_creator"),
        )
        self.anime_by_uid.clear()
        self.anime_by_uid.update({
            row["anime_uid"]: row.to_dict() for _, row in anime_merged.iterrows()
        })

        self.anime_final_by_uid.clear()
        if anime_final_df is not None and len(anime_final_df) > 0:
            anime_final_df = normalize_df_columns(anime_final_df)
            for _, row in anime_final_df.iterrows():
                row_dict = row.to_dict()
                candidate_uids = [
                    first_nonempty(
                        row_dict.get("myanimelist_id"),
                        row_dict.get("mal_id"),
                        row_dict.get("anime_uid"),
                    ),
                    first_nonempty(row_dict.get("bangumi_id")),
                ]
                for uid in candidate_uids:
                    uid = normalize_anime_uid(uid)
                    if uid:
                        self.anime_final_by_uid[uid] = row_dict

        # -------------------- manga --------------------
        print("[ACG] 加载漫画推荐文件...", flush=True)
        self.manga_recommend_cache.clear()
        for model_name, path in MANGA_RECOMMEND_FILES.items():
            self._load_recommend_file(
                self.manga_recommend_cache,
                model_name,
                path,
                "source_manga_uid",
                "rec_manga_uid",
                normalize_manga_uid,
            )
        self.manga_recommend_source_ids = set()
        self.manga_recommend_source_ids_by_model = {}
        for model_name, df in self.manga_recommend_cache.items():
            model_ids: set[str] = set()
            if "source_manga_uid" in df.columns:
                model_ids = {normalize_manga_uid(x) for x in df["source_manga_uid"].astype(str).tolist()}
                model_ids = {x for x in model_ids if x}
            self.manga_recommend_source_ids_by_model[str(model_name)] = model_ids
            self.manga_recommend_source_ids.update(model_ids)

        print("[ACG] 加载漫画元数据...", flush=True)
        manga_score_df = read_csv_local(MANGA_SCORE_PATH, self.search_roots, required=True)
        manga_base_df = read_csv_local(MANGA_BASE_PATH, self.search_roots, required=True)
        manga_assets_path = prefer_local_zh_enriched(MANGA_ASSETS_PATH)
        manga_master_path = prefer_local_zh_enriched(MANGA_MASTER_PATH)
        manga_assets_df = read_csv_local(manga_assets_path, self.search_roots, required=True)
        manga_final_df = read_csv_local(manga_master_path, self.search_roots, required=False)

        manga_score_df["manga_uid"] = manga_score_df["manga_uid"].astype(str).apply(normalize_manga_uid)
        manga_base_df["manga_uid"] = manga_base_df["manga_uid"].astype(str).apply(normalize_manga_uid)
        manga_assets_df["manga_uid"] = manga_assets_df["manga_uid"].astype(str).apply(normalize_manga_uid)

        manga_score_df.drop_duplicates(subset=["manga_uid"], keep="last", inplace=True)
        manga_base_df.drop_duplicates(subset=["manga_uid"], keep="last", inplace=True)
        manga_assets_df.drop_duplicates(subset=["manga_uid"], keep="last", inplace=True)

        self.manga_assets_by_uid.clear()
        self.manga_assets_by_uid.update({
            row["manga_uid"]: row.to_dict() for _, row in manga_assets_df.iterrows()
        })

        manga_merged = manga_score_df.merge(
            manga_base_df,
            on="manga_uid",
            how="outer",
            suffixes=("_score", "_base"),
        )
        self.manga_by_uid.clear()
        self.manga_by_uid.update({
            row["manga_uid"]: row.to_dict() for _, row in manga_merged.iterrows()
        })

        self.manga_final_by_uid.clear()
        if manga_final_df is not None and len(manga_final_df) > 0:
            manga_final_df = normalize_df_columns(manga_final_df)
            for _, row in manga_final_df.iterrows():
                row_dict = row.to_dict()

                bgm_val = first_nonempty(row_dict.get("bgm_id"))
                if bgm_val:
                    self.manga_final_by_uid[prefixed_manga_uid("bgm", bgm_val)] = row_dict

                mal_val = first_nonempty(row_dict.get("mal_id"))
                if mal_val:
                    self.manga_final_by_uid[prefixed_manga_uid("mal", mal_val)] = row_dict

                direct_uid = first_nonempty(row_dict.get("manga_uid"))
                if direct_uid:
                    self.manga_final_by_uid[normalize_manga_uid(direct_uid)] = row_dict

        # -------------------- search index --------------------
        print("[ACG] 构建搜索索引...", flush=True)
        self._build_search_indices()
        with self._recommend_result_cache_lock:
            self._game_recommend_result_cache.clear()
            self._anime_recommend_result_cache.clear()
            self._manga_recommend_result_cache.clear()
        self.flow_tag_option_cache = {"anime": [], "manga": [], "game": []}

    def _build_search_indices(self):
        self.game_search_entries = []
        self.game_entry_map = {}
        self.game_alias_index = {}
        for app_id in sorted(self.meta_by_app.keys(), key=lambda x: safe_str(x)):
            if self.game_recommend_source_ids and app_id not in self.game_recommend_source_ids:
                continue
            meta = self.meta_by_app.get(app_id, {})
            profile = self.profile_by_app.get(app_id, {})
            text_pool = " ".join(
                [
                    safe_str(meta.get("name")),
                    safe_str(meta.get("short_description")),
                    safe_str(meta.get("genres")),
                    safe_str(meta.get("categories")),
                    safe_str(meta.get("developers")),
                    safe_str(meta.get("publishers")),
                    safe_str(profile.get("app_name")),
                ]
            ).lower()
            aliases = [
                safe_str(meta.get("name")),
                safe_str(profile.get("app_name")),
                safe_str(meta.get("name_cn")),
                safe_str(meta.get("name_en")),
                safe_str(meta.get("name_jp")),
            ]
            title = safe_str(meta.get("name", profile.get("app_name", "")))
            self.game_search_entries.append(
                {
                    "app_id": app_id,
                    "name": title,
                    "score_hint": safe_float(profile.get("coverage_score", 0.0)),
                    "aliases": aliases,
                    "search_text": text_pool,
                    "search_text_norm": self._normalize_search_text(text_pool),
                    "search_text_compact": self._compact_search_text(text_pool),
                    "title_norm": self._normalize_search_text(title),
                    "aliases_norm": [self._normalize_search_text(x) for x in aliases if safe_str(x)],
                }
            )
        self.game_entry_map = {safe_str(x.get("app_id")): x for x in self.game_search_entries}
        for item in self.game_search_entries:
            item_id = safe_str(item.get("app_id"))
            self._register_alias(self.game_alias_index, item.get("name"), item_id)
            for a in (item.get("aliases") or []):
                self._register_alias(self.game_alias_index, a, item_id)

        self.anime_search_entries = []
        self.anime_entry_map = {}
        self.anime_alias_index = {}
        all_anime_uids = sorted(
            set(self.anime_by_uid.keys()) | set(self.anime_assets_by_uid.keys()) | set(self.anime_final_by_uid.keys()),
            key=lambda x: safe_str(x),
        )
        for anime_uid in all_anime_uids:
            if self.anime_recommend_source_ids and anime_uid not in self.anime_recommend_source_ids:
                continue
            row = self.anime_by_uid.get(anime_uid, {})
            asset = self.anime_assets_by_uid.get(anime_uid, {})
            final_info = self.anime_final_by_uid.get(anime_uid, {})
            anime_aliases = [
                safe_str(final_info.get("Chinese_title")),
                safe_str(final_info.get("中文名[CN]")),
                safe_str(final_info.get("bangumi_title_cn")),
                safe_str(final_info.get("title")),
                safe_str(final_info.get("英文名[EN]")),
                safe_str(final_info.get("日文名[JP]")),
                safe_str(final_info.get("罗马音[JPTR]")),
                safe_str(final_info.get("title_en")),
                safe_str(final_info.get("title_jp")),
                safe_str(final_info.get("english_title")),
                safe_str(final_info.get("japanese_title")),
                safe_str(final_info.get("romaji_title")),
                safe_str(final_info.get("name_en")),
                safe_str(final_info.get("name_jp")),
                safe_str(final_info.get("英文名[EN]")),
                safe_str(final_info.get("日文名[JP]")),
                safe_str(final_info.get("鑻辨枃鍚峓EN]")),
                safe_str(final_info.get("鏃ユ枃鍚峓JP]")),
                safe_str(row.get("title_display_score")),
                safe_str(row.get("title_display_creator")),
                safe_str(row.get("title_display")),
                safe_str(asset.get("title_display")),
            ]
            title = first_nonempty(
                *anime_aliases,
                final_info.get("中文名[CN]"),
                final_info.get("涓枃鍚峓CN]"),
            )
            text_pool = " ".join(
                [
                    *anime_aliases,
                    safe_str(final_info.get("description")),
                    safe_str(final_info.get("bangumi_summary")),
                    safe_str(final_info.get("bgm_summary")),
                    safe_str(final_info.get("mal_description")),
                    safe_str(row.get("theme_text")),
                    safe_str(row.get("creator_text")),
                    safe_str(final_info.get("Genre")),
                    safe_str(final_info.get("Genres")),
                    safe_str(final_info.get("Themes")),
                    safe_str(final_info.get("制作公司")),
                    safe_str(final_info.get("鍒朵綔鍏徃")),
                    safe_str(final_info.get("Studios")),
                ]
            ).lower()
            self.anime_search_entries.append(
                {
                    "anime_uid": anime_uid,
                    "title_display": title,
                    "score_hint": safe_float(row.get("quality_score", 0.0)),
                    "aliases": anime_aliases,
                    "search_text": text_pool,
                    "search_text_norm": self._normalize_search_text(text_pool),
                    "search_text_compact": self._compact_search_text(text_pool),
                    "title_norm": self._normalize_search_text(title),
                    "aliases_norm": [self._normalize_search_text(x) for x in anime_aliases if safe_str(x)],
                }
            )
        self.anime_entry_map = {safe_str(x.get("anime_uid")): x for x in self.anime_search_entries}
        for item in self.anime_search_entries:
            item_id = safe_str(item.get("anime_uid"))
            self._register_alias(self.anime_alias_index, item.get("title_display"), item_id)
            for a in (item.get("aliases") or []):
                self._register_alias(self.anime_alias_index, a, item_id)

        self.manga_search_entries = []
        self.manga_entry_map = {}
        self.manga_alias_index = {}
        all_manga_uids = sorted(
            set(self.manga_by_uid.keys()) | set(self.manga_assets_by_uid.keys()) | set(self.manga_final_by_uid.keys()),
            key=lambda x: safe_str(x),
        )
        for manga_uid in all_manga_uids:
            if self.manga_recommend_source_ids and manga_uid not in self.manga_recommend_source_ids:
                continue
            row = self.manga_by_uid.get(manga_uid, {})
            asset = self.manga_assets_by_uid.get(manga_uid, {})
            final_info = self.manga_final_by_uid.get(manga_uid, {})
            title = first_nonempty(
                final_info.get("bgm_title_cn"),
                final_info.get("cs_title"),
                final_info.get("mal_title_en"),
                final_info.get("bgm_title_jp"),
                final_info.get("mal_title_jp"),
                row.get("title_display_score"),
                row.get("title_display_base"),
                row.get("title_display"),
                asset.get("title_display"),
            )
            text_pool = " ".join(
                [
                    safe_str(title),
                    safe_str(final_info.get("bgm_summary")),
                    safe_str(final_info.get("mal_description")),
                    safe_str(final_info.get("mal_background")),
                    safe_str(final_info.get("bgm_authors")),
                    safe_str(final_info.get("mal_authors")),
                    safe_str(final_info.get("bgm_tags")),
                    safe_str(final_info.get("bgm_genres")),
                    safe_str(final_info.get("cs_genres")),
                    safe_str(final_info.get("mal_genres")),
                    safe_str(asset.get("tags_text")),
                    safe_str(asset.get("genres_text")),
                    safe_str(asset.get("authors_text")),
                ]
            ).lower()
            self.manga_search_entries.append(
                {
                    "manga_uid": manga_uid,
                    "title_display": title,
                    "score_hint": safe_float(row.get("quality_score", 0.0)),
                    "aliases": [
                        safe_str(final_info.get("bgm_title_cn")),
                        safe_str(final_info.get("cs_title")),
                        safe_str(final_info.get("mal_title_en")),
                        safe_str(final_info.get("bgm_title_jp")),
                        safe_str(final_info.get("mal_title_jp")),
                        safe_str(row.get("title_display_score")),
                        safe_str(row.get("title_display_base")),
                        safe_str(row.get("title_display")),
                        safe_str(asset.get("title_display")),
                    ],
                    "search_text": text_pool,
                    "search_text_norm": self._normalize_search_text(text_pool),
                    "search_text_compact": self._compact_search_text(text_pool),
                    "title_norm": self._normalize_search_text(title),
                    "aliases_norm": [
                        self._normalize_search_text(x)
                        for x in [
                            safe_str(final_info.get("bgm_title_cn")),
                            safe_str(final_info.get("cs_title")),
                            safe_str(final_info.get("mal_title_en")),
                            safe_str(final_info.get("bgm_title_jp")),
                            safe_str(final_info.get("mal_title_jp")),
                            safe_str(row.get("title_display_score")),
                            safe_str(row.get("title_display_base")),
                            safe_str(row.get("title_display")),
                            safe_str(asset.get("title_display")),
                        ]
                        if safe_str(x)
                    ],
                }
            )
        self.manga_entry_map = {safe_str(x.get("manga_uid")): x for x in self.manga_search_entries}
        for item in self.manga_search_entries:
            item_id = safe_str(item.get("manga_uid"))
            self._register_alias(self.manga_alias_index, item.get("title_display"), item_id)
            for a in (item.get("aliases") or []):
                self._register_alias(self.manga_alias_index, a, item_id)

    # -------------------- translate --------------------
    def translate_field(self, text: str) -> str:
        return self.translation.translate(text)

    # -------------------- search --------------------
    @staticmethod
    def _normalize_search_text(text: str) -> str:
        value = normalize_query(text)
        if not value:
            return ""
        value = unicodedata.normalize("NFKC", value)
        value = value.lower().strip()
        value = re.sub(r"[\W_]+", " ", value, flags=re.UNICODE)
        value = re.sub(r"\s+", " ", value).strip()
        return value

    @staticmethod
    def _compact_search_text(text: str) -> str:
        return re.sub(r"\s+", "", ACGContentService._normalize_search_text(text))

    @staticmethod
    def _register_alias(alias_index: Dict[str, List[str]], alias: str, item_id: str):
        key = ACGContentService._normalize_search_text(alias)
        if not key or not item_id:
            return
        bucket = alias_index.setdefault(key, [])
        if item_id not in bucket:
            bucket.append(item_id)

        compact = ACGContentService._compact_search_text(alias)
        if compact and compact != key:
            bucket2 = alias_index.setdefault(compact, [])
            if item_id not in bucket2:
                bucket2.append(item_id)

    def _fast_alias_hits(self, content_type: str, query: str, limit: int) -> list[dict]:
        q_norm = self._normalize_search_text(query)
        q_compact = self._compact_search_text(query)
        if not q_norm and not q_compact:
            return []

        if content_type == "game":
            alias_index = self.game_alias_index
            entry_map = self.game_entry_map
            key_id = "app_id"
            key_title = "name"
        elif content_type == "manga":
            alias_index = self.manga_alias_index
            entry_map = self.manga_entry_map
            key_id = "manga_uid"
            key_title = "title_display"
        else:
            alias_index = self.anime_alias_index
            entry_map = self.anime_entry_map
            key_id = "anime_uid"
            key_title = "title_display"

        ids = alias_index.get(q_norm, [])
        if not ids and q_compact:
            ids = alias_index.get(q_compact, [])
        if not ids:
            return []

        def _rank_entry(item: dict) -> tuple[float, float, str]:
            title_norm = safe_str(item.get("title_norm")) or self._normalize_search_text(item.get(key_title, ""))
            aliases_norm = item.get("aliases_norm") or []
            exact_alias = any(alias == q_norm for alias in aliases_norm if alias)
            exact_compact = any(self._compact_search_text(alias) == q_compact for alias in aliases_norm if alias and q_compact)
            title_exact = title_norm == q_norm or (q_compact and self._compact_search_text(title_norm) == q_compact)
            priority = 0.0
            if title_exact:
                priority += 3.0
            if exact_alias or exact_compact:
                priority += 2.5
            priority += float(item.get("score_hint", 0.0))
            return (priority, float(item.get("score_hint", 0.0)), safe_str(item.get(key_title, "")))

        ranked_items = []
        for item_id in ids:
            it = entry_map.get(item_id)
            if it:
                ranked_items.append(it)
        ranked_items = sorted(ranked_items, key=_rank_entry, reverse=True)

        out = []
        for it in ranked_items[: max(1, int(limit))]:
            out.append({key_id: safe_str(it.get(key_id)), key_title: it.get(key_title)})
        return out

    def _search_entries(self, entries: List[dict], query: str, key_name: str, title_name: str, default_limit: int, max_limit: int):
        self.ensure_loaded()
        query_norm = self._normalize_search_text(query)
        query_compact = self._compact_search_text(query)
        query_tokens = [tok for tok in query_norm.split(" ") if tok and len(tok) >= 2]
        strict_title_or_alias = len(query_tokens) <= 1 and len(query_norm) <= 8
        limit = clamp_limit(default_limit, default_limit, max_limit)

        if query is not None:
            limit = clamp_limit(max_limit if isinstance(default_limit, str) else default_limit, default_limit, max_limit)

        if not query_norm:
            ranked = sorted(entries, key=lambda x: (-x.get("score_hint", 0), x.get(title_name, "")))[:limit]
        else:
            ranked = []
            for item in entries:
                hay = safe_str(item.get("search_text_norm")) or self._normalize_search_text(item.get("search_text", ""))
                hay_compact = safe_str(item.get("search_text_compact")) or self._compact_search_text(item.get("search_text", ""))
                title_val = safe_str(item.get("title_norm")) or self._normalize_search_text(item.get(title_name, ""))
                alias_vals = item.get("aliases_norm") or [self._normalize_search_text(x) for x in (item.get("aliases") or []) if safe_str(x)]

                bonus = 0.0
                if title_val.startswith(query_norm):
                    bonus = max(bonus, 4.4)
                elif query_norm in title_val:
                    bonus = max(bonus, 4.0)
                if (not strict_title_or_alias) and query_norm in hay:
                    bonus = max(bonus, 2.3)
                if (not strict_title_or_alias) and query_compact and query_compact in hay_compact:
                    bonus = max(bonus, 2.1)

                for alias in alias_vals[:6]:
                    if not alias:
                        continue
                    if query_norm == alias:
                        bonus = max(bonus, 4.5)
                    elif query_norm in alias:
                        bonus = max(bonus, 3.1)
                    elif query_compact and query_compact in self._compact_search_text(alias):
                        bonus = max(bonus, 2.7)
                    elif (not strict_title_or_alias) and len(query_norm) >= 4:
                        fuzzy = SequenceMatcher(None, query_norm, alias).ratio()
                        if fuzzy >= 0.74:
                            bonus = max(bonus, 1.7 + fuzzy)

                if bonus <= 0 and (not strict_title_or_alias):
                    stop_words = {"the", "and", "for", "to", "a", "an", "on", "of", "in", "is", "with"}
                    tokens = [tok for tok in query_tokens if len(tok) >= 3 and tok not in stop_words]
                    hit = sum(1 for tok in tokens if tok in hay)
                    if hit > 0:
                        bonus = max(bonus, 0.55 * hit)

                if bonus <= 0 and (not strict_title_or_alias) and len(query_norm) >= 4:
                    fuzzy_title = SequenceMatcher(None, query_norm, title_val).ratio()
                    if fuzzy_title >= 0.70:
                        bonus = max(bonus, 1.2 + fuzzy_title)

                if bonus <= 0:
                    continue

                title_len_penalty = 0.0
                if strict_title_or_alias:
                    title_len_penalty = min(1.0, abs(len(title_val) - len(query_norm)) * 0.035)
                ranked.append((bonus - title_len_penalty + safe_float(item.get("score_hint", 0.0)) * 0.25, item))
            ranked = [x[1] for x in sorted(ranked, key=lambda t: (-t[0], t[1].get(title_name, "")))[:limit]]

        out = []
        for item in ranked:
            out.append(
                {
                    key_name: item.get(key_name),
                    title_name: item.get(title_name),
                }
            )
        return out

    def _is_recommendable_source(self, content_type: str, item_id: str) -> bool:
        ctype = safe_str(content_type).lower().strip()
        if ctype == "game":
            sid = normalize_app_id(item_id)
            if not sid:
                return False
            if self.game_recommend_source_ids and sid not in self.game_recommend_source_ids:
                return False
            return sid in self.meta_by_app

        if ctype == "anime":
            sid = normalize_anime_uid(item_id)
            if not sid:
                return False
            if self.anime_recommend_source_ids and sid not in self.anime_recommend_source_ids:
                return False
            return sid in self.anime_by_uid or sid in self.anime_assets_by_uid or sid in self.anime_final_by_uid

        if ctype == "manga":
            sid = normalize_manga_uid(item_id)
            if not sid:
                return False
            if self.manga_recommend_source_ids and sid not in self.manga_recommend_source_ids:
                return False
            return sid in self.manga_by_uid or sid in self.manga_assets_by_uid or sid in self.manga_final_by_uid

        return False

    def _dedupe_rows_by_title(self, content_type: str, rows: list[dict]) -> list[dict]:
        if not rows:
            return []
        ctype = safe_str(content_type).lower().strip()
        title_key = "name" if ctype == "game" else "title_display"
        out = []
        seen_titles: set[str] = set()
        for row in rows:
            norm_title = self._normalize_search_text(row.get(title_key))
            if norm_title:
                if norm_title in seen_titles:
                    continue
                seen_titles.add(norm_title)
            out.append(row)
        return out

    def suggest(self, content_type: str, q: str, limit) -> list[dict]:
        self.ensure_loaded()
        content_type = safe_str(content_type).lower()
        limit = clamp_limit(limit, SUGGEST_LIMIT_DEFAULT, SUGGEST_LIMIT_MAX)
        q = normalize_query(q)

        fast_rows = self._fast_alias_hits(content_type, q, limit)
        if fast_rows:
            if content_type == "game":
                out = []
                for r in fast_rows:
                    sid = normalize_app_id(r.get("app_id"))
                    if not self._is_recommendable_source("game", sid):
                        continue
                    out.append({"app_id": sid, "name": r["name"]})
                return self._dedupe_rows_by_title("game", out)[:limit]
            if content_type == "anime":
                out = []
                for r in fast_rows:
                    sid = normalize_anime_uid(r.get("anime_uid"))
                    if not self._is_recommendable_source("anime", sid):
                        continue
                    final_info = self.anime_final_by_uid.get(sid, {})
                    title_raw = first_nonempty(
                        final_info.get("title"),
                        final_info.get("英文名[EN]"),
                        final_info.get("日文名[JP]"),
                        r.get("title_display"),
                    )
                    out.append({"anime_uid": sid, "title_display": r["title_display"], "title_raw": title_raw})
                return self._dedupe_rows_by_title("anime", out)[:limit]
            if content_type == "manga":
                out = []
                for r in fast_rows:
                    sid = normalize_manga_uid(r.get("manga_uid"))
                    if not self._is_recommendable_source("manga", sid):
                        continue
                    final_info = self.manga_final_by_uid.get(sid, {})
                    title_raw = first_nonempty(
                        final_info.get("mal_title_en"),
                        final_info.get("bgm_title_jp"),
                        final_info.get("mal_title_jp"),
                        r.get("title_display"),
                    )
                    out.append({"manga_uid": sid, "title_display": r["title_display"], "title_raw": title_raw})
                return self._dedupe_rows_by_title("manga", out)[:limit]

        if content_type == "game":
            rows = self._search_entries(self.game_search_entries, q, "app_id", "name", limit, SUGGEST_LIMIT_MAX)
            out = []
            for r in rows:
                sid = normalize_app_id(r.get("app_id"))
                if not self._is_recommendable_source("game", sid):
                    continue
                out.append({"app_id": sid, "name": r["name"]})
            return self._dedupe_rows_by_title("game", out)[:limit]

        if content_type == "anime":
            rows = self._search_entries(self.anime_search_entries, q, "anime_uid", "title_display", limit, SUGGEST_LIMIT_MAX)
            out = []
            for r in rows:
                sid = normalize_anime_uid(r.get("anime_uid"))
                if not self._is_recommendable_source("anime", sid):
                    continue
                final_info = self.anime_final_by_uid.get(sid, {})
                title_raw = first_nonempty(
                    final_info.get("title"),
                    final_info.get("英文名[EN]"),
                    final_info.get("日文名[JP]"),
                    r.get("title_display"),
                )
                out.append({"anime_uid": sid, "title_display": r["title_display"], "title_raw": title_raw})
            return self._dedupe_rows_by_title("anime", out)[:limit]

        if content_type == "manga":
            rows = self._search_entries(self.manga_search_entries, q, "manga_uid", "title_display", limit, SUGGEST_LIMIT_MAX)
            out = []
            for r in rows:
                sid = normalize_manga_uid(r.get("manga_uid"))
                if not self._is_recommendable_source("manga", sid):
                    continue
                final_info = self.manga_final_by_uid.get(sid, {})
                title_raw = first_nonempty(
                    final_info.get("mal_title_en"),
                    final_info.get("bgm_title_jp"),
                    final_info.get("mal_title_jp"),
                    r.get("title_display"),
                )
                out.append({"manga_uid": sid, "title_display": r["title_display"], "title_raw": title_raw})
            return self._dedupe_rows_by_title("manga", out)[:limit]

        raise ValueError("unsupported_content_type")

    def search(self, content_type: str, q: str, limit) -> list[dict]:
        self.ensure_loaded()
        content_type = safe_str(content_type).lower()
        limit = clamp_limit(limit, SEARCH_LIMIT_DEFAULT, SEARCH_LIMIT_MAX)
        q = normalize_query(q)
        fast_rows = self._fast_alias_hits(content_type, q, limit)
        if fast_rows:
            rows = fast_rows
        elif content_type == "game":
            rows = self._search_entries(self.game_search_entries, q, "app_id", "name", limit, SEARCH_LIMIT_MAX)
        elif content_type == "anime":
            rows = self._search_entries(self.anime_search_entries, q, "anime_uid", "title_display", limit, SEARCH_LIMIT_MAX)
        elif content_type == "manga":
            rows = self._search_entries(self.manga_search_entries, q, "manga_uid", "title_display", limit, SEARCH_LIMIT_MAX)
        else:
            raise ValueError("unsupported_content_type")

        filtered_rows = []
        if content_type == "game":
            for row in rows:
                sid = normalize_app_id(row.get("app_id"))
                if not self._is_recommendable_source("game", sid):
                    continue
                filtered_rows.append({"app_id": sid, "name": row.get("name")})
            rows = self._dedupe_rows_by_title("game", filtered_rows)[:limit]
        elif content_type == "anime":
            for row in rows:
                sid = normalize_anime_uid(row.get("anime_uid"))
                if not self._is_recommendable_source("anime", sid):
                    continue
                filtered_rows.append({"anime_uid": sid, "title_display": row.get("title_display")})
            rows = self._dedupe_rows_by_title("anime", filtered_rows)[:limit]
        elif content_type == "manga":
            for row in rows:
                sid = normalize_manga_uid(row.get("manga_uid"))
                if not self._is_recommendable_source("manga", sid):
                    continue
                filtered_rows.append({"manga_uid": sid, "title_display": row.get("title_display")})
            rows = self._dedupe_rows_by_title("manga", filtered_rows)[:limit]

        if content_type == "game":
            out = []
            for r in rows:
                app_id = normalize_app_id(r.get("app_id"))
                meta = self.meta_by_app.get(app_id, {})
                profile = self.profile_by_app.get(app_id, {})
                short_desc = clean_description(first_nonempty(meta.get("short_description"), meta.get("about_the_game")))
                short_desc_zh = safe_str(first_nonempty(meta.get("short_description_zh"), meta.get("about_the_game_zh"))).strip()
                genres = normalize_list_text(meta.get("genres", ""))
                genres_zh = normalize_list_text(meta.get("genres_zh", ""))
                zh_source = "raw" if short_desc_zh or genres_zh else "translation_failed"
                out.append(
                    {
                        "app_id": app_id,
                        "name": first_nonempty(meta.get("name"), profile.get("app_name"), r.get("name")),
                        "short_description": short_desc,
                        "short_description_zh": short_desc_zh or short_desc,
                        "short_description_zh_source": "raw" if short_desc_zh else "translation_failed",
                        "genres": genres,
                        "genres_zh": genres_zh or genres,
                        "genres_zh_source": "raw" if genres_zh else "translation_failed",
                        "zh_display_source": zh_source,
                        "header_image": safe_str(meta.get("header_image", "")),
                    }
                )
            return out

        if content_type == "anime":
            out = []
            for r in rows:
                anime_uid = normalize_anime_uid(r.get("anime_uid"))
                row = self.anime_by_uid.get(anime_uid, {})
                asset = self.anime_assets_by_uid.get(anime_uid, {})
                final_info = self.anime_final_by_uid.get(anime_uid, {})
                title = first_nonempty(
                    final_info.get("Chinese_title"),
                    final_info.get("bangumi_title_cn"),
                    final_info.get("title"),
                    row.get("title_display_score"),
                    row.get("title_display_creator"),
                    row.get("title_display"),
                    asset.get("title_display"),
                    r.get("title_display"),
                )
                title_raw = first_nonempty(
                    final_info.get("title"),
                    final_info.get("英文名[EN]"),
                    final_info.get("日文名[JP]"),
                    row.get("title_display_score"),
                    row.get("title_display_creator"),
                    row.get("title_display"),
                    asset.get("title_display"),
                    r.get("title_display"),
                )
                description = clean_description(
                    first_nonempty(
                        final_info.get("bangumi_summary"),
                        final_info.get("bgm_summary"),
                        final_info.get("description"),
                        final_info.get("mal_description"),
                        asset.get("summary"),
                        asset.get("description_text"),
                        row.get("summary"),
                        row.get("description_text"),
                    )
                )
                description_zh = clean_description(
                    first_nonempty(
                        final_info.get("description_zh"),
                        asset.get("description_zh"),
                        row.get("description_zh"),
                    )
                )
                theme_text = normalize_list_text(
                    first_nonempty(
                        row.get("theme_text"),
                        final_info.get("Themes"),
                        final_info.get("tags_text"),
                    )
                )
                theme_text_zh = normalize_list_text(
                    first_nonempty(
                        row.get("theme_text_zh"),
                        asset.get("theme_text_zh"),
                        final_info.get("themes_zh"),
                    )
                )
                zh_source = "raw" if description_zh or theme_text_zh else "translation_failed"
                out.append(
                    {
                        "anime_uid": anime_uid,
                        "title_display": title,
                        "title_raw": title_raw,
                        "description": description,
                        "description_zh": description_zh or description,
                        "description_zh_source": "raw" if description_zh else "translation_failed",
                        "theme_text": theme_text,
                        "theme_text_zh": theme_text_zh or theme_text,
                        "theme_text_zh_source": "raw" if theme_text_zh else "translation_failed",
                        "zh_display_source": zh_source,
                        "poster_url": self._normalize_image_url(
                            asset.get("poster_url"),
                            final_info.get("ImageURL"),
                            final_info.get("bgm_cover"),
                            asset.get("image_url"),
                        ),
                        "image_url": self._normalize_image_url(
                            asset.get("image_url"),
                            asset.get("poster_url"),
                            final_info.get("ImageURL"),
                            final_info.get("bgm_cover"),
                        ),
                    }
                )
            return out

        if content_type == "manga":
            out = []
            for r in rows:
                manga_uid = normalize_manga_uid(r.get("manga_uid"))
                row = self.manga_by_uid.get(manga_uid, {})
                asset = self.manga_assets_by_uid.get(manga_uid, {})
                final_info = self.manga_final_by_uid.get(manga_uid, {})
                title = first_nonempty(
                    final_info.get("bgm_title_cn"),
                    final_info.get("cs_title"),
                    final_info.get("mal_title_en"),
                    final_info.get("bgm_title_jp"),
                    final_info.get("mal_title_jp"),
                    row.get("title_display_score"),
                    row.get("title_display_base"),
                    row.get("title_display"),
                    asset.get("title_display"),
                    r.get("title_display"),
                )
                title_raw = first_nonempty(
                    final_info.get("mal_title_en"),
                    final_info.get("bgm_title_jp"),
                    final_info.get("mal_title_jp"),
                    final_info.get("cs_title"),
                    row.get("title_display_score"),
                    row.get("title_display_base"),
                    row.get("title_display"),
                    asset.get("title_display"),
                    r.get("title_display"),
                )
                description = clean_description(
                    first_nonempty(
                        final_info.get("bgm_summary"),
                        final_info.get("mal_description"),
                        final_info.get("mal_background"),
                        asset.get("description_text"),
                        row.get("description_text"),
                        row.get("content_text"),
                    )
                )
                description_zh = clean_description(
                    first_nonempty(
                        final_info.get("description_zh"),
                        asset.get("description_zh"),
                        row.get("description_zh"),
                    )
                )
                tags_text = normalize_list_text(first_nonempty(final_info.get("bgm_tags"), asset.get("tags_text")))
                tags_text_zh = normalize_list_text(
                    first_nonempty(
                        final_info.get("tags_zh"),
                        asset.get("tags_text_zh"),
                        row.get("tags_text_zh"),
                    )
                )
                zh_source = "raw" if description_zh or tags_text_zh else "translation_failed"
                out.append(
                    {
                        "manga_uid": manga_uid,
                        "title_display": title,
                        "title_raw": title_raw,
                        "description": description,
                        "description_zh": description_zh or description,
                        "description_zh_source": "raw" if description_zh else "translation_failed",
                        "tags_text": tags_text,
                        "tags_text_zh": tags_text_zh or tags_text,
                        "tags_text_zh_source": "raw" if tags_text_zh else "translation_failed",
                        "zh_display_source": zh_source,
                        "poster_url": self._normalize_image_url(
                            asset.get("poster_url"),
                            final_info.get("bgm_cover"),
                            final_info.get("mal_image"),
                            asset.get("image_url"),
                        ),
                        "image_url": self._normalize_image_url(
                            asset.get("image_url"),
                            asset.get("poster_url"),
                            final_info.get("bgm_cover"),
                            final_info.get("mal_image"),
                        ),
                    }
                )
            return out

        raise ValueError("unsupported_content_type")

    # -------------------- game meta --------------------
    def _build_game_meta_uncached(self, app_id: str):
        app_id = normalize_app_id(app_id)
        meta = self.meta_by_app.get(app_id, {})
        profile = self.profile_by_app.get(app_id, {})
        release_date_text = first_nonempty(meta.get("release_date"), meta.get("release"), meta.get("release_date_steam"))
        release_year = extract_year(release_date_text)

        short_desc = clean_description(first_nonempty(meta.get("short_description"), meta.get("about_the_game")))
        about_full = clean_description(meta.get("about_the_game", ""))
        genres = normalize_list_text(meta.get("genres", ""))
        categories = normalize_list_text(meta.get("categories", ""))
        short_desc_zh, short_desc_zh_source = self._prefer_local_zh_or_translate_with_source(
            meta.get("short_description_zh"), short_desc
        )
        about_full_zh, about_full_zh_source = self._prefer_local_zh_or_translate_with_source(
            meta.get("about_the_game_zh"), about_full, max_translate_chars=self.translation_long_chars
        )
        genres_zh, genres_zh_source = self._translate_tag_like_text_with_source(first_nonempty(meta.get("genres_zh"), genres))
        categories_zh, categories_zh_source = self._translate_tag_like_text_with_source(
            first_nonempty(meta.get("categories_zh"), categories)
        )
        short_desc_zh_source = self._normalize_zh_source_by_text(short_desc_zh, short_desc_zh_source)
        about_full_zh_source = self._normalize_zh_source_by_text(about_full_zh, about_full_zh_source)
        genres_zh_source = self._normalize_zh_source_by_text(genres_zh, genres_zh_source)
        categories_zh_source = self._normalize_zh_source_by_text(categories_zh, categories_zh_source)

        return {
            "app_id": app_id,
            "name": safe_str(meta.get("name", profile.get("app_name", ""))),
            "short_description": short_desc,
            "short_description_zh": short_desc_zh,
            "short_description_zh_source": short_desc_zh_source,
            "about_the_game": about_full,
            "about_the_game_zh": about_full_zh,
            "about_the_game_zh_source": about_full_zh_source,
            "genres": genres,
            "genres_zh": genres_zh,
            "genres_zh_source": genres_zh_source,
            "categories": categories,
            "categories_zh": categories_zh,
            "categories_zh_source": categories_zh_source,
            "zh_display_source": self._merge_zh_source(
                short_desc_zh_source, about_full_zh_source, genres_zh_source, categories_zh_source
            ),
            "developers": normalize_list_text(meta.get("developers", "")),
            "publishers": normalize_list_text(meta.get("publishers", "")),
            "supported_languages": normalize_list_text(meta.get("supported_languages", "")),
            "header_image": safe_str(meta.get("header_image", "")),
            "website": safe_str(meta.get("website", "")),
            "release_date": safe_str(release_date_text),
            "release": safe_str(release_date_text),
            "year": safe_int(release_year, 0),
            "total_review_count": safe_int(profile.get("total_review_count", 0)),
            "coverage_score": safe_float(profile.get("coverage_score", 0.0)),
            "global_approval_rate": safe_float(profile.get("global_approval_rate", 0.0)),
            "global_wilson_lb": safe_float(profile.get("global_wilson_lb", 0.0)),
            "cn_approval_rate": safe_float(profile.get("cn_approval_rate", 0.0)),
            "jp_approval_rate": safe_float(profile.get("jp_approval_rate", 0.0)),
            "en_approval_rate": safe_float(profile.get("en_approval_rate", 0.0)),
            "cn_approval_delta": safe_float(profile.get("cn_approval_delta", 0.0)),
            "jp_approval_delta": safe_float(profile.get("jp_approval_delta", 0.0)),
            "en_approval_delta": safe_float(profile.get("en_approval_delta", 0.0)),
        }

    def build_game_meta(self, app_id: str):
        self.ensure_loaded()
        app_id = normalize_app_id(app_id)
        cached = self._game_meta_cache.get(app_id)
        if self._should_refresh_meta(cached):
            self._game_meta_cache[app_id] = self._build_game_meta_uncached(app_id)
        return self._game_meta_cache.get(app_id, {})

    def has_game_record(self, app_id: str) -> bool:
        self.ensure_loaded()
        app_id = normalize_app_id(app_id)
        return app_id in self.meta_by_app or app_id in self.profile_by_app

    def build_game_card_by_app_id(self, app_id: str):
        self.ensure_loaded()
        app_id = normalize_app_id(app_id)

        if not self.has_game_record(app_id):
            return None

        meta = self.build_game_meta(app_id)
        if not meta.get("name"):
            return None

        return {
            "app_id": meta["app_id"],
            "name": meta["name"],
            "header_image": meta["header_image"],
            "short_description": meta["short_description"],
            "short_description_zh": meta["short_description_zh"],
            "short_description_zh_source": meta.get("short_description_zh_source", "raw"),
            "about_the_game": meta["about_the_game"],
            "about_the_game_zh": meta.get("about_the_game_zh", ""),
            "about_the_game_zh_source": meta.get("about_the_game_zh_source", "raw"),
            "genres": meta["genres"],
            "genres_zh": meta["genres_zh"],
            "genres_zh_source": meta.get("genres_zh_source", "raw"),
            "categories": meta["categories"],
            "categories_zh": meta["categories_zh"],
            "categories_zh_source": meta.get("categories_zh_source", "raw"),
            "zh_display_source": meta.get("zh_display_source", "raw"),
            "developers": meta["developers"],
            "publishers": meta["publishers"],
            "supported_languages": meta["supported_languages"],
            "website": meta["website"],
            "release_date": meta.get("release_date", ""),
            "release": meta.get("release", ""),
            "year": safe_int(meta.get("year", 0), 0),
            "total_review_count": meta["total_review_count"],
            "coverage_score": meta["coverage_score"],
            "global_approval_rate": meta["global_approval_rate"],
            "global_wilson_lb": meta["global_wilson_lb"],
            "cn_approval_rate": meta["cn_approval_rate"],
            "jp_approval_rate": meta["jp_approval_rate"],
            "en_approval_rate": meta["en_approval_rate"],
            "cn_approval_delta": meta["cn_approval_delta"],
            "jp_approval_delta": meta["jp_approval_delta"],
            "en_approval_delta": meta["en_approval_delta"],
            "is_in_db": True,
        }

    def _build_anime_meta_uncached(self, anime_uid: str):
        anime_uid = normalize_anime_uid(anime_uid)
        row = self.anime_by_uid.get(anime_uid, {})
        asset = self.anime_assets_by_uid.get(anime_uid, {})
        final_info = self.anime_final_by_uid.get(anime_uid, {})

        title = first_nonempty(
            final_info.get("Chinese_title"),
            final_info.get("中文名[CN]"),
            final_info.get("涓枃鍚峓CN]"),
            final_info.get("bangumi_title_cn"),
            final_info.get("title"),
            final_info.get("英文名[EN]"),
            final_info.get("日文名[JP]"),
            final_info.get("鑻辨枃鍚峓EN]"),
            final_info.get("鏃ユ枃鍚峓JP]"),
            row.get("title_display_score"),
            row.get("title_display_creator"),
            row.get("title_display"),
            asset.get("title_display"),
        )
        title_raw = first_nonempty(
            final_info.get("title"),
            final_info.get("英文名[EN]"),
            final_info.get("日文名[JP]"),
            final_info.get("英文名"),
            final_info.get("日文名"),
            row.get("title_display_score"),
            row.get("title_display_creator"),
            row.get("title_display"),
            asset.get("title_display"),
        )

        description = clean_description(
            first_nonempty(
                final_info.get("bangumi_summary"),
                final_info.get("bgm_summary"),
                final_info.get("description_zh"),
                final_info.get("description"),
                final_info.get("mal_description"),
                asset.get("summary"),
                asset.get("description_text"),
                asset.get("description"),
                row.get("summary"),
                row.get("description_text"),
                row.get("description"),
            )
        )
        description_zh_src = first_nonempty(
            final_info.get("description_zh"),
            asset.get("description_zh"),
            row.get("description_zh"),
        )

        theme_text = normalize_list_text(
            first_nonempty(
                row.get("theme_text"),
                final_info.get("Themes"),
                final_info.get("tags_text"),
                final_info.get("official_tags"),
            )
        )
        theme_text_zh_src = first_nonempty(
            row.get("theme_text_zh"),
            asset.get("theme_text_zh"),
            final_info.get("themes_zh"),
        )

        genres_text = normalize_list_text(
            first_nonempty(
                final_info.get("Genre"),
                final_info.get("Genres"),
                final_info.get("Themes"),
                final_info.get("官方标签"),
                final_info.get("瀹樻柟鏍囩"),
            )
        )
        genres_text_zh_src = first_nonempty(
            row.get("genres_text_zh"),
            asset.get("genres_text_zh"),
            final_info.get("genres_zh"),
        )

        studio_text = normalize_list_text(
            first_nonempty(
                final_info.get("制作公司"),
                final_info.get("鍒朵綔鍏徃"),
                final_info.get("Studios"),
                row.get("studio_text"),
            )
        )
        studio_text_zh_src = first_nonempty(
            row.get("studio_text_zh"),
            asset.get("studio_text_zh"),
            final_info.get("studios_zh"),
        )

        creator_text = normalize_list_text(
            first_nonempty(
                row.get("creator_text"),
                final_info.get("bangumi_director"),
                final_info.get("bangumi_series_composition"),
                final_info.get("Producers"),
            )
        )
        creator_text_zh_src = first_nonempty(
            row.get("creator_text_zh"),
            asset.get("creator_text_zh"),
            final_info.get("creators_zh"),
        )

        date_text = first_nonempty(
            final_info.get("broadcast_date"),
            final_info.get("bangumi_start_date"),
            final_info.get("Released_Year"),
            final_info.get("Premiered"),
            final_info.get("Released_Season"),
        )

        creator_text_zh, creator_text_zh_source = self._prefer_local_zh_or_translate_with_source(creator_text_zh_src, creator_text)
        theme_text_zh, theme_text_zh_source = self._translate_tag_like_text_with_source(
            first_nonempty(theme_text_zh_src, theme_text)
        )
        studio_text_zh, studio_text_zh_source = self._prefer_local_zh_or_translate_with_source(studio_text_zh_src, studio_text)
        genres_text_zh, genres_text_zh_source = self._translate_tag_like_text_with_source(
            first_nonempty(genres_text_zh_src, genres_text)
        )
        description_zh, description_zh_source = self._prefer_local_zh_or_translate_with_source(
            description_zh_src, description, max_translate_chars=self.translation_long_chars
        )
        creator_text_zh_source = self._normalize_zh_source_by_text(creator_text_zh, creator_text_zh_source)
        theme_text_zh_source = self._normalize_zh_source_by_text(theme_text_zh, theme_text_zh_source)
        studio_text_zh_source = self._normalize_zh_source_by_text(studio_text_zh, studio_text_zh_source)
        genres_text_zh_source = self._normalize_zh_source_by_text(genres_text_zh, genres_text_zh_source)
        description_zh_source = self._normalize_zh_source_by_text(description_zh, description_zh_source)

        return {
            "anime_uid": anime_uid,
            "title_display": title,
            "title_raw": title_raw,
            "quality_score": safe_float(row.get("quality_score", 0.0)),
            "quality_confidence": safe_float(row.get("quality_confidence", 0.0)),
            "site_coverage_count": safe_int(row.get("site_coverage_count", 0)),
            "creator_text": creator_text,
            "creator_text_zh": creator_text_zh,
            "creator_text_zh_source": creator_text_zh_source,
            "theme_text": theme_text,
            "theme_text_zh": theme_text_zh,
            "theme_text_zh_source": theme_text_zh_source,
            "studio_text": studio_text,
            "studio_text_zh": studio_text_zh,
            "studio_text_zh_source": studio_text_zh_source,
            "genres_text": genres_text,
            "genres_text_zh": genres_text_zh,
            "genres_text_zh_source": genres_text_zh_source,
            "description": description,
            "description_zh": description_zh,
            "description_zh_source": description_zh_source,
            "zh_display_source": self._merge_zh_source(
                description_zh_source,
                theme_text_zh_source,
                genres_text_zh_source,
                creator_text_zh_source,
                studio_text_zh_source,
            ),
            "date": date_text,
            "year": extract_year(date_text),
            "episodes": first_nonempty(final_info.get("璇濇暟"), final_info.get("Episodes"), final_info.get("bangumi_eps")),
            "rating_bangumi": safe_float(
                first_nonempty(
                    final_info.get("bangumi_rating_score"),
                    final_info.get("bangumi_score"),
                    final_info.get("BGM加权评分"),
                    final_info.get("bgm_score"),
                ),
                0.0,
            ),
            "rating_mal": safe_float(
                first_nonempty(
                    final_info.get("Score"),
                    final_info.get("mal_score"),
                    final_info.get("MAL评分"),
                ),
                0.0,
            ),
            "bangumi_url": first_nonempty(
                asset.get("bangumi_url"),
                asset.get("bgm_url"),
                final_info.get("bangumi_url"),
                final_info.get("bgm_url"),
                self._bangumi_subject_url(
                    final_info.get("bangumi_id"),
                    final_info.get("bgm_id"),
                    final_info.get("subject_id"),
                ),
            ),
            "bgm_url": first_nonempty(
                asset.get("bgm_url"),
                asset.get("bangumi_url"),
                final_info.get("bgm_url"),
                final_info.get("bangumi_url"),
                self._bangumi_subject_url(
                    final_info.get("bangumi_id"),
                    final_info.get("bgm_id"),
                    final_info.get("subject_id"),
                ),
            ),
            "mal_url": first_nonempty(
                asset.get("mal_url"),
                final_info.get("mal_url"),
                final_info.get("mal_link"),
            ),
            "anikore_url": first_nonempty(asset.get("anikore_url"), final_info.get("anikore_url")),
            "poster_url": self._normalize_image_url(
                asset.get("poster_url"),
                final_info.get("PosterURL"),
                final_info.get("bgm_cover"),
                final_info.get("ImageURL"),
                final_info.get("image"),
                asset.get("image_url"),
            ),
            "image_url": self._normalize_image_url(
                asset.get("image_url"),
                asset.get("poster_url"),
                final_info.get("ImageURL"),
                final_info.get("image"),
                final_info.get("PosterURL"),
                final_info.get("bgm_cover"),
            ),
        }

    def build_anime_meta(self, anime_uid: str):
        self.ensure_loaded()
        anime_uid = normalize_anime_uid(anime_uid)
        cached = self._anime_meta_cache.get(anime_uid)
        if self._should_refresh_meta(cached):
            self._anime_meta_cache[anime_uid] = self._build_anime_meta_uncached(anime_uid)
        return self._anime_meta_cache.get(anime_uid, {})

    def _build_manga_meta_uncached(self, manga_uid: str):
        manga_uid = normalize_manga_uid(manga_uid)
        row = self.manga_by_uid.get(manga_uid, {})
        asset = self.manga_assets_by_uid.get(manga_uid, {})
        final_info = self.manga_final_by_uid.get(manga_uid, {})

        title = first_nonempty(
            final_info.get("bgm_title_cn"),
            final_info.get("cs_title"),
            final_info.get("mal_title_en"),
            final_info.get("bgm_title_jp"),
            final_info.get("mal_title_jp"),
            row.get("title_display_score"),
            row.get("title_display_base"),
            row.get("title_display"),
            asset.get("title_display"),
        )
        title_raw = first_nonempty(
            final_info.get("mal_title_en"),
            final_info.get("bgm_title_jp"),
            final_info.get("mal_title_jp"),
            final_info.get("cs_title"),
            row.get("title_display_score"),
            row.get("title_display_base"),
            row.get("title_display"),
            asset.get("title_display"),
        )

        description = clean_description(
            first_nonempty(
                final_info.get("bgm_summary"),
                final_info.get("description_zh"),
                final_info.get("mal_description"),
                final_info.get("mal_background"),
                asset.get("description_text"),
                asset.get("description"),
                row.get("description_text"),
                row.get("content_text"),
            )
        )
        description_zh_src = first_nonempty(
            final_info.get("description_zh"),
            asset.get("description_zh"),
            row.get("description_zh"),
        )

        authors_text = normalize_list_text(
            first_nonempty(final_info.get("bgm_authors"), final_info.get("mal_authors"), asset.get("authors_text"))
        )
        authors_text_zh_src = first_nonempty(
            final_info.get("authors_zh"),
            asset.get("authors_text_zh"),
            row.get("authors_text_zh"),
        )
        tags_text = normalize_list_text(first_nonempty(final_info.get("bgm_tags"), asset.get("tags_text")))
        tags_text_zh_src = first_nonempty(
            final_info.get("tags_zh"),
            asset.get("tags_text_zh"),
            row.get("tags_text_zh"),
        )
        genres_text = normalize_list_text(
            first_nonempty(
                final_info.get("bgm_genres"),
                final_info.get("cs_genres"),
                final_info.get("mal_genres"),
                asset.get("genres_text"),
            )
        )
        genres_text_zh_src = first_nonempty(
            final_info.get("genres_zh"),
            asset.get("genres_text_zh"),
            row.get("genres_text_zh"),
        )

        date_text = first_nonempty(
            final_info.get("bgm_publish_time"),
            final_info.get("mal_published"),
            final_info.get("cs_release_date"),
            row.get("date_text"),
        )

        authors_text_zh, authors_text_zh_source = self._prefer_local_zh_or_translate_with_source(authors_text_zh_src, authors_text)
        tags_text_zh, tags_text_zh_source = self._translate_tag_like_text_with_source(first_nonempty(tags_text_zh_src, tags_text))
        genres_text_zh, genres_text_zh_source = self._translate_tag_like_text_with_source(
            first_nonempty(genres_text_zh_src, genres_text)
        )
        description_zh, description_zh_source = self._prefer_local_zh_or_translate_with_source(
            description_zh_src, description, max_translate_chars=self.translation_long_chars
        )
        authors_text_zh_source = self._normalize_zh_source_by_text(authors_text_zh, authors_text_zh_source)
        tags_text_zh_source = self._normalize_zh_source_by_text(tags_text_zh, tags_text_zh_source)
        genres_text_zh_source = self._normalize_zh_source_by_text(genres_text_zh, genres_text_zh_source)
        description_zh_source = self._normalize_zh_source_by_text(description_zh, description_zh_source)

        return {
            "manga_uid": manga_uid,
            "title_display": title,
            "title_raw": title_raw,
            "quality_score": safe_float(row.get("quality_score", 0.0)),
            "quality_confidence": safe_float(row.get("quality_confidence", 0.0)),
            "site_coverage_count": safe_int(row.get("site_coverage_count", 0)),
            "authors_text": authors_text,
            "authors_text_zh": authors_text_zh,
            "authors_text_zh_source": authors_text_zh_source,
            "tags_text": tags_text,
            "tags_text_zh": tags_text_zh,
            "tags_text_zh_source": tags_text_zh_source,
            "genres_text": genres_text,
            "genres_text_zh": genres_text_zh,
            "genres_text_zh_source": genres_text_zh_source,
            "description": description,
            "description_zh": description_zh,
            "description_zh_source": description_zh_source,
            "zh_display_source": self._merge_zh_source(
                description_zh_source,
                tags_text_zh_source,
                authors_text_zh_source,
                genres_text_zh_source,
            ),
            "date": date_text,
            "year": extract_year(date_text),
            "volumes": first_nonempty(final_info.get("bgm_volumes"), final_info.get("mal_volumes")),
            "chapters": first_nonempty(final_info.get("bgm_chapters"), final_info.get("mal_chapters")),
            "rating_bangumi": safe_float(final_info.get("bgm_rating_score", 0.0)),
            "rating_mal": safe_float(final_info.get("mal_score", 0.0)),
            "bangumi_url": first_nonempty(
                asset.get("bgm_url"),
                asset.get("bangumi_url"),
                final_info.get("bgm_url"),
                self._bangumi_subject_url(
                    final_info.get("bgm_id"),
                    final_info.get("subject_id"),
                    asset.get("bgm_id"),
                    manga_uid,
                ),
            ),
            "bgm_url": first_nonempty(
                asset.get("bgm_url"),
                asset.get("bangumi_url"),
                final_info.get("bgm_url"),
                self._bangumi_subject_url(
                    final_info.get("bgm_id"),
                    final_info.get("subject_id"),
                    asset.get("bgm_id"),
                    manga_uid,
                ),
            ),
            "mal_url": first_nonempty(asset.get("mal_url"), final_info.get("mal_link")),
            "cs_url": first_nonempty(asset.get("cs_url"), final_info.get("cs_url")),
            "poster_url": self._normalize_image_url(
                asset.get("poster_url"),
                final_info.get("bgm_cover"),
                final_info.get("mal_image"),
                final_info.get("cs_cover"),
                asset.get("image_url"),
            ),
            "image_url": self._normalize_image_url(
                asset.get("image_url"),
                asset.get("poster_url"),
                final_info.get("bgm_cover"),
                final_info.get("mal_image"),
                final_info.get("cs_cover"),
            ),
        }

    def build_manga_meta(self, manga_uid: str):
        self.ensure_loaded()
        manga_uid = normalize_manga_uid(manga_uid)
        cached = self._manga_meta_cache.get(manga_uid)
        if self._should_refresh_meta(cached):
            self._manga_meta_cache[manga_uid] = self._build_manga_meta_uncached(manga_uid)
        return self._manga_meta_cache.get(manga_uid, {})

    # -------------------- recommendation item builders --------------------
    def build_game_rec_item(self, row: dict):
        self.ensure_loaded()
        rec_app_id = normalize_app_id(row["rec_app_id"])
        game_meta = self.build_game_meta(rec_app_id)
        return {
            "rank": safe_int(row.get("rank", 0)),
            "app_id": rec_app_id,
            "name": game_meta["name"],
            "short_description": game_meta["short_description"],
            "short_description_zh": game_meta["short_description_zh"],
            "short_description_zh_source": game_meta.get("short_description_zh_source", "raw"),
            "genres": game_meta["genres"],
            "genres_zh": game_meta["genres_zh"],
            "genres_zh_source": game_meta.get("genres_zh_source", "raw"),
            "categories": game_meta["categories"],
            "categories_zh": game_meta["categories_zh"],
            "categories_zh_source": game_meta.get("categories_zh_source", "raw"),
            "zh_display_source": game_meta.get("zh_display_source", "raw"),
            "developers": game_meta["developers"],
            "publishers": game_meta["publishers"],
            "header_image": game_meta["header_image"],
            "release_date": game_meta.get("release_date", ""),
            "release": game_meta.get("release", ""),
            "year": safe_int(game_meta.get("year", 0), 0),
            "total_review_count": game_meta["total_review_count"],
            "global_approval_rate": game_meta["global_approval_rate"],
            "final_score": safe_float(row.get("final_score", 0.0)),
            "meta_similarity": safe_float(row.get("meta_similarity", 0.0)),
            "meta_similarity_norm": safe_float(row.get("meta_similarity_norm", 0.0)),
            "nlp_similarity": safe_float(row.get("nlp_similarity", 0.0)),
            "nlp_similarity_norm": safe_float(row.get("nlp_similarity_norm", 0.0)),
            "mention_similarity": safe_float(row.get("mention_similarity", 0.0)),
            "aspect_sentiment_similarity": safe_float(row.get("aspect_sentiment_similarity", 0.0)),
            "avg_sentiment_alignment": safe_float(row.get("avg_sentiment_alignment", 0.0)),
            "region_stat_alignment": safe_float(row.get("region_stat_alignment", 0.0)),
            "regional_quality": safe_float(row.get("regional_quality", 0.0)),
            "popularity_boost": safe_float(row.get("popularity_boost", 0.0)),
            "guardrail_score": safe_float(row.get("guardrail_score", 0.0)),
            "is_in_db": self.has_game_record(rec_app_id),
        }

    def build_anime_rec_item(self, row: dict):
        self.ensure_loaded()
        rec_anime_uid = normalize_anime_uid(row["rec_anime_uid"])
        anime_meta = self.build_anime_meta(rec_anime_uid)
        return {
            "rank": safe_int(row.get("rank", 0)),
            "anime_uid": rec_anime_uid,
            "title_display": anime_meta["title_display"],
            "description": anime_meta["description"],
            "description_zh": anime_meta["description_zh"],
            "description_zh_source": anime_meta.get("description_zh_source", "raw"),
            "theme_text": anime_meta["theme_text"],
            "theme_text_zh": anime_meta["theme_text_zh"],
            "theme_text_zh_source": anime_meta.get("theme_text_zh_source", "raw"),
            "studio_text": anime_meta["studio_text"],
            "studio_text_zh": anime_meta["studio_text_zh"],
            "studio_text_zh_source": anime_meta.get("studio_text_zh_source", "raw"),
            "creator_text": anime_meta["creator_text"],
            "creator_text_zh": anime_meta["creator_text_zh"],
            "creator_text_zh_source": anime_meta.get("creator_text_zh_source", "raw"),
            "zh_display_source": anime_meta.get("zh_display_source", "raw"),
            "bangumi_url": anime_meta["bangumi_url"],
            "bgm_url": anime_meta.get("bgm_url", anime_meta.get("bangumi_url", "")),
            "mal_url": anime_meta["mal_url"],
            "anikore_url": anime_meta["anikore_url"],
            "poster_url": anime_meta["poster_url"],
            "image_url": anime_meta["image_url"],
            "quality_score": anime_meta["quality_score"],
            "quality_confidence": anime_meta["quality_confidence"],
            "final_score": safe_float(row.get("final_score", 0.0)),
            "meta_similarity": safe_float(row.get("meta_similarity", 0.0)),
            "meta_similarity_norm": safe_float(row.get("meta_similarity_norm", 0.0)),
            # keep legacy keys for frontend compatibility, but map to current dataset columns
            "theme_similarity_score": safe_float(
                first_nonempty(row.get("theme_similarity_norm"), row.get("theme_similarity"), row.get("clean_theme_jaccard")),
                0.0,
            ),
            "creator_overlap_score": safe_float(
                first_nonempty(
                    row.get("effective_creator_similarity_norm"),
                    row.get("effective_creator_similarity"),
                    row.get("creator_similarity"),
                ),
                0.0,
            ),
            "quality_alignment_score": safe_float(first_nonempty(row.get("raw_score_alignment"), row.get("quality_score")), 0.0),
            "theme_similarity_norm": safe_float(row.get("theme_similarity_norm", 0.0)),
            "theme_similarity": safe_float(row.get("theme_similarity", 0.0)),
            "effective_creator_similarity_norm": safe_float(row.get("effective_creator_similarity_norm", 0.0)),
            "effective_creator_similarity": safe_float(row.get("effective_creator_similarity", 0.0)),
            "creator_similarity": safe_float(row.get("creator_similarity", 0.0)),
            "raw_score_alignment": safe_float(row.get("raw_score_alignment", 0.0)),
            "coverage_balance_score": safe_float(row.get("coverage_balance_score", 0.0)),
        }

    def build_manga_rec_item(self, row: dict):
        self.ensure_loaded()
        rec_manga_uid = normalize_manga_uid(row["rec_manga_uid"])
        manga_meta = self.build_manga_meta(rec_manga_uid)
        return {
            "rank": safe_int(row.get("rank", 0)),
            "manga_uid": rec_manga_uid,
            "title_display": manga_meta["title_display"],
            "description": manga_meta["description"],
            "description_zh": manga_meta["description_zh"],
            "description_zh_source": manga_meta.get("description_zh_source", "raw"),
            "tags_text": manga_meta["tags_text"],
            "tags_text_zh": manga_meta["tags_text_zh"],
            "tags_text_zh_source": manga_meta.get("tags_text_zh_source", "raw"),
            "genres_text": manga_meta["genres_text"],
            "genres_text_zh": manga_meta["genres_text_zh"],
            "genres_text_zh_source": manga_meta.get("genres_text_zh_source", "raw"),
            "authors_text": manga_meta["authors_text"],
            "authors_text_zh": manga_meta["authors_text_zh"],
            "authors_text_zh_source": manga_meta.get("authors_text_zh_source", "raw"),
            "zh_display_source": manga_meta.get("zh_display_source", "raw"),
            "bangumi_url": manga_meta.get("bangumi_url", ""),
            "bgm_url": manga_meta.get("bgm_url", ""),
            "mal_url": manga_meta.get("mal_url", ""),
            "cs_url": manga_meta.get("cs_url", ""),
            "poster_url": manga_meta["poster_url"],
            "image_url": manga_meta["image_url"],
            "quality_score": manga_meta["quality_score"],
            "quality_confidence": manga_meta["quality_confidence"],
            "final_score": safe_float(row.get("final_score", 0.0)),
            "meta_similarity": safe_float(row.get("meta_similarity", 0.0)),
            "meta_similarity_norm": safe_float(row.get("meta_similarity_norm", 0.0)),
            # keep legacy keys for frontend compatibility, but map to current dataset columns
            "tag_similarity_score": safe_float(
                first_nonempty(row.get("clean_tag_jaccard"), row.get("tag_jaccard"), row.get("content_tag_jaccard")),
                0.0,
            ),
            "author_overlap_score": safe_float(first_nonempty(row.get("clean_author_jaccard"), row.get("author_jaccard")), 0.0),
            "quality_alignment_score": safe_float(first_nonempty(row.get("raw_score_alignment"), row.get("quality_score")), 0.0),
            "clean_tag_jaccard": safe_float(row.get("clean_tag_jaccard", 0.0)),
            "tag_jaccard": safe_float(row.get("tag_jaccard", 0.0)),
            "content_tag_jaccard": safe_float(row.get("content_tag_jaccard", 0.0)),
            "clean_author_jaccard": safe_float(row.get("clean_author_jaccard", 0.0)),
            "author_jaccard": safe_float(row.get("author_jaccard", 0.0)),
            "raw_score_alignment": safe_float(row.get("raw_score_alignment", 0.0)),
            "coverage_balance_score": safe_float(row.get("coverage_balance_score", 0.0)),
        }

    # -------------------- item endpoints --------------------
    def get_game_item(self, app_id: str) -> dict:
        return self.build_game_meta(app_id)

    def get_anime_item(self, anime_uid: str) -> dict:
        return self.build_anime_meta(anime_uid)

    def get_manga_item(self, manga_uid: str) -> dict:
        return self.build_manga_meta(manga_uid)

    def _read_recommend_result_cache(self, cache: Dict[tuple, dict], key: tuple):
        with self._recommend_result_cache_lock:
            cached = cache.get(key)
        if cached is None:
            return None
        return copy.deepcopy(cached)

    def _write_recommend_result_cache(self, cache: Dict[tuple, dict], key: tuple, value: dict):
        with self._recommend_result_cache_lock:
            cache[key] = copy.deepcopy(value)

    # -------------------- recommendation endpoints --------------------
    def get_game_recommendations(self, app_id: str, model: str, topn: int) -> dict:
        self.ensure_loaded()
        model = model if model in self.game_recommend_cache else "final"
        topn = clamp_limit(topn, TOPN_DEFAULT, TOPN_MAX)
        app_id = normalize_app_id(app_id)
        cache_key = (model, app_id, int(topn))
        cached = self._read_recommend_result_cache(self._game_recommend_result_cache, cache_key)
        if cached is not None:
            return cached

        rec_df = self.game_recommend_cache[model]
        if app_id not in rec_df.index:
            raise ValueError("game_not_found_in_recommendations")
        sub = rec_df.loc[[app_id]].copy()

        regions = {}
        for region in REGION_ORDER:
            rows = sub[sub["region"] == region].sort_values(["rank", "final_score"], ascending=[True, False]).head(topn)
            regions[region] = [self.build_game_rec_item(row.to_dict()) for _, row in rows.iterrows()]

        payload = {"success": True, "model": model, "source_app_id": app_id, "regions": regions}
        self._write_recommend_result_cache(self._game_recommend_result_cache, cache_key, payload)
        return payload

    def get_anime_recommendations(self, anime_uid: str, model: str, topn: int) -> dict:
        self.ensure_loaded()
        model = model if model in self.anime_recommend_cache else "final"
        topn = clamp_limit(topn, TOPN_DEFAULT, TOPN_MAX)
        anime_uid = normalize_anime_uid(anime_uid)
        cache_key = (model, anime_uid, int(topn))
        cached = self._read_recommend_result_cache(self._anime_recommend_result_cache, cache_key)
        if cached is not None:
            return cached

        rec_df = self.anime_recommend_cache[model]
        if anime_uid not in rec_df.index:
            raise ValueError("anime_not_found_in_recommendations")
        sub = rec_df.loc[[anime_uid]].copy()

        regions = {}
        for region in REGION_ORDER:
            rows = sub[sub["region"] == region].sort_values(["rank", "final_score"], ascending=[True, False]).head(topn)
            regions[region] = [self.build_anime_rec_item(row.to_dict()) for _, row in rows.iterrows()]

        payload = {"success": True, "model": model, "source_anime_uid": anime_uid, "regions": regions}
        self._write_recommend_result_cache(self._anime_recommend_result_cache, cache_key, payload)
        return payload

    def get_manga_recommendations(self, manga_uid: str, model: str, topn: int) -> dict:
        self.ensure_loaded()
        model = model if model in self.manga_recommend_cache else "final"
        topn = clamp_limit(topn, TOPN_DEFAULT, TOPN_MAX)
        manga_uid = normalize_manga_uid(manga_uid)
        cache_key = (model, manga_uid, int(topn))
        cached = self._read_recommend_result_cache(self._manga_recommend_result_cache, cache_key)
        if cached is not None:
            return cached

        rec_df = self.manga_recommend_cache[model]
        if manga_uid not in rec_df.index:
            raise ValueError("manga_not_found_in_recommendations")
        sub = rec_df.loc[[manga_uid]].copy()

        regions = {}
        for region in REGION_ORDER:
            rows = sub[sub["region"] == region].sort_values(["rank", "final_score"], ascending=[True, False]).head(topn)
            regions[region] = [self.build_manga_rec_item(row.to_dict()) for _, row in rows.iterrows()]

        payload = {"success": True, "model": model, "source_manga_uid": manga_uid, "regions": regions}
        self._write_recommend_result_cache(self._manga_recommend_result_cache, cache_key, payload)
        return payload

    # -------------------- distribution endpoints --------------------
    @staticmethod
    def _zscore(value: float, mean_val: float, std_val: float) -> float:
        if std_val <= 1e-9:
            return 0.0
        return (value - mean_val) / std_val

    @staticmethod
    def _percentile(values: List[float], pct: float) -> float:
        if not values:
            return 0.0
        p = max(0.0, min(100.0, float(pct)))
        arr = sorted(float(v) for v in values)
        if len(arr) == 1:
            return arr[0]
        pos = (len(arr) - 1) * (p / 100.0)
        lo = int(math.floor(pos))
        hi = int(math.ceil(pos))
        if lo == hi:
            return arr[lo]
        frac = pos - lo
        return arr[lo] * (1.0 - frac) + arr[hi] * frac

    @staticmethod
    def _safe_year(value: str) -> int:
        y = extract_year(value)
        if not y:
            return 0
        try:
            return int(y)
        except Exception:
            return 0

    @staticmethod
    def _normalize_distribution_score(value: Any) -> float:
        score = safe_float(value, 0.0)
        if score <= 0:
            return 0.0
        # Keep one score scale (0~10) across anime/manga/game charts.
        if score <= 1.2:
            score = score * 10.0
        return max(0.0, min(score, 10.0))

    @staticmethod
    def _distribution_point_quality(point: dict) -> float:
        poster_bonus = 3.0 if safe_str(point.get("poster_url")).strip() else 0.0
        link_bonus = 2.0 if safe_str(point.get("link_url")).strip() else 0.0
        kw_bonus = 1.0 if safe_str(point.get("keywords")).strip() else 0.0
        pop_bonus = min(2.0, math.log1p(max(0, safe_int(point.get("popularity", 0), 0))) / 6.0)
        score_bonus = safe_float(point.get("score", 0.0), 0.0) / 10.0
        return poster_bonus + link_bonus + kw_bonus + pop_bonus + score_bonus

    def _build_distribution_for_type(self, content_type: str) -> List[dict]:
        points: List[dict] = []

        if content_type == "game":
            all_game_ids = set(self.meta_by_app.keys()) | set(self.profile_by_app.keys()) | set(self.game_recommend_source_ids)
            for app_id in all_game_ids:
                meta = self.meta_by_app.get(app_id, {})
                profile = self.profile_by_app.get(app_id, {})
                score = self._normalize_distribution_score(
                    first_nonempty(profile.get("global_wilson_lb"), profile.get("global_approval_rate")),
                )
                pop = safe_int(first_nonempty(profile.get("total_review_count"), 0), 0)
                date_text = first_nonempty(meta.get("release_date"), meta.get("release"), meta.get("release_date_steam"))
                year = self._safe_year(date_text)
                norm_id = normalize_app_id(app_id)
                if not norm_id:
                    continue
                title = safe_str(meta.get("name", profile.get("app_name", ""))).strip() or norm_id
                points.append(
                    {
                        "id": norm_id,
                        "title": title,
                        "keywords": normalize_list_text(
                            first_nonempty(
                                meta.get("genres"),
                                profile.get("genres"),
                                meta.get("categories"),
                                profile.get("categories"),
                            )
                        ),
                        "score": score,
                        "popularity": pop,
                        "year": year,
                        "poster_url": safe_str(meta.get("header_image", "")),
                        "link_url": f"https://store.steampowered.com/app/{norm_id}",
                    }
                )

        elif content_type == "anime":
            all_uids = set(self.anime_by_uid.keys()) | set(self.anime_assets_by_uid.keys()) | set(self.anime_final_by_uid.keys())
            for anime_uid in all_uids:
                row = self.anime_by_uid.get(anime_uid, {})
                asset = self.anime_assets_by_uid.get(anime_uid, {})
                final_info = self.anime_final_by_uid.get(anime_uid, {})
                title = first_nonempty(
                    final_info.get("Chinese_title"),
                    final_info.get("bangumi_title_cn"),
                    final_info.get("title"),
                    row.get("title_display_score"),
                    row.get("title_display_creator"),
                    row.get("title_display"),
                    asset.get("title_display"),
                )
                score = self._normalize_distribution_score(
                    first_nonempty(row.get("quality_score"), final_info.get("Score"), final_info.get("bangumi_rating_score")),
                )
                vote_candidates = [
                    safe_int(first_nonempty(row.get("mal_votes_raw"), row.get("mal_vote_count"), 0), 0),
                    safe_int(first_nonempty(row.get("bgm_votes_raw"), row.get("bangumi_votes"), 0), 0),
                    safe_int(first_nonempty(row.get("ank_votes_raw"), row.get("anikore_members_shelf"), 0), 0),
                    safe_int(first_nonempty(final_info.get("Scored By"), final_info.get("Members"), 0), 0),
                    safe_int(first_nonempty(final_info.get("Popularity"), row.get("mal_popularity_raw"), 0), 0),
                ]
                pop = max(vote_candidates) if vote_candidates else 0
                date_text = first_nonempty(
                    final_info.get("bangumi_start_date"),
                    final_info.get("Premiered"),
                    final_info.get("Released_Year"),
                )
                points.append(
                    {
                        "id": normalize_anime_uid(anime_uid),
                        "title": title,
                        "keywords": normalize_list_text(
                            first_nonempty(
                                final_info.get("theme_text"),
                                final_info.get("bgm_tags"),
                                final_info.get("Genres"),
                                asset.get("theme_text"),
                                asset.get("creator_text"),
                            )
                        ),
                        "score": score,
                        "popularity": pop,
                        "year": self._safe_year(date_text),
                        "poster_url": self._normalize_image_url(asset.get("poster_url"), final_info.get("ImageURL"), asset.get("image_url")),
                        "link_url": first_nonempty(
                            asset.get("bangumi_url"),
                            asset.get("bgm_url"),
                            final_info.get("bangumi_url"),
                            final_info.get("bgm_url"),
                            self._bangumi_subject_url(final_info.get("bangumi_id"), final_info.get("bgm_id"), anime_uid),
                            asset.get("mal_url"),
                            final_info.get("mal_url"),
                        ),
                    }
                )

        elif content_type == "manga":
            all_uids = set(self.manga_by_uid.keys()) | set(self.manga_assets_by_uid.keys()) | set(self.manga_final_by_uid.keys())
            for manga_uid in all_uids:
                row = self.manga_by_uid.get(manga_uid, {})
                asset = self.manga_assets_by_uid.get(manga_uid, {})
                final_info = self.manga_final_by_uid.get(manga_uid, {})
                canonical_uid = normalize_manga_uid(manga_uid)

                bgm_fallback_uid = prefixed_manga_uid(
                    "bgm",
                    first_nonempty(
                        row.get("bgm_id"),
                        final_info.get("bgm_id"),
                        final_info.get("subject_id"),
                        asset.get("bgm_id"),
                    ),
                )
                if bgm_fallback_uid:
                    if not asset and bgm_fallback_uid in self.manga_assets_by_uid:
                        asset = self.manga_assets_by_uid.get(bgm_fallback_uid, asset)
                    if not final_info and bgm_fallback_uid in self.manga_final_by_uid:
                        final_info = self.manga_final_by_uid.get(bgm_fallback_uid, final_info)
                    if bgm_fallback_uid in self.manga_assets_by_uid or bgm_fallback_uid in self.manga_final_by_uid:
                        canonical_uid = normalize_manga_uid(bgm_fallback_uid)

                title = first_nonempty(
                    final_info.get("bgm_title_cn"),
                    final_info.get("cs_title"),
                    final_info.get("mal_title_en"),
                    final_info.get("bgm_title_jp"),
                    final_info.get("mal_title_jp"),
                    row.get("title_display_score"),
                    row.get("title_display_base"),
                    row.get("title_display"),
                    asset.get("title_display"),
                )
                score = self._normalize_distribution_score(
                    first_nonempty(
                        row.get("quality_score"),
                        row.get("bgm_score"),
                        row.get("mal_score"),
                        final_info.get("bgm_score"),
                        final_info.get("mal_score"),
                    )
                )
                pop = safe_int(first_nonempty(final_info.get("bgm_vote_count"), final_info.get("mal_vote_count"), final_info.get("cs_vote_count"), 0), 0)
                date_text = first_nonempty(final_info.get("bgm_date"), final_info.get("mal_publishing_date"), row.get("date_text"))
                points.append(
                    {
                        "id": canonical_uid,
                        "title": title,
                        "keywords": normalize_list_text(
                            first_nonempty(
                                final_info.get("bgm_tags"),
                                final_info.get("mal_genres"),
                                final_info.get("cs_genres"),
                                asset.get("tags_text"),
                                asset.get("authors_text"),
                            )
                        ),
                        "score": score,
                        "popularity": pop,
                        "year": self._safe_year(date_text),
                        "poster_url": self._normalize_image_url(asset.get("poster_url"), final_info.get("bgm_cover"), final_info.get("mal_image"), asset.get("image_url")),
                        "link_url": first_nonempty(
                            asset.get("bgm_url"),
                            asset.get("bangumi_url"),
                            final_info.get("bgm_url"),
                            self._bangumi_subject_url(final_info.get("bgm_id"), final_info.get("subject_id"), asset.get("bgm_id"), canonical_uid),
                            asset.get("mal_url"),
                            final_info.get("mal_link"),
                            asset.get("cs_url"),
                        ),
                    }
                )

        best_by_id: Dict[str, dict] = {}
        for point in points:
            pid = safe_str(point.get("id")).strip()
            title = safe_str(point.get("title")).strip()
            if not pid or not title:
                continue
            existing = best_by_id.get(pid)
            if existing is None:
                best_by_id[pid] = point
                continue
            if self._distribution_point_quality(point) > self._distribution_point_quality(existing):
                best_by_id[pid] = point

        clean = list(best_by_id.values())
        if not clean:
            return []

        score_vals = [safe_float(p.get("score", 0.0), 0.0) for p in clean]
        pop_vals = [math.log1p(max(0, safe_int(p.get("popularity", 0), 0))) for p in clean]
        score_mean = sum(score_vals) / max(len(score_vals), 1)
        pop_mean = sum(pop_vals) / max(len(pop_vals), 1)
        score_std = math.sqrt(sum((x - score_mean) ** 2 for x in score_vals) / max(len(score_vals), 1))
        pop_std = math.sqrt(sum((x - pop_mean) ** 2 for x in pop_vals) / max(len(pop_vals), 1))

        for p in clean:
            s = safe_float(p.get("score", 0.0), 0.0)
            plog = math.log1p(max(0, safe_int(p.get("popularity", 0), 0)))
            p["x"] = round(self._zscore(s, score_mean, score_std), 6)
            p["y"] = round(self._zscore(plog, pop_mean, pop_std), 6)
            p["score"] = round(s, 6)
            p["popularity"] = safe_int(p.get("popularity", 0), 0)
            p["year"] = safe_int(p.get("year", 0), 0)
        return clean

    def _get_distribution_points(self, content_type: str) -> List[dict]:
        if content_type not in self.distribution_cache:
            return []
        if self.distribution_cache[content_type]:
            return self.distribution_cache[content_type]
        points = self._build_distribution_for_type(content_type)
        self.distribution_cache[content_type] = points
        return points

    def get_distribution(self, content_type: str, target_id: str, score_min, score_max, pop_min, pop_max, year_min, year_max, max_points) -> dict:
        self.ensure_loaded()
        content_type = safe_str(content_type).lower().strip()
        if content_type not in {"anime", "manga", "game"}:
            raise ValueError("invalid_distribution_type")

        points = self._get_distribution_points(content_type)
        if not points:
            return {"success": True, "type": content_type, "total_count": 0, "points": [], "target": None}

        all_scores = [safe_float(p.get("score", 0.0), 0.0) for p in points]
        all_pops = [safe_int(p.get("popularity", 0), 0) for p in points]
        all_years = [safe_int(p.get("year", 0), 0) for p in points if safe_int(p.get("year", 0), 0) > 0]

        smin = safe_float(score_min, min(all_scores))
        smax = safe_float(score_max, max(all_scores))
        # Compatibility: frontend score filters may be entered in 0-10,
        # while current score fields are normalized around 0-1.
        score_ceiling = max(all_scores) if all_scores else 1.0
        if score_ceiling <= 1.2 and (smin > 1.2 or smax > 1.2):
            smin = smin / 10.0
            smax = smax / 10.0
        pmin = safe_int(pop_min, min(all_pops))
        pmax = safe_int(pop_max, max(all_pops))
        ymin = safe_int(year_min, min(all_years) if all_years else 0)
        ymax = safe_int(year_max, max(all_years) if all_years else 0)
        if smin > smax:
            smin, smax = smax, smin
        if pmin > pmax:
            pmin, pmax = pmax, pmin
        if ymin > ymax and ymax > 0:
            ymin, ymax = ymax, ymin
        max_points = clamp_limit(max_points, 2500, 8000)

        filtered = []
        for p in points:
            score_val = safe_float(p.get("score", 0.0), 0.0)
            pop_val = safe_int(p.get("popularity", 0), 0)
            year_val = safe_int(p.get("year", 0), 0)
            if score_val < smin or score_val > smax:
                continue
            if pop_val < pmin or pop_val > pmax:
                continue
            if ymin > 0 and (year_val <= 0 or year_val < ymin):
                continue
            if ymax > 0 and (year_val <= 0 or year_val > ymax):
                continue
            filtered.append(p)

        if len(filtered) > max_points:
            step = max(1, len(filtered) // max_points)
            sampled = filtered[::step][:max_points]
        else:
            sampled = filtered

        target_norm = (
            normalize_app_id(target_id) if content_type == "game"
            else normalize_anime_uid(target_id) if content_type == "anime"
            else normalize_manga_uid(target_id)
        )
        target = None
        if target_norm:
            for p in points:
                if safe_str(p.get("id")) == target_norm:
                    target = dict(p)
                    break

        if target:
            score_sorted = sorted(all_scores)
            rank = sum(1 for x in score_sorted if x <= safe_float(target.get("score", 0.0), 0.0))
            target["score_percentile"] = round(rank / max(len(score_sorted), 1) * 100.0, 2)
            target["in_filtered"] = any(safe_str(x.get("id")) == target_norm for x in filtered)
            # Ensure located target is visible on current plot whenever it is inside current filter range.
            if target.get("in_filtered"):
                already_sampled = any(safe_str(x.get("id")) == target_norm for x in sampled)
                if not already_sampled:
                    if len(sampled) >= max_points and len(sampled) > 0:
                        sampled = sampled[:-1]
                    sampled = list(sampled) + [target]

        x_vals = [safe_float(p.get("x", 0.0), 0.0) for p in sampled] or [0.0]
        y_vals = [safe_float(p.get("y", 0.0), 0.0) for p in sampled] or [0.0]

        if len(x_vals) >= 30:
            x_lo = self._percentile(x_vals, 1.0)
            x_hi = self._percentile(x_vals, 99.0)
            y_lo = self._percentile(y_vals, 1.0)
            y_hi = self._percentile(y_vals, 99.0)
        else:
            x_lo, x_hi = min(x_vals), max(x_vals)
            y_lo, y_hi = min(y_vals), max(y_vals)

        if x_hi - x_lo < 1e-6:
            x_lo, x_hi = min(x_vals), max(x_vals)
        if y_hi - y_lo < 1e-6:
            y_lo, y_hi = min(y_vals), max(y_vals)

        pad = 0.25

        return {
            "success": True,
            "type": content_type,
            "total_count": len(points),
            "filtered_count": len(filtered),
            "sampled_count": len(sampled),
            "points": sampled,
            "target": target,
            "axis": {
                "x_min": x_lo - pad,
                "x_max": x_hi + pad,
                "y_min": y_lo - pad,
                "y_max": y_hi + pad,
                "x_label": "综合评分（标准化）",
                "y_label": "热度（标准化）",
            },
            "filters": {
                "score_min": min(all_scores),
                "score_max": max(all_scores),
                "pop_min": min(all_pops),
                "pop_max": max(all_pops),
                "year_min": min(all_years) if all_years else 0,
                "year_max": max(all_years) if all_years else 0,
            },
        }

    @staticmethod
    def _extract_keywords_from_text(text: str) -> List[str]:
        raw = safe_str(text)
        if not raw:
            return []
        stopwords = {
            "the", "and", "with", "for", "of", "to", "in", "a", "an",
            "action", "adventure", "indie", "game", "anime", "manga",
            "tv", "ova", "ona", "movie", "original",
            "series", "version", "edition", "chapter", "volume", "official",
            "play", "access", "early", "free",
            "动画", "漫画", "游戏", "系列", "版本", "作品", "条目", "已完结", "前", "后", "篇", "版",
        }
        chunks = re.split(r"[|,，/、;；()\[\]{}【】·\s]+", raw.lower())
        out: List[str] = []
        for token in chunks:
            t = token.strip()
            if not t or t in stopwords:
                continue
            if len(t) < 2:
                continue
            if re.fullmatch(r"[\W_]+", t):
                continue
            if re.fullmatch(r"\d+(\.\d+)?", t):
                continue
            if re.search(r"^[a-z]$", t):
                continue
            if re.search(r"^[a-z0-9_]{2,}$", t) and len(t) < 3:
                continue
            out.append(t[:24])
        return out

    @staticmethod
    def _extract_flow_tags_from_text(text: str) -> List[str]:
        raw = safe_str(text).strip()
        if not raw:
            return []
        stopwords = {
            "the", "and", "with", "for", "of", "to", "in", "a", "an",
            "anime", "manga", "game", "unknown", "others", "other",
            "series", "version", "edition", "volume", "chapter", "official",
            "play", "access", "early", "free",
            "动画", "漫画", "游戏", "系列", "版本", "作品", "已完结", "条目", "前", "后", "篇", "版",
        }
        parts = re.split(r"\||,|，|/|、|;|；", raw)
        out: List[str] = []
        for part in parts:
            token = re.sub(r"\s+", " ", safe_str(part)).strip()
            if not token:
                continue
            if len(token) < 2:
                continue
            if re.fullmatch(r"[\W_0-9]+", token):
                continue
            if re.fullmatch(r"\d+(\.\d+)?", token):
                continue
            if token in {"前", "后", "篇", "版"}:
                continue
            token_l = token.lower()
            if token_l in stopwords:
                continue
            out.append(token[:40])
        return out

    def get_flow_tag_options(self, content_type: str, limit: int = 80) -> dict:
        self.ensure_loaded()
        ctype = safe_str(content_type).lower().strip()
        if ctype not in {"anime", "manga", "game"}:
            raise ValueError("unsupported_content_type")
        topn = clamp_limit(limit, 80, 240)

        cached = self.flow_tag_option_cache.get(ctype) or []
        if cached:
            return {"success": True, "type": ctype, "options": cached[:topn], "total": len(cached)}

        points = self._get_distribution_points(ctype)
        token_count: Dict[str, int] = {}
        token_display: Dict[str, str] = {}

        for point in points:
            keywords = safe_str(point.get("keywords")).strip()
            if not keywords:
                continue
            for token in self._extract_flow_tags_from_text(keywords):
                mapped = safe_str(self.translation.translate_tag_token(token)).strip()
                canonical = mapped if mapped and self._is_mostly_chinese_text(mapped) else token
                key = normalize_query(canonical)
                if not key:
                    continue
                token_count[key] = token_count.get(key, 0) + 1
                prev = token_display.get(key, "")
                if not prev:
                    token_display[key] = canonical
                    continue
                if self._is_mostly_chinese_text(canonical) and not self._is_mostly_chinese_text(prev):
                    token_display[key] = canonical

        options: List[dict] = []
        for key, count in token_count.items():
            label = safe_str(token_display.get(key) or key).strip()
            if not label:
                continue
            options.append({"value": label, "label": label, "count": int(count)})
        options.sort(key=lambda x: (-safe_int(x.get("count", 0), 0), normalize_query(x.get("label", ""))))
        self.flow_tag_option_cache[ctype] = options
        return {"success": True, "type": ctype, "options": options[:topn], "total": len(options)}

    @staticmethod
    def _kmeans_cluster_2d(points: List[dict], k: int, max_iter: int = 24):
        if not points:
            return [], []
        k = max(1, min(k, len(points)))
        xs = [safe_float(p.get("x", 0.0), 0.0) for p in points]
        ys = [safe_float(p.get("y", 0.0), 0.0) for p in points]

        step = max(1, len(points) // k)
        centers = [(xs[min(i * step, len(xs) - 1)], ys[min(i * step, len(ys) - 1)]) for i in range(k)]
        labels = [0] * len(points)

        for _ in range(max_iter):
            changed = False
            for i, (xv, yv) in enumerate(zip(xs, ys)):
                best = 0
                best_dist = float("inf")
                for cid, (cx, cy) in enumerate(centers):
                    dist = (xv - cx) ** 2 + (yv - cy) ** 2
                    if dist < best_dist:
                        best = cid
                        best_dist = dist
                if labels[i] != best:
                    labels[i] = best
                    changed = True

            sums = [[0.0, 0.0, 0] for _ in range(k)]
            for i, cid in enumerate(labels):
                sums[cid][0] += xs[i]
                sums[cid][1] += ys[i]
                sums[cid][2] += 1

            new_centers = []
            for cid in range(k):
                if sums[cid][2] <= 0:
                    new_centers.append(centers[cid])
                else:
                    cnt = sums[cid][2]
                    new_centers.append((sums[cid][0] / cnt, sums[cid][1] / cnt))
            centers = new_centers
            if not changed:
                break

        return labels, centers

    @staticmethod
    def _is_meaningful_cluster_label(label: str, content_type: str) -> bool:
        text = safe_str(label).strip()
        if not text:
            return False
        low = text.lower()
        if re.fullmatch(r"(?:簇|cluster)\s*\d+", text, flags=re.IGNORECASE):
            return False
        if re.fullmatch(r"[\d\W_]+", text):
            return False
        banned_common = {
            "簇", "cluster", "tag", "tags", "标签", "主题", "topic",
            "其他", "其它", "other", "others", "misc", "unknown", "未知",
        }
        if low in banned_common:
            return False
        if content_type == "anime" and text in {"卖肉"}:
            return False
        return True

    def get_distribution_map(
        self,
        content_type: str,
        target_id,
        score_min,
        score_max,
        pop_min,
        pop_max,
        year_min,
        year_max,
        max_points,
        cluster_k,
    ) -> dict:
        payload = self.get_distribution(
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
        points = payload.get("points", []) or []
        if not points:
            return {**payload, "clusters": [], "cluster_k": 0}

        k = clamp_limit(cluster_k, 6, 12)
        labels, centers = self._kmeans_cluster_2d(points, k)
        for i, p in enumerate(points):
            p["cluster_id"] = int(labels[i]) if i < len(labels) else 0

        clusters = []
        used_labels: set[str] = set()
        for cid, (cx, cy) in enumerate(centers):
            members = [p for p in points if safe_int(p.get("cluster_id"), 0) == cid]
            if not members:
                continue
            token_count: Dict[str, int] = {}
            token_display: Dict[str, str] = {}
            for p in members:
                merged = safe_str(p.get("keywords"))
                if not merged:
                    merged = safe_str(p.get("title"))
                for token in self._extract_keywords_from_text(merged):
                    mapped = safe_str(self.translation.translate_tag_token(token)).strip()
                    canonical = mapped if mapped and self._is_mostly_chinese_text(mapped) else token
                    key = normalize_query(canonical)
                    if not key:
                        continue
                    token_count[key] = token_count.get(key, 0) + 1
                    prev = token_display.get(key, "")
                    if not prev:
                        token_display[key] = canonical
                    elif self._is_mostly_chinese_text(canonical) and not self._is_mostly_chinese_text(prev):
                        token_display[key] = canonical
            top_tokens = [
                safe_str(token_display.get(k) or k).strip()
                for k, _ in sorted(token_count.items(), key=lambda it: (-it[1], it[0]))[:8]
            ]
            label = ""
            for tk in top_tokens:
                if not tk:
                    continue
                if not self._is_meaningful_cluster_label(tk, content_type):
                    continue
                if tk not in used_labels:
                    label = tk
                    break
            if not label:
                # try non-Chinese but still meaningful fallback from current cluster
                for tk in top_tokens:
                    if not self._is_meaningful_cluster_label(tk, content_type):
                        continue
                    if tk not in used_labels:
                        label = tk
                        break
            if not label:
                label = f"主题 {cid + 1}"
            if label in used_labels:
                label = f"{label}-{cid + 1}"
            used_labels.add(label)
            clusters.append(
                {
                    "cluster_id": cid,
                    "label": label,
                    "count": len(members),
                    "center_x": round(cx, 6),
                    "center_y": round(cy, 6),
                    "avg_score": round(sum(safe_float(m.get("score", 0.0), 0.0) for m in members) / max(1, len(members)), 4),
                    "avg_popularity": int(sum(safe_int(m.get("popularity", 0), 0) for m in members) / max(1, len(members))),
                }
            )

        payload["clusters"] = sorted(clusters, key=lambda x: x["count"], reverse=True)
        payload["cluster_k"] = len(payload["clusters"])
        payload["points"] = points
        return payload

    def pick_random_seed(
        self,
        content_type: str,
        keyword: str,
        score_min,
        score_max,
        pop_min,
        pop_max,
        year_min,
        year_max,
        exclude_id: str = "",
        model: str = "final",
    ) -> dict:
        self.ensure_loaded()
        content_type = safe_str(content_type).lower().strip()
        if content_type not in {"anime", "manga", "game"}:
            raise ValueError("invalid_random_type")

        points = self._get_distribution_points(content_type)
        if not points:
            raise ValueError("random_no_candidate")

        all_scores = [safe_float(p.get("score", 0.0), 0.0) for p in points]
        all_pops = [safe_int(p.get("popularity", 0), 0) for p in points]
        all_years = [safe_int(p.get("year", 0), 0) for p in points if safe_int(p.get("year", 0), 0) > 0]

        smin = safe_float(score_min, min(all_scores))
        smax = safe_float(score_max, max(all_scores))
        score_ceiling = max(all_scores) if all_scores else 1.0
        if score_ceiling <= 1.2 and (smin > 1.2 or smax > 1.2):
            smin = smin / 10.0
            smax = smax / 10.0
        pmin = safe_int(pop_min, min(all_pops))
        pmax = safe_int(pop_max, max(all_pops))
        ymin = safe_int(year_min, min(all_years) if all_years else 0)
        ymax = safe_int(year_max, max(all_years) if all_years else 0)
        if smin > smax:
            smin, smax = smax, smin
        if pmin > pmax:
            pmin, pmax = pmax, pmin
        if ymin > ymax and ymax > 0:
            ymin, ymax = ymax, ymin

        point_map = {}
        for p in points:
            score_val = safe_float(p.get("score", 0.0), 0.0)
            pop_val = safe_int(p.get("popularity", 0), 0)
            year_val = safe_int(p.get("year", 0), 0)
            if score_val < smin or score_val > smax:
                continue
            if pop_val < pmin or pop_val > pmax:
                continue
            if ymin > 0 and (year_val <= 0 or year_val < ymin):
                continue
            if ymax > 0 and (year_val <= 0 or year_val > ymax):
                continue
            pid = safe_str(p.get("id"))
            if pid:
                point_map[pid] = p

        filter_relaxed = False
        if not point_map:
            # Fallback: if current bounds are too strict, relax to full pool first.
            filter_relaxed = True
            for p in points:
                pid = safe_str(p.get("id"))
                if pid:
                    point_map[pid] = p
        if not point_map:
            raise ValueError("random_no_candidate")

        model_name = safe_str(model).strip() or "final"
        if content_type == "game":
            source_pool = set(self.game_recommend_source_ids_by_model.get(model_name) or [])
            if not source_pool:
                source_pool = set(self.game_recommend_source_ids or [])
        elif content_type == "manga":
            source_pool = set(self.manga_recommend_source_ids_by_model.get(model_name) or [])
            if not source_pool:
                source_pool = set(self.manga_recommend_source_ids or [])
        else:
            source_pool = set(self.anime_recommend_source_ids_by_model.get(model_name) or [])
            if not source_pool:
                source_pool = set(self.anime_recommend_source_ids or [])
        source_pool = {safe_str(x) for x in source_pool if safe_str(x)}

        if content_type == "game":
            valid_item_ids = (
                {safe_str(k) for k in self.meta_by_app.keys()}
                | {safe_str(k) for k in self.profile_by_app.keys()}
                | set(source_pool)
            )
        elif content_type == "manga":
            valid_item_ids = (
                {safe_str(k) for k in self.manga_by_uid.keys()}
                | {safe_str(k) for k in self.manga_assets_by_uid.keys()}
                | {safe_str(k) for k in self.manga_final_by_uid.keys()}
            )
        else:
            valid_item_ids = (
                {safe_str(k) for k in self.anime_by_uid.keys()}
                | {safe_str(k) for k in self.anime_assets_by_uid.keys()}
                | {safe_str(k) for k in self.anime_final_by_uid.keys()}
            )

        candidate_map: Dict[str, dict] = {}
        for pid, raw_point in point_map.items():
            cid = safe_str(pid)
            point = dict(raw_point)
            if content_type == "anime":
                final_info = self.anime_final_by_uid.get(cid, {})
                preferred = normalize_anime_uid(
                    first_nonempty(
                        final_info.get("myanimelist_id"),
                        final_info.get("mal_id"),
                        final_info.get("anime_uid"),
                        cid,
                    )
                )
                if preferred:
                    cid = preferred
            elif content_type == "manga":
                final_info = self.manga_final_by_uid.get(cid, {})
                preferred = normalize_manga_uid(
                    first_nonempty(
                        final_info.get("manga_uid"),
                        cid,
                    )
                )
                if preferred:
                    cid = preferred

            if not cid:
                continue
            if source_pool and cid not in source_pool:
                continue
            if valid_item_ids and cid not in valid_item_ids:
                continue

            point["id"] = cid
            candidate_map[cid] = point

        base_candidates = list(candidate_map.values())
        kw = normalize_query(keyword)
        candidates = base_candidates
        if kw:
            search_hits = self.search(content_type, keyword, 180)
            hit_ids = set()
            for hit in search_hits:
                sid = safe_str(hit.get("app_id") or hit.get("anime_uid") or hit.get("manga_uid"))
                if not sid:
                    continue
                if content_type == "game":
                    sid = normalize_app_id(sid)
                elif content_type == "anime":
                    sid = normalize_anime_uid(sid)
                else:
                    sid = normalize_manga_uid(sid)
                hit_ids.add(sid)
            filtered_by_kw = [x for x in candidates if safe_str(x.get("id")) in hit_ids]
            if filtered_by_kw:
                candidates = filtered_by_kw

        if not candidates:
            candidates = base_candidates
        if not candidates:
            raise ValueError("random_no_candidate")

        exclude_norm = safe_str(exclude_id)
        if exclude_norm:
            if content_type == "game":
                exclude_norm = normalize_app_id(exclude_norm)
            elif content_type == "anime":
                exclude_norm = normalize_anime_uid(exclude_norm)
            else:
                exclude_norm = normalize_manga_uid(exclude_norm)

            if exclude_norm:
                filtered_candidates = [x for x in candidates if safe_str(x.get("id")) != exclude_norm]
                if filtered_candidates:
                    candidates = filtered_candidates

        seed = random.choice(candidates)
        return {
            "success": True,
            "type": content_type,
            "seed": seed,
            "candidate_count": len(candidates),
            "filter_relaxed": bool(filter_relaxed),
        }

    # -------------------- translation coverage --------------------
    @staticmethod
    def _is_mostly_chinese(text: str) -> bool:
        s = safe_str(text).strip()
        if not s:
            return False
        cjk = len(re.findall(r"[\u4e00-\u9fff]", s))
        return cjk >= max(1, len(s) // 5)

    def _coverage_for_file(self, path: str, columns: List[str]) -> dict:
        real_path = path
        if not os.path.exists(real_path):
            return {"path": real_path, "exists": False, "rows": 0, "columns": {}}
        df = read_csv_local(real_path, self.search_roots, required=False)
        if df is None or len(df) == 0:
            return {"path": real_path, "exists": True, "rows": 0, "columns": {}}
        rows = len(df)
        result = {}
        for col in columns:
            if col not in df.columns:
                result[col] = {"exists": False, "filled_ratio": 0.0, "chinese_ratio": 0.0}
                continue
            series = df[col].fillna("").astype(str).str.strip()
            filled = int(series.ne("").sum())
            chinese = int(series.apply(self._is_mostly_chinese).sum())
            result[col] = {
                "exists": True,
                "filled_ratio": round(filled / max(rows, 1), 4),
                "chinese_ratio": round(chinese / max(rows, 1), 4),
                "filled_count": filled,
                "chinese_count": chinese,
            }
        return {"path": real_path, "exists": True, "rows": rows, "columns": result}

    def get_translation_coverage(self) -> dict:
        self.ensure_loaded()
        game = self._coverage_for_file(
            GAME_META_PATH,
            ["name_zh", "short_description_zh", "genres_zh", "categories_zh", "developers_zh", "publishers_zh"],
        )
        anime_assets = self._coverage_for_file(
            ANIME_ASSETS_PATH,
            ["title_display_zh", "description_zh", "theme_text_zh", "creator_text_zh", "studio_text_zh", "genres_text_zh"],
        )
        anime_master = self._coverage_for_file(
            ANIME_MASTER_PATH,
            ["Chinese_title", "description_zh", "themes_zh", "studios_zh"],
        )
        manga_assets = self._coverage_for_file(
            MANGA_ASSETS_PATH,
            ["title_display_zh", "description_zh", "tags_text_zh", "authors_text_zh", "genres_text_zh"],
        )
        manga_master = self._coverage_for_file(
            MANGA_MASTER_PATH,
            ["bgm_title_cn", "description_zh", "tags_zh", "authors_zh"],
        )
        return {
            "success": True,
            "datasets": {
                "game_meta": game,
                "anime_assets": anime_assets,
                "anime_master": anime_master,
                "manga_assets": manga_assets,
                "manga_master": manga_master,
            },
        }

    @staticmethod
    def _push_candidate_text(pool: list[str], text: str, max_chars: int = 220):
        s = clean_description(safe_str(text)).strip()
        if not s:
            return
        if len(s) > max_chars:
            s = s[:max_chars].rstrip() + " ..."
        pool.append(s)

    def _collect_translation_candidates(self, content_type: str, per_type_limit: int = 400) -> list[str]:
        self.ensure_loaded()
        limit = max(10, min(int(per_type_limit), 5000))
        content_type = safe_str(content_type).lower().strip()
        pool: list[str] = []

        if content_type in {"all", "game"}:
            for app_id in list(self.meta_by_app.keys())[:limit]:
                meta = self.meta_by_app.get(app_id, {})
                self._push_candidate_text(pool, first_nonempty(meta.get("short_description"), meta.get("about_the_game")))
                self._push_candidate_text(pool, meta.get("genres"))
                self._push_candidate_text(pool, meta.get("categories"))
                self._push_candidate_text(pool, meta.get("developers"))
                self._push_candidate_text(pool, meta.get("publishers"))

        if content_type in {"all", "anime"}:
            anime_uids = list(
                set(self.anime_by_uid.keys()) | set(self.anime_assets_by_uid.keys()) | set(self.anime_final_by_uid.keys())
            )[:limit]
            for anime_uid in anime_uids:
                row = self.anime_by_uid.get(anime_uid, {})
                asset = self.anime_assets_by_uid.get(anime_uid, {})
                final_info = self.anime_final_by_uid.get(anime_uid, {})
                self._push_candidate_text(
                    pool,
                    first_nonempty(
                        final_info.get("bangumi_summary"),
                        final_info.get("bgm_summary"),
                        final_info.get("mal_description"),
                        asset.get("description_text"),
                        row.get("description_text"),
                    ),
                )
                self._push_candidate_text(
                    pool,
                    first_nonempty(
                        row.get("theme_text"),
                        final_info.get("Themes"),
                        final_info.get("tags_text"),
                        final_info.get("official_tags"),
                    ),
                )
                self._push_candidate_text(
                    pool,
                    first_nonempty(
                        final_info.get("Genre"),
                        final_info.get("Genres"),
                        asset.get("genres_text"),
                        row.get("genres_text"),
                    ),
                )
                self._push_candidate_text(pool, first_nonempty(row.get("creator_text"), final_info.get("Producers")))
                self._push_candidate_text(pool, first_nonempty(row.get("studio_text"), final_info.get("Studios")))

        if content_type in {"all", "manga"}:
            manga_uids = list(
                set(self.manga_by_uid.keys()) | set(self.manga_assets_by_uid.keys()) | set(self.manga_final_by_uid.keys())
            )[:limit]
            for manga_uid in manga_uids:
                row = self.manga_by_uid.get(manga_uid, {})
                asset = self.manga_assets_by_uid.get(manga_uid, {})
                final_info = self.manga_final_by_uid.get(manga_uid, {})
                self._push_candidate_text(
                    pool,
                    first_nonempty(
                        final_info.get("bgm_summary"),
                        final_info.get("mal_description"),
                        final_info.get("mal_background"),
                        asset.get("description_text"),
                        row.get("description_text"),
                        row.get("content_text"),
                    ),
                )
                self._push_candidate_text(pool, first_nonempty(final_info.get("bgm_tags"), asset.get("tags_text"), row.get("tags_text")))
                self._push_candidate_text(
                    pool,
                    first_nonempty(final_info.get("bgm_genres"), final_info.get("mal_genres"), asset.get("genres_text"), row.get("genres_text")),
                )
                self._push_candidate_text(
                    pool,
                    first_nonempty(final_info.get("bgm_authors"), final_info.get("mal_authors"), asset.get("authors_text"), row.get("authors_text")),
                )

        return pool

    def warmup_translation_cache(self, content_type: str = "all", per_type_limit: int = 400) -> dict:
        self.ensure_loaded()
        ctype = safe_str(content_type).lower().strip() or "all"
        texts = self._collect_translation_candidates(ctype, per_type_limit=per_type_limit)
        result = self.translation.prewarm_texts(texts, limit=0, label=f"{ctype}:{per_type_limit}")
        return {
            "success": True,
            "content_type": ctype,
            "per_type_limit": int(per_type_limit),
            "candidate_texts": len(texts),
            "prewarm": result,
            "translation_runtime": self.translation.get_runtime_stats(),
        }

    def get_translation_runtime_status(self) -> dict:
        self.ensure_loaded()
        return {
            "success": True,
            "runtime": self.translation.get_runtime_stats(),
            "coverage": self.get_translation_coverage(),
        }

    # -------------------- graph builder for steam personalization --------------------
    def build_game_region_graph(self, model_name: str, region: str):
        self.ensure_loaded()
        rec_df = self.game_recommend_cache[model_name]
        if rec_df is None or len(rec_df) == 0:
            return {}

        # Avoid ambiguous pandas state where source_app_id exists both as index level and column label.
        # Normalize to plain columns and keep only fields required by Steam PPR.
        region_rows = rec_df.reset_index(drop=True)
        required_cols = [
            "region",
            "source_app_id",
            "rec_app_id",
            "rank",
            "final_score",
            "guardrail_score",
            "meta_similarity_norm",
            "meta_similarity",
            "nlp_similarity_norm",
            "nlp_similarity",
            "region_stat_alignment",
            "avg_sentiment_alignment",
        ]
        keep_cols = [c for c in required_cols if c in region_rows.columns]
        region_rows = region_rows[keep_cols].copy()
        if "region" not in region_rows.columns or "source_app_id" not in region_rows.columns or "rec_app_id" not in region_rows.columns:
            return {}

        # Ensure optional columns exist so tuple unpacking stays stable.
        optional_defaults = {
            "rank": 999,
            "final_score": 0.0,
            "guardrail_score": 0.0,
            "meta_similarity_norm": 0.0,
            "meta_similarity": 0.0,
            "nlp_similarity_norm": 0.0,
            "nlp_similarity": 0.0,
            "region_stat_alignment": 0.0,
            "avg_sentiment_alignment": 0.0,
        }
        for col, default_val in optional_defaults.items():
            if col not in region_rows.columns:
                region_rows[col] = default_val

        region_rows = region_rows[region_rows["region"] == region]
        if len(region_rows) == 0:
            return {}
        region_rows = region_rows.sort_values(["source_app_id", "rank"], ascending=[True, True], kind="mergesort")

        graph = {}
        row_cols = [
            "rec_app_id",
            "rank",
            "final_score",
            "guardrail_score",
            "meta_similarity_norm",
            "meta_similarity",
            "nlp_similarity_norm",
            "nlp_similarity",
            "region_stat_alignment",
            "avg_sentiment_alignment",
        ]
        for source_app_id, sub in region_rows.groupby("source_app_id", sort=False):
            edges = []
            head_rows = sub[row_cols].head(24)
            for (
                rec_app_raw,
                rank_raw,
                final_score_raw,
                guardrail_raw,
                meta_norm_raw,
                meta_raw,
                nlp_norm_raw,
                nlp_raw,
                align_raw,
                align_fallback_raw,
            ) in head_rows.itertuples(index=False, name=None):
                rec_app_id = normalize_app_id(rec_app_raw)
                if not rec_app_id:
                    continue

                final_score = safe_float(final_score_raw, 0.0)
                guardrail_score = safe_float(guardrail_raw, final_score)
                meta_norm = safe_float(meta_norm_raw, safe_float(meta_raw, 0.0))
                nlp_norm = safe_float(nlp_norm_raw, safe_float(nlp_raw, 0.0))
                align = safe_float(align_raw, safe_float(align_fallback_raw, 0.0))
                rank = max(safe_int(rank_raw, 999), 1)

                edge_weight = (
                    0.52 * guardrail_score
                    + 0.22 * meta_norm
                    + 0.14 * nlp_norm
                    + 0.12 * align
                ) / math.log2(rank + 1.5)

                if edge_weight > 0:
                    edges.append(
                        (
                            rec_app_id,
                            float(edge_weight),
                            {
                                "rec_app_id": rec_app_id,
                                "rank": rank,
                                "final_score": final_score,
                                "guardrail_score": guardrail_score,
                                "meta_similarity_norm": meta_norm,
                                "nlp_similarity_norm": nlp_norm,
                                "region_stat_alignment": align,
                            },
                        )
                    )

            total = sum(w for _, w, _ in edges)
            if total > 0:
                graph[source_app_id] = [(dst, w / total, rd) for dst, w, rd in edges]

        return graph
