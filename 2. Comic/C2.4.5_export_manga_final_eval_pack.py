import os
import re
import math
from collections import Counter

import pandas as pd

# ============================================================
# C2.4.5_export_manga_final_eval_pack.py
# 目标：
# 1) 导出漫画最终版评估包
# 2) 方便人工检查 Top10 是否可接受
# 3) 方便论文写“优化前 vs 优化后”对比
# ============================================================

INPUT_V2 = r"manga_recommendations_v2.csv"
INPUT_V4 = r"manga_recommendations_v4_filtered.csv"

OUTPUT_DIR = r"manga_final_eval_pack"

OUTPUT_TOP10_ALL = os.path.join(OUTPUT_DIR, "manga_v4_top10_all.csv")
OUTPUT_TOP15_DIAG = os.path.join(OUTPUT_DIR, "manga_v4_top15_diagnostic.csv")
OUTPUT_COMPARE = os.path.join(OUTPUT_DIR, "manga_v2_vs_v4_selected_cases.csv")
OUTPUT_REPORT = os.path.join(OUTPUT_DIR, "C2.4.5_manga_final_eval_report.md")

# 手动指定重点看的作品；留空则自动挑
TARGET_TITLES = [
    # "座敷女",
    "进击的巨人",
    "炎拳",
]

AUTO_PICK_COUNT = 12
TOPK_EXPORT = 10
TOPK_DIAG = 15

MIN_REGIONS_REQUIRED = 3
MIN_RECS_PER_REGION = 10

WEAK_SUPPORT_TAXONOMY_MAX = 0.08
WEAK_SUPPORT_STRUCTURE_MAX = 0.08
WEAK_SUPPORT_CONTENT_MAX = 0.25


def normalize_text(x):
    if pd.isna(x):
        return ""
    return re.sub(r"\s+", " ", str(x).strip())


