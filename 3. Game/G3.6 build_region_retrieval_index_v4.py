import os
import re
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from sklearn.preprocessing import MinMaxScaler, MultiLabelBinarizer


PROFILE_PATH = r"region_game_profile_v2.csv"
META_PATH = r"steam_games_meta.csv"
OUTPUT_PATH = r"region_recommendations_v4.csv"

TOPK_CANDIDATES = 120
TOPK_FINAL = 20

DOMAIN_STOPWORDS = {
    "single", "player", "singleplayer", "multi", "multiplayer",
    "online", "co", "op", "coop", "shared", "split", "screen",
    "family", "sharing", "steam", "cloud", "achievements",
    "leaderboards", "stats", "controller", "support", "full",
    "audio", "remote", "play", "together", "keyboard", "mouse",
    "custom", "volume", "controls", "color", "alternatives",
    "adjustable", "difficulty", "save", "anytime",
    "valve", "anti", "cheat", "enabled",
    "includes", "feature", "features", "experience", "edition",
    "bundle", "content", "new", "game", "games"
}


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
    x = re.sub(r"[^a-zA-Z0-9\s|:-]", " ", x)
    x = re.sub(r"\s+", " ", x).strip().lower()
    return x


def remove_domain_stopwords(text: str) -> str:
    words = text.split()
    words = [w for w in words if w not in DOMAIN_STOPWORDS and len(w) > 1]
    return " ".join(words)


def split_pipe_text(x: str):
    x = clean_text(x)
    if not x:
        return []
    parts = re.split(r"\||,|/|;", x)
    parts = [p.strip() for p in parts if p.strip()]
    parts = [remove_domain_stopwords(p) for p in parts]
    parts = [p.strip() for p in parts if p.strip()]
    return list(dict.fromkeys(parts))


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

    for col in [
        "name", "short_description", "about_the_game",
        "genres", "categories", "developers", "publishers"
    ]:
        if col not in meta_df.columns:
            meta_df[col] = ""
        meta_df[col] = meta_df[col].fillna("").astype(str)

    # 只截 about 前 400 词，避免长描述把所有游戏拉近
    def truncate_about(x, max_words=400):
        x = clean_text(x)
        words = x.split()
        return " ".join(words[:max_words])

    meta_df["genres_list"] = meta_df["genres"].apply(split_pipe_text)
    meta_df["categories_list"] = meta_df["categories"].apply(split_pipe_text)

    meta_df["desc_text"] = (
        meta_df["name"].apply(clean_text) + " " +
        meta_df["name"].apply(clean_text) + " " +
        meta_df["short_description"].apply(clean_text) + " " +
        meta_df["short_description"].apply(clean_text) + " " +
        meta_df["about_the_game"].apply(truncate_about)
    ).apply(remove_domain_stopwords)

    keep_cols = [
        "app_id", "name", "genres", "categories",
        "genres_list", "categories_list", "desc_text", "fetch_success"
    ]
    keep_cols = [c for c in keep_cols if c in meta_df.columns]
    return meta_df[keep_cols].drop_duplicates(subset=["app_id"])


def jaccard_from_overlap(overlap_row, row_sum_i, row_sums_all):
    union = row_sum_i + row_sums_all - overlap_row
    out = np.divide(
        overlap_row,
        union,
        out=np.zeros_like(overlap_row, dtype=np.float32),
        where=union > 0
    )
    return out.astype(np.float32)


def mmr_select(cand_df: pd.DataFrame, pairwise_sim: np.ndarray, topk: int, lambda_mmr: float = 0.84):
    if len(cand_df) <= topk:
        return cand_df.copy()

    selected = [0]
    remaining = list(range(1, len(cand_df)))

    while remaining and len(selected) < topk:
        best_idx = None
        best_score = -1e9

        for i in remaining:
            rel = cand_df.iloc[i]["_base_rank_score"]
            div_penalty = max(pairwise_sim[i, j] for j in selected) if selected else 0.0
            score = lambda_mmr * rel - (1 - lambda_mmr) * div_penalty
            if score > best_score:
                best_score = score
                best_idx = i

        selected.append(best_idx)
        remaining.remove(best_idx)

    return cand_df.iloc[selected].copy()


