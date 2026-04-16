import math
import os
import re
import time
from collections import Counter

import pandas as pd

# ============================================================
# A5.5.3_rerank_anime_recommendations_with_taxonomy.py
# 目标：
# 1) 在 anime_recommendations_v6_metadata.csv 基础上继续重排
# 2) 显式加入 genre / theme / tag overlap
# 3) 修正 same_source_material / same_type / year_gap 过宽的问题
# ============================================================

INPUT_RECOMMENDATION_CSV = r"anime_recommendations_v6_metadata.csv"
INPUT_MASTER_ANIME_CSV = r"BGM&MAL&ANK_Anime_Final.csv"

OUTPUT_RECOMMENDATION_CSV = r"anime_recommendations_v7_taxonomy.csv"
OUTPUT_REPORT_MD = r"A5.5.3_taxonomy_rerank_report.md"

TEST_MODE = False
TEST_MAX_ROWS = 100000

PROGRESS_EVERY_ROWS = 3000
PROGRESS_EVERY_SECONDS = 1.2

# ============================================================
# taxonomy bonus / penalty 参数
# ============================================================

# 显式 taxonomy overlap bonus
BONUS_GENRE_OVERLAP_HIGH = 0.055
BONUS_GENRE_OVERLAP_MID = 0.028

BONUS_THEME_OVERLAP_HIGH = 0.045
BONUS_THEME_OVERLAP_MID = 0.022

BONUS_TAG_OVERLAP_HIGH = 0.020
BONUS_TAG_OVERLAP_MID = 0.010

BONUS_GENRE_THEME_BOTH = 0.018

# taxonomy 连续分加权
TAXONOMY_SCORE_WEIGHT = 0.085

# penalty
PENALTY_SOURCE_ONLY_NO_TAXONOMY = 0.065
PENALTY_TYPE_YEAR_ONLY_NO_TAXONOMY = 0.055
PENALTY_THEME_NLP_HIGH_BUT_TAXONOMY_WEAK = 0.060
PENALTY_HUGE_YEAR_GAP_AND_NO_TAXONOMY = 0.040

# 阈值
GENRE_OVERLAP_HIGH = 0.25
GENRE_OVERLAP_MID = 0.12

THEME_OVERLAP_HIGH = 0.20
THEME_OVERLAP_MID = 0.10

TAG_OVERLAP_HIGH = 0.15
TAG_OVERLAP_MID = 0.08

TAXONOMY_WEAK = 0.03
TAXONOMY_LOW = 0.08

HIGH_THEME_NORM = 0.65
HIGH_NLP_NORM = 0.60
LOW_STRUCTURAL_SCORE = 0.10
LOW_CREATOR_NORM = 0.05
BIG_YEAR_GAP = 15

# ============================================================
# 原始表字段
# ============================================================

TITLE_CANDIDATE_COLS = [
    "Chinese_title",
    "title",
    "中文名[CN]",
    "日文名[JP]",
    "英文名[EN]",
    "罗马音[JPTR]",
    "bangumi_title_cn",
    "bangumi_title_jp",
]

GENRE_COLS = [
    "Genres",
    "Genre",
    "bangumi_genre",
]

THEME_COLS = [
    "Themes",
    "官方标签",
]

TAG_COLS = [
    "标签（标记量前十）",
    "bangumi_tags",
]

# ============================================================
# 过滤掉过泛 / 非 taxonomy 的 token
# ============================================================

DROP_EXACT = {
    "",
    "tv", "ova", "oad", "ona", "movie", "film", "special", "web", "anime", "动画", "アニメ",
    "original", "原创", "manga", "漫画", "light novel", "lightnovel", "轻小说", "novel", "小说",
    "game", "游戏", "visual novel", "galgame",
    "japan", "日本", "japanese",
    "spring", "summer", "fall", "autumn", "winter",
    "神作", "经典", "新番", "tv动画", "日本动画",
    "1990s", "2000s", "2010s", "90年代",
    "male", "female"
}

