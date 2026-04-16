import math
import os
import re
import time
from collections import Counter

import pandas as pd

# ============================================================
# C2.4.4_hard_filter_manga_recommendations.py
# 目标：
# 1) 读取 manga_recommendations_v3_clean.csv
# 2) 对“弱 clean structure + 弱 taxonomy + 高 review/content 幻觉”的候选做硬过滤
# 3) 重新补 rank
# 4) 输出最终版 manga_recommendations_v4_filtered.csv
# 5) 输出过滤报告 + 被过滤样本
# ============================================================

INPUT_RECOMMENDATION_CSV = r"manga_recommendations_v3_clean.csv"

OUTPUT_RECOMMENDATION_CSV = r"manga_recommendations_v4_filtered.csv"
OUTPUT_REMOVED_CSV = r"manga_recommendations_v4_filtered_removed.csv"
OUTPUT_REPORT_MD = r"C2.4.4_hard_filter_report.md"

TEST_MODE = False
TEST_MAX_ROWS = 100000

PROGRESS_EVERY_ROWS = 3000
PROGRESS_EVERY_SECONDS = 1.2

# ============================================================
# 过滤阈值（保守版）
# 目标：只杀最危险的残余误推，不大面积破坏召回
# ============================================================

# 规则 A：
# 已被前一轮明确判为高 review 低支撑 / 几乎无支撑，且仍在榜单前列
ENABLE_RULE_A = True
RULE_A_TOP_RANK_MAX = 10

# 规则 B：
# review 很高 + region alignment 很高，但 clean support 很弱
ENABLE_RULE_B = True
RULE_B_REVIEW_MIN = 0.88
RULE_B_REGION_ALIGN_MIN = 0.88
RULE_B_CONTENT_MAX = 0.30
RULE_B_CLEAN_STRUCTURE_MAX = 0.08
RULE_B_CLEAN_TAXONOMY_MAX = 0.08

# 规则 C：
# 类型不一致 + 干净结构/题材都弱 + 仍排在前面
ENABLE_RULE_C = True
RULE_C_TOP_RANK_MAX = 10
RULE_C_CLEAN_STRUCTURE_MAX = 0.08
RULE_C_CLEAN_TAXONOMY_MAX = 0.08

# 规则 D：
# 年代差过大 + clean support 弱
ENABLE_RULE_D = True
RULE_D_YEAR_GAP_MIN = 15
RULE_D_CLEAN_STRUCTURE_MAX = 0.10
RULE_D_CLEAN_TAXONOMY_MAX = 0.10

# 规则 E：
# 头部候选几乎只有 same_item_type / same_status / year_gap 在撑
ENABLE_RULE_E = True
RULE_E_TOP_RANK_MAX = 8
RULE_E_CLEAN_STRUCTURE_MAX = 0.06
RULE_E_CLEAN_TAXONOMY_MAX = 0.06
RULE_E_CONTENT_MAX = 0.22
RULE_E_REVIEW_MIN = 0.70

# ============================================================
# rescue（放行）条件：满足任意一条就不做硬过滤
# ============================================================

RESCUE_AUTHOR_MIN = 0.20
RESCUE_SERIALIZATION_MIN = 0.20
RESCUE_GENRE_MIN = 0.25
RESCUE_THEME_MIN = 0.20
RESCUE_TAG_MIN = 0.18
RESCUE_STRUCTURE_SCORE_MIN = 0.20
RESCUE_TAXONOMY_SCORE_MIN = 0.20
RESCUE_CONTENT_MIN = 0.55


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


def split_reason_tokens(reason_str):
    s = normalize_text(reason_str)
    if not s:
        return set()
    return {x.strip() for x in s.split("|") if x.strip()}


