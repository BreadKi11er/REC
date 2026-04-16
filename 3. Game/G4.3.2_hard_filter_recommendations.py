import math
import os
import re
import time
from collections import Counter

import pandas as pd

# ============================================================
# G4.3.2_hard_filter_recommendations.py
# 目标：
# 1) 读取 region_recommendations_nlp_v4_guardrail.csv
# 2) 对高风险串题结果做硬过滤
# 3) 重新补 rank
# 4) 输出最终版 region_recommendations_nlp_v5_filtered.csv
# 5) 输出过滤报告 + 被过滤样本
# ============================================================

INPUT_RECOMMENDATION_CSV = r"region_recommendations_nlp_v4_guardrail.csv"

OUTPUT_RECOMMENDATION_CSV = r"region_recommendations_nlp_v5_filtered.csv"
OUTPUT_REMOVED_CSV = r"region_recommendations_nlp_v5_filtered_removed.csv"
OUTPUT_REPORT_MD = r"G4.3.2_hard_filter_report.md"

TEST_MODE = False
TEST_MAX_ROWS = 100000

PROGRESS_EVERY_ROWS = 3000
PROGRESS_EVERY_SECONDS = 1.2

# ============================================================
# 过滤阈值（先用这一组保守参数）
# 设计原则：
# - 只杀最危险的极端串题
# - 不追求“清空所有边界样本”
# ============================================================

# 规则 A：G4.3.1 已经标为 suspicious_cross_topic
ENABLE_RULE_A = True

# 规则 B：meta 极低 + 结构极低 + nlp 极高
ENABLE_RULE_B = True
RULE_B_META_MAX = 0.03
RULE_B_STRUCT_MAX = 0.05
RULE_B_NLP_MIN = 0.80

# 规则 C：meta 极低 + genre/category 都为 0 + gap 特别大 + penalty 高
ENABLE_RULE_C = True
RULE_C_META_MAX = 0.02
RULE_C_GENRE_MAX = 0.00
RULE_C_CATEGORY_MAX = 0.00
RULE_C_GAP_MIN = 0.80
RULE_C_PENALTY_MIN = 0.16

# 规则 D：已经被 guardrail 压到很后，同时仍然是极端低 meta / 低结构
# 这个规则只处理“榜尾残留噪声”
ENABLE_RULE_D = True
RULE_D_RANK_MIN = 15
RULE_D_META_MAX = 0.05
RULE_D_STRUCT_MAX = 0.05
RULE_D_NLP_MIN = 0.75

# 保底“放行”条件（避免误伤）
# 只要满足任意一条，就不做硬过滤
RESCUE_GENRE_JACCARD_MIN = 0.25
RESCUE_CATEGORY_JACCARD_MIN = 0.25
RESCUE_META_MIN = 0.16
RESCUE_GUARDRAIL_SCORE_MIN = 0.75

# ============================================================
# 工具函数
# ============================================================

def normalize_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    return x


def normalize_app_id(x):
    x = normalize_text(x)
    if not x:
        return ""
    x = x.replace(".0", "")
    if "." in x:
        x = x.split(".")[0]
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
# 决策逻辑
# ============================================================

def should_rescue(row):
    genre_jaccard = safe_float(row.get("genre_jaccard", 0.0))
    category_jaccard = safe_float(row.get("category_jaccard", 0.0))
    meta_norm = safe_float(row.get("meta_similarity_norm", 0.0))
    guardrail_score = safe_float(row.get("guardrail_score", 0.0))

    if genre_jaccard >= RESCUE_GENRE_JACCARD_MIN:
        return True, "rescue_good_genre_overlap"
    if category_jaccard >= RESCUE_CATEGORY_JACCARD_MIN:
        return True, "rescue_good_category_overlap"
    if meta_norm >= RESCUE_META_MIN:
        return True, "rescue_meta_not_low"
    if guardrail_score >= RESCUE_GUARDRAIL_SCORE_MIN:
        return True, "rescue_high_guardrail_score"
    return False, ""


