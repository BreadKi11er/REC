import ast
import json
import math
import os
import re
import time
from collections import Counter

import pandas as pd

# ============================================================
# C2.4.3_rerank_manga_recommendations_with_clean_structure.py
# 目标：
# 1) 在 manga_recommendations_v2.csv 基础上做“干净结构 + 元数据”重排
# 2) 直接从原始漫画主表提取更干净的作者/连载/题材/年份/类型/状态
# 3) 修正当前结构字段污染、评论相似度过强的问题
# ============================================================

INPUT_RECOMMENDATION_CSV = r"manga_recommendations_v2.csv"
INPUT_MASTER_MANGA_CSV = r"BGM&MAL&CS_books_FINAL.csv"   # !!! 改成你的漫画主条目总表真实文件名

OUTPUT_RECOMMENDATION_CSV = r"manga_recommendations_v3_clean.csv"
OUTPUT_REPORT_MD = r"C2.4.3_clean_structure_rerank_report.md"

TEST_MODE = False
TEST_MAX_ROWS = 100000

PROGRESS_EVERY_ROWS = 3000
PROGRESS_EVERY_SECONDS = 1.2

# ============================================================
# bonus / penalty 参数
# ============================================================

# clean structure / taxonomy bonus
BONUS_AUTHOR_OVERLAP = 0.060
BONUS_SERIALIZATION_OVERLAP = 0.040
BONUS_GENRE_OVERLAP_HIGH = 0.045
BONUS_GENRE_OVERLAP_MID = 0.022
BONUS_THEME_OVERLAP_HIGH = 0.035
BONUS_THEME_OVERLAP_MID = 0.018
BONUS_TAG_OVERLAP_HIGH = 0.018
BONUS_TAG_OVERLAP_MID = 0.008
BONUS_DEMOGRAPHIC_MATCH = 0.018
BONUS_SAME_ITEM_TYPE = 0.018
BONUS_SAME_STATUS_BUCKET = 0.012
BONUS_YEAR_GAP_LE_5 = 0.020
BONUS_YEAR_GAP_LE_12 = 0.010
BONUS_GENRE_THEME_BOTH = 0.015

CLEAN_STRUCTURE_SCORE_WEIGHT = 0.10
CLEAN_TAXONOMY_SCORE_WEIGHT = 0.08

# penalties
PENALTY_HIGH_REVIEW_LOW_SUPPORT = 0.070
PENALTY_ALMOST_NO_SUPPORT = 0.060
PENALTY_HUGE_YEAR_GAP_NO_SUPPORT = 0.030
PENALTY_TYPE_MISMATCH_NO_SUPPORT = 0.030

# thresholds
GENRE_OVERLAP_HIGH = 0.25
GENRE_OVERLAP_MID = 0.12
THEME_OVERLAP_HIGH = 0.20
THEME_OVERLAP_MID = 0.10
TAG_OVERLAP_HIGH = 0.18
TAG_OVERLAP_MID = 0.08

HIGH_REVIEW_NLP_NORM = 0.90
HIGH_REGION_ALIGN = 0.90
LOW_CONTENT_NORM = 0.25
LOW_CLEAN_STRUCTURE = 0.08
LOW_CLEAN_TAXONOMY = 0.08
BIG_YEAR_GAP = 15

# ============================================================
# 原始主表字段
# ============================================================

COL_BGM_ID = "bgm_id"

TITLE_COLS = [
    "bgm_title_cn",
    "bgm_title_jp",
    "mal_title_en",
    "mal_title_jp",
    "cs_title",
]

AUTHOR_COLS = [
    "mal_authors",
    "bgm_authors",
]

SERIALIZATION_COLS = [
    "mal_serialization",
]

GENRE_COLS = [
    "mal_genres",
]

THEME_COLS = [
    "mal_themes",
]

DEMOGRAPHIC_COLS = [
    "mal_demographic",
]

TAG_COLS = [
    "bgm_tags",
]

DATE_COLS = [
    "bgm_date",
    "mal_publishing_date",
]

TYPE_COLS = [
    "mal_item_type",
    "bgm_type",
]

STATUS_COLS = [
    "mal_status",
]

