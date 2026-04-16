import os
import json
import hashlib
import pandas as pd
import numpy as np


# =========================
# 1. 修改这里的路径
# =========================
MAL_RICH_PATH = r"mal_anime_reviews.csv"
MAL_SIMPLE_PATH = r"mal_reviews_anime.csv"

OUTPUT_REPORT_PATH = r"mal_review_comparison_report.txt"
OUTPUT_SUMMARY_CSV = r"mal_review_comparison_summary.csv"


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def clean_text(x):
    if pd.isna(x):
        return ""
    return " ".join(str(x).replace("\r", " ").replace("\n", " ").replace("\t", " ").split()).strip()


def normalize_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def to_numeric_clean(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.strip()
    s = s.str.replace(",", "", regex=False)
    s = s.str.replace("，", "", regex=False)
    s = s.str.replace("#", "", regex=False)
    s = s.str.replace(r"[^\d\.\-]", "", regex=True)
    s = s.replace("", np.nan)
    return pd.to_numeric(s, errors="coerce")


def text_hash(text):
    text = clean_text(text).lower()
    if not text:
        return ""
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def evaluate_mal_csv(path, label):
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到文件: {path}")

    df = pd.read_csv(path, low_memory=False)

    result = {
        "label": label,
        "path": path,
        "row_count_raw": len(df),
        "column_count": len(df.columns),
        "columns": list(df.columns),
    }

    mal_id_col = pick_first_existing_col(df, ["mal_id"])
    review_id_col = pick_first_existing_col(df, ["review_id"])
    username_col = pick_first_existing_col(df, ["username"])
    score_col = pick_first_existing_col(df, ["score"])
    content_col = pick_first_existing_col(df, ["content"])
    tags_col = pick_first_existing_col(df, ["tags"])
    date_col = pick_first_existing_col(df, ["date"])
    episodes_col = pick_first_existing_col(df, ["episodes_watched"])
    prelim_col = pick_first_existing_col(df, ["is_preliminary"])
    spoiler_col = pick_first_existing_col(df, ["is_spoiler"])

    if mal_id_col is None:
        raise ValueError(f"{label}: 缺少 mal_id 列")
    if content_col is None:
        raise ValueError(f"{label}: 缺少 content 列")

    df["mal_id_norm"] = normalize_id(df[mal_id_col])
    df["content_clean"] = df[content_col].fillna("").astype(str).apply(clean_text)
    df["content_hash"] = df["content_clean"].apply(text_hash)

    if review_id_col:
        df["review_id_norm"] = normalize_id(df[review_id_col])
    else:
        df["review_id_norm"] = ""

    if username_col:
        df["username_norm"] = df[username_col].fillna("").astype(str).str.strip().str.lower()
    else:
        df["username_norm"] = ""

    if score_col:
        df["score_num"] = to_numeric_clean(df[score_col])
    else:
        df["score_num"] = np.nan

    # 基础有效性
    result["row_count_nonempty_content"] = int((df["content_clean"] != "").sum())
    result["empty_content_count"] = int((df["content_clean"] == "").sum())
    result["unique_mal_id_count"] = int(df["mal_id_norm"].nunique())
    result["unique_review_id_count"] = int(df["review_id_norm"].replace("", np.nan).dropna().nunique())
    result["unique_user_count"] = int(df["username_norm"].replace("", np.nan).dropna().nunique())

    # 评论长度
    content_len = df["content_clean"].str.len()
    result["content_len_mean"] = float(content_len.mean()) if len(content_len) else 0.0
    result["content_len_median"] = float(content_len.median()) if len(content_len) else 0.0
    result["content_len_p90"] = float(content_len.quantile(0.90)) if len(content_len) else 0.0

    # 覆盖率：平均每个动画有多少条评论
    result["reviews_per_anime_mean"] = (
        float(len(df) / max(df["mal_id_norm"].nunique(), 1))
    )

    # 去重检查
    if review_id_col:
        dup_review_id = int(df["review_id_norm"].replace("", np.nan).duplicated().sum())
    else:
        dup_review_id = 0
    result["duplicate_review_id_count"] = dup_review_id

    dup_user_item_text = int(
        df.duplicated(subset=["mal_id_norm", "username_norm", "content_hash"]).sum()
    )
    result["duplicate_user_item_text_count"] = dup_user_item_text

    # 分数字段情况
    result["score_nonnull_count"] = int(df["score_num"].notna().sum())
    result["score_nonnull_ratio"] = float(df["score_num"].notna().mean())

    # tags
    if tags_col:
        tags_nonempty = int(df[tags_col].fillna("").astype(str).str.strip().ne("").sum())
        result["tags_nonempty_count"] = tags_nonempty
        result["tags_nonempty_ratio"] = float(tags_nonempty / max(len(df), 1))
    else:
        result["tags_nonempty_count"] = 0
        result["tags_nonempty_ratio"] = 0.0

    # richer 字段有效性
    rich_extra_cols = [
        "votes_overall", "reaction_nice", "reaction_love_it", "reaction_funny",
        "reaction_confusing", "reaction_informative", "reaction_well_written",
        "reaction_creative", "episodes_watched", "type"
    ]
    for c in rich_extra_cols:
        if c in df.columns:
            nonnull_ratio = float(df[c].notna().mean())
            result[f"{c}_nonnull_ratio"] = nonnull_ratio
        else:
            result[f"{c}_nonnull_ratio"] = np.nan

    # 预评估分
    # 更偏向“评论覆盖”和“可用字段”
    feature_bonus = 0.0
    for c in rich_extra_cols:
        v = result.get(f"{c}_nonnull_ratio", np.nan)
        if not pd.isna(v):
            feature_bonus += v

    result["auto_quality_score"] = (
        0.30 * np.log1p(result["row_count_nonempty_content"]) +
        0.20 * np.log1p(result["unique_mal_id_count"]) +
        0.10 * np.log1p(result["unique_user_count"]) +
        0.15 * result["score_nonnull_ratio"] +
        0.10 * result["tags_nonempty_ratio"] +
        0.15 * (feature_bonus / max(len(rich_extra_cols), 1))
    )

    return result, df


def compare_overlap(df_a, df_b, label_a, label_b):
    # 按 review_id 比
    set_a_review = set(df_a["review_id_norm"].replace("", np.nan).dropna().unique())
    set_b_review = set(df_b["review_id_norm"].replace("", np.nan).dropna().unique())

    review_overlap = len(set_a_review & set_b_review)
    review_union = len(set_a_review | set_b_review)

    # 按内容哈希比
    set_a_text = set(df_a["content_hash"].replace("", np.nan).dropna().unique())
    set_b_text = set(df_b["content_hash"].replace("", np.nan).dropna().unique())

    text_overlap = len(set_a_text & set_b_text)
    text_union = len(set_a_text | set_b_text)

    # 按 mal_id 覆盖比
    set_a_item = set(df_a["mal_id_norm"].dropna().unique())
    set_b_item = set(df_b["mal_id_norm"].dropna().unique())

    item_overlap = len(set_a_item & set_b_item)
    item_union = len(set_a_item | set_b_item)

    overlap_info = {
        "review_id_overlap_count": review_overlap,
        "review_id_jaccard": review_overlap / review_union if review_union else 0.0,
        "content_hash_overlap_count": text_overlap,
        "content_hash_jaccard": text_overlap / text_union if text_union else 0.0,
        "mal_id_overlap_count": item_overlap,
        "mal_id_jaccard": item_overlap / item_union if item_union else 0.0,
    }

    return overlap_info


def build_recommendation(rich_result, simple_result):
    reasons = []

    if rich_result["row_count_nonempty_content"] >= simple_result["row_count_nonempty_content"] * 0.95:
        reasons.append("rich 版有效评论数没有明显更差")
    else:
        reasons.append("rich 版有效评论数明显更少，需要谨慎")

    if rich_result["unique_mal_id_count"] >= simple_result["unique_mal_id_count"] * 0.95:
        reasons.append("rich 版覆盖动画数没有明显更差")
    else:
        reasons.append("rich 版覆盖动画数明显更少，需要谨慎")

    if rich_result["auto_quality_score"] >= simple_result["auto_quality_score"]:
        reasons.append("rich 版自动质量评分更高")
    else:
        reasons.append("simple 版自动质量评分更高")

    # 默认推荐 richer
    recommend = "rich"
    if (
        rich_result["row_count_nonempty_content"] < simple_result["row_count_nonempty_content"] * 0.85 or
        rich_result["unique_mal_id_count"] < simple_result["unique_mal_id_count"] * 0.85
    ):
        recommend = "simple"

    return recommend, reasons


def main():
    print("========== 开始比较两份 MAL 评论 CSV ==========")

    rich_result, rich_df = evaluate_mal_csv(MAL_RICH_PATH, "rich")
    simple_result, simple_df = evaluate_mal_csv(MAL_SIMPLE_PATH, "simple")
    overlap_info = compare_overlap(rich_df, simple_df, "rich", "simple")
    recommend, reasons = build_recommendation(rich_result, simple_result)

    summary_df = pd.DataFrame([rich_result, simple_result])
    summary_df.to_csv(OUTPUT_SUMMARY_CSV, index=False, encoding="utf-8-sig")

    lines = []
    lines.append("========== MAL 评论文件比较报告 ==========\n")

    for result in [rich_result, simple_result]:
        lines.append(f"[{result['label']}]")
        lines.append(f"文件路径: {result['path']}")
        lines.append(f"原始行数: {result['row_count_raw']:,}")
        lines.append(f"非空评论数: {result['row_count_nonempty_content']:,}")
        lines.append(f"动画覆盖数: {result['unique_mal_id_count']:,}")
        lines.append(f"唯一评论ID数: {result['unique_review_id_count']:,}")
        lines.append(f"唯一用户数: {result['unique_user_count']:,}")
        lines.append(f"平均评论长度: {result['content_len_mean']:.2f}")
        lines.append(f"中位评论长度: {result['content_len_median']:.2f}")
        lines.append(f"P90评论长度: {result['content_len_p90']:.2f}")
        lines.append(f"每部动画平均评论数: {result['reviews_per_anime_mean']:.2f}")
        lines.append(f"重复 review_id 数: {result['duplicate_review_id_count']:,}")
        lines.append(f"重复 (动画-用户-文本) 数: {result['duplicate_user_item_text_count']:,}")
        lines.append(f"score 非空率: {result['score_nonnull_ratio']:.4f}")
        lines.append(f"tags 非空率: {result['tags_nonempty_ratio']:.4f}")
        lines.append(f"自动质量评分: {result['auto_quality_score']:.4f}")
        lines.append("额外字段非空率：")
        for c in [
            "votes_overall", "reaction_nice", "reaction_love_it", "reaction_funny",
            "reaction_confusing", "reaction_informative", "reaction_well_written",
            "reaction_creative", "episodes_watched", "type"
        ]:
            key = f"{c}_nonnull_ratio"
            v = result.get(key, np.nan)
            lines.append(f"  - {c}: {v:.4f}" if not pd.isna(v) else f"  - {c}: N/A")
        lines.append("")

    lines.append("[重叠情况]")
    for k, v in overlap_info.items():
        if isinstance(v, float):
            lines.append(f"{k}: {v:.4f}")
        else:
            lines.append(f"{k}: {v:,}")
    lines.append("")

    lines.append("[建议]")
    lines.append(f"推荐使用版本: {recommend}")
    for r in reasons:
        lines.append(f"- {r}")

    with open(OUTPUT_REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("\n".join(lines))
    print(f"\n已输出汇总 CSV: {OUTPUT_SUMMARY_CSV}")
    print(f"已输出文字报告: {OUTPUT_REPORT_PATH}")


if __name__ == "__main__":
    main()