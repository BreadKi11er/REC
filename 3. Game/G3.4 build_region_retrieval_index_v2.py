import os
import re
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from sklearn.preprocessing import MinMaxScaler


# =========================
# 1. 修改这里的路径
# =========================
PROFILE_PATH = r"region_game_profile_v2.csv"
META_PATH = r"steam_games_meta.csv"
OUTPUT_PATH = r"region_recommendations_v2.csv"

TOPK_CANDIDATES = 150
TOPK_FINAL = 20


def normalize_app_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def clean_text(x):
    if pd.isna(x):
        return ""
    x = str(x)
    x = re.sub(r"<[^>]+>", " ", x)   # 去 HTML
    x = re.sub(r"[\r\n\t]+", " ", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x.lower()


def safe_series(df: pd.DataFrame, col: str, fill_value=0.0):
    if col in df.columns:
        return df[col].fillna(fill_value)
    return pd.Series([fill_value] * len(df), index=df.index)


def scale_column(s: pd.Series) -> pd.Series:
    vals = s.fillna(0).values.reshape(-1, 1)
    scaler = MinMaxScaler()
    return pd.Series(scaler.fit_transform(vals).reshape(-1), index=s.index)


def build_meta_features(meta_df: pd.DataFrame) -> pd.DataFrame:
    meta_df = meta_df.copy()

    meta_df["app_id"] = normalize_app_id(meta_df["app_id"])
    meta_df["name"] = meta_df["name"].fillna("").astype(str)
    meta_df["short_description"] = meta_df["short_description"].fillna("").astype(str)
    meta_df["about_the_game"] = meta_df["about_the_game"].fillna("").astype(str)
    meta_df["genres"] = meta_df["genres"].fillna("").astype(str)
    meta_df["categories"] = meta_df["categories"].fillna("").astype(str)
    meta_df["supported_languages"] = meta_df["supported_languages"].fillna("").astype(str)
    meta_df["developers"] = meta_df["developers"].fillna("").astype(str)
    meta_df["publishers"] = meta_df["publishers"].fillna("").astype(str)

    # 支持语言字段不适合给太高权重，所以只保留一次
    # 游戏名 / genres / categories 更重要，因此重复拼接增强权重
    meta_df["content_text"] = (
        meta_df["name"].apply(clean_text) + " " +
        meta_df["name"].apply(clean_text) + " " +
        meta_df["genres"].apply(clean_text) + " " +
        meta_df["genres"].apply(clean_text) + " " +
        meta_df["categories"].apply(clean_text) + " " +
        meta_df["categories"].apply(clean_text) + " " +
        meta_df["short_description"].apply(clean_text) + " " +
        meta_df["about_the_game"].apply(clean_text) + " " +
        meta_df["developers"].apply(clean_text) + " " +
        meta_df["publishers"].apply(clean_text) + " " +
        meta_df["supported_languages"].apply(clean_text)
    ).str.strip()

    keep_cols = [
        "app_id", "name", "genres", "categories",
        "short_description", "about_the_game",
        "supported_languages", "developers", "publishers",
        "content_text", "fetch_success"
    ]
    keep_cols = [c for c in keep_cols if c in meta_df.columns]

    meta_df = meta_df[keep_cols].drop_duplicates(subset=["app_id"])
    return meta_df


def main():
    print("========== 开始构建 region_recommendations_v2 ==========")

    if not os.path.exists(PROFILE_PATH):
        raise FileNotFoundError(f"找不到画像表: {PROFILE_PATH}")
    if not os.path.exists(META_PATH):
        raise FileNotFoundError(f"找不到元数据表: {META_PATH}")

    profile_df = pd.read_csv(PROFILE_PATH, low_memory=False)
    meta_df = pd.read_csv(META_PATH, low_memory=False)

    profile_df["app_id"] = normalize_app_id(profile_df["app_id"])
    meta_df = build_meta_features(meta_df)

    # 只保留抓取成功的元数据
    if "fetch_success" in meta_df.columns:
        meta_df = meta_df[meta_df["fetch_success"] == 1].copy()

    print(f"画像表游戏数: {len(profile_df):,}")
    print(f"成功元数据游戏数: {len(meta_df):,}")

    df = profile_df.merge(meta_df, on="app_id", how="inner")

    # 名称兜底
    if "app_name" in df.columns and "name" in df.columns:
        df["game_name"] = df["name"].fillna(df["app_name"])
    elif "name" in df.columns:
        df["game_name"] = df["name"]
    else:
        df["game_name"] = df["app_name"]

    df["content_text"] = df["content_text"].fillna("").astype(str)

    print(f"成功合并后的游戏数: {len(df):,}")

    # ========= 文本字段检查 =========
    print("\n========== 文本字段检查 ==========")
    for col in ["game_name", "short_description", "about_the_game", "genres", "categories", "content_text"]:
        if col in df.columns:
            non_empty_ratio = (df[col].fillna("").astype(str).str.strip() != "").mean()
            print(f"{col}: 非空占比 = {non_empty_ratio:.4f}")

    # ========= 构建 TF-IDF =========
    print("\n构建 TF-IDF 内容向量...")
    vectorizer = TfidfVectorizer(
        max_features=20000,
        stop_words=None,
        ngram_range=(1, 2),
        min_df=1,
        max_df=0.95
    )
    tfidf_matrix = vectorizer.fit_transform(df["content_text"])

    print("计算内容相似度矩阵...")
    content_sim = linear_kernel(tfidf_matrix, tfidf_matrix)

    print("\n========== 相似度矩阵检查 ==========")
    print("content_sim shape:", content_sim.shape)
    print("content_sim 对角线前5个值:", np.diag(content_sim)[:5])

    nonzero_ratio = float((content_sim > 0).mean())
    print("content_sim > 0 的占比:", nonzero_ratio)

    row_nonzero = (content_sim > 0).sum(axis=1)
    print("每行非零相似项数量（前20个）:", row_nonzero[:20])

    # ========= 质量与热度辅助特征 =========
    df["global_quality_score"] = (
        0.75 * safe_series(df, "global_wilson_lb") +
        0.25 * safe_series(df, "global_approval_rate")
    )

    df["popularity_score_raw"] = np.log1p(safe_series(df, "total_review_count"))

    df["global_quality_score_norm"] = scale_column(df["global_quality_score"])
    df["popularity_score_norm"] = scale_column(df["popularity_score_raw"])
    df["coverage_score_norm"] = scale_column(safe_series(df, "coverage_score"))

    # 每地区质量分
    regions = ["cn", "jp", "en"]
    for region in regions:
        df[f"{region}_regional_quality"] = (
            0.60 * safe_series(df, f"{region}_wilson_lb") +
            0.20 * safe_series(df, f"{region}_approval_rate") +
            0.10 * safe_series(df, "coverage_score") +
            0.10 * safe_series(df, "global_wilson_lb")
        )
        df[f"{region}_regional_quality_norm"] = scale_column(df[f"{region}_regional_quality"])

    # ========= 逐游戏生成三区推荐 =========
    print("\n开始逐游戏生成三区推荐结果...")
    records = []
    n = len(df)

    for i in range(n):
        if (i + 1) % 300 == 0:
            print(f"已处理 {i + 1:,} / {n:,}")

        target = df.iloc[i]
        source_app_id = target["app_id"]

        sim_scores = content_sim[i].copy()
        sim_scores[i] = -1.0  # 去掉自己

        # 候选池先看内容相似
        topn = min(TOPK_CANDIDATES, n - 1)
        candidate_idx = np.argpartition(sim_scores, -topn)[-topn:]
        candidate_idx = candidate_idx[np.argsort(sim_scores[candidate_idx])[::-1]]

        cand = df.iloc[candidate_idx].copy()
        cand["content_similarity"] = sim_scores[candidate_idx]

        # 去掉 content_similarity=0 的候选
        cand = cand[cand["content_similarity"] > 0].copy()

        if len(cand) == 0:
            continue

        # 对内容相似度重新归一化，避免数值过小
        cand["content_similarity_norm"] = scale_column(cand["content_similarity"])

        for region in regions:
            approval_delta_col = f"{region}_approval_delta"
            wilson_delta_col = f"{region}_wilson_delta"
            playtime_delta_col = f"{region}_playtime_delta"

            target_approval_delta = float(target.get(approval_delta_col, 0.0))
            target_wilson_delta = float(target.get(wilson_delta_col, 0.0))
            target_playtime_delta = float(target.get(playtime_delta_col, 0.0))

            approval_alignment = 1.0 - np.abs(
                safe_series(cand, approval_delta_col).values - target_approval_delta
            )
            wilson_alignment = 1.0 - np.abs(
                safe_series(cand, wilson_delta_col).values - target_wilson_delta
            )
            playtime_alignment = 1.0 - np.abs(
                safe_series(cand, playtime_delta_col).values - target_playtime_delta
            )

            approval_alignment = np.clip(approval_alignment, 0, 1)
            wilson_alignment = np.clip(wilson_alignment, 0, 1)
            playtime_alignment = np.clip(playtime_alignment, 0, 1)

            cand[f"{region}_alignment"] = (
                0.50 * approval_alignment +
                0.30 * wilson_alignment +
                0.20 * playtime_alignment
            )

            # 这次让内容相似成为主导项
            cand[f"{region}_score"] = (
                0.72 * cand["content_similarity_norm"] +
                0.18 * cand[f"{region}_alignment"] +
                0.07 * safe_series(cand, f"{region}_regional_quality_norm").values +
                0.03 * safe_series(cand, "popularity_score_norm").values
            )

        for region in regions:
            top_region = cand.sort_values(
                by=[f"{region}_score", "content_similarity_norm"],
                ascending=False
            ).head(TOPK_FINAL)

            for rank, (_, row) in enumerate(top_region.iterrows(), start=1):
                records.append({
                    "source_app_id": source_app_id,
                    "source_game_name": target["game_name"],
                    "region": region,
                    "rank": rank,
                    "rec_app_id": row["app_id"],
                    "rec_game_name": row["game_name"],
                    "final_score": row[f"{region}_score"],
                    "content_similarity": row["content_similarity"],
                    "content_similarity_norm": row["content_similarity_norm"],
                    "region_alignment": row[f"{region}_alignment"],
                    "regional_quality": row[f"{region}_regional_quality_norm"],
                    "popularity_score": row["popularity_score_norm"],
                })

    rec_df = pd.DataFrame(records)

    if len(rec_df) == 0:
        raise ValueError("没有生成任何推荐结果，请检查 content_text 和 content_similarity。")

    rec_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总推荐记录数: {len(rec_df):,}")

    print("\n前10行预览:")
    print(rec_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()