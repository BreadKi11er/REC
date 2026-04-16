import os
import re
import json
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from sklearn.preprocessing import MinMaxScaler


PROFILE_PATH = r"region_game_profile_v2.csv"
META_PATH = r"steam_games_meta.csv"
REVIEW_PROFILE_PATH = r"region_review_profile_v4.csv"
OUTPUT_PATH = r"region_recommendations_nlp_v3.csv"

TOPK_CANDIDATES = 120
TOPK_FINAL = 20

ASPECTS = [
    "puzzle",
    "story",
    "co_op",
    "difficulty",
    "atmosphere",
    "controls",
    "combat",
    "exploration",
    "horror",
    "performance",
    "price_value",
    "music",
    "art_visual",
    "replayability"
]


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
    x = re.sub(r"<[^>]+>", " ", x)
    x = re.sub(r"[\r\n\t]+", " ", x)
    x = re.sub(r"[^a-zA-Z0-9\s|:/-]", " ", x)
    x = re.sub(r"\s+", " ", x).strip().lower()
    return x


def safe_series(df: pd.DataFrame, col: str, fill_value=0.0):
    if col in df.columns:
        return df[col].fillna(fill_value)
    return pd.Series([fill_value] * len(df), index=df.index)


def scale_column(s: pd.Series) -> pd.Series:
    vals = s.fillna(0).values.reshape(-1, 1)
    scaler = MinMaxScaler()
    return pd.Series(scaler.fit_transform(vals).reshape(-1), index=s.index)


def cosine_sim(a, b):
    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def build_meta_features(meta_df: pd.DataFrame) -> pd.DataFrame:
    meta_df = meta_df.copy()
    meta_df["app_id"] = normalize_app_id(meta_df["app_id"])

    for col in [
        "name", "short_description", "about_the_game",
        "genres", "categories", "developers", "publishers"
    ]:
        if col not in meta_df.columns:
            meta_df[col] = ""
        meta_df[col] = meta_df[col].fillna("").astype(str)

    def truncate_about(x, max_words=180):
        x = clean_text(x)
        words = x.split()
        return " ".join(words[:max_words])

    meta_df["meta_text"] = (
        meta_df["name"].apply(clean_text) + " " +
        meta_df["name"].apply(clean_text) + " " +
        meta_df["genres"].apply(clean_text) + " " +
        meta_df["categories"].apply(clean_text) + " " +
        meta_df["short_description"].apply(clean_text) + " " +
        meta_df["about_the_game"].apply(truncate_about)
    ).str.strip()

    keep_cols = [
        "app_id", "name", "genres", "categories",
        "short_description", "about_the_game",
        "developers", "publishers", "meta_text", "fetch_success"
    ]
    keep_cols = [c for c in keep_cols if c in meta_df.columns]
    return meta_df[keep_cols].drop_duplicates(subset=["app_id"])


def build_region_review_dict(review_df: pd.DataFrame):
    """
    结构:
    review_dict[(app_id, region)] = {
        "avg_sentiment_score": ...,
        "positive_ratio": ...,
        "negative_ratio": ...,
        "mention_vec": np.array([...]),
        "sentiment_vec": np.array([...]),
        "review_count": ...
    }
    """
    review_dict = {}

    for _, row in review_df.iterrows():
        app_id = str(row["app_id"])
        region = str(row["region"]).lower().strip()

        mention_vec = np.array(
            [float(row.get(f"{a}_mention_ratio", 0.0)) for a in ASPECTS],
            dtype=np.float32
        )
        sentiment_vec = np.array(
            [float(row.get(f"{a}_avg_sentiment", 0.0)) for a in ASPECTS],
            dtype=np.float32
        )

        review_dict[(app_id, region)] = {
            "avg_sentiment_score": float(row.get("avg_sentiment_score", 0.0)),
            "positive_ratio": float(row.get("positive_ratio", 0.0)),
            "negative_ratio": float(row.get("negative_ratio", 0.0)),
            "vote_sentiment_consistency": float(row.get("vote_sentiment_consistency", 0.0)),
            "mention_vec": mention_vec,
            "sentiment_vec": sentiment_vec,
            "review_count": int(row.get("review_count", 0)),
            "top_aspects_json": row.get("top_aspects_json", "[]"),
            "aspect_vector_json": row.get("aspect_vector_json", "{}")
        }

    return review_dict


