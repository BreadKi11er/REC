import math
import os
import re
import time
from collections import Counter, defaultdict

import pandas as pd

# ============================================================
# A5.5.2_rerank_anime_recommendations_with_metadata.py
# 目标：
# 1) 在 anime_recommendations_v5_structured.csv 基础上继续重排
# 2) 显式加入 年份 / 季度 / 类型 / 来源类型 / studio 元数据
# 3) 修正 A5.5.1 中 source_overlap 过宽的问题
# ============================================================

INPUT_RECOMMENDATION_CSV = r"anime_recommendations_v5_structured.csv"

# !!! 这里改成你的原始动画总表文件名 !!!
INPUT_MASTER_ANIME_CSV = r"BGM&MAL&ANK_Anime_Final.csv"

OUTPUT_RECOMMENDATION_CSV = r"anime_recommendations_v6_metadata.csv"
OUTPUT_REPORT_MD = r"A5.5.2_metadata_rerank_report.md"

TEST_MODE = False
TEST_MAX_ROWS = 100000

PROGRESS_EVERY_ROWS = 3000
PROGRESS_EVERY_SECONDS = 1.2

# ============================================================
# 元数据 bonus / penalty 参数
# ============================================================

# bonus
BONUS_STUDIO_META_OVERLAP = 0.040
BONUS_SAME_TYPE = 0.028
BONUS_SAME_SOURCE_MATERIAL = 0.022
BONUS_YEAR_GAP_LE_3 = 0.030
BONUS_YEAR_GAP_LE_8 = 0.015
BONUS_SAME_SEASON_NEAR_YEAR = 0.010

# penalty
PENALTY_ONLY_SOURCE_OVERLAP_METADATA_WEAK = 0.050
PENALTY_HUGE_YEAR_GAP_NO_SUPPORT = 0.040
PENALTY_TYPE_MISMATCH_NO_SUPPORT = 0.040
PENALTY_THEME_NLP_HIGH_BUT_METADATA_WEAK = 0.050

# threshold
YEAR_GAP_BIG = 15
YEAR_GAP_MID = 8
YEAR_GAP_SMALL = 3

HIGH_THEME_NORM = 0.65
HIGH_NLP_NORM = 0.60

LOW_CREATOR_NORM = 0.05
LOW_STRUCTURAL_SCORE = 0.10

# ============================================================
# 原始表标题候选列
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

YEAR_CANDIDATE_COLS = [
    "Released_Year",
    "开播日期",
    "bangumi_start_date",
    "Premiered",
]

SEASON_CANDIDATE_COLS = [
    "Released_Season",
    "季度",
    "Premiered",
]

TYPE_CANDIDATE_COLS = [
    "Type",
    "类型",
    "bangumi_type",
]

SOURCE_CANDIDATE_COLS = [
    "Source",
    "bangumi_source",
]

STUDIO_CANDIDATE_COLS = [
    "Studios",
    "制作公司",
    "bangumi_animation_production",
    "bangumi_production",
]

# ============================================================
# 工具函数
# ============================================================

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


def safe_int(x, default=0):
    try:
        v = int(float(pd.to_numeric(x, errors="coerce")))
        return v
    except Exception:
        return default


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


def parse_season_from_value(x):
    s = normalize_text(x).lower()
    if not s:
        return ""

    mapping = {
        "spring": "spring",
        "summer": "summer",
        "fall": "fall",
        "autumn": "fall",
        "winter": "winter",
    }

    for k, v in mapping.items():
        if k in s:
            return v

    # 中文季度
    if "春" in s:
        return "spring"
    if "夏" in s:
        return "summer"
    if "秋" in s:
        return "fall"
    if "冬" in s:
        return "winter"

    return ""


def normalize_type(x):
    s = normalize_text(x).lower()
    if not s:
        return ""

    aliases = {
        "tv": "tv",
        "movie": "movie",
        "film": "movie",
        "ova": "ova",
        "oad": "oad",
        "ona": "ona",
        "special": "special",
        "web": "ona",
    }

    for k, v in aliases.items():
        if k in s:
            return v

    # 中文
    if "剧场" in s:
        return "movie"
    if "电视" in s:
        return "tv"
    return s


