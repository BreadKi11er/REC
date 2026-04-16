import os
import json
import numpy as np
import pandas as pd

from tqdm import tqdm
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from sklearn.preprocessing import MinMaxScaler


# =========================
# 1. 路径
# =========================
BASE_PROFILE_PATH = r"manga_base_profile.csv"
SCORE_PROFILE_PATH = r"manga_score_profile.csv"
REGION_REVIEW_PROFILE_PATH = r"manga_region_review_profile.csv"
OUTPUT_PATH = r"manga_recommendations_v1.csv"

TOPK_CANDIDATES = 120
TOPK_FINAL = 15

DEBUG_LIMIT = None   # 测速时可填 200；全量跑设为 None

ASPECTS = [
    "story",
    "character",
    "art",
    "emotion",
    "pacing",
    "worldbuilding",
    "theme_depth",
    "action",
    "comedy",
    "romance",
    "darkness",
    "readability"
]


# =========================
# 2. 工具函数
# =========================
def normalize_id(x):
    if pd.isna(x):
        return ""
    return str(x).strip().replace(".0", "")


def clean_text(x):
    if pd.isna(x):
        return ""
    return str(x).strip()


def safe_float(x, default=0.0):
    try:
        if pd.isna(x) or x == "":
            return default
        return float(x)
    except Exception:
        return default


def scale_column(s: pd.Series) -> pd.Series:
    vals = s.fillna(0).values.reshape(-1, 1)
    scaler = MinMaxScaler()
    return pd.Series(scaler.fit_transform(vals).reshape(-1), index=s.index)


def cosine_sim(a, b):
    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def parse_json_dict(x):
    if pd.isna(x):
        return {}
    if isinstance(x, dict):
        return x
    x = str(x).strip()
    if not x:
        return {}
    try:
        obj = json.loads(x)
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def parse_json_list(x):
    if pd.isna(x):
        return []
    if isinstance(x, list):
        return x
    x = str(x).strip()
    if not x:
        return []
    try:
        obj = json.loads(x)
        return obj if isinstance(obj, list) else []
    except Exception:
        return []


def build_review_vector_dict(review_df: pd.DataFrame):
    review_dict = {}
    for _, row in review_df.iterrows():
        manga_uid = str(row["manga_uid"])
        region = str(row["region"]).lower().strip()

        mention_vec = np.array(
            [float(row.get(f"{a}_mention_ratio", 0.0)) for a in ASPECTS],
            dtype=np.float32
        )
        sentiment_vec = np.array(
            [float(row.get(f"{a}_avg_sentiment", 0.0)) for a in ASPECTS],
            dtype=np.float32
        )

        review_dict[(manga_uid, region)] = {
            "mention_vec": mention_vec,
            "sentiment_vec": sentiment_vec,
            "avg_sentiment_score": float(row.get("avg_sentiment_score", 0.0)),
            "positive_ratio": float(row.get("positive_ratio", 0.0)),
            "negative_ratio": float(row.get("negative_ratio", 0.0)),
            "raw_score_mean": float(row.get("raw_score_mean", 0.0)),
            "review_count": int(row.get("review_count", 0)),
            "top_aspects_json": row.get("top_aspects_json", "[]")
        }
    return review_dict