def should_rescue(row):
    clean_author = safe_float(row.get("clean_author_jaccard", 0.0))
    clean_serialization = safe_float(row.get("clean_serialization_jaccard", 0.0))
    clean_genre = safe_float(row.get("clean_genre_jaccard", 0.0))
    clean_theme = safe_float(row.get("clean_theme_jaccard", 0.0))
    clean_tag = safe_float(row.get("clean_tag_jaccard", 0.0))
    clean_structure = safe_float(row.get("clean_structure_score", 0.0))
    clean_taxonomy = safe_float(row.get("clean_taxonomy_score", 0.0))
    content_norm = safe_float(row.get("content_similarity_norm", 0.0))

    if clean_author >= RESCUE_AUTHOR_MIN:
        return True, "rescue_author_overlap"
    if clean_serialization >= RESCUE_SERIALIZATION_MIN:
        return True, "rescue_serialization_overlap"
    if clean_genre >= RESCUE_GENRE_MIN and clean_theme >= RESCUE_THEME_MIN:
        return True, "rescue_genre_theme_overlap"
    if clean_tag >= RESCUE_TAG_MIN:
        return True, "rescue_tag_overlap"
    if clean_structure >= RESCUE_STRUCTURE_SCORE_MIN:
        return True, "rescue_clean_structure"
    if clean_taxonomy >= RESCUE_TAXONOMY_SCORE_MIN:
        return True, "rescue_clean_taxonomy"
    if content_norm >= RESCUE_CONTENT_MIN:
        return True, "rescue_content_similarity"

    return False, ""


def hard_filter_decision(row, stats):
    reasons = []

    rank_now = safe_int(row.get("rank", 0))
    year_gap = safe_int(row.get("clean_year_gap", -1))

    content_norm = safe_float(row.get("content_similarity_norm", 0.0))
    review_norm = safe_float(row.get("review_nlp_similarity_norm", 0.0))
    region_align = safe_float(row.get("region_stat_alignment", 0.0))

    clean_structure = safe_float(row.get("clean_structure_score", 0.0))
    clean_taxonomy = safe_float(row.get("clean_taxonomy_score", 0.0))

    same_item_type = safe_int(row.get("clean_same_item_type", 0))
    same_status = safe_int(row.get("clean_same_status_bucket", 0))

    clean_author = safe_float(row.get("clean_author_jaccard", 0.0))
    clean_serialization = safe_float(row.get("clean_serialization_jaccard", 0.0))
    clean_genre = safe_float(row.get("clean_genre_jaccard", 0.0))
    clean_theme = safe_float(row.get("clean_theme_jaccard", 0.0))
    clean_tag = safe_float(row.get("clean_tag_jaccard", 0.0))

    clean_reasons = split_reason_tokens(row.get("clean_rerank_reasons", ""))

    rescue, rescue_reason = should_rescue(row)
    if rescue:
        return 0, "", rescue_reason

    weak_structure = clean_structure <= RULE_B_CLEAN_STRUCTURE_MAX
    weak_taxonomy = clean_taxonomy <= RULE_B_CLEAN_TAXONOMY_MAX

    almost_no_clean_support = (
        clean_author == 0
        and clean_serialization == 0
        and clean_genre == 0
        and clean_theme == 0
        and clean_tag == 0
    )

    # 规则 A：前一轮已经明确判定弱支撑，但仍在前列
    if ENABLE_RULE_A:
        if rank_now <= RULE_A_TOP_RANK_MAX and (
            "high_review_low_clean_support" in clean_reasons
            or "almost_no_clean_support" in clean_reasons
        ):
            reasons.append("rule_a_preflagged_weak_support")
            stats["reason_counter"]["rule_a_preflagged_weak_support"] += 1

    # 规则 B：review/region 很强，但 clean support 很弱
    if ENABLE_RULE_B:
        if (
            review_norm >= RULE_B_REVIEW_MIN
            and region_align >= RULE_B_REGION_ALIGN_MIN
            and content_norm <= RULE_B_CONTENT_MAX
            and weak_structure
            and weak_taxonomy
        ):
            reasons.append("rule_b_review_alignment_hallucination")
            stats["reason_counter"]["rule_b_review_alignment_hallucination"] += 1

    # 规则 C：类型不一致且 clean support 很弱，还排在前列
    if ENABLE_RULE_C:
        if (
            rank_now <= RULE_C_TOP_RANK_MAX
            and same_item_type == 0
            and clean_structure <= RULE_C_CLEAN_STRUCTURE_MAX
            and clean_taxonomy <= RULE_C_CLEAN_TAXONOMY_MAX
        ):
            reasons.append("rule_c_type_mismatch_weak_support")
            stats["reason_counter"]["rule_c_type_mismatch_weak_support"] += 1

    # 规则 D：年代差大 + clean support 弱
    if ENABLE_RULE_D:
        if (
            year_gap >= RULE_D_YEAR_GAP_MIN
            and clean_structure <= RULE_D_CLEAN_STRUCTURE_MAX
            and clean_taxonomy <= RULE_D_CLEAN_TAXONOMY_MAX
        ):
            reasons.append("rule_d_huge_year_gap_weak_support")
            stats["reason_counter"]["rule_d_huge_year_gap_weak_support"] += 1

    # 规则 E：头部候选几乎只靠 same_item_type / same_status / year 在撑
    if ENABLE_RULE_E:
        if (
            rank_now <= RULE_E_TOP_RANK_MAX
            and same_item_type == 1
            and (same_status == 1 or year_gap >= 0)
            and clean_structure <= RULE_E_CLEAN_STRUCTURE_MAX
            and clean_taxonomy <= RULE_E_CLEAN_TAXONOMY_MAX
            and content_norm <= RULE_E_CONTENT_MAX
            and review_norm >= RULE_E_REVIEW_MIN
            and almost_no_clean_support
        ):
            reasons.append("rule_e_metadata_only_support")
            stats["reason_counter"]["rule_e_metadata_only_support"] += 1

    if reasons:
        return 1, "|".join(sorted(set(reasons))), ""

    return 0, "", ""