# ============================================================
# 清洗规则
# ============================================================

DROP_EXACT = {
    "",
    "出版社",
    "漫画",
    "日本漫画",
    "一般向漫画",
    "台版",
    "日本",
    "完结",
    "已完结",
    "连载中",
    "連載中",
    "連載",
    "原创",
    "原作",
    "comic",
    "manga",
    "manhua",
    "manhwa",
}

DROP_REGEX = [
    r"^\d+$",
    r"^(19|20)\d{2}$",
    r"^(19|20)\d{2}年$",
    r"^[\W_]+$",
]

SERIALIZATION_HINTS = [
    "jump", "magazine", "ace", "young", "big comic", "comic", "gangan", "sunday",
    "ジャンプ", "マガジン", "エース", "サンデー", "コミック", "ヤング"
]

PUBLISHER_HINTS = [
    "社", "出版社", "書店", "社出版", "press", "media", "文庫", "kadokawa",
    "講談社", "集英社", "小学館", "白泉社", "角川", "東立", "青文", "尖端"
]


def normalize_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    return x


def normalize_id_from_manga_uid(x):
    """
    bgm_268279 -> 268279
    """
    s = normalize_text(x)
    if not s:
        return ""
    m = re.search(r"(\d+)$", s)
    return m.group(1) if m else s


def safe_float(x, default=0.0):
    try:
        v = float(pd.to_numeric(x, errors="coerce"))
        if math.isnan(v):
            return default
        return v
    except Exception:
        return default


def safe_json_loads(x, default):
    if pd.isna(x) or x == "":
        return default
    try:
        return json.loads(x)
    except Exception:
        return default


def parse_list_like(x):
    """
    兼容：
    - ["A", "B"]
    - ['A', 'B']
    - A, B, C
    """
    if pd.isna(x):
        return []

    s = str(x).strip()
    if not s:
        return []

    if s.startswith("[") and s.endswith("]"):
        try:
            vals = json.loads(s)
            if isinstance(vals, list):
                return vals
        except Exception:
            pass
        try:
            vals = ast.literal_eval(s)
            if isinstance(vals, list):
                return vals
        except Exception:
            pass

    parts = re.split(r"[|,/;，、]+", s)
    return [p.strip() for p in parts if str(p).strip()]


def clean_generic_token(x):
    x = normalize_text(x).lower()

    if not x:
        return ""

    x = re.sub(r"\([^)]*\)", "", x)
    x = re.sub(r"（[^）]*）", "", x)
    x = normalize_text(x).lower()

    if not x or x in DROP_EXACT:
        return ""

    for p in DROP_REGEX:
        if re.fullmatch(p, x):
            return ""

    return x


def clean_author_token(x):
    x = clean_generic_token(x)
    if not x:
        return ""

    # 去掉明显出版社/连载平台残留
    for hint in PUBLISHER_HINTS:
        if hint in x:
            return ""
    for hint in SERIALIZATION_HINTS:
        if hint in x:
            return ""

    # 太像标签的也剔除
    if x in {"热血", "战斗", "悬疑", "治愈", "校园", "奇幻", "百合", "恋爱"}:
        return ""

    return x


def clean_serialization_token(x):
    x = clean_generic_token(x)
    if not x:
        return ""

    # 只保留更像连载平台/刊物名的项
    if any(h in x for h in SERIALIZATION_HINTS):
        return x

    # 如果是普通词，丢掉
    return ""


def clean_genre_theme_token(x):
    x = clean_generic_token(x)
    if not x:
        return ""
    if x in DROP_EXACT:
        return ""
    return x


def clean_tag_token(x):
    x = clean_generic_token(x)
    if not x:
        return ""

    # 去掉年份、宽泛无效词
    if re.fullmatch(r"(19|20)\d{2}", x):
        return ""
    if x in {"漫画", "日本漫画", "一般向漫画", "台版", "日本", "连载", "完结", "已完结"}:
        return ""

    # 去掉出版社/刊物名痕迹
    for hint in PUBLISHER_HINTS:
        if hint in x:
            return ""
    for hint in SERIALIZATION_HINTS:
        if hint in x:
            return ""

    return x


