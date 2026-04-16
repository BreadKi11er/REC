import os
import re
import json
import html
import time
import math
import numpy as np
import pandas as pd

from tqdm import tqdm
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from sklearn.preprocessing import MinMaxScaler


# =========================
# 1. 路径
# =========================
SCORE_PATH = r"anime_score_profile.csv"
REVIEW_PROFILE_PATH = r"anime_region_review_profile.csv"
CREATOR_PROFILE_PATH = r"anime_creator_profile.csv"
OUTPUT_PATH = r"anime_recommendations_v4.csv"

# =========================
# 2. 参数
# =========================
TOPK_CANDIDATES = 80
TOPK_FINAL = 15
DEBUG_LIMIT = None   # 测速时可设 200；正式跑设 None

ASPECTS = [
    "story", "character", "art", "voice", "music", "pacing", "ending",
    "emotion", "comedy", "action", "romance", "adaptation", "production",
    "watchability", "worldbuilding"
]

# 门控阈值
THEME_GATE_STRONG = 0.12
THEME_GATE_WEAK = 0.08
CREATOR_GATE_STRONG = 0.22
NLP_GATE_STRONG = 0.40
NLP_GATE_WEAK = 0.22
VERY_HIGH_THEME = 0.22

# 同系列处理
FRANCHISE_PENALTY_SAME = 0.72
FRANCHISE_PENALTY_PARTIAL = 0.86

# 类型簇关键词
CLUSTER_RULES = {
    "sci_fi": [
        "sci-fi", "science fiction", "科幻", "未来", "赛博", "时间旅行", "time travel",
        "parallel world", "世界线", "机器人", "robot", "android"
    ],
    "mecha": [
        "mecha", "robot", "机战", "机甲", "高达", "eva", "装甲", "机器人动画"
    ],
    "space": [
        "space", "宇宙", "银河", "太空", "spaceship", "宇宙船", "宇宙戦艦"
    ],
    "fantasy": [
        "fantasy", "异世界", "魔法", "奇幻", "精灵", "魔女", "龙", "冒险", "adventure"
    ],
    "battle": [
        "action", "battle", "战斗", "热血", "武斗", "冒险战斗", "枪战", "刀剑", "shounen"
    ],
    "mystery_psychological": [
        "mystery", "psychological", "thriller", "suspense", "悬疑", "推理",
        "心理", "惊悚", "侦探", "案件", "阴谋", "死亡游戏"
    ],
    "school_slice": [
        "school", "校园", "青春", "club", "社团", "学生", "学园", "school life"
    ],
    "romance_drama": [
        "romance", "love", "恋爱", "爱情", "催泪", "治愈", "drama", "情感", "成长"
    ],
    "music_idol": [
        "music", "idol", "band", "乐队", "音乐", "偶像", "演唱会", "歌", "live"
    ],
    "crime_dark": [
        "crime", "noir", "police", "gang", "mafia", "黑帮", "犯罪", "警察", "侦探剧", "黑暗"
    ],
    "iyashikei_daily": [
        "daily", "slice of life", "日常", "温馨", "慢节奏", "治愈系", "轻松", "生活流"
    ],
    "sports": [
        "sports", "sport", "体育", "运动", "棒球", "足球", "篮球", "排球", "网球"
    ]
}


def normalize_id_series(series: pd.Series) -> pd.Series:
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
    x = html.unescape(x)
    x = re.sub(r"<[^>]+>", " ", x)
    x = re.sub(r"[\r\n\t]+", " ", x)
    x = re.sub(r"\s+", " ", x).strip().lower()
    return x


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


def weighted_mean(values, weights):
    values = np.asarray(values, dtype=np.float32)
    weights = np.asarray(weights, dtype=np.float32)
    if len(values) == 0:
        return 0.0
    if weights.sum() == 0:
        return float(values.mean())
    return float(np.average(values, weights=weights))


def tokenize_title_for_franchise(title: str):
    t = clean_text(title)
    t = re.sub(r"[^\w\u4e00-\u9fff\u3040-\u30ff]+", " ", t)
    toks = [x.strip() for x in t.split() if x.strip()]
    toks = [x for x in toks if len(x) >= 2]
    return toks


