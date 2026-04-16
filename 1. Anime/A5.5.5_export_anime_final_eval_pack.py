import os
import re
import math
from collections import Counter

import pandas as pd

# ============================================================
# A5.5.5_export_anime_final_eval_pack.py
# 目标：
# 1) 导出动画最终版评估包
# 2) 方便人工检查 Top10 是否可接受
# 3) 方便论文写“优化前 vs 优化后”对比
# ============================================================

INPUT_V4 = r"anime_recommendations_v4.csv"
INPUT_V8 = r"anime_recommendations_v8_filtered.csv"

OUTPUT_DIR = r"anime_final_eval_pack"

OUTPUT_TOP10_ALL = os.path.join(OUTPUT_DIR, "anime_v8_top10_all.csv")
OUTPUT_TOP15_DIAG = os.path.join(OUTPUT_DIR, "anime_v8_top15_diagnostic.csv")
OUTPUT_COMPARE = os.path.join(OUTPUT_DIR, "anime_v4_vs_v8_selected_cases.csv")
OUTPUT_REPORT = os.path.join(OUTPUT_DIR, "A5.5.5_anime_final_eval_report.md")

# 你可以手动指定想重点看的作品；如果留空，会自动选样
TARGET_TITLES = [
    "星际牛仔",
    # "星际牛仔 天国之扉",
    "CLANNAD",
]

AUTO_PICK_COUNT = 12
TOPK_EXPORT = 10
TOPK_DIAG = 15

# 如果没有手动指定标题，自动挑选：
# 条件：三地区都存在，且每地区至少有 TOPK_EXPORT 条推荐
MIN_REGIONS_REQUIRED = 3
MIN_RECS_PER_REGION = 10