def dedup_clean(values, cleaner):
    out = []
    seen = set()
    for v in values:
        cv = cleaner(v)
        if cv and cv not in seen:
            out.append(cv)
            seen.add(cv)
    return out


def jaccard(a, b):
    a = set(a)
    b = set(b)
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return 0.0 if union == 0 else inter / union


def parse_year_from_value(x):
    s = normalize_text(x)
    if not s:
        return None
    m = re.search(r"(19|20)\d{2}", s)
    if m:
        return int(m.group(0))
    try:
        v = int(float(s))
        if 1900 <= v <= 2100:
            return v
    except Exception:
        pass
    return None


def normalize_item_type(x):
    s = normalize_text(x).lower()
    if not s:
        return ""

    if "one-shot" in s or "oneshot" in s:
        return "one_shot"
    if "manga" in s:
        return "manga"
    if "manhwa" in s:
        return "manhwa"
    if "manhua" in s:
        return "manhua"
    if "novel" in s:
        return "novel"

    # bgm_type 兜底
    if s == "1":
        return "manga"
    return s


def normalize_status_bucket(x):
    s = normalize_text(x).lower()
    if not s:
        return ""

    if "publishing" in s or "连载" in s:
        return "publishing"
    if "finished" in s or "completed" in s or "完结" in s:
        return "finished"
    if "hiatus" in s or "休载" in s:
        return "hiatus"
    if "discontinued" in s or "cancel" in s:
        return "discontinued"
    return s


class ProgressTracker:
    def __init__(self, total_rows):
        self.total_rows = max(int(total_rows), 0)
        self.start_time = time.time()
        self.last_print_time = self.start_time
        self.last_print_rows = 0
        self.processed_rows = 0

    @staticmethod
    def _fmt_seconds(seconds):
        seconds = max(float(seconds), 0.0)
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        return f"{m:02d}:{s:02d}"

    def _bar(self, width=28):
        if self.total_rows <= 0:
            return "[" + ("=" * width) + "]"
        ratio = min(max(self.processed_rows / self.total_rows, 0.0), 1.0)
        filled = int(width * ratio)
        return "[" + ("=" * filled) + ("-" * (width - filled)) + "]"

    def maybe_print(self, force=False):
        now = time.time()
        delta_rows = self.processed_rows - self.last_print_rows
        delta_time = now - self.last_print_time

        if not force and delta_rows < PROGRESS_EVERY_ROWS and delta_time < PROGRESS_EVERY_SECONDS:
            return

        elapsed = now - self.start_time
        speed = self.processed_rows / elapsed if elapsed > 0 else 0.0

        if self.total_rows > 0:
            remaining = max(self.total_rows - self.processed_rows, 0)
            eta = remaining / speed if speed > 0 else 0.0
            pct = self.processed_rows / self.total_rows * 100.0
            msg = (
                f"\r{self._bar()} {pct:6.2f}%  "
                f"{self.processed_rows:,}/{self.total_rows:,}  "
                f"elapsed={self._fmt_seconds(elapsed)}  "
                f"speed={speed:,.0f} rows/s  "
                f"eta={self._fmt_seconds(eta)}"
            )
        else:
            msg = (
                f"\r{self._bar()} rows={self.processed_rows:,}  "
                f"elapsed={self._fmt_seconds(elapsed)}  "
                f"speed={speed:,.0f} rows/s"
            )
        print(msg, end="", flush=True)
        self.last_print_time = now
        self.last_print_rows = self.processed_rows

    def add(self, n=1):
        self.processed_rows += n
        self.maybe_print(force=False)

    def finish(self):
        self.maybe_print(force=True)
        print()


# ============================================================
# 读取主表，建立 clean lookup
# ============================================================

def first_existing_value(row_dict, cols):
    for c in cols:
        if c in row_dict and normalize_text(row_dict[c]):
            return row_dict[c]
    return ""