DROP_REGEX = [
    r"^\d+$",
    r"^(19|20)\d{2}$",
    r"^(19|20)\d{2}年$",
    r"^(spring|summer|fall|autumn|winter)\s*(19|20)\d{2}$",
    r"^[\W_]+$",
    r"^h[1-6]$",
]

# 制作体系词不计入 taxonomy，避免和 A5.5.1 重复
STAFF_STUDIO_HINTS = {
    "sunrise", "bones", "mappa", "shaft", "madhouse", "toei", "kyoto animation", "kyoani",
    "production i.g", "wit studio", "a-1 pictures", "cloverworks",
    "渡辺信一郎", "渡边信一郎", "菅野よう子", "菅野洋子", "林原めぐみ", "山寺宏一",
}

# source material 词不计入 taxonomy，避免和 A5.5.2 重复
SOURCE_MATERIAL_HINTS = {
    "original", "原创", "manga", "漫画", "light novel", "轻小说", "novel", "小说", "game", "游戏"
}


def normalize_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    return x


def normalize_title(x):
    x = normalize_text(x)
    x = x.lower()
    x = x.replace("（", "(").replace("）", ")")
    x = x.replace("：", ":")
    x = x.replace("～", "~")
    x = x.replace("·", "")
    x = x.replace("・", "")
    x = x.replace(" ", "")
    return x


def safe_float(x, default=0.0):
    try:
        v = float(pd.to_numeric(x, errors="coerce"))
        if math.isnan(v):
            return default
        return v
    except Exception:
        return default


def parse_multi_token_field(x):
    """
    兼容：
    - A, B, C
    - A|B|C
    - A / B / C
    - 中文字段里空格分隔的热门标签
    """
    s = normalize_text(x)
    if not s:
        return []

    # 先按强分隔符
    if any(sep in s for sep in ["|", ",", "、", "，", ";", "/", "／"]):
        parts = re.split(r"\||,|、|，|;|/|／", s)
    else:
        # 对“标签（标记量前十）”这类空格分隔字段使用空格拆分
        parts = s.split()

    out = []
    for p in parts:
        p = normalize_text(p).lower()
        if p:
            out.append(p)
    return out


def clean_taxonomy_token(x):
    x = normalize_text(x).lower()
    if not x:
        return ""

    # 去括号内容
    x = re.sub(r"\([^)]*\)", "", x)
    x = re.sub(r"（[^）]*）", "", x)
    x = normalize_text(x).lower()

    if not x or x in DROP_EXACT:
        return ""

    for p in DROP_REGEX:
        if re.fullmatch(p, x):
            return ""

    if x in STAFF_STUDIO_HINTS:
        return ""

    if x in SOURCE_MATERIAL_HINTS:
        return ""

    # 长度太短
    if len(x) <= 1:
        return ""

    return x


def clean_token_set_from_fields(row_dict, cols):
    out = set()
    for c in cols:
        if c in row_dict and normalize_text(row_dict[c]):
            vals = parse_multi_token_field(row_dict[c])
            for v in vals:
                cv = clean_taxonomy_token(v)
                if cv:
                    out.add(cv)
    return out


def jaccard(a, b):
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    if union == 0:
        return 0.0
    return inter / union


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
# 读取原始主表，建立 title -> taxonomy lookup
# ============================================================