def normalize_source_material(x):
    s = normalize_text(x).lower()
    if not s:
        return ""

    rules = [
        (["original", "原创"], "original"),
        (["manga", "漫画"], "manga"),
        (["light novel", "lightnovel", "轻小说"], "light_novel"),
        (["novel", "小说"], "novel"),
        (["game", "游戏"], "game"),
        (["visual novel", "galgame"], "visual_novel"),
        (["web manga", "网络漫画"], "web_manga"),
        (["4-koma", "4koma", "四格"], "four_koma"),
        (["music", "音乐"], "music"),
        (["book", "绘本", "书籍"], "book"),
    ]

    for keys, label in rules:
        for k in keys:
            if k in s:
                return label

    return s


def parse_token_set(x):
    s = normalize_text(x)
    if not s:
        return set()

    parts = re.split(r"[|,/;、，]+", s)
    out = set()
    for p in parts:
        p = normalize_text(p).lower()
        if not p:
            continue
        # 去括号内容
        p = re.sub(r"\([^)]*\)", "", p)
        p = re.sub(r"（[^）]*）", "", p)
        p = normalize_text(p).lower()
        if p:
            out.add(p)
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
# 读取原始主表并建立 title -> metadata lookup
# ============================================================

def first_existing_value(row, cols):
    for c in cols:
        if c in row and normalize_text(row[c]):
            return row[c]
    return ""