WEAK_SUPPORT_TAXONOMY_MAX = 0.08
WEAK_SUPPORT_STRUCT_MAX = 0.10
WEAK_SUPPORT_CREATOR_NORM_MAX = 0.05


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
        return int(float(pd.to_numeric(x, errors="coerce")))
    except Exception:
        return default


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def load_csv(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到文件: {path}")
    return pd.read_csv(path, low_memory=False)


def pick_titles_auto(v8_df):
    # 只看 Top10 以内
    sub = v8_df[v8_df["rank"] <= TOPK_EXPORT].copy()

    # 每个标题-地区的推荐条数
    grp = (
        sub.groupby(["source_title_display", "region"])
        .size()
        .reset_index(name="cnt")
    )

    # 统计有几个地区满足至少 MIN_RECS_PER_REGION
    grp_ok = grp[grp["cnt"] >= MIN_RECS_PER_REGION].copy()
    title_region_cnt = (
        grp_ok.groupby("source_title_display")["region"]
        .nunique()
        .reset_index(name="region_n")
    )

    # 计算每个源标题 Top10 的平均质量（用 taxonomy_rerank_score 均值做个粗排序）
    score_df = (
        sub.groupby("source_title_display")["taxonomy_rerank_score"]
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

    # 优先：平均分高、弱支撑比例低
    title_df = title_df.sort_values(
        by=["weak_top10_ratio", "avg_top10_score", "source_title_display"],
        ascending=[True, False, True]
    ).reset_index(drop=True)

    return title_df["source_title_display"].head(AUTO_PICK_COUNT).tolist()


def is_weak_support_row(row):
    taxonomy_score = safe_float(row.get("taxonomy_score", 0.0))
    structural_score = safe_float(row.get("structural_score", 0.0))
    creator_norm = safe_float(row.get("effective_creator_similarity_norm", 0.0))
    rescue_reason = normalize_text(row.get("hard_filter_rescue_reason", ""))

    weak = (
        taxonomy_score <= WEAK_SUPPORT_TAXONOMY_MAX
        and structural_score < WEAK_SUPPORT_STRUCT_MAX
        and creator_norm < WEAK_SUPPORT_CREATOR_NORM_MAX
        and rescue_reason == ""
    )
    return 1 if weak else 0


def export_top10_all(v8_df):
    cols = [
        "source_title_display", "region", "rank",
        "rec_title_display",
        "taxonomy_rerank_score",
        "theme_similarity_norm",
        "effective_creator_similarity_norm",
        "effective_nlp_similarity_norm",
        "creator_core_overlap",
        "director_script_overlap",
        "studio_overlap",
        "source_overlap",
        "year_gap",
        "genre_overlap",
        "theme_overlap",
        "tag_overlap",
        "taxonomy_score",
        "hard_filter_rescue_reason"
    ]
    cols = [c for c in cols if c in v8_df.columns]

    out = v8_df[v8_df["rank"] <= TOPK_EXPORT].copy()
    out = out[cols].sort_values(
        by=["source_title_display", "region", "rank"],
        ascending=[True, True, True]
    ).reset_index(drop=True)

    out.to_csv(OUTPUT_TOP10_ALL, index=False, encoding="utf-8-sig")
    return out


def export_top15_diag(v8_df):
    diag = v8_df[v8_df["rank"] <= TOPK_DIAG].copy()
    diag["weak_support_flag"] = diag.apply(is_weak_support_row, axis=1)

    cols = [
        "source_title_display", "region", "rank",
        "rec_title_display",
        "taxonomy_rerank_score",
        "theme_similarity_norm",
        "effective_creator_similarity_norm",
        "effective_nlp_similarity_norm",
        "structural_score",
        "creator_core_overlap",
        "director_script_overlap",
        "studio_overlap",
        "studio_meta_overlap",
        "source_overlap",
        "year_gap",
        "same_type",
        "same_source_material",
        "genre_overlap",
        "theme_overlap",
        "tag_overlap",
        "taxonomy_score",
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


def export_compare(v4_df, v8_df, selected_titles):
    v4_sub = v4_df[v4_df["source_title_display"].isin(selected_titles)].copy()
    v8_sub = v8_df[v8_df["source_title_display"].isin(selected_titles)].copy()

    v4_sub = v4_sub[v4_sub["rank"] <= TOPK_DIAG].copy()
    v8_sub = v8_sub[v8_sub["rank"] <= TOPK_DIAG].copy()

    v4_keep_cols = [
        "source_title_display", "region", "rec_title_display",
        "rank", "final_score", "theme_similarity_norm",
        "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "cluster_alignment", "quality_score"
    ]
    v4_keep_cols = [c for c in v4_keep_cols if c in v4_sub.columns]
    v4_sub = v4_sub[v4_keep_cols].copy()
    v4_sub = v4_sub.rename(columns={c: f"v4_{c}" for c in v4_sub.columns if c not in ["source_title_display", "region", "rec_title_display"]})

    v8_keep_cols = [
        "source_title_display", "region", "rec_title_display",
        "rank", "taxonomy_rerank_score", "final_score",
        "theme_similarity_norm", "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "creator_core_overlap", "director_script_overlap", "studio_overlap",
        "genre_overlap", "theme_overlap", "tag_overlap",
        "taxonomy_score", "hard_filter_rescue_reason"
    ]
    v8_keep_cols = [c for c in v8_keep_cols if c in v8_sub.columns]
    v8_sub = v8_sub[v8_keep_cols].copy()
    v8_sub = v8_sub.rename(columns={c: f"v8_{c}" for c in v8_sub.columns if c not in ["source_title_display", "region", "rec_title_display"]})

    merged = pd.merge(
        v4_sub,
        v8_sub,
        on=["source_title_display", "region", "rec_title_display"],
        how="outer"
    )

    # rank 差值（正数表示在 v8 里排名更靠前）
    if "v4_rank" in merged.columns and "v8_rank" in merged.columns:
        merged["rank_delta_v4_to_v8"] = merged["v4_rank"].fillna(TOPK_DIAG + 1) - merged["v8_rank"].fillna(TOPK_DIAG + 1)

    merged = merged.sort_values(
        by=["source_title_display", "region", "v8_rank", "v4_rank"],
        ascending=[True, True, True, True]
    ).reset_index(drop=True)

    merged.to_csv(OUTPUT_COMPARE, index=False, encoding="utf-8-sig")
    return merged


def build_report(v8_df, top10_df, diag_df, selected_titles, compare_df):
    lines = []
    lines.append("# A5.5.5 动画最终评估包报告")
    lines.append("")

    lines.append("## 1. 基本信息")
    lines.append(f"- 最终推荐文件总行数: {len(v8_df):,}")
    lines.append(f"- Top10 导出总行数: {len(top10_df):,}")
    lines.append(f"- Top15 诊断总行数: {len(diag_df):,}")
    lines.append(f"- 选中的样例源作品数: {len(selected_titles)}")
    lines.append("")

    lines.append("## 2. 样例源作品")
    for t in selected_titles:
        lines.append(f"- {t}")
    lines.append("")

    # Top10 弱支撑比例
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

    # rescue reason 分布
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

    # 对比表中的 rank 改变量
    if "rank_delta_v4_to_v8" in compare_df.columns:
        lines.append("## 5. v4 -> v8 样例排名变化 Top 80")
        compare_show_cols = [
            "source_title_display", "region", "rec_title_display",
            "v4_rank", "v8_rank", "rank_delta_v4_to_v8",
            "v8_taxonomy_rerank_score", "v8_creator_core_overlap",
            "v8_director_script_overlap", "v8_studio_overlap",
            "v8_genre_overlap", "v8_theme_overlap", "v8_hard_filter_rescue_reason"
        ]
        compare_show_cols = [c for c in compare_show_cols if c in compare_df.columns]

        compare_show = compare_df.sort_values(
            by=["rank_delta_v4_to_v8", "source_title_display", "region"],
            ascending=[False, True, True]
        )
        lines.append(compare_show.head(80)[compare_show_cols].to_string(index=False))
        lines.append("")

    with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    print("========== 开始执行 A5.5.5 动画最终评估包导出 ==========")
    ensure_dir(OUTPUT_DIR)

    v4_df = load_csv(INPUT_V4)
    v8_df = load_csv(INPUT_V8)

    # 基本清洗
    for df in [v4_df, v8_df]:
        if "region" in df.columns:
            df["region"] = df["region"].astype(str).str.strip().str.lower()

   # if TEST_MODE:
       # v4_df = v4_df.head(TEST_MAX_ROWS).copy()
       # v8_df = v8_df.head(TEST_MAX_ROWS).copy()

    required_v8 = {"source_title_display", "region", "rank", "rec_title_display"}
    missing_v8 = [c for c in required_v8 if c not in v8_df.columns]
    if missing_v8:
        raise ValueError(f"anime_recommendations_v8_filtered.csv 缺少必要列: {missing_v8}")

    required_v4 = {"source_title_display", "region", "rank", "rec_title_display"}
    missing_v4 = [c for c in required_v4 if c not in v4_df.columns]
    if missing_v4:
        raise ValueError(f"anime_recommendations_v4.csv 缺少必要列: {missing_v4}")

    selected_titles = [x for x in TARGET_TITLES if normalize_title_safe(x)]
    if not selected_titles:
        selected_titles = pick_titles_auto(v8_df)

    top10_df = export_top10_all(v8_df)
    diag_df = export_top15_diag(v8_df)
    compare_df = export_compare(v4_df, v8_df, selected_titles)

    build_report(v8_df, top10_df, diag_df, selected_titles, compare_df)

    print("\n========== A5.5.5 执行完成 ==========")
    print(f"输出目录: {OUTPUT_DIR}")
    print(f"Top10 全量导出: {OUTPUT_TOP10_ALL}")
    print(f"Top15 诊断导出: {OUTPUT_TOP15_DIAG}")
    print(f"v4 vs v8 样例对比: {OUTPUT_COMPARE}")
    print(f"评估报告: {OUTPUT_REPORT}")

    print("\n选中的样例源作品：")
    for t in selected_titles:
        print(f"- {t}")


def normalize_title_safe(x):
    s = normalize_text(x)
    return s != ""


if __name__ == "__main__":
    main()