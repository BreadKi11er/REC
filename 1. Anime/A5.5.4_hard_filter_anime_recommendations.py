import math
import os
import re
import time
from collections import Counter

import pandas as pd

# ============================================================
# A5.5.4_hard_filter_anime_recommendations.py
# 目标：
# 1) 读取 anime_recommendations_v7_taxonomy.csv
# 2) 对“弱结构 + 弱 taxonomy + 高 theme/NLP 幻觉”的候选做硬过滤
# 3) 重新补 rank
# 4) 输出最终版 anime_recommendations_v8_filtered.csv
# 5) 输出过滤报告 + 被过滤样本
# ============================================================

INPUT_RECOMMENDATION_CSV = r"anime_recommendations_v7_taxonomy.csv"

OUTPUT_RECOMMENDATION_CSV = r"anime_recommendations_v8_filtered.csv"
OUTPUT_REMOVED_CSV = r"anime_recommendations_v8_filtered_removed.csv"
OUTPUT_REPORT_MD = r"A5.5.4_hard_filter_report.md"

TEST_MODE = False
TEST_MAX_ROWS = 100000

PROGRESS_EVERY_ROWS = 3000
PROGRESS_EVERY_SECONDS = 1.2

# ============================================================
# 过滤阈值（保守版）
# 目标：只杀最危险的残余误推，不大面积破坏召回
# ============================================================

# 规则 A：
# 同时命中 “type_year_only_no_taxonomy + theme_nlp_high_but_taxonomy_weak”
ENABLE_RULE_A = True

# 规则 B：
# taxonomy 极弱 + 结构极弱 + theme/nlp 高
ENABLE_RULE_B = True
RULE_B_TAXONOMY_MAX = 0.03
RULE_B_STRUCT_MAX = 0.10
RULE_B_THEME_MIN = 0.65
RULE_B_NLP_MIN = 0.60

# 规则 C：
# 只有 source/source_material 在支撑，但 taxonomy 和结构都弱
ENABLE_RULE_C = True
RULE_C_TAXONOMY_MAX = 0.05

# 规则 D：
# 年代跨度过大，taxonomy 仍弱，且结构无支撑
ENABLE_RULE_D = True
RULE_D_YEAR_GAP_MIN = 15
RULE_D_TAXONOMY_MAX = 0.08
RULE_D_STRUCT_MAX = 0.10

# 规则 E：
# 在榜单前列仍然缺乏任何实质支撑
ENABLE_RULE_E = True
RULE_E_TOP_RANK_MAX = 8
RULE_E_TAXONOMY_MAX = 0.06
RULE_E_STRUCT_MAX = 0.10
RULE_E_CREATOR_NORM_MAX = 0.05
RULE_E_THEME_MIN = 0.55
RULE_E_NLP_MIN = 0.45

# ============================================================
# rescue（放行）条件：满足任意一条就不做硬过滤
# ============================================================

RESCUE_CREATOR_CORE_MIN = 0.10
RESCUE_DIRECTOR_SCRIPT_MIN = 0.10
RESCUE_STUDIO_OVERLAP_MIN = 0.25
RESCUE_STUDIO_META_OVERLAP_MIN = 0.20
RESCUE_GENRE_OVERLAP_MIN = 0.25
RESCUE_THEME_OVERLAP_MIN = 0.20
RESCUE_TAXONOMY_SCORE_MIN = 0.20
RESCUE_EFFECTIVE_CREATOR_NORM_MIN = 0.20

# ============================================================
# 工具函数
# ============================================================

def normalize_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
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
# 判定逻辑
# ============================================================

def split_reason_tokens(reason_str):
    s = normalize_text(reason_str)
    if not s:
        return set()
    return {x.strip() for x in s.split("|") if x.strip()}