def load_master_metadata(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到原始动画主表文件: {path}")

    df = pd.read_csv(path, low_memory=False)

    lookup = {}

    for _, row in df.iterrows():
        row_dict = row.to_dict()

        year_val = first_existing_value(row_dict, YEAR_CANDIDATE_COLS)
        season_val = first_existing_value(row_dict, SEASON_CANDIDATE_COLS)
        type_val = first_existing_value(row_dict, TYPE_CANDIDATE_COLS)
        source_val = first_existing_value(row_dict, SOURCE_CANDIDATE_COLS)

        studio_vals = []
        for c in STUDIO_CANDIDATE_COLS:
            if c in row_dict and normalize_text(row_dict[c]):
                studio_vals.append(row_dict[c])

        studio_set = set()
        for sv in studio_vals:
            studio_set |= parse_token_set(sv)

        meta = {
            "year": parse_year_from_value(year_val),
            "season": parse_season_from_value(season_val),
            "anime_type": normalize_type(type_val),
            "source_material": normalize_source_material(source_val),
            "studio_set": studio_set,
        }

        for tc in TITLE_CANDIDATE_COLS:
            if tc in row_dict:
                title = normalize_title(row_dict[tc])
                if title and title not in lookup:
                    lookup[title] = meta

    return lookup


# ============================================================
# 核心打分
# ============================================================

def compute_meta_features(src_meta, rec_meta):
    src_year = src_meta.get("year")
    rec_year = rec_meta.get("year")

    year_gap = None
    if src_year is not None and rec_year is not None:
        year_gap = abs(src_year - rec_year)

    same_type = 1 if src_meta.get("anime_type") and src_meta.get("anime_type") == rec_meta.get("anime_type") else 0
    same_source_material = 1 if src_meta.get("source_material") and src_meta.get("source_material") == rec_meta.get("source_material") else 0
    same_season = 1 if src_meta.get("season") and src_meta.get("season") == rec_meta.get("season") else 0
    studio_meta_overlap = jaccard(src_meta.get("studio_set", set()), rec_meta.get("studio_set", set()))

    return {
        "year_gap": year_gap if year_gap is not None else -1,
        "same_type": same_type,
        "same_source_material": same_source_material,
        "same_season": same_season,
        "studio_meta_overlap": round(studio_meta_overlap, 6),
    }


def rerank_row(row, meta_lookup, stats):
    src_title = normalize_title(row.get("source_title_display", ""))
    rec_title = normalize_title(row.get("rec_title_display", ""))

    src_meta = meta_lookup.get(src_title, {})
    rec_meta = meta_lookup.get(rec_title, {})

    final_score = safe_float(row.get("final_score", 0.0))
    rerank_score_prev = safe_float(row.get("rerank_score", final_score))

    theme_norm = safe_float(row.get("theme_similarity_norm", 0.0))
    creator_norm = safe_float(row.get("effective_creator_similarity_norm", 0.0))
    nlp_norm = safe_float(row.get("effective_nlp_similarity_norm", 0.0))
    structural_score = safe_float(row.get("structural_score", 0.0))

    creator_core_overlap = safe_float(row.get("creator_core_overlap", 0.0))
    director_script_overlap = safe_float(row.get("director_script_overlap", 0.0))
    studio_overlap = safe_float(row.get("studio_overlap", 0.0))
    source_overlap = safe_float(row.get("source_overlap", 0.0))

    feat = compute_meta_features(src_meta, rec_meta)

    bonus = 0.0
    penalty = 0.0
    reasons = []

    # ===== bonus =====
    if feat["studio_meta_overlap"] > 0:
        bonus += BONUS_STUDIO_META_OVERLAP * min(feat["studio_meta_overlap"] / 0.34, 1.0)
        reasons.append("studio_meta_overlap")
        stats["reason_counter"]["studio_meta_overlap"] += 1

    if feat["same_type"] == 1:
        bonus += BONUS_SAME_TYPE
        reasons.append("same_type")
        stats["reason_counter"]["same_type"] += 1

    if feat["same_source_material"] == 1:
        bonus += BONUS_SAME_SOURCE_MATERIAL
        reasons.append("same_source_material")
        stats["reason_counter"]["same_source_material"] += 1

    if feat["year_gap"] >= 0:
        if feat["year_gap"] <= YEAR_GAP_SMALL:
            bonus += BONUS_YEAR_GAP_LE_3
            reasons.append("year_gap_le_3")
            stats["reason_counter"]["year_gap_le_3"] += 1
        elif feat["year_gap"] <= YEAR_GAP_MID:
            bonus += BONUS_YEAR_GAP_LE_8
            reasons.append("year_gap_le_8")
            stats["reason_counter"]["year_gap_le_8"] += 1

    if feat["same_season"] == 1 and feat["year_gap"] >= 0 and feat["year_gap"] <= YEAR_GAP_SMALL:
        bonus += BONUS_SAME_SEASON_NEAR_YEAR
        reasons.append("same_season_near_year")
        stats["reason_counter"]["same_season_near_year"] += 1

    # ===== penalty =====
    only_source_overlap = (
        source_overlap > 0
        and creator_core_overlap == 0
        and director_script_overlap == 0
        and studio_overlap == 0
    )

    if only_source_overlap:
        weak_support = (
            feat["same_type"] == 0
            or (feat["year_gap"] >= 0 and feat["year_gap"] > YEAR_GAP_MID)
            or feat["studio_meta_overlap"] == 0
        )
        if weak_support:
            penalty += PENALTY_ONLY_SOURCE_OVERLAP_METADATA_WEAK
            reasons.append("only_source_overlap_metadata_weak")
            stats["reason_counter"]["only_source_overlap_metadata_weak"] += 1

    if (
        feat["year_gap"] >= YEAR_GAP_BIG
        and structural_score < LOW_STRUCTURAL_SCORE
        and creator_norm < LOW_CREATOR_NORM
    ):
        penalty += PENALTY_HUGE_YEAR_GAP_NO_SUPPORT
        reasons.append("huge_year_gap_no_support")
        stats["reason_counter"]["huge_year_gap_no_support"] += 1

    if (
        feat["same_type"] == 0
        and structural_score < LOW_STRUCTURAL_SCORE
        and creator_norm < LOW_CREATOR_NORM
        and theme_norm > HIGH_THEME_NORM
    ):
        penalty += PENALTY_TYPE_MISMATCH_NO_SUPPORT
        reasons.append("type_mismatch_no_support")
        stats["reason_counter"]["type_mismatch_no_support"] += 1

    if (
        theme_norm > HIGH_THEME_NORM
        and nlp_norm > HIGH_NLP_NORM
        and structural_score < LOW_STRUCTURAL_SCORE
        and feat["same_type"] == 0
        and (feat["year_gap"] == -1 or feat["year_gap"] > YEAR_GAP_MID)
        and feat["studio_meta_overlap"] == 0
    ):
        penalty += PENALTY_THEME_NLP_HIGH_BUT_METADATA_WEAK
        reasons.append("theme_nlp_high_but_metadata_weak")
        stats["reason_counter"]["theme_nlp_high_but_metadata_weak"] += 1

    metadata_rerank_score = rerank_score_prev + bonus - penalty

    return {
        **feat,
        "metadata_bonus": round(bonus, 6),
        "metadata_penalty": round(penalty, 6),
        "metadata_rerank_score": round(metadata_rerank_score, 6),
        "metadata_rerank_reasons": "|".join(reasons) if reasons else "",
    }


# ============================================================
# 主流程
# ============================================================

def main():
    print("========== 开始执行 A5.5.2 年份/类型/季度元数据重排 ==========")

    if not os.path.exists(INPUT_RECOMMENDATION_CSV):
        raise FileNotFoundError(f"找不到输入推荐文件: {INPUT_RECOMMENDATION_CSV}")

    meta_lookup = load_master_metadata(INPUT_MASTER_ANIME_CSV)
    print(f"已加载 master title 元数据数: {len(meta_lookup):,}")

    rec_df = pd.read_csv(INPUT_RECOMMENDATION_CSV, low_memory=False)
    if TEST_MODE:
        rec_df = rec_df.head(TEST_MAX_ROWS).copy()

    required_cols = {
        "source_title_display", "rec_title_display", "region", "rank",
        "final_score", "rerank_score", "theme_similarity_norm",
        "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "creator_core_overlap", "director_script_overlap",
        "studio_overlap", "source_overlap", "structural_score"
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
        extra_rows.append(rerank_row(row, meta_lookup, stats))
        tracker.add(1)

    tracker.finish()

    extra_df = pd.DataFrame(extra_rows)

    out_df = rec_df.copy()
    for col in extra_df.columns:
        out_df[col] = extra_df[col]

    out_df["rank_old_v5"] = out_df["rank"]

    out_df["region"] = out_df["region"].astype(str).str.strip().str.lower()

    out_df = out_df.sort_values(
        by=["source_title_display", "region", "metadata_rerank_score", "rerank_score", "final_score"],
        ascending=[True, True, False, False, False]
    ).reset_index(drop=True)

    out_df["rank"] = out_df.groupby(["source_title_display", "region"]).cumcount() + 1
    out_df["rank_delta"] = out_df["rank_old_v5"] - out_df["rank"]

    out_df.to_csv(OUTPUT_RECOMMENDATION_CSV, index=False, encoding="utf-8-sig")

    lines = []
    lines.append("# A5.5.2 年份/类型/季度元数据重排报告\n")
    lines.append(f"- 输入推荐行数: {len(rec_df):,}")
    lines.append(f"- 输出推荐行数: {len(out_df):,}")
    lines.append("")

    lines.append("## 元数据规则触发计数")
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
        "rank_old_v5", "rank", "rank_delta",
        "rerank_score", "metadata_rerank_score",
        "theme_similarity_norm", "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "creator_core_overlap", "director_script_overlap", "studio_overlap", "source_overlap",
        "year_gap", "same_type", "same_source_material", "same_season", "studio_meta_overlap",
        "metadata_bonus", "metadata_penalty", "metadata_rerank_reasons"
    ]
    show_cols = [c for c in show_cols if c in out_df.columns]

    moved_up = out_df.sort_values(
        by=["rank_delta", "metadata_rerank_score"],
        ascending=[False, False]
    )

    lines.append("## 排名前移最大 Top 100")
    lines.append(moved_up.head(100)[show_cols].to_string(index=False))
    lines.append("")

    moved_down = out_df.sort_values(
        by=["rank_delta", "metadata_rerank_score"],
        ascending=[True, False]
    )

    lines.append("## 排名后移最大 Top 100")
    lines.append(moved_down.head(100)[show_cols].to_string(index=False))
    lines.append("")

    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("\n========== A5.5.2 执行完成 ==========")
    print(f"输出推荐文件: {OUTPUT_RECOMMENDATION_CSV}")
    print(f"输出报告: {OUTPUT_REPORT_MD}")

    if stats["reason_counter"]:
        print("\n[Top 元数据规则触发]")
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        print(reason_df.head(20).to_string(index=False))


if __name__ == "__main__":
    main()