def franchise_overlap_key(source_title: str, rec_title: str):
    s = clean_text(source_title)
    r = clean_text(rec_title)

    if not s or not r:
        return ""

    if s in r or r in s:
        return s if len(s) <= len(r) else r

    s_toks = set(tokenize_title_for_franchise(s))
    r_toks = set(tokenize_title_for_franchise(r))
    if not s_toks or not r_toks:
        return ""

    inter = s_toks & r_toks
    union = s_toks | r_toks
    jacc = len(inter) / max(len(union), 1)

    if jacc >= 0.25:
        return "|".join(sorted(inter))
    return ""


def franchise_penalty(source_title: str, rec_title: str):
    s = clean_text(source_title)
    r = clean_text(rec_title)

    if not s or not r:
        return 1.0

    if s in r or r in s:
        return FRANCHISE_PENALTY_SAME

    s_toks = set(tokenize_title_for_franchise(s))
    r_toks = set(tokenize_title_for_franchise(r))
    if not s_toks or not r_toks:
        return 1.0

    inter = s_toks & r_toks
    union = s_toks | r_toks
    jacc = len(inter) / max(len(union), 1)

    if jacc >= 0.50:
        return FRANCHISE_PENALTY_SAME
    if jacc >= 0.25:
        return FRANCHISE_PENALTY_PARTIAL
    return 1.0


def extract_clusters(theme_text: str):
    t = clean_text(theme_text)
    found = set()

    for cluster, keywords in CLUSTER_RULES.items():
        for kw in keywords:
            if kw in t:
                found.add(cluster)
                break

    return sorted(found)


def cluster_overlap_score(source_clusters, rec_clusters):
    s = set(source_clusters)
    r = set(rec_clusters)
    if not s or not r:
        return 0.0
    inter = s & r
    union = s | r
    return len(inter) / max(len(union), 1)


def aggregate_region_review_profile(df: pd.DataFrame) -> pd.DataFrame:
    groups = []

    count_cols = [c for c in df.columns if c.endswith("_count")]
    ratio_cols = [c for c in df.columns if c.endswith("_ratio")]
    avg_sent_cols = [c for c in df.columns if c.endswith("_avg_sentiment")]
    pos_strength_cols = [c for c in df.columns if c.endswith("_positive_strength")]
    neg_strength_cols = [c for c in df.columns if c.endswith("_negative_strength")]
    delta_cols = [c for c in df.columns if c.endswith("_region_delta")]

    base_weighted_cols = [
        "avg_sentiment_score", "positive_ratio", "neutral_ratio", "negative_ratio",
        "raw_score_mean", "text_sentiment_mean", "score_sentiment_mean", "reaction_sentiment_mean",
    ]

    weighted_cols = set(
        base_weighted_cols + ratio_cols + avg_sent_cols + pos_strength_cols + neg_strength_cols + delta_cols
    )

    for (anime_uid, region), sub in df.groupby(["anime_uid", "region"], sort=False):
        row = {
            "anime_uid": anime_uid,
            "region": region,
            "title_display": sub["title_display"].iloc[0] if "title_display" in sub.columns else ""
        }

        weights = sub["review_count"].fillna(0).values.astype(np.float32)

        for c in count_cols:
            row[c] = int(sub[c].fillna(0).sum())

        for c in weighted_cols:
            if c in sub.columns:
                row[c] = weighted_mean(sub[c].fillna(0).values, weights)

        if "unique_user_count" in sub.columns:
            row["unique_user_count"] = int(sub["unique_user_count"].fillna(0).sum())

        row["review_count"] = int(sub["review_count"].fillna(0).sum())

        total = row["review_count"]
        if total > 0 and all(k in row for k in ["positive_count", "neutral_count", "negative_count"]):
            row["positive_ratio"] = row["positive_count"] / total
            row["neutral_ratio"] = row["neutral_count"] / total
            row["negative_ratio"] = row["negative_count"] / total

        top_aspects = []
        for aspect in ASPECTS:
            mc = int(row.get(f"{aspect}_mention_count", 0))
            if mc > 0:
                top_aspects.append({
                    "aspect": aspect,
                    "mention_count": mc,
                    "avg_sentiment": round(float(row.get(f"{aspect}_avg_sentiment", 0.0)), 4)
                })
        top_aspects = sorted(top_aspects, key=lambda x: x["mention_count"], reverse=True)[:8]
        row["top_aspects_json"] = json.dumps(top_aspects, ensure_ascii=False)

        groups.append(row)

    return pd.DataFrame(groups)