def main():
    print("========== 开始执行 C2.4.4 漫画硬过滤 ==========")

    if not os.path.exists(INPUT_RECOMMENDATION_CSV):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_RECOMMENDATION_CSV}")

    df = pd.read_csv(INPUT_RECOMMENDATION_CSV, low_memory=False)
    if TEST_MODE:
        df = df.head(TEST_MAX_ROWS).copy()

    required_cols = {
        "source_manga_uid", "source_title_display", "region", "rank",
        "rec_manga_uid", "rec_title_display",
        "clean_rerank_score",
        "content_similarity_norm", "review_nlp_similarity_norm", "region_stat_alignment",
        "clean_author_jaccard", "clean_serialization_jaccard",
        "clean_genre_jaccard", "clean_theme_jaccard", "clean_tag_jaccard",
        "clean_year_gap", "clean_same_item_type", "clean_same_status_bucket",
        "clean_structure_score", "clean_taxonomy_score", "clean_rerank_reasons"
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
        by=["source_manga_uid", "region", "clean_rerank_score", "final_score", "content_similarity_norm"],
        ascending=[True, True, False, False, False]
    ).reset_index(drop=True)

    kept_df["rank_old_v3"] = kept_df["rank"]
    kept_df["rank"] = kept_df.groupby(["source_manga_uid", "region"]).cumcount() + 1

    kept_df.to_csv(OUTPUT_RECOMMENDATION_CSV, index=False, encoding="utf-8-sig")
    removed_df.to_csv(OUTPUT_REMOVED_CSV, index=False, encoding="utf-8-sig")

    lines = []
    lines.append("# C2.4.4 漫画硬过滤报告\n")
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
        "clean_rerank_score",
        "content_similarity_norm", "review_nlp_similarity_norm", "region_stat_alignment",
        "clean_author_jaccard", "clean_serialization_jaccard",
        "clean_genre_jaccard", "clean_theme_jaccard", "clean_tag_jaccard",
        "clean_year_gap", "clean_same_item_type", "clean_same_status_bucket",
        "clean_structure_score", "clean_taxonomy_score",
        "hard_filter_reason"
    ]
    removed_cols = [c for c in removed_cols if c in removed_df.columns]

    lines.append("## 被过滤样本 Top 120")
    if len(removed_df) > 0:
        removed_show = removed_df.sort_values(
            by=["hard_filter_reason", "clean_taxonomy_score", "clean_structure_score", "rank"],
            ascending=[True, True, True, True]
        )
        lines.append(removed_show.head(120)[removed_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    kept_cols = [
        "source_title_display", "region", "rec_title_display",
        "rank_old_v3", "rank",
        "clean_rerank_score",
        "clean_author_jaccard", "clean_serialization_jaccard",
        "clean_genre_jaccard", "clean_theme_jaccard", "clean_tag_jaccard",
        "clean_structure_score", "clean_taxonomy_score",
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

    print("\n========== C2.4.4 执行完成 ==========")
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