def main():
    print("========== 开始构建 region_recommendations_nlp_v1 ==========")

    for p in [PROFILE_PATH, META_PATH, REVIEW_PROFILE_PATH]:
        if not os.path.exists(p):
            raise FileNotFoundError(f"找不到文件: {p}")

    profile_df = pd.read_csv(PROFILE_PATH, low_memory=False)
    meta_df = pd.read_csv(META_PATH, low_memory=False)
    review_profile_df = pd.read_csv(REVIEW_PROFILE_PATH, low_memory=False)

    profile_df["app_id"] = normalize_app_id(profile_df["app_id"])
    meta_df["app_id"] = normalize_app_id(meta_df["app_id"])
    review_profile_df["app_id"] = normalize_app_id(review_profile_df["app_id"])
    review_profile_df["region"] = review_profile_df["region"].astype(str).str.lower().str.strip()

    if "fetch_success" in meta_df.columns:
        meta_df = meta_df[pd.to_numeric(meta_df["fetch_success"], errors="coerce").fillna(0) == 1].copy()

    meta_df = build_meta_features(meta_df)

    # 只保留有元数据的游戏作为候选基础集
    base_df = profile_df.merge(meta_df, on="app_id", how="inner")

    if "app_name" in base_df.columns and "name" in base_df.columns:
        base_df["game_name"] = base_df["name"].fillna(base_df["app_name"])
    elif "name" in base_df.columns:
        base_df["game_name"] = base_df["name"]
    else:
        base_df["game_name"] = base_df["app_name"]

    print(f"基础游戏数: {len(base_df):,}")
    print(f"评论画像行数: {len(review_profile_df):,}")

    review_dict = build_region_review_dict(review_profile_df)

    # ========= 商店元数据语义相似 =========
    print("\n构建 meta_text TF-IDF ...")
    vectorizer = TfidfVectorizer(
        max_features=12000,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=3,
        max_df=0.85
    )
    meta_matrix = vectorizer.fit_transform(base_df["meta_text"])
    meta_sim = linear_kernel(meta_matrix, meta_matrix).astype(np.float32)

    print("meta_sim > 0 占比:", float((meta_sim > 0).mean()))

    # ========= 质量分 =========
    base_df["global_quality_score"] = (
        0.75 * safe_series(base_df, "global_wilson_lb") +
        0.25 * safe_series(base_df, "global_approval_rate")
    )
    base_df["popularity_score_raw"] = np.log1p(safe_series(base_df, "total_review_count"))

    base_df["global_quality_score_norm"] = scale_column(base_df["global_quality_score"])
    base_df["popularity_score_norm"] = scale_column(base_df["popularity_score_raw"])

    regions = ["cn", "jp", "en"]
    for region in regions:
        base_df[f"{region}_regional_quality"] = (
            0.60 * safe_series(base_df, f"{region}_wilson_lb") +
            0.20 * safe_series(base_df, f"{region}_approval_rate") +
            0.10 * safe_series(base_df, "coverage_score") +
            0.10 * safe_series(base_df, "global_wilson_lb")
        )
        base_df[f"{region}_regional_quality_norm"] = scale_column(base_df[f"{region}_regional_quality"])

    # ========= 开始逐游戏逐地区推荐 =========
    print("\n开始生成三区 NLP 推荐结果...")
    records = []
    n = len(base_df)

    for i in range(n):
        if (i + 1) % 300 == 0:
            print(f"已处理 {i + 1:,} / {n:,}")

        source = base_df.iloc[i]
        source_app_id = source["app_id"]

        # 先用元数据相似做粗召回
        sim_scores = meta_sim[i].copy()
        sim_scores[i] = -1.0

        topn = min(TOPK_CANDIDATES, n - 1)
        candidate_idx = np.argpartition(sim_scores, -topn)[-topn:]
        candidate_idx = candidate_idx[np.argsort(sim_scores[candidate_idx])[::-1]]

        cand_df = base_df.iloc[candidate_idx].copy()
        cand_df["meta_similarity"] = sim_scores[candidate_idx]

        # 去掉完全不相似的
        cand_df = cand_df[cand_df["meta_similarity"] > 0].copy()
        if len(cand_df) == 0:
            continue

        for region in regions:
            source_key = (source_app_id, region)
            if source_key not in review_dict:
                continue

            source_review = review_dict[source_key]

            nlp_rows = []
            for _, cand in cand_df.iterrows():
                rec_app_id = cand["app_id"]
                rec_key = (rec_app_id, region)

                if rec_key not in review_dict:
                    # 这个候选在该地区没有评论画像，降级处理
                    mention_sim = 0.0
                    sentiment_sim = 0.0
                    avg_sentiment_align = 0.0
                    nlp_similarity = 0.0
                else:
                    rec_review = review_dict[rec_key]

                    mention_sim = cosine_sim(
                        source_review["mention_vec"],
                        rec_review["mention_vec"]
                    )
                    sentiment_sim = cosine_sim(
                        source_review["sentiment_vec"],
                        rec_review["sentiment_vec"]
                    )

                    avg_sentiment_align = 1.0 - abs(
                        source_review["avg_sentiment_score"] - rec_review["avg_sentiment_score"]
                    )
                    avg_sentiment_align = float(np.clip(avg_sentiment_align, 0.0, 1.0))

                    nlp_similarity = (
                        0.40 * mention_sim +
                        0.40 * sentiment_sim +
                        0.20 * avg_sentiment_align
                    )

                # 旧的地区统计偏差仍可保留，作为弱信号
                approval_delta_col = f"{region}_approval_delta"
                wilson_delta_col = f"{region}_wilson_delta"
                playtime_delta_col = f"{region}_playtime_delta"

                target_approval_delta = float(source.get(approval_delta_col, 0.0))
                target_wilson_delta = float(source.get(wilson_delta_col, 0.0))
                target_playtime_delta = float(source.get(playtime_delta_col, 0.0))

                approval_alignment = 1.0 - abs(float(cand.get(approval_delta_col, 0.0)) - target_approval_delta)
                wilson_alignment = 1.0 - abs(float(cand.get(wilson_delta_col, 0.0)) - target_wilson_delta)
                playtime_alignment = 1.0 - abs(float(cand.get(playtime_delta_col, 0.0)) - target_playtime_delta)

                approval_alignment = float(np.clip(approval_alignment, 0.0, 1.0))
                wilson_alignment = float(np.clip(wilson_alignment, 0.0, 1.0))
                playtime_alignment = float(np.clip(playtime_alignment, 0.0, 1.0))

                region_stat_alignment = (
                    0.50 * approval_alignment +
                    0.30 * wilson_alignment +
                    0.20 * playtime_alignment
                )

                nlp_rows.append({
                    "rec_app_id": rec_app_id,
                    "rec_game_name": cand["game_name"],
                    "meta_similarity": float(cand["meta_similarity"]),
                    "nlp_similarity": float(nlp_similarity),
                    "mention_similarity": float(mention_sim),
                    "aspect_sentiment_similarity": float(sentiment_sim),
                    "avg_sentiment_alignment": float(avg_sentiment_align),
                    "region_stat_alignment": float(region_stat_alignment),
                    "regional_quality": float(cand.get(f"{region}_regional_quality_norm", 0.0)),
                    "popularity_score": float(cand.get("popularity_score_norm", 0.0)),
                    "genres": cand.get("genres", ""),
                    "categories": cand.get("categories", ""),
                    "short_description": cand.get("short_description", "")
                })

            if not nlp_rows:
                continue

            region_rank_df = pd.DataFrame(nlp_rows)

            # 归一化主相似信号
            region_rank_df["meta_similarity_norm"] = scale_column(region_rank_df["meta_similarity"])
            region_rank_df["nlp_similarity_norm"] = scale_column(region_rank_df["nlp_similarity"])

            # 最终分：评论 NLP 成为主角
            region_rank_df["final_score"] = (
                0.25 * region_rank_df["meta_similarity_norm"] +
                0.45 * region_rank_df["nlp_similarity_norm"] +
                0.18 * region_rank_df["region_stat_alignment"] +
                0.08 * region_rank_df["regional_quality"] +
                0.04 * region_rank_df["popularity_score"]
            )

            region_rank_df = region_rank_df.sort_values(
                by=["final_score", "nlp_similarity_norm", "meta_similarity_norm"],
                ascending=False
            ).head(TOPK_FINAL)

            for rank, (_, row) in enumerate(region_rank_df.iterrows(), start=1):
                records.append({
                    "source_app_id": source_app_id,
                    "source_game_name": source["game_name"],
                    "region": region,
                    "rank": rank,
                    "rec_app_id": row["rec_app_id"],
                    "rec_game_name": row["rec_game_name"],
                    "final_score": row["final_score"],
                    "meta_similarity": row["meta_similarity"],
                    "meta_similarity_norm": row["meta_similarity_norm"],
                    "nlp_similarity": row["nlp_similarity"],
                    "nlp_similarity_norm": row["nlp_similarity_norm"],
                    "mention_similarity": row["mention_similarity"],
                    "aspect_sentiment_similarity": row["aspect_sentiment_similarity"],
                    "avg_sentiment_alignment": row["avg_sentiment_alignment"],
                    "region_stat_alignment": row["region_stat_alignment"],
                    "regional_quality": row["regional_quality"],
                    "popularity_score": row["popularity_score"],
                    "genres": row["genres"],
                    "categories": row["categories"],
                    "short_description": row["short_description"]
                })

    out_df = pd.DataFrame(records)
    if len(out_df) == 0:
        raise ValueError("没有生成任何推荐结果，请检查评论画像与元数据是否成功接入。")

    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总推荐记录数: {len(out_df):,}")

    print("\n前10行预览：")
    print(out_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()