def build_review_vector_dict(review_df: pd.DataFrame):
    review_dict = {}
    for _, row in review_df.iterrows():
        anime_uid = str(row["anime_uid"])
        region = str(row["region"]).lower().strip()

        mention_vec = np.array(
            [float(row.get(f"{a}_mention_ratio", 0.0)) for a in ASPECTS],
            dtype=np.float32
        )
        sentiment_vec = np.array(
            [float(row.get(f"{a}_avg_sentiment", 0.0)) for a in ASPECTS],
            dtype=np.float32
        )

        review_dict[(anime_uid, region)] = {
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


def apply_franchise_quota(df: pd.DataFrame, source_title: str, topk: int):
    """
    同系列限额：
    - Top5 内同系列最多 1 个
    - Top15 内同系列最多 2 个
    """
    selected = []
    franchise_counter = {}

    for _, row in df.iterrows():
        key = franchise_overlap_key(source_title, row["rec_title_display"])
        if not key:
            key = f"unique::{row['rec_anime_uid']}"

        current_count = franchise_counter.get(key, 0)
        next_rank = len(selected) + 1

        if next_rank <= 5:
            if current_count >= 1:
                continue
        else:
            if current_count >= 2:
                continue

        selected.append(row)
        franchise_counter[key] = current_count + 1

        if len(selected) >= topk:
            break

    if not selected:
        return df.head(topk).copy()

    return pd.DataFrame(selected)


def main():
    print("========== 开始构建 anime_recommendations_v4.csv ==========")

    for p in [SCORE_PATH, REVIEW_PROFILE_PATH, CREATOR_PROFILE_PATH]:
        if not os.path.exists(p):
            raise FileNotFoundError(f"找不到文件: {p}")

    score_df = pd.read_csv(SCORE_PATH, low_memory=False)
    review_df = pd.read_csv(REVIEW_PROFILE_PATH, low_memory=False)
    creator_df = pd.read_csv(CREATOR_PROFILE_PATH, low_memory=False)

    score_df["anime_uid"] = normalize_id_series(score_df["anime_uid"])
    review_df["anime_uid"] = normalize_id_series(review_df["anime_uid"])
    creator_df["anime_uid"] = normalize_id_series(creator_df["anime_uid"])
    review_df["region"] = review_df["region"].astype(str).str.lower().str.strip()

    review_agg_df = aggregate_region_review_profile(review_df)

    base_df = score_df.merge(
        creator_df[["anime_uid", "title_display", "creator_text", "theme_text"]],
        on="anime_uid",
        how="inner",
        suffixes=("_score", "_creator")
    )

    if "title_display_score" in base_df.columns and "title_display_creator" in base_df.columns:
        base_df["title_display"] = base_df["title_display_score"].fillna(base_df["title_display_creator"])
    elif "title_display_score" in base_df.columns:
        base_df["title_display"] = base_df["title_display_score"]
    elif "title_display_creator" in base_df.columns:
        base_df["title_display"] = base_df["title_display_creator"]

    base_df["quality_score_norm"] = scale_column(base_df["quality_score"])
    base_df["cluster_list"] = base_df["theme_text"].fillna("").astype(str).apply(extract_clusters)

    print(f"评分+创作者合并后条目数: {len(base_df):,}")
    print(f"地区评论画像条目数(聚合后): {len(review_agg_df):,}")

    print("\n构建 theme_text TF-IDF ...")
    theme_vectorizer = TfidfVectorizer(
        max_features=12000,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.85
    )
    theme_matrix = theme_vectorizer.fit_transform(base_df["theme_text"].fillna("").astype(str))
    theme_sim = linear_kernel(theme_matrix, theme_matrix).astype(np.float32)

    print("构建 creator_text TF-IDF ...")
    creator_vectorizer = TfidfVectorizer(
        max_features=10000,
        stop_words=None,
        ngram_range=(1, 2),
        min_df=1,
        max_df=0.95
    )
    creator_matrix = creator_vectorizer.fit_transform(base_df["creator_text"].fillna("").astype(str))
    creator_sim = linear_kernel(creator_matrix, creator_matrix).astype(np.float32)

    review_dict = build_review_vector_dict(review_agg_df)

    regions = ["cn", "jp", "en"]
    records = []

    n_total = len(base_df)
    n = n_total if DEBUG_LIMIT is None else min(DEBUG_LIMIT, n_total)

    start_time = time.time()
    print("\n开始逐条目生成三地区推荐...")

    for i in tqdm(range(n), desc="构建推荐", unit="anime"):
        source = base_df.iloc[i]
        source_uid = source["anime_uid"]
        source_title = source["title_display"]
        source_clusters = source["cluster_list"]

        hybrid_meta_sim = 0.78 * theme_sim[i] + 0.22 * creator_sim[i]
        hybrid_meta_sim[i] = -1.0

        topn = min(TOPK_CANDIDATES, n_total - 1)
        candidate_idx = np.argpartition(hybrid_meta_sim, -topn)[-topn:]
        candidate_idx = candidate_idx[np.argsort(hybrid_meta_sim[candidate_idx])[::-1]]

        cand_df = base_df.iloc[candidate_idx].copy()
        cand_df["theme_similarity"] = theme_sim[i, candidate_idx]
        cand_df["creator_similarity"] = creator_sim[i, candidate_idx]
        cand_df["hybrid_meta_similarity"] = hybrid_meta_sim[candidate_idx]

        cand_df = cand_df[cand_df["hybrid_meta_similarity"] > 0].copy()
        if len(cand_df) == 0:
            continue

        for region in regions:
            source_key = (source_uid, region)
            if source_key not in review_dict:
                continue

            source_review = review_dict[source_key]
            rows = []

            for _, cand in cand_df.iterrows():
                rec_uid = cand["anime_uid"]
                rec_title = cand["title_display"]
                rec_clusters = cand["cluster_list"]
                rec_key = (rec_uid, region)

                if rec_key not in review_dict:
                    mention_sim = 0.0
                    aspect_sentiment_sim = 0.0
                    avg_sentiment_align = 0.0
                    ratio_align = 0.0
                    raw_score_align = 0.0
                    review_nlp_similarity = 0.0
                    region_sentiment_alignment = 0.0
                else:
                    rec_review = review_dict[rec_key]

                    mention_sim = cosine_sim(source_review["mention_vec"], rec_review["mention_vec"])
                    aspect_sentiment_sim = cosine_sim(source_review["sentiment_vec"], rec_review["sentiment_vec"])

                    avg_sentiment_align = float(np.clip(
                        1.0 - abs(source_review["avg_sentiment_score"] - rec_review["avg_sentiment_score"]),
                        0.0, 1.0
                    ))

                    pos_align = 1.0 - abs(source_review["positive_ratio"] - rec_review["positive_ratio"])
                    neg_align = 1.0 - abs(source_review["negative_ratio"] - rec_review["negative_ratio"])
                    ratio_align = float(np.clip((pos_align + neg_align) / 2.0, 0.0, 1.0))

                    s_raw = np.clip(source_review["raw_score_mean"], 0, 10)
                    r_raw = np.clip(rec_review["raw_score_mean"], 0, 10)
                    raw_score_align = float(np.clip(1.0 - abs(s_raw - r_raw) / 10.0, 0.0, 1.0))

                    review_nlp_similarity = 0.5 * mention_sim + 0.5 * aspect_sentiment_sim
                    region_sentiment_alignment = (
                        0.45 * avg_sentiment_align +
                        0.35 * ratio_align +
                        0.20 * raw_score_align
                    )

                theme_s = float(cand["theme_similarity"])
                creator_s = float(cand["creator_similarity"])
                cluster_align = cluster_overlap_score(source_clusters, rec_clusters)
                f_penalty = franchise_penalty(source_title, rec_title)

                # 题材约束下的 creator / NLP
                effective_creator = creator_s * (0.35 + 0.65 * max(theme_s, cluster_align))
                effective_nlp = review_nlp_similarity * (0.20 + 0.80 * (max(theme_s, 0.0) ** 1.5))

                # 更硬的门控
                shared_cluster = cluster_align > 0
                same_franchise = f_penalty < 1.0

                passes_gate = (
                    same_franchise or
                    (shared_cluster and theme_s >= THEME_GATE_WEAK) or
                    (theme_s >= VERY_HIGH_THEME) or
                    (shared_cluster and effective_nlp >= NLP_GATE_WEAK) or
                    (shared_cluster and creator_s >= CREATOR_GATE_STRONG and theme_s >= THEME_GATE_WEAK)
                )

                if not passes_gate:
                    continue

                rows.append({
                    "rec_anime_uid": rec_uid,
                    "rec_title_display": rec_title,
                    "theme_similarity": theme_s,
                    "creator_similarity": creator_s,
                    "effective_creator_similarity": float(effective_creator),
                    "review_nlp_similarity": float(review_nlp_similarity),
                    "effective_nlp_similarity": float(effective_nlp),
                    "mention_similarity": float(mention_sim),
                    "aspect_sentiment_similarity": float(aspect_sentiment_sim),
                    "cluster_alignment": float(cluster_align),
                    "avg_sentiment_alignment": float(avg_sentiment_align),
                    "ratio_alignment": float(ratio_align),
                    "raw_score_alignment": float(raw_score_align),
                    "region_sentiment_alignment": float(region_sentiment_alignment),
                    "quality_score": float(cand["quality_score_norm"]),
                    "franchise_penalty": float(f_penalty),
                    "source_clusters": " | ".join(source_clusters),
                    "rec_clusters": " | ".join(rec_clusters),
                    "top_aspects_json": review_dict.get((rec_uid, region), {}).get("top_aspects_json", "[]")
                })

            if not rows:
                continue

            region_rank_df = pd.DataFrame(rows)

            region_rank_df["theme_similarity_norm"] = scale_column(region_rank_df["theme_similarity"])
            region_rank_df["effective_creator_similarity_norm"] = scale_column(region_rank_df["effective_creator_similarity"])
            region_rank_df["effective_nlp_similarity_norm"] = scale_column(region_rank_df["effective_nlp_similarity"])

            region_rank_df["base_score"] = (
                0.44 * region_rank_df["theme_similarity_norm"] +
                0.10 * region_rank_df["effective_creator_similarity_norm"] +
                0.22 * region_rank_df["effective_nlp_similarity_norm"] +
                0.12 * region_rank_df["region_sentiment_alignment"] +
                0.07 * region_rank_df["quality_score"] +
                0.05 * region_rank_df["cluster_alignment"]
            )

            region_rank_df["final_score"] = region_rank_df["base_score"] * region_rank_df["franchise_penalty"]

            region_rank_df = region_rank_df.sort_values(
                by=["final_score", "theme_similarity_norm", "effective_nlp_similarity_norm"],
                ascending=False
            ).reset_index(drop=True)

            diversified = apply_franchise_quota(region_rank_df, source_title, TOPK_FINAL)

            for rank, (_, row) in enumerate(diversified.iterrows(), start=1):
                records.append({
                    "source_anime_uid": source_uid,
                    "source_title_display": source_title,
                    "region": region,
                    "rank": rank,
                    "rec_anime_uid": row["rec_anime_uid"],
                    "rec_title_display": row["rec_title_display"],
                    "final_score": row["final_score"],
                    "theme_similarity": row["theme_similarity"],
                    "theme_similarity_norm": row["theme_similarity_norm"],
                    "creator_similarity": row["creator_similarity"],
                    "effective_creator_similarity": row["effective_creator_similarity"],
                    "effective_creator_similarity_norm": row["effective_creator_similarity_norm"],
                    "review_nlp_similarity": row["review_nlp_similarity"],
                    "effective_nlp_similarity": row["effective_nlp_similarity"],
                    "effective_nlp_similarity_norm": row["effective_nlp_similarity_norm"],
                    "mention_similarity": row["mention_similarity"],
                    "aspect_sentiment_similarity": row["aspect_sentiment_similarity"],
                    "cluster_alignment": row["cluster_alignment"],
                    "avg_sentiment_alignment": row["avg_sentiment_alignment"],
                    "ratio_alignment": row["ratio_alignment"],
                    "raw_score_alignment": row["raw_score_alignment"],
                    "region_sentiment_alignment": row["region_sentiment_alignment"],
                    "quality_score": row["quality_score"],
                    "franchise_penalty": row["franchise_penalty"],
                    "source_clusters": row["source_clusters"],
                    "rec_clusters": row["rec_clusters"],
                    "top_aspects_json": row["top_aspects_json"]
                })

    out_df = pd.DataFrame(records)
    if len(out_df) == 0:
        raise ValueError("没有生成任何动画推荐结果，请检查输入表或阈值。")

    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    elapsed = time.time() - start_time
    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总推荐记录数: {len(out_df):,}")
    print(f"总耗时: {elapsed:.1f} 秒")
    print(f"平均速度: {n / elapsed:.2f} 个源条目/秒")
    print("\n前10行预览：")
    print(out_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()