def main():
    print("========== 开始构建 region_recommendations_v4 ==========")

    if not os.path.exists(PROFILE_PATH):
        raise FileNotFoundError(f"找不到画像表: {PROFILE_PATH}")
    if not os.path.exists(META_PATH):
        raise FileNotFoundError(f"找不到元数据表: {META_PATH}")

    profile_df = pd.read_csv(PROFILE_PATH, low_memory=False)
    meta_df = pd.read_csv(META_PATH, low_memory=False)

    profile_df["app_id"] = normalize_app_id(profile_df["app_id"])
    meta_df = build_meta_features(meta_df)

    if "fetch_success" in meta_df.columns:
        meta_df = meta_df[meta_df["fetch_success"] == 1].copy()

    df = profile_df.merge(meta_df, on="app_id", how="inner")

    if "app_name" in df.columns and "name" in df.columns:
        df["game_name"] = df["name"].fillna(df["app_name"])
    elif "name" in df.columns:
        df["game_name"] = df["name"]
    else:
        df["game_name"] = df["app_name"]

    print(f"成功合并后的游戏数: {len(df):,}")

    print("\n========== 文本字段检查 ==========")
    for col in ["game_name", "desc_text", "genres", "categories"]:
        if col in df.columns:
            non_empty_ratio = (df[col].fillna("").astype(str).str.strip() != "").mean()
            print(f"{col}: 非空占比 = {non_empty_ratio:.4f}")

    # ========= 结构化标签矩阵 =========
    print("\n构建 genres/categories 二值矩阵...")
    genre_mlb = MultiLabelBinarizer(sparse_output=True)
    category_mlb = MultiLabelBinarizer(sparse_output=True)

    genre_mat = genre_mlb.fit_transform(df["genres_list"])
    category_mat = category_mlb.fit_transform(df["categories_list"])

    genre_overlap = (genre_mat @ genre_mat.T).toarray().astype(np.float32)
    category_overlap = (category_mat @ category_mat.T).toarray().astype(np.float32)

    genre_counts = np.asarray(genre_mat.sum(axis=1)).reshape(-1).astype(np.float32)
    category_counts = np.asarray(category_mat.sum(axis=1)).reshape(-1).astype(np.float32)

    # ========= 描述文本 TF-IDF =========
    print("构建 desc_text TF-IDF ...")
    desc_vectorizer = TfidfVectorizer(
        max_features=12000,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=3,
        max_df=0.85
    )
    desc_matrix = desc_vectorizer.fit_transform(df["desc_text"])
    desc_sim = linear_kernel(desc_matrix, desc_matrix).astype(np.float32)

    print("\n========== 相似度矩阵检查 ==========")
    print("desc_sim shape:", desc_sim.shape)
    print("desc_sim 对角线前5个值:", np.diag(desc_sim)[:5])
    print("desc_sim > 0 的占比:", float((desc_sim > 0).mean()))
    print("每行 desc_sim 非零数量（前20个）:", (desc_sim > 0).sum(axis=1)[:20])

    # ========= 质量与热度 =========
    df["global_quality_score"] = (
        0.75 * safe_series(df, "global_wilson_lb") +
        0.25 * safe_series(df, "global_approval_rate")
    )
    df["popularity_score_raw"] = np.log1p(safe_series(df, "total_review_count"))

    df["global_quality_score_norm"] = scale_column(df["global_quality_score"])
    df["popularity_score_norm"] = scale_column(df["popularity_score_raw"])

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

        genre_jacc = jaccard_from_overlap(genre_overlap[i], genre_counts[i], genre_counts)
        category_jacc = jaccard_from_overlap(category_overlap[i], category_counts[i], category_counts)

        structural_sim = 0.70 * genre_jacc + 0.30 * category_jacc
        semantic_sim = desc_sim[i]

        # 候选门控：先要有结构相似，或描述足够强
        candidate_mask = (
            (structural_sim >= 0.20) |
            ((genre_jacc > 0) & (semantic_sim >= 0.08)) |
            (semantic_sim >= 0.18)
        )

        candidate_mask[i] = False
        candidate_idx = np.where(candidate_mask)[0]

        if len(candidate_idx) == 0:
            continue

        hybrid_sim = 0.72 * structural_sim[candidate_idx] + 0.28 * semantic_sim[candidate_idx]

        # 保留最强一批候选
        keep_n = min(TOPK_CANDIDATES, len(candidate_idx))
        order = np.argsort(hybrid_sim)[::-1][:keep_n]
        candidate_idx = candidate_idx[order]
        hybrid_sim = hybrid_sim[order]

        cand = df.iloc[candidate_idx].copy()
        cand["content_similarity"] = hybrid_sim

        # 再做一次下限过滤
        cand = cand[cand["content_similarity"] >= 0.08].copy()
        if len(cand) == 0:
            continue

        cand["content_similarity_norm"] = scale_column(cand["content_similarity"])
        cand["genre_jaccard"] = genre_jacc[candidate_idx][:len(cand)]
        cand["category_jaccard"] = category_jacc[candidate_idx][:len(cand)]
        cand["semantic_similarity"] = semantic_sim[candidate_idx][:len(cand)]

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

            cand[f"{region}_score"] = (
                0.74 * cand["content_similarity_norm"] +
                0.17 * cand[f"{region}_alignment"] +
                0.06 * safe_series(cand, f"{region}_regional_quality_norm").values +
                0.03 * safe_series(cand, "popularity_score_norm").values
            )

        pairwise_subset = np.zeros((len(cand), len(cand)), dtype=np.float32)
        cand_idx_array = cand.index.to_numpy()

        for a, idx_a in enumerate(cand_idx_array):
            pairwise_subset[a, :] = (
                0.72 * (
                    0.70 * jaccard_from_overlap(genre_overlap[idx_a, cand_idx_array], genre_counts[idx_a], genre_counts[cand_idx_array]) +
                    0.30 * jaccard_from_overlap(category_overlap[idx_a, cand_idx_array], category_counts[idx_a], category_counts[cand_idx_array])
                ) +
                0.28 * desc_sim[idx_a, cand_idx_array]
            )

        for region in regions:
            ranked = cand.sort_values(
                by=[f"{region}_score", "content_similarity_norm"],
                ascending=False
            ).copy()

            ranked["_base_rank_score"] = ranked[f"{region}_score"].values
            diversified = mmr_select(ranked, pairwise_subset, TOPK_FINAL, lambda_mmr=0.86)

            diversified = diversified.sort_values(
                by=[f"{region}_score", "content_similarity_norm"],
                ascending=False
            ).head(TOPK_FINAL)

            for rank, (_, row) in enumerate(diversified.iterrows(), start=1):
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
                    "genre_jaccard": row["genre_jaccard"],
                    "category_jaccard": row["category_jaccard"],
                    "semantic_similarity": row["semantic_similarity"],
                    "region_alignment": row[f"{region}_alignment"],
                    "regional_quality": row[f"{region}_regional_quality_norm"],
                    "popularity_score": row["popularity_score_norm"],
                    "genres": row.get("genres", ""),
                    "categories": row.get("categories", "")
                })

    rec_df = pd.DataFrame(records)

    if len(rec_df) == 0:
        raise ValueError("没有生成任何推荐结果，请检查 genres/categories/desc_text。")

    rec_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总推荐记录数: {len(rec_df):,}")

    print("\n前10行预览:")
    print(rec_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()