def load_master_taxonomy(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到原始动画主表文件: {path}")

    df = pd.read_csv(path, low_memory=False)

    lookup = {}

    for _, row in df.iterrows():
        row_dict = row.to_dict()

        meta = {
            "genre_set": clean_token_set_from_fields(row_dict, GENRE_COLS),
            "theme_set": clean_token_set_from_fields(row_dict, THEME_COLS),
            "tag_set": clean_token_set_from_fields(row_dict, TAG_COLS),
        }

        for tc in TITLE_CANDIDATE_COLS:
            if tc in row_dict:
                title_norm = normalize_title(row_dict[tc])
                if title_norm and title_norm not in lookup:
                    lookup[title_norm] = meta

    return lookup


# ============================================================
# taxonomy 特征与重排
# ============================================================

def compute_taxonomy_features(src_tax, rec_tax):
    genre_overlap = jaccard(src_tax.get("genre_set", set()), rec_tax.get("genre_set", set()))
    theme_overlap = jaccard(src_tax.get("theme_set", set()), rec_tax.get("theme_set", set()))
    tag_overlap = jaccard(src_tax.get("tag_set", set()), rec_tax.get("tag_set", set()))

    taxonomy_score = (
        0.50 * genre_overlap +
        0.30 * theme_overlap +
        0.20 * tag_overlap
    )

    return {
        "genre_overlap": round(genre_overlap, 6),
        "theme_overlap": round(theme_overlap, 6),
        "tag_overlap": round(tag_overlap, 6),
        "taxonomy_score": round(taxonomy_score, 6),
    }


def rerank_row(row, taxonomy_lookup, stats):
    src_title = normalize_title(row.get("source_title_display", ""))
    rec_title = normalize_title(row.get("rec_title_display", ""))

    src_tax = taxonomy_lookup.get(src_title, {})
    rec_tax = taxonomy_lookup.get(rec_title, {})

    metadata_rerank_score = safe_float(row.get("metadata_rerank_score", 0.0))
    theme_norm = safe_float(row.get("theme_similarity_norm", 0.0))
    nlp_norm = safe_float(row.get("effective_nlp_similarity_norm", 0.0))
    creator_norm = safe_float(row.get("effective_creator_similarity_norm", 0.0))
    structural_score = safe_float(row.get("structural_score", 0.0))

    same_type = int(safe_float(row.get("same_type", 0.0)))
    same_source_material = int(safe_float(row.get("same_source_material", 0.0)))
    year_gap = int(safe_float(row.get("year_gap", -1)))

    creator_core_overlap = safe_float(row.get("creator_core_overlap", 0.0))
    director_script_overlap = safe_float(row.get("director_script_overlap", 0.0))
    studio_overlap = safe_float(row.get("studio_overlap", 0.0))
    source_overlap = safe_float(row.get("source_overlap", 0.0))
    cluster_alignment = safe_float(row.get("cluster_alignment", 0.0))

    feat = compute_taxonomy_features(src_tax, rec_tax)

    bonus = 0.0
    penalty = 0.0
    reasons = []

    # ========== bonus ==========
    if feat["genre_overlap"] >= GENRE_OVERLAP_HIGH:
        bonus += BONUS_GENRE_OVERLAP_HIGH
        reasons.append("genre_overlap_high")
        stats["reason_counter"]["genre_overlap_high"] += 1
    elif feat["genre_overlap"] >= GENRE_OVERLAP_MID:
        bonus += BONUS_GENRE_OVERLAP_MID
        reasons.append("genre_overlap_mid")
        stats["reason_counter"]["genre_overlap_mid"] += 1

    if feat["theme_overlap"] >= THEME_OVERLAP_HIGH:
        bonus += BONUS_THEME_OVERLAP_HIGH
        reasons.append("theme_overlap_high")
        stats["reason_counter"]["theme_overlap_high"] += 1
    elif feat["theme_overlap"] >= THEME_OVERLAP_MID:
        bonus += BONUS_THEME_OVERLAP_MID
        reasons.append("theme_overlap_mid")
        stats["reason_counter"]["theme_overlap_mid"] += 1

    if feat["tag_overlap"] >= TAG_OVERLAP_HIGH:
        bonus += BONUS_TAG_OVERLAP_HIGH
        reasons.append("tag_overlap_high")
        stats["reason_counter"]["tag_overlap_high"] += 1
    elif feat["tag_overlap"] >= TAG_OVERLAP_MID:
        bonus += BONUS_TAG_OVERLAP_MID
        reasons.append("tag_overlap_mid")
        stats["reason_counter"]["tag_overlap_mid"] += 1

    if feat["genre_overlap"] > 0 and feat["theme_overlap"] > 0:
        bonus += BONUS_GENRE_THEME_BOTH
        reasons.append("genre_theme_both")
        stats["reason_counter"]["genre_theme_both"] += 1

    # ========== penalty ==========
    no_structure_support = (
        creator_core_overlap == 0 and
        director_script_overlap == 0 and
        studio_overlap == 0 and
        structural_score < LOW_STRUCTURAL_SCORE
    )

    no_taxonomy_support = feat["taxonomy_score"] <= TAXONOMY_WEAK

    # 只剩 source/source material 在撑
    if (
        same_source_material == 1
        and source_overlap > 0
        and no_structure_support
        and no_taxonomy_support
    ):
        penalty += PENALTY_SOURCE_ONLY_NO_TAXONOMY
        reasons.append("source_only_no_taxonomy")
        stats["reason_counter"]["source_only_no_taxonomy"] += 1

    # 只是 type + year 接近，但 taxonomy 仍然空
    if (
        same_type == 1
        and year_gap >= 0 and year_gap <= 3
        and no_structure_support
        and feat["taxonomy_score"] <= TAXONOMY_WEAK
    ):
        penalty += PENALTY_TYPE_YEAR_ONLY_NO_TAXONOMY
        reasons.append("type_year_only_no_taxonomy")
        stats["reason_counter"]["type_year_only_no_taxonomy"] += 1

    # theme/nlp 很高，但 taxonomy 几乎为空，说明更像宽泛误推
    if (
        theme_norm > HIGH_THEME_NORM
        and nlp_norm > HIGH_NLP_NORM
        and no_structure_support
        and feat["taxonomy_score"] < TAXONOMY_LOW
    ):
        penalty += PENALTY_THEME_NLP_HIGH_BUT_TAXONOMY_WEAK
        reasons.append("theme_nlp_high_but_taxonomy_weak")
        stats["reason_counter"]["theme_nlp_high_but_taxonomy_weak"] += 1

    # 年代差很大，taxonomy 也弱
    if (
        year_gap >= BIG_YEAR_GAP
        and feat["taxonomy_score"] < TAXONOMY_LOW
        and no_structure_support
    ):
        penalty += PENALTY_HUGE_YEAR_GAP_AND_NO_TAXONOMY
        reasons.append("huge_year_gap_and_no_taxonomy")
        stats["reason_counter"]["huge_year_gap_and_no_taxonomy"] += 1

    taxonomy_rerank_score = metadata_rerank_score + bonus - penalty + TAXONOMY_SCORE_WEIGHT * feat["taxonomy_score"]

    return {
        **feat,
        "taxonomy_bonus": round(bonus, 6),
        "taxonomy_penalty": round(penalty, 6),
        "taxonomy_rerank_score": round(taxonomy_rerank_score, 6),
        "taxonomy_rerank_reasons": "|".join(reasons) if reasons else "",
    }


# ============================================================
# 主流程
# ============================================================

def main():
    print("========== 开始执行 A5.5.3 taxonomy 重排 ==========")

    if not os.path.exists(INPUT_RECOMMENDATION_CSV):
        raise FileNotFoundError(f"找不到输入推荐文件: {INPUT_RECOMMENDATION_CSV}")

    taxonomy_lookup = load_master_taxonomy(INPUT_MASTER_ANIME_CSV)
    print(f"已加载 taxonomy title 数: {len(taxonomy_lookup):,}")

    rec_df = pd.read_csv(INPUT_RECOMMENDATION_CSV, low_memory=False)
    if TEST_MODE:
        rec_df = rec_df.head(TEST_MAX_ROWS).copy()

    required_cols = {
        "source_title_display", "rec_title_display", "region", "rank",
        "metadata_rerank_score", "theme_similarity_norm",
        "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "creator_core_overlap", "director_script_overlap",
        "studio_overlap", "source_overlap", "structural_score",
        "same_type", "same_source_material", "year_gap", "cluster_alignment"
    }
    missing = [c for c in required_cols if c not in rec_df.columns]
    if missing:
        raise ValueError(f"输入推荐文件缺少必要列: {missing}")

    total_rows = len(rec_df)
    print(f"待处理推荐行数: {total_rows:,}")

    tracker = ProgressTracker(total_rows)
    stats = {"reason_counter": Counter()}

    extra_rows = []
    for _, row in rec_df.iterrows():
        extra_rows.append(rerank_row(row, taxonomy_lookup, stats))
        tracker.add(1)

    tracker.finish()

    extra_df = pd.DataFrame(extra_rows)

    out_df = rec_df.copy()
    for col in extra_df.columns:
        out_df[col] = extra_df[col]

    out_df["rank_old_v6"] = out_df["rank"]
    out_df["region"] = out_df["region"].astype(str).str.strip().str.lower()

    out_df = out_df.sort_values(
        by=["source_title_display", "region", "taxonomy_rerank_score", "metadata_rerank_score", "rerank_score"],
        ascending=[True, True, False, False, False]
    ).reset_index(drop=True)

    out_df["rank"] = out_df.groupby(["source_title_display", "region"]).cumcount() + 1
    out_df["rank_delta"] = out_df["rank_old_v6"] - out_df["rank"]

    out_df.to_csv(OUTPUT_RECOMMENDATION_CSV, index=False, encoding="utf-8-sig")

    # 报告
    lines = []
    lines.append("# A5.5.3 taxonomy 重排报告\n")
    lines.append(f"- 输入推荐行数: {len(rec_df):,}")
    lines.append(f"- 输出推荐行数: {len(out_df):,}")
    lines.append("")

    lines.append("## taxonomy 规则触发计数")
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
        "rank_old_v6", "rank", "rank_delta",
        "metadata_rerank_score", "taxonomy_rerank_score",
        "theme_similarity_norm", "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "creator_core_overlap", "director_script_overlap", "studio_overlap", "source_overlap",
        "same_type", "same_source_material", "year_gap",
        "genre_overlap", "theme_overlap", "tag_overlap", "taxonomy_score",
        "taxonomy_bonus", "taxonomy_penalty", "taxonomy_rerank_reasons"
    ]
    show_cols = [c for c in show_cols if c in out_df.columns]

    moved_up = out_df.sort_values(
        by=["rank_delta", "taxonomy_rerank_score"],
        ascending=[False, False]
    )

    lines.append("## 排名前移最大 Top 100")
    lines.append(moved_up.head(100)[show_cols].to_string(index=False))
    lines.append("")

    moved_down = out_df.sort_values(
        by=["rank_delta", "taxonomy_rerank_score"],
        ascending=[True, False]
    )

    lines.append("## 排名后移最大 Top 100")
    lines.append(moved_down.head(100)[show_cols].to_string(index=False))
    lines.append("")

    weak_rows = out_df[
        (out_df["same_source_material"] == 1) &
        (out_df["genre_overlap"] == 0) &
        (out_df["theme_overlap"] == 0) &
        (out_df["tag_overlap"] == 0)
    ].copy()

    lines.append("## same_source_material 但 taxonomy 全空 Top 120")
    if len(weak_rows) > 0:
        weak_show_cols = [c for c in show_cols if c in weak_rows.columns]
        weak_rows = weak_rows.sort_values(
            by=["taxonomy_penalty", "theme_similarity_norm", "effective_nlp_similarity_norm"],
            ascending=[False, False, False]
        )
        lines.append(weak_rows.head(120)[weak_show_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("\n========== A5.5.3 执行完成 ==========")
    print(f"输出推荐文件: {OUTPUT_RECOMMENDATION_CSV}")
    print(f"输出报告: {OUTPUT_REPORT_MD}")

    if stats["reason_counter"]:
        print("\n[Top taxonomy 规则触发]")
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        print(reason_df.head(20).to_string(index=False))


if __name__ == "__main__":
    main()