def should_rescue(row):
    creator_core_overlap = safe_float(row.get("creator_core_overlap", 0.0))
    director_script_overlap = safe_float(row.get("director_script_overlap", 0.0))
    studio_overlap = safe_float(row.get("studio_overlap", 0.0))
    studio_meta_overlap = safe_float(row.get("studio_meta_overlap", 0.0))
    genre_overlap = safe_float(row.get("genre_overlap", 0.0))
    theme_overlap = safe_float(row.get("theme_overlap", 0.0))
    taxonomy_score = safe_float(row.get("taxonomy_score", 0.0))
    creator_norm = safe_float(row.get("effective_creator_similarity_norm", 0.0))

    if creator_core_overlap >= RESCUE_CREATOR_CORE_MIN:
        return True, "rescue_creator_core_overlap"
    if director_script_overlap >= RESCUE_DIRECTOR_SCRIPT_MIN:
        return True, "rescue_director_script_overlap"
    if studio_overlap >= RESCUE_STUDIO_OVERLAP_MIN:
        return True, "rescue_studio_overlap"
    if studio_meta_overlap >= RESCUE_STUDIO_META_OVERLAP_MIN:
        return True, "rescue_studio_meta_overlap"
    if genre_overlap >= RESCUE_GENRE_OVERLAP_MIN and theme_overlap >= RESCUE_THEME_OVERLAP_MIN:
        return True, "rescue_genre_theme_overlap"
    if taxonomy_score >= RESCUE_TAXONOMY_SCORE_MIN:
        return True, "rescue_taxonomy_score"
    if creator_norm >= RESCUE_EFFECTIVE_CREATOR_NORM_MIN:
        return True, "rescue_effective_creator_norm"

    return False, ""


def hard_filter_decision(row, stats):
    reasons = []

    rank_now = safe_int(row.get("rank", 0))
    year_gap = safe_int(row.get("year_gap", -1))

    theme_norm = safe_float(row.get("theme_similarity_norm", 0.0))
    nlp_norm = safe_float(row.get("effective_nlp_similarity_norm", 0.0))
    creator_norm = safe_float(row.get("effective_creator_similarity_norm", 0.0))

    structural_score = safe_float(row.get("structural_score", 0.0))
    taxonomy_score = safe_float(row.get("taxonomy_score", 0.0))

    creator_core_overlap = safe_float(row.get("creator_core_overlap", 0.0))
    director_script_overlap = safe_float(row.get("director_script_overlap", 0.0))
    studio_overlap = safe_float(row.get("studio_overlap", 0.0))
    source_overlap = safe_float(row.get("source_overlap", 0.0))
    genre_overlap = safe_float(row.get("genre_overlap", 0.0))
    theme_overlap = safe_float(row.get("theme_overlap", 0.0))
    tag_overlap = safe_float(row.get("tag_overlap", 0.0))
    same_source_material = safe_int(row.get("same_source_material", 0))

    metadata_reasons = split_reason_tokens(row.get("metadata_rerank_reasons", ""))
    taxonomy_reasons = split_reason_tokens(row.get("taxonomy_rerank_reasons", ""))

    rescue, rescue_reason = should_rescue(row)
    if rescue:
        return 0, "", rescue_reason

    no_structure_support = (
        creator_core_overlap == 0
        and director_script_overlap == 0
        and studio_overlap == 0
        and structural_score < RULE_B_STRUCT_MAX
        and creator_norm < RULE_E_CREATOR_NORM_MAX
    )

    no_taxonomy_support = (
        genre_overlap == 0
        and theme_overlap == 0
        and tag_overlap == 0
        and taxonomy_score <= RULE_B_TAXONOMY_MAX
    )

    # 规则 A：已被前一轮明确判为“双重弱支撑”
    if ENABLE_RULE_A:
        if (
            "type_year_only_no_taxonomy" in taxonomy_reasons
            and "theme_nlp_high_but_taxonomy_weak" in taxonomy_reasons
        ):
            reasons.append("rule_a_double_weak_support")
            stats["reason_counter"]["rule_a_double_weak_support"] += 1

    # 规则 B：taxonomy 极弱 + 结构极弱 + theme/nlp 高
    if ENABLE_RULE_B:
        if (
            taxonomy_score <= RULE_B_TAXONOMY_MAX
            and structural_score < RULE_B_STRUCT_MAX
            and theme_norm >= RULE_B_THEME_MIN
            and nlp_norm >= RULE_B_NLP_MIN
            and no_structure_support
        ):
            reasons.append("rule_b_theme_nlp_high_but_no_real_support")
            stats["reason_counter"]["rule_b_theme_nlp_high_but_no_real_support"] += 1

    # 规则 C：只有 source/source_material 在撑
    if ENABLE_RULE_C:
        if (
            same_source_material == 1
            and source_overlap > 0
            and no_structure_support
            and taxonomy_score <= RULE_C_TAXONOMY_MAX
        ):
            reasons.append("rule_c_source_only_support")
            stats["reason_counter"]["rule_c_source_only_support"] += 1

    # 规则 D：年代差巨大且 taxonomy 弱
    if ENABLE_RULE_D:
        if (
            year_gap >= RULE_D_YEAR_GAP_MIN
            and taxonomy_score <= RULE_D_TAXONOMY_MAX
            and structural_score < RULE_D_STRUCT_MAX
            and no_structure_support
        ):
            reasons.append("rule_d_huge_year_gap_and_weak_support")
            stats["reason_counter"]["rule_d_huge_year_gap_and_weak_support"] += 1

    # 规则 E：还在前排，但几乎没有任何实质支撑
    if ENABLE_RULE_E:
        if (
            rank_now <= RULE_E_TOP_RANK_MAX
            and taxonomy_score <= RULE_E_TAXONOMY_MAX
            and structural_score < RULE_E_STRUCT_MAX
            and creator_norm < RULE_E_CREATOR_NORM_MAX
            and theme_norm >= RULE_E_THEME_MIN
            and nlp_norm >= RULE_E_NLP_MIN
            and no_structure_support
        ):
            reasons.append("rule_e_top_rank_weak_support")
            stats["reason_counter"]["rule_e_top_rank_weak_support"] += 1

    if reasons:
        return 1, "|".join(sorted(set(reasons))), ""

    return 0, "", ""