# =========================
# 3. 主流程
# =========================
def main():
    print("========== 开始构建 manga_recommendations_v1.csv ==========")

    for p in [BASE_PROFILE_PATH, SCORE_PROFILE_PATH, REGION_REVIEW_PROFILE_PATH]:
        if not os.path.exists(p):
            raise FileNotFoundError(f"找不到文件: {p}")

    base_df = pd.read_csv(BASE_PROFILE_PATH, low_memory=False)
    score_df = pd.read_csv(SCORE_PROFILE_PATH, low_memory=False)
    review_df = pd.read_csv(REGION_REVIEW_PROFILE_PATH, low_memory=False)

    base_df["manga_uid"] = base_df["manga_uid"].astype(str).apply(normalize_id)
    score_df["manga_uid"] = score_df["manga_uid"].astype(str).apply(normalize_id)
    review_df["manga_uid"] = review_df["manga_uid"].astype(str).apply(normalize_id)
    review_df["region"] = review_df["region"].astype(str).str.lower().str.strip()

    # 合并主表 + 评分表
    merged_df = base_df.merge(
        score_df[[
            "manga_uid",
            "title_display",
            "quality_score",
            "quality_confidence",
            "site_coverage_count"
        ]],
        on="manga_uid",
        how="inner",
        suffixes=("_base", "_score")
    )

    if "title_display_score" in merged_df.columns and "title_display_base" in merged_df.columns:
        merged_df["title_display"] = merged_df["title_display_score"].fillna(merged_df["title_display_base"])
    elif "title_display_score" in merged_df.columns:
        merged_df["title_display"] = merged_df["title_display_score"]
    elif "title_display_base" in merged_df.columns:
        merged_df["title_display"] = merged_df["title_display_base"]

    print(f"主表+评分表合并后条目数: {len(merged_df):,}")
    print(f"地区评论画像条目数: {len(review_df):,}")

    # 质量分归一化
    merged_df["quality_score_norm"] = scale_column(merged_df["quality_score"])

    # 构造文本
    merged_df["meta_text"] = merged_df["meta_text"].fillna("").astype(str)
    merged_df["content_text"] = merged_df["content_text"].fillna("").astype(str)

    # 文本相似
    print("\n构建 meta_text TF-IDF ...")
    meta_vectorizer = TfidfVectorizer(
        max_features=15000,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.90
    )
    meta_matrix = meta_vectorizer.fit_transform(merged_df["meta_text"])
    meta_sim = linear_kernel(meta_matrix, meta_matrix).astype(np.float32)

    print("构建 content_text TF-IDF ...")
    content_vectorizer = TfidfVectorizer(
        max_features=18000,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.90
    )
    content_matrix = content_vectorizer.fit_transform(merged_df["content_text"])
    content_sim = linear_kernel(content_matrix, content_matrix).astype(np.float32)

    print("\n========== 相似度矩阵检查 ==========")
    print(f"meta_sim shape: {meta_sim.shape}")
    print(f"content_sim shape: {content_sim.shape}")
    print(f"meta_sim > 0 占比: {(meta_sim > 0).mean():.6f}")
    print(f"content_sim > 0 占比: {(content_sim > 0).mean():.6f}")

    review_dict = build_review_vector_dict(review_df)

    regions = ["cn", "jp", "en"]
    records = []

    n_total = len(merged_df)
    n = n_total if DEBUG_LIMIT is None else min(DEBUG_LIMIT, n_total)

    print("\n开始逐漫画生成三区推荐结果...")

    for i in tqdm(range(n), desc="构建推荐", unit="manga"):
        source = merged_df.iloc[i]
        source_uid = source["manga_uid"]

        # 粗召回：内容为主，meta 为辅
        hybrid_text_sim = 0.62 * content_sim[i] + 0.38 * meta_sim[i]
        hybrid_text_sim[i] = -1.0

        topn = min(TOPK_CANDIDATES, n_total - 1)
        candidate_idx = np.argpartition(hybrid_text_sim, -topn)[-topn:]
        candidate_idx = candidate_idx[np.argsort(hybrid_text_sim[candidate_idx])[::-1]]

        cand_df = merged_df.iloc[candidate_idx].copy()
        cand_df["meta_similarity"] = meta_sim[i, candidate_idx]
        cand_df["content_similarity"] = content_sim[i, candidate_idx]
        cand_df["hybrid_text_similarity"] = hybrid_text_sim[candidate_idx]

        cand_df = cand_df[cand_df["hybrid_text_similarity"] > 0].copy()
        if len(cand_df) == 0:
            continue

        for region in regions:
            source_key = (source_uid, region)
            if source_key not in review_dict:
                continue

            source_review = review_dict[source_key]
            rows = []

            for _, cand in cand_df.iterrows():
                rec_uid = cand["manga_uid"]
                rec_key = (rec_uid, region)

                if rec_key not in review_dict:
                    mention_sim = 0.0
                    aspect_sentiment_sim = 0.0
                    avg_sentiment_align = 0.0
                    ratio_align = 0.0
                    raw_score_align = 0.0
                    review_nlp_similarity = 0.0
                    region_stat_alignment = 0.0
                else:
                    rec_review = review_dict[rec_key]

                    mention_sim = cosine_sim(source_review["mention_vec"], rec_review["mention_vec"])
                    aspect_sentiment_sim = cosine_sim(source_review["sentiment_vec"], rec_review["sentiment_vec"])

                    avg_sentiment_align = 1.0 - abs(
                        source_review["avg_sentiment_score"] - rec_review["avg_sentiment_score"]
                    )
                    avg_sentiment_align = float(np.clip(avg_sentiment_align, 0.0, 1.0))

                    pos_align = 1.0 - abs(source_review["positive_ratio"] - rec_review["positive_ratio"])
                    neg_align = 1.0 - abs(source_review["negative_ratio"] - rec_review["negative_ratio"])
                    ratio_align = float(np.clip((pos_align + neg_align) / 2.0, 0.0, 1.0))

                    # raw_score_mean 漫画评论里的用户评分，粗略按 10 分制对齐
                    s_raw = np.clip(source_review["raw_score_mean"], 0, 10)
                    r_raw = np.clip(rec_review["raw_score_mean"], 0, 10)
                    raw_score_align = 1.0 - abs(s_raw - r_raw) / 10.0
                    raw_score_align = float(np.clip(raw_score_align, 0.0, 1.0))

                    review_nlp_similarity = 0.50 * mention_sim + 0.50 * aspect_sentiment_sim
                    region_stat_alignment = (
                        0.45 * avg_sentiment_align +
                        0.35 * ratio_align +
                        0.20 * raw_score_align
                    )

                rows.append({
                    "rec_manga_uid": rec_uid,
                    "rec_title_display": cand["title_display"],
                    "meta_similarity": float(cand["meta_similarity"]),
                    "content_similarity": float(cand["content_similarity"]),
                    "hybrid_text_similarity": float(cand["hybrid_text_similarity"]),
                    "review_nlp_similarity": float(review_nlp_similarity),
                    "mention_similarity": float(mention_sim),
                    "aspect_sentiment_similarity": float(aspect_sentiment_sim),
                    "avg_sentiment_alignment": float(avg_sentiment_align),
                    "ratio_alignment": float(ratio_align),
                    "raw_score_alignment": float(raw_score_align),
                    "region_stat_alignment": float(region_stat_alignment),
                    "quality_score": float(cand["quality_score_norm"]),
                    "quality_confidence": float(cand.get("quality_confidence", 0.0)),
                    "site_coverage_count": float(cand.get("site_coverage_count", 0.0)),
                    "top_aspects_json": review_dict.get((rec_uid, region), {}).get("top_aspects_json", "[]")
                })

            if not rows:
                continue

            region_rank_df = pd.DataFrame(rows)

            # 归一化主信号
            region_rank_df["meta_similarity_norm"] = scale_column(region_rank_df["meta_similarity"])
            region_rank_df["content_similarity_norm"] = scale_column(region_rank_df["content_similarity"])
            region_rank_df["review_nlp_similarity_norm"] = scale_column(region_rank_df["review_nlp_similarity"])

            # 最终总分
            region_rank_df["final_score"] = (
                0.26 * region_rank_df["meta_similarity_norm"] +
                0.28 * region_rank_df["content_similarity_norm"] +
                0.24 * region_rank_df["review_nlp_similarity_norm"] +
                0.12 * region_rank_df["region_stat_alignment"] +
                0.10 * region_rank_df["quality_score"]
            )

            region_rank_df = region_rank_df.sort_values(
                by=[
                    "final_score",
                    "review_nlp_similarity_norm",
                    "content_similarity_norm",
                    "meta_similarity_norm"
                ],
                ascending=False
            ).head(TOPK_FINAL)

            for rank, (_, row) in enumerate(region_rank_df.iterrows(), start=1):
                records.append({
                    "source_manga_uid": source_uid,
                    "source_title_display": source["title_display"],
                    "region": region,
                    "rank": rank,
                    "rec_manga_uid": row["rec_manga_uid"],
                    "rec_title_display": row["rec_title_display"],
                    "final_score": row["final_score"],
                    "meta_similarity": row["meta_similarity"],
                    "meta_similarity_norm": row["meta_similarity_norm"],
                    "content_similarity": row["content_similarity"],
                    "content_similarity_norm": row["content_similarity_norm"],
                    "review_nlp_similarity": row["review_nlp_similarity"],
                    "review_nlp_similarity_norm": row["review_nlp_similarity_norm"],
                    "mention_similarity": row["mention_similarity"],
                    "aspect_sentiment_similarity": row["aspect_sentiment_similarity"],
                    "avg_sentiment_alignment": row["avg_sentiment_alignment"],
                    "ratio_alignment": row["ratio_alignment"],
                    "raw_score_alignment": row["raw_score_alignment"],
                    "region_stat_alignment": row["region_stat_alignment"],
                    "quality_score": row["quality_score"],
                    "quality_confidence": row["quality_confidence"],
                    "site_coverage_count": row["site_coverage_count"],
                    "top_aspects_json": row["top_aspects_json"]
                })

    out_df = pd.DataFrame(records)

    if len(out_df) == 0:
        raise ValueError("没有生成任何漫画推荐结果，请检查输入表或评论画像覆盖。")

    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总推荐记录数: {len(out_df):,}")
    print(f"覆盖源漫画数: {out_df['source_manga_uid'].nunique():,}")

    print("\n前10行预览：")
    print(out_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()