def load_master_clean_lookup(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到漫画主条目总表: {path}")

    df = pd.read_csv(path, low_memory=False)

    if COL_BGM_ID not in df.columns:
        raise ValueError(f"主表缺少必要列: {COL_BGM_ID}")

    lookup = {}

    for _, row in df.iterrows():
        row_dict = row.to_dict()

        bgm_id = normalize_text(row_dict.get(COL_BGM_ID, ""))
        if not bgm_id:
            continue

        author_vals = []
        for c in AUTHOR_COLS:
            if c in row_dict and normalize_text(row_dict[c]):
                author_vals.extend(parse_list_like(row_dict[c]))

        serialization_vals = []
        for c in SERIALIZATION_COLS:
            if c in row_dict and normalize_text(row_dict[c]):
                serialization_vals.extend(parse_list_like(row_dict[c]))

        genre_vals = []
        for c in GENRE_COLS:
            if c in row_dict and normalize_text(row_dict[c]):
                genre_vals.extend(parse_list_like(row_dict[c]))

        theme_vals = []
        for c in THEME_COLS:
            if c in row_dict and normalize_text(row_dict[c]):
                theme_vals.extend(parse_list_like(row_dict[c]))

        demographic_vals = []
        for c in DEMOGRAPHIC_COLS:
            if c in row_dict and normalize_text(row_dict[c]):
                demographic_vals.extend(parse_list_like(row_dict[c]))

        tag_vals = []
        for c in TAG_COLS:
            if c in row_dict and normalize_text(row_dict[c]):
                tag_vals.extend(parse_list_like(row_dict[c]))

        year_val = first_existing_value(row_dict, DATE_COLS)
        type_val = first_existing_value(row_dict, TYPE_COLS)
        status_val = first_existing_value(row_dict, STATUS_COLS)

        authors = dedup_clean(author_vals, clean_author_token)
        serializations = dedup_clean(serialization_vals, clean_serialization_token)
        genres = dedup_clean(genre_vals, clean_genre_theme_token)
        themes = dedup_clean(theme_vals, clean_genre_theme_token)
        demographics = dedup_clean(demographic_vals, clean_genre_theme_token)
        tags = dedup_clean(tag_vals, clean_tag_token)

        lookup[bgm_id] = {
            "authors": set(authors),
            "serializations": set(serializations),
            "genres": set(genres),
            "themes": set(themes),
            "demographics": set(demographics),
            "tags": set(tags),
            "year": parse_year_from_value(year_val),
            "item_type": normalize_item_type(type_val),
            "status_bucket": normalize_status_bucket(status_val),
            "title_preview": normalize_text(first_existing_value(row_dict, TITLE_COLS)),
        }

    return lookup


# ============================================================
# 核心特征与重排
# ============================================================

def compute_clean_features(src, rec):
    author_j = jaccard(src["authors"], rec["authors"])
    serialization_j = jaccard(src["serializations"], rec["serializations"])
    genre_j = jaccard(src["genres"], rec["genres"])
    theme_j = jaccard(src["themes"], rec["themes"])
    demographic_j = jaccard(src["demographics"], rec["demographics"])
    tag_j = jaccard(src["tags"], rec["tags"])

    year_gap = -1
    if src["year"] is not None and rec["year"] is not None:
        year_gap = abs(src["year"] - rec["year"])

    same_item_type = 1 if src["item_type"] and src["item_type"] == rec["item_type"] else 0
    same_status_bucket = 1 if src["status_bucket"] and src["status_bucket"] == rec["status_bucket"] else 0

    clean_structure_score = (
        0.45 * author_j +
        0.35 * serialization_j +
        0.20 * demographic_j
    )

    clean_taxonomy_score = (
        0.45 * genre_j +
        0.30 * theme_j +
        0.25 * tag_j
    )

    return {
        "clean_author_jaccard": round(author_j, 6),
        "clean_serialization_jaccard": round(serialization_j, 6),
        "clean_genre_jaccard": round(genre_j, 6),
        "clean_theme_jaccard": round(theme_j, 6),
        "clean_demographic_jaccard": round(demographic_j, 6),
        "clean_tag_jaccard": round(tag_j, 6),
        "clean_year_gap": year_gap,
        "clean_same_item_type": same_item_type,
        "clean_same_status_bucket": same_status_bucket,
        "clean_structure_score": round(clean_structure_score, 6),
        "clean_taxonomy_score": round(clean_taxonomy_score, 6),
    }


def rerank_row(row, lookup, stats):
    src_id = normalize_id_from_manga_uid(row.get("source_manga_uid", ""))
    rec_id = normalize_id_from_manga_uid(row.get("rec_manga_uid", ""))

    src = lookup.get(src_id)
    rec = lookup.get(rec_id)

    final_score = safe_float(row.get("final_score", 0.0))
    content_norm = safe_float(row.get("content_similarity_norm", 0.0))
    review_norm = safe_float(row.get("review_nlp_similarity_norm", 0.0))
    region_align = safe_float(row.get("region_stat_alignment", 0.0))

    if src is None or rec is None:
        return {
            "clean_author_jaccard": 0.0,
            "clean_serialization_jaccard": 0.0,
            "clean_genre_jaccard": 0.0,
            "clean_theme_jaccard": 0.0,
            "clean_demographic_jaccard": 0.0,
            "clean_tag_jaccard": 0.0,
            "clean_year_gap": -1,
            "clean_same_item_type": 0,
            "clean_same_status_bucket": 0,
            "clean_structure_score": 0.0,
            "clean_taxonomy_score": 0.0,
            "clean_bonus": 0.0,
            "clean_penalty": 0.0,
            "clean_rerank_score": final_score,
            "clean_rerank_reasons": "missing_master_lookup"
        }

    feat = compute_clean_features(src, rec)

    bonus = 0.0
    penalty = 0.0
    reasons = []

    # ===== bonus =====
    if feat["clean_author_jaccard"] > 0:
        bonus += BONUS_AUTHOR_OVERLAP * min(feat["clean_author_jaccard"] / 0.25, 1.0)
        reasons.append("author_overlap")
        stats["reason_counter"]["author_overlap"] += 1

    if feat["clean_serialization_jaccard"] > 0:
        bonus += BONUS_SERIALIZATION_OVERLAP * min(feat["clean_serialization_jaccard"] / 0.25, 1.0)
        reasons.append("serialization_overlap")
        stats["reason_counter"]["serialization_overlap"] += 1

    if feat["clean_genre_jaccard"] >= GENRE_OVERLAP_HIGH:
        bonus += BONUS_GENRE_OVERLAP_HIGH
        reasons.append("genre_overlap_high")
        stats["reason_counter"]["genre_overlap_high"] += 1
    elif feat["clean_genre_jaccard"] >= GENRE_OVERLAP_MID:
        bonus += BONUS_GENRE_OVERLAP_MID
        reasons.append("genre_overlap_mid")
        stats["reason_counter"]["genre_overlap_mid"] += 1

    if feat["clean_theme_jaccard"] >= THEME_OVERLAP_HIGH:
        bonus += BONUS_THEME_OVERLAP_HIGH
        reasons.append("theme_overlap_high")
        stats["reason_counter"]["theme_overlap_high"] += 1
    elif feat["clean_theme_jaccard"] >= THEME_OVERLAP_MID:
        bonus += BONUS_THEME_OVERLAP_MID
        reasons.append("theme_overlap_mid")
        stats["reason_counter"]["theme_overlap_mid"] += 1

    if feat["clean_tag_jaccard"] >= TAG_OVERLAP_HIGH:
        bonus += BONUS_TAG_OVERLAP_HIGH
        reasons.append("tag_overlap_high")
        stats["reason_counter"]["tag_overlap_high"] += 1
    elif feat["clean_tag_jaccard"] >= TAG_OVERLAP_MID:
        bonus += BONUS_TAG_OVERLAP_MID
        reasons.append("tag_overlap_mid")
        stats["reason_counter"]["tag_overlap_mid"] += 1

    if feat["clean_demographic_jaccard"] > 0:
        bonus += BONUS_DEMOGRAPHIC_MATCH
        reasons.append("demographic_match")
        stats["reason_counter"]["demographic_match"] += 1

    if feat["clean_same_item_type"] == 1:
        bonus += BONUS_SAME_ITEM_TYPE
        reasons.append("same_item_type")
        stats["reason_counter"]["same_item_type"] += 1

    if feat["clean_same_status_bucket"] == 1:
        bonus += BONUS_SAME_STATUS_BUCKET
        reasons.append("same_status_bucket")
        stats["reason_counter"]["same_status_bucket"] += 1

    if feat["clean_year_gap"] >= 0:
        if feat["clean_year_gap"] <= 5:
            bonus += BONUS_YEAR_GAP_LE_5
            reasons.append("year_gap_le_5")
            stats["reason_counter"]["year_gap_le_5"] += 1
        elif feat["clean_year_gap"] <= 12:
            bonus += BONUS_YEAR_GAP_LE_12
            reasons.append("year_gap_le_12")
            stats["reason_counter"]["year_gap_le_12"] += 1

    if feat["clean_genre_jaccard"] > 0 and feat["clean_theme_jaccard"] > 0:
        bonus += BONUS_GENRE_THEME_BOTH
        reasons.append("genre_theme_both")
        stats["reason_counter"]["genre_theme_both"] += 1

    # ===== penalty =====
    weak_clean_support = (
        feat["clean_structure_score"] < LOW_CLEAN_STRUCTURE and
        feat["clean_taxonomy_score"] < LOW_CLEAN_TAXONOMY
    )

    if (
        review_norm >= HIGH_REVIEW_NLP_NORM and
        region_align >= HIGH_REGION_ALIGN and
        content_norm < LOW_CONTENT_NORM and
        weak_clean_support
    ):
        penalty += PENALTY_HIGH_REVIEW_LOW_SUPPORT
        reasons.append("high_review_low_clean_support")
        stats["reason_counter"]["high_review_low_clean_support"] += 1

    if (
        feat["clean_author_jaccard"] == 0 and
        feat["clean_serialization_jaccard"] == 0 and
        feat["clean_genre_jaccard"] == 0 and
        feat["clean_theme_jaccard"] == 0 and
        feat["clean_tag_jaccard"] == 0 and
        content_norm < LOW_CONTENT_NORM
    ):
        penalty += PENALTY_ALMOST_NO_SUPPORT
        reasons.append("almost_no_clean_support")
        stats["reason_counter"]["almost_no_clean_support"] += 1

    if feat["clean_year_gap"] >= BIG_YEAR_GAP and weak_clean_support:
        penalty += PENALTY_HUGE_YEAR_GAP_NO_SUPPORT
        reasons.append("huge_year_gap_no_support")
        stats["reason_counter"]["huge_year_gap_no_support"] += 1

    if feat["clean_same_item_type"] == 0 and weak_clean_support:
        penalty += PENALTY_TYPE_MISMATCH_NO_SUPPORT
        reasons.append("type_mismatch_no_support")
        stats["reason_counter"]["type_mismatch_no_support"] += 1

    clean_rerank_score = (
        final_score
        + bonus
        - penalty
        + CLEAN_STRUCTURE_SCORE_WEIGHT * feat["clean_structure_score"]
        + CLEAN_TAXONOMY_SCORE_WEIGHT * feat["clean_taxonomy_score"]
    )

    return {
        **feat,
        "clean_bonus": round(bonus, 6),
        "clean_penalty": round(penalty, 6),
        "clean_rerank_score": round(clean_rerank_score, 6),
        "clean_rerank_reasons": "|".join(reasons) if reasons else ""
    }


# ============================================================
# 主流程
# ============================================================

def main():
    print("========== 开始执行 C2.4.3 漫画干净结构重排 ==========")

    if not os.path.exists(INPUT_RECOMMENDATION_CSV):
        raise FileNotFoundError(f"找不到推荐文件: {INPUT_RECOMMENDATION_CSV}")

    lookup = load_master_clean_lookup(INPUT_MASTER_MANGA_CSV)
    print(f"已加载 clean master 条目数: {len(lookup):,}")

    rec_df = pd.read_csv(INPUT_RECOMMENDATION_CSV, low_memory=False)
    if TEST_MODE:
        rec_df = rec_df.head(TEST_MAX_ROWS).copy()

    required_cols = {
        "source_manga_uid", "source_title_display", "region", "rank",
        "rec_manga_uid", "rec_title_display",
        "final_score", "content_similarity_norm",
        "review_nlp_similarity_norm", "region_stat_alignment"
    }
    missing = [c for c in required_cols if c not in rec_df.columns]
    if missing:
        raise ValueError(f"推荐文件缺少必要列: {missing}")

    total_rows = len(rec_df)
    print(f"待处理推荐行数: {total_rows:,}")

    tracker = ProgressTracker(total_rows)
    stats = {"reason_counter": Counter()}

    extra_rows = []
    for _, row in rec_df.iterrows():
        extra_rows.append(rerank_row(row, lookup, stats))
        tracker.add(1)

    tracker.finish()

    extra_df = pd.DataFrame(extra_rows)
    out_df = rec_df.copy()
    for col in extra_df.columns:
        out_df[col] = extra_df[col]

    out_df["rank_old_v2"] = out_df["rank"]
    out_df["region"] = out_df["region"].astype(str).str.strip().str.lower()

    out_df = out_df.sort_values(
        by=["source_manga_uid", "region", "clean_rerank_score", "final_score", "content_similarity_norm"],
        ascending=[True, True, False, False, False]
    ).reset_index(drop=True)

    out_df["rank"] = out_df.groupby(["source_manga_uid", "region"]).cumcount() + 1
    out_df["rank_delta"] = out_df["rank_old_v2"] - out_df["rank"]

    out_df.to_csv(OUTPUT_RECOMMENDATION_CSV, index=False, encoding="utf-8-sig")

    lines = []
    lines.append("# C2.4.3 漫画干净结构重排报告\n")
    lines.append(f"- 输入推荐行数: {len(rec_df):,}")
    lines.append(f"- 输出推荐行数: {len(out_df):,}")
    lines.append("")

    lines.append("## 规则触发计数")
    if stats["reason_counter"]:
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        lines.append(reason_df.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    show_cols = [
        "source_title_display", "region", "rec_title_display",
        "rank_old_v2", "rank", "rank_delta",
        "final_score", "clean_rerank_score",
        "content_similarity_norm", "review_nlp_similarity_norm", "region_stat_alignment",
        "clean_author_jaccard", "clean_serialization_jaccard",
        "clean_genre_jaccard", "clean_theme_jaccard",
        "clean_demographic_jaccard", "clean_tag_jaccard",
        "clean_year_gap", "clean_same_item_type", "clean_same_status_bucket",
        "clean_structure_score", "clean_taxonomy_score",
        "clean_bonus", "clean_penalty", "clean_rerank_reasons"
    ]
    show_cols = [c for c in show_cols if c in out_df.columns]

    moved_up = out_df.sort_values(
        by=["rank_delta", "clean_rerank_score"],
        ascending=[False, False]
    )
    lines.append("## 排名前移最大 Top 100")
    lines.append(moved_up.head(100)[show_cols].to_string(index=False))
    lines.append("")

    moved_down = out_df.sort_values(
        by=["rank_delta", "clean_rerank_score"],
        ascending=[True, False]
    )
    lines.append("## 排名后移最大 Top 100")
    lines.append(moved_down.head(100)[show_cols].to_string(index=False))
    lines.append("")

    weak_support = out_df[
        (out_df["clean_structure_score"] < LOW_CLEAN_STRUCTURE) &
        (out_df["clean_taxonomy_score"] < LOW_CLEAN_TAXONOMY)
    ].copy()

    lines.append("## clean support 很弱的样本 Top 120")
    if len(weak_support) > 0:
        weak_support = weak_support.sort_values(
            by=["clean_penalty", "review_nlp_similarity_norm", "region_stat_alignment"],
            ascending=[False, False, False]
        )
        weak_cols = [c for c in show_cols if c in weak_support.columns]
        lines.append(weak_support.head(120)[weak_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("\n========== C2.4.3 执行完成 ==========")
    print(f"输出推荐文件: {OUTPUT_RECOMMENDATION_CSV}")
    print(f"输出报告: {OUTPUT_REPORT_MD}")

    if stats["reason_counter"]:
        print("\n[Top 规则触发]")
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        print(reason_df.head(20).to_string(index=False))


if __name__ == "__main__":
    main()