# ============================================================
# 主流程
# ============================================================

def main():
    print("========== 开始执行 A5.5.4 动画硬过滤 ==========")

    if not os.path.exists(INPUT_RECOMMENDATION_CSV):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_RECOMMENDATION_CSV}")

    df = pd.read_csv(INPUT_RECOMMENDATION_CSV, low_memory=False)
    if TEST_MODE:
        df = df.head(TEST_MAX_ROWS).copy()

    required_cols = {
        "source_anime_uid", "source_title_display", "region", "rank",
        "rec_anime_uid", "rec_title_display",
        "taxonomy_rerank_score", "theme_similarity_norm",
        "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "creator_core_overlap", "director_script_overlap", "studio_overlap",
        "source_overlap", "structural_score",
        "year_gap", "same_source_material",
        "genre_overlap", "theme_overlap", "tag_overlap", "taxonomy_score",
        "metadata_rerank_reasons", "taxonomy_rerank_reasons"
    }
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"输入文件缺少必要列: {missing}")

    df["region"] = df["region"].astype(str).str.strip().str.lower()

    total_rows = len(df)
    print(f"待处理推荐行数: {total_rows:,}")

    stats = {
        "reason_counter": Counter(),
        "rescue_counter": Counter(),
    }

    tracker = ProgressTracker(total_rows)

    flags = []
    reasons = []
    rescues = []

    for _, row in df.iterrows():
        hard_flag, hard_reason, rescue_reason = hard_filter_decision(row, stats)
        flags.append(hard_flag)
        reasons.append(hard_reason)
        rescues.append(rescue_reason)
        if rescue_reason:
            stats["rescue_counter"][rescue_reason] += 1
        tracker.add(1)

    tracker.finish()

    df["hard_filter_flag"] = flags
    df["hard_filter_reason"] = reasons
    df["hard_filter_rescue_reason"] = rescues

    removed_df = df[df["hard_filter_flag"] == 1].copy()
    kept_df = df[df["hard_filter_flag"] == 0].copy()

    kept_df = kept_df.sort_values(
        by=["source_anime_uid", "region", "taxonomy_rerank_score", "metadata_rerank_score", "rerank_score"],
        ascending=[True, True, False, False, False]
    ).reset_index(drop=True)

    kept_df["rank_old_v7"] = kept_df["rank"]
    kept_df["rank"] = kept_df.groupby(["source_anime_uid", "region"]).cumcount() + 1

    kept_df.to_csv(OUTPUT_RECOMMENDATION_CSV, index=False, encoding="utf-8-sig")
    removed_df.to_csv(OUTPUT_REMOVED_CSV, index=False, encoding="utf-8-sig")

    lines = []
    lines.append("# A5.5.4 动画硬过滤报告\n")
    lines.append(f"- 输入推荐行数: {len(df):,}")
    lines.append(f"- 保留推荐行数: {len(kept_df):,}")
    lines.append(f"- 被过滤行数: {len(removed_df):,}")
    lines.append(f"- 过滤比例: {len(removed_df) / max(len(df), 1):.4%}")
    lines.append("")

    lines.append("## 过滤原因计数")
    if stats["reason_counter"]:
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        lines.append(reason_df.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    lines.append("## 放行原因计数")
    if stats["rescue_counter"]:
        rescue_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["rescue_counter"].items()]
        ).sort_values("count", ascending=False)
        lines.append(rescue_df.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    removed_cols = [
        "source_title_display", "region", "rec_title_display", "rank",
        "taxonomy_rerank_score",
        "theme_similarity_norm", "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "creator_core_overlap", "director_script_overlap", "studio_overlap",
        "source_overlap", "structural_score",
        "year_gap", "same_source_material",
        "genre_overlap", "theme_overlap", "tag_overlap", "taxonomy_score",
        "hard_filter_reason"
    ]
    removed_cols = [c for c in removed_cols if c in removed_df.columns]

    lines.append("## 被过滤样本 Top 120")
    if len(removed_df) > 0:
        removed_show = removed_df.sort_values(
            by=["hard_filter_reason", "taxonomy_score", "structural_score", "rank"],
            ascending=[True, True, True, True]
        )
        lines.append(removed_show.head(120)[removed_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    kept_cols = [
        "source_title_display", "region", "rec_title_display",
        "rank_old_v7", "rank",
        "taxonomy_rerank_score",
        "genre_overlap", "theme_overlap", "tag_overlap", "taxonomy_score",
        "creator_core_overlap", "director_script_overlap", "studio_overlap",
        "hard_filter_rescue_reason"
    ]
    kept_cols = [c for c in kept_cols if c in kept_df.columns]

    lines.append("## 保留样本 Top 120（按新 rank）")
    if len(kept_df) > 0:
        lines.append(kept_df.head(120)[kept_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("\n========== A5.5.4 执行完成 ==========")
    print(f"输出最终推荐文件: {OUTPUT_RECOMMENDATION_CSV}")
    print(f"输出被过滤文件: {OUTPUT_REMOVED_CSV}")
    print(f"输出报告: {OUTPUT_REPORT_MD}")

    print(f"\n输入推荐行数: {len(df):,}")
    print(f"保留推荐行数: {len(kept_df):,}")
    print(f"被过滤行数: {len(removed_df):,}")
    print(f"过滤比例: {len(removed_df) / max(len(df), 1):.4%}")

    if stats["reason_counter"]:
        print("\n[Top 过滤原因]")
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        print(reason_df.head(20).to_string(index=False))

    if stats["rescue_counter"]:
        print("\n[Top 放行原因]")
        rescue_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["rescue_counter"].items()]
        ).sort_values("count", ascending=False)
        print(rescue_df.head(20).to_string(index=False))


if __name__ == "__main__":
    main()