def safe_float(x, default=0.0):
    try:
        v = float(pd.to_numeric(x, errors="coerce"))
        if math.isnan(v):
            return default
        return v
    except Exception:
        return default


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def load_csv(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到文件: {path}")
    return pd.read_csv(path, low_memory=False)


def is_weak_support_row(row):
    clean_taxonomy = safe_float(row.get("clean_taxonomy_score", 0.0))
    clean_structure = safe_float(row.get("clean_structure_score", 0.0))
    content_norm = safe_float(row.get("content_similarity_norm", 0.0))
    rescue_reason = normalize_text(row.get("hard_filter_rescue_reason", ""))

    weak = (
        clean_taxonomy <= WEAK_SUPPORT_TAXONOMY_MAX
        and clean_structure <= WEAK_SUPPORT_STRUCTURE_MAX
        and content_norm <= WEAK_SUPPORT_CONTENT_MAX
        and rescue_reason == ""
    )
    return 1 if weak else 0


def pick_titles_auto(v4_df):
    sub = v4_df[v4_df["rank"] <= TOPK_EXPORT].copy()

    grp = (
        sub.groupby(["source_title_display", "region"])
        .size()
        .reset_index(name="cnt")
    )
    grp_ok = grp[grp["cnt"] >= MIN_RECS_PER_REGION].copy()

    title_region_cnt = (
        grp_ok.groupby("source_title_display")["region"]
        .nunique()
        .reset_index(name="region_n")
    )

    score_df = (
        sub.groupby("source_title_display")["clean_rerank_score"]
        .mean()
        .reset_index(name="avg_top10_score")
    )

    weak_df = sub.copy()
    weak_df["weak_support_flag"] = weak_df.apply(is_weak_support_row, axis=1)
    weak_ratio_df = (
        weak_df.groupby("source_title_display")["weak_support_flag"]
        .mean()
        .reset_index(name="weak_top10_ratio")
    )

    title_df = title_region_cnt.merge(score_df, on="source_title_display", how="left")
    title_df = title_df.merge(weak_ratio_df, on="source_title_display", how="left")
    title_df = title_df[title_df["region_n"] >= MIN_REGIONS_REQUIRED].copy()
    title_df["weak_top10_ratio"] = title_df["weak_top10_ratio"].fillna(0.0)

    title_df = title_df.sort_values(
        by=["weak_top10_ratio", "avg_top10_score", "source_title_display"],
        ascending=[True, False, True]
    ).reset_index(drop=True)

    return title_df["source_title_display"].head(AUTO_PICK_COUNT).tolist()


def export_top10_all(v4_df):
    cols = [
        "source_title_display", "region", "rank",
        "rec_title_display",
        "clean_rerank_score",
        "final_score",
        "content_similarity_norm",
        "review_nlp_similarity_norm",
        "region_stat_alignment",
        "clean_author_jaccard",
        "clean_serialization_jaccard",
        "clean_genre_jaccard",
        "clean_theme_jaccard",
        "clean_tag_jaccard",
        "clean_year_gap",
        "clean_structure_score",
        "clean_taxonomy_score",
        "hard_filter_rescue_reason"
    ]
    cols = [c for c in cols if c in v4_df.columns]

    out = v4_df[v4_df["rank"] <= TOPK_EXPORT].copy()
    out = out[cols].sort_values(
        by=["source_title_display", "region", "rank"],
        ascending=[True, True, True]
    ).reset_index(drop=True)

    out.to_csv(OUTPUT_TOP10_ALL, index=False, encoding="utf-8-sig")
    return out


def export_top15_diag(v4_df):
    diag = v4_df[v4_df["rank"] <= TOPK_DIAG].copy()
    diag["weak_support_flag"] = diag.apply(is_weak_support_row, axis=1)

    cols = [
        "source_title_display", "region", "rank",
        "rec_title_display",
        "clean_rerank_score",
        "final_score",
        "content_similarity_norm",
        "review_nlp_similarity_norm",
        "region_stat_alignment",
        "clean_author_jaccard",
        "clean_serialization_jaccard",
        "clean_genre_jaccard",
        "clean_theme_jaccard",
        "clean_tag_jaccard",
        "clean_year_gap",
        "clean_same_item_type",
        "clean_same_status_bucket",
        "clean_structure_score",
        "clean_taxonomy_score",
        "hard_filter_rescue_reason",
        "weak_support_flag"
    ]
    cols = [c for c in cols if c in diag.columns]

    diag = diag[cols].sort_values(
        by=["source_title_display", "region", "rank"],
        ascending=[True, True, True]
    ).reset_index(drop=True)

    diag.to_csv(OUTPUT_TOP15_DIAG, index=False, encoding="utf-8-sig")
    return diag


def export_compare(v2_df, v4_df, selected_titles):
    v2_sub = v2_df[v2_df["source_title_display"].isin(selected_titles)].copy()
    v4_sub = v4_df[v4_df["source_title_display"].isin(selected_titles)].copy()

    v2_sub = v2_sub[v2_sub["rank"] <= TOPK_DIAG].copy()
    v4_sub = v4_sub[v4_sub["rank"] <= TOPK_DIAG].copy()

    v2_keep_cols = [
        "source_title_display", "region", "rec_title_display",
        "rank", "final_score",
        "meta_similarity_norm", "content_similarity_norm",
        "structure_similarity_norm", "review_nlp_similarity_norm",
        "region_stat_alignment", "quality_score"
    ]
    v2_keep_cols = [c for c in v2_keep_cols if c in v2_sub.columns]
    v2_sub = v2_sub[v2_keep_cols].copy()
    v2_sub = v2_sub.rename(columns={c: f"v2_{c}" for c in v2_sub.columns if c not in ["source_title_display", "region", "rec_title_display"]})

    v4_keep_cols = [
        "source_title_display", "region", "rec_title_display",
        "rank", "clean_rerank_score", "final_score",
        "content_similarity_norm", "review_nlp_similarity_norm",
        "clean_author_jaccard", "clean_serialization_jaccard",
        "clean_genre_jaccard", "clean_theme_jaccard", "clean_tag_jaccard",
        "clean_structure_score", "clean_taxonomy_score",
        "hard_filter_rescue_reason"
    ]
    v4_keep_cols = [c for c in v4_keep_cols if c in v4_sub.columns]
    v4_sub = v4_sub[v4_keep_cols].copy()
    v4_sub = v4_sub.rename(columns={c: f"v4_{c}" for c in v4_sub.columns if c not in ["source_title_display", "region", "rec_title_display"]})

    merged = pd.merge(
        v2_sub,
        v4_sub,
        on=["source_title_display", "region", "rec_title_display"],
        how="outer"
    )

    if "v2_rank" in merged.columns and "v4_rank" in merged.columns:
        merged["rank_delta_v2_to_v4"] = merged["v2_rank"].fillna(TOPK_DIAG + 1) - merged["v4_rank"].fillna(TOPK_DIAG + 1)

    merged = merged.sort_values(
        by=["source_title_display", "region", "v4_rank", "v2_rank"],
        ascending=[True, True, True, True]
    ).reset_index(drop=True)

    merged.to_csv(OUTPUT_COMPARE, index=False, encoding="utf-8-sig")
    return merged


def build_report(v4_df, top10_df, diag_df, selected_titles, compare_df):
    lines = []
    lines.append("# C2.4.5 漫画最终评估包报告")
    lines.append("")

    lines.append("## 1. 基本信息")
    lines.append(f"- 最终推荐文件总行数: {len(v4_df):,}")
    lines.append(f"- Top10 导出总行数: {len(top10_df):,}")
    lines.append(f"- Top15 诊断总行数: {len(diag_df):,}")
    lines.append(f"- 选中的样例源作品数: {len(selected_titles)}")
    lines.append("")

    lines.append("## 2. 样例源作品")
    for t in selected_titles:
        lines.append(f"- {t}")
    lines.append("")

    top10_diag = diag_df[diag_df["rank"] <= TOPK_EXPORT].copy()
    if "weak_support_flag" in top10_diag.columns:
        weak_ratio = top10_diag["weak_support_flag"].mean() if len(top10_diag) > 0 else 0.0
        lines.append("## 3. Top10 弱支撑比例")
        lines.append(f"- 全局 Top10 弱支撑比例: {weak_ratio:.4%}")
        lines.append("")

        weak_title_df = (
            top10_diag.groupby("source_title_display")["weak_support_flag"]
            .mean()
            .reset_index(name="weak_top10_ratio")
            .sort_values(["weak_top10_ratio", "source_title_display"], ascending=[False, True])
        )
        lines.append("### Top10 弱支撑比例最高的源作品 Top 20")
        lines.append(weak_title_df.head(20).to_string(index=False))
        lines.append("")

    if "hard_filter_rescue_reason" in top10_diag.columns:
        rescue_counter = Counter()
        for x in top10_diag["hard_filter_rescue_reason"].fillna("").astype(str):
            x = x.strip()
            if x:
                rescue_counter[x] += 1

        lines.append("## 4. Top10 放行理由分布")
        if rescue_counter:
            rescue_df = pd.DataFrame(
                [{"reason": k, "count": v} for k, v in rescue_counter.items()]
            ).sort_values("count", ascending=False)
            lines.append(rescue_df.to_string(index=False))
        else:
            lines.append("无")
        lines.append("")

    if "rank_delta_v2_to_v4" in compare_df.columns:
        lines.append("## 5. v2 -> v4 样例排名变化 Top 80")
        compare_show_cols = [
            "source_title_display", "region", "rec_title_display",
            "v2_rank", "v4_rank", "rank_delta_v2_to_v4",
            "v4_clean_rerank_score",
            "v4_clean_author_jaccard", "v4_clean_serialization_jaccard",
            "v4_clean_genre_jaccard", "v4_clean_theme_jaccard",
            "v4_clean_taxonomy_score", "v4_hard_filter_rescue_reason"
        ]
        compare_show_cols = [c for c in compare_show_cols if c in compare_df.columns]

        compare_show = compare_df.sort_values(
            by=["rank_delta_v2_to_v4", "source_title_display", "region"],
            ascending=[False, True, True]
        )
        lines.append(compare_show.head(80)[compare_show_cols].to_string(index=False))
        lines.append("")

    with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    print("========== 开始执行 C2.4.5 漫画最终评估包导出 ==========")
    ensure_dir(OUTPUT_DIR)

    v2_df = load_csv(INPUT_V2)
    v4_df = load_csv(INPUT_V4)

    for df in [v2_df, v4_df]:
        if "region" in df.columns:
            df["region"] = df["region"].astype(str).str.strip().str.lower()

    required_v4 = {"source_title_display", "region", "rank", "rec_title_display"}
    missing_v4 = [c for c in required_v4 if c not in v4_df.columns]
    if missing_v4:
        raise ValueError(f"manga_recommendations_v4_filtered.csv 缺少必要列: {missing_v4}")

    required_v2 = {"source_title_display", "region", "rank", "rec_title_display"}
    missing_v2 = [c for c in required_v2 if c not in v2_df.columns]
    if missing_v2:
        raise ValueError(f"manga_recommendations_v2.csv 缺少必要列: {missing_v2}")

    selected_titles = [x for x in TARGET_TITLES if normalize_text(x)]
    if not selected_titles:
        selected_titles = pick_titles_auto(v4_df)

    top10_df = export_top10_all(v4_df)
    diag_df = export_top15_diag(v4_df)
    compare_df = export_compare(v2_df, v4_df, selected_titles)

    build_report(v4_df, top10_df, diag_df, selected_titles, compare_df)

    print("\n========== C2.4.5 执行完成 ==========")
    print(f"输出目录: {OUTPUT_DIR}")
    print(f"Top10 全量导出: {OUTPUT_TOP10_ALL}")
    print(f"Top15 诊断导出: {OUTPUT_TOP15_DIAG}")
    print(f"v2 vs v4 样例对比: {OUTPUT_COMPARE}")
    print(f"评估报告: {OUTPUT_REPORT}")

    print("\n选中的样例源作品：")
    for t in selected_titles:
        print(f"- {t}")


if __name__ == "__main__":
    main()