def hard_filter_decision(row, stats):
    reasons = []

    suspicious = safe_int(row.get("suspicious_cross_topic", 0))
    meta_norm = safe_float(row.get("meta_similarity_norm", 0.0))
    nlp_norm = safe_float(row.get("nlp_similarity_norm", 0.0))
    gap = safe_float(row.get("nlp_meta_gap", 0.0))
    genre_jaccard = safe_float(row.get("genre_jaccard", 0.0))
    category_jaccard = safe_float(row.get("category_jaccard", 0.0))
    struct_overlap = safe_float(row.get("struct_overlap", 0.0))
    penalty = safe_float(row.get("guardrail_penalty", 0.0))
    rank_now = safe_int(row.get("rank", 0))

    rescue, rescue_reason = should_rescue(row)
    if rescue:
        return 0, "", rescue_reason

    if ENABLE_RULE_A and suspicious == 1:
        reasons.append("rule_a_suspicious_cross_topic")
        stats["reason_counter"]["rule_a_suspicious_cross_topic"] += 1

    if ENABLE_RULE_B:
        if meta_norm < RULE_B_META_MAX and struct_overlap < RULE_B_STRUCT_MAX and nlp_norm > RULE_B_NLP_MIN:
            reasons.append("rule_b_low_meta_low_struct_high_nlp")
            stats["reason_counter"]["rule_b_low_meta_low_struct_high_nlp"] += 1

    if ENABLE_RULE_C:
        if (
            meta_norm < RULE_C_META_MAX
            and genre_jaccard <= RULE_C_GENRE_MAX
            and category_jaccard <= RULE_C_CATEGORY_MAX
            and gap > RULE_C_GAP_MIN
            and penalty >= RULE_C_PENALTY_MIN
        ):
            reasons.append("rule_c_extreme_gap_zero_overlap")
            stats["reason_counter"]["rule_c_extreme_gap_zero_overlap"] += 1

    if ENABLE_RULE_D:
        if (
            rank_now >= RULE_D_RANK_MIN
            and meta_norm < RULE_D_META_MAX
            and struct_overlap < RULE_D_STRUCT_MAX
            and nlp_norm > RULE_D_NLP_MIN
        ):
            reasons.append("rule_d_tail_noise_cleanup")
            stats["reason_counter"]["rule_d_tail_noise_cleanup"] += 1

    if reasons:
        return 1, "|".join(sorted(set(reasons))), ""

    return 0, "", ""


# ============================================================
# 主流程
# ============================================================

def main():
    print("========== 开始执行 G4.3.2 硬过滤 ==========")

    if not os.path.exists(INPUT_RECOMMENDATION_CSV):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_RECOMMENDATION_CSV}")

    df = pd.read_csv(INPUT_RECOMMENDATION_CSV, low_memory=False)
    if TEST_MODE:
        df = df.head(TEST_MAX_ROWS).copy()

    required_cols = {
        "source_app_id", "source_game_name", "region", "rank",
        "rec_app_id", "rec_game_name", "final_score",
        "guardrail_score", "meta_similarity_norm", "nlp_similarity_norm",
        "genre_jaccard", "category_jaccard", "struct_overlap",
        "guardrail_penalty", "nlp_meta_gap", "suspicious_cross_topic"
    }
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"输入文件缺少必要列: {missing}")

    df["source_app_id"] = df["source_app_id"].map(normalize_app_id)
    df["rec_app_id"] = df["rec_app_id"].map(normalize_app_id)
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

    # 重新排序
    kept_df = kept_df.sort_values(
        by=["source_app_id", "region", "guardrail_score", "final_score", "nlp_similarity_norm"],
        ascending=[True, True, False, False, False]
    ).reset_index(drop=True)

    kept_df["rank_old_v4_guardrail"] = kept_df["rank"]
    kept_df["rank"] = kept_df.groupby(["source_app_id", "region"]).cumcount() + 1

    # 输出
    kept_df.to_csv(OUTPUT_RECOMMENDATION_CSV, index=False, encoding="utf-8-sig")
    removed_df.to_csv(OUTPUT_REMOVED_CSV, index=False, encoding="utf-8-sig")

    # 报告
    lines = []
    lines.append("# G4.3.2 硬过滤报告\n")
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

    show_cols_removed = [
        "source_game_name", "region", "rec_game_name", "rank",
        "final_score", "guardrail_score",
        "meta_similarity_norm", "nlp_similarity_norm",
        "genre_jaccard", "category_jaccard", "struct_overlap",
        "guardrail_penalty", "nlp_meta_gap",
        "suspicious_cross_topic", "hard_filter_reason"
    ]
    show_cols_removed = [c for c in show_cols_removed if c in removed_df.columns]

    lines.append("## 被过滤样本 Top 120")
    if len(removed_df) > 0:
        removed_show = removed_df.sort_values(
            by=["hard_filter_reason", "guardrail_penalty", "nlp_meta_gap"],
            ascending=[True, False, False]
        )
        lines.append(removed_show.head(120)[show_cols_removed].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    show_cols_kept = [
        "source_game_name", "region", "rec_game_name", "rank_old_v4_guardrail", "rank",
        "final_score", "guardrail_score",
        "meta_similarity_norm", "nlp_similarity_norm",
        "genre_jaccard", "category_jaccard", "hard_filter_rescue_reason"
    ]
    show_cols_kept = [c for c in show_cols_kept if c in kept_df.columns]

    lines.append("## 保留样本 Top 120（按新 rank）")
    if len(kept_df) > 0:
        lines.append(kept_df.head(120)[show_cols_kept].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("\n========== G4.3.2 执行完成 ==========")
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