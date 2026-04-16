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
OUTPUT_PATH = r"region_recommendations_v3.csv"

TOPK_CANDIDATES = 180
TOPK_FINAL = 20

# 领域停用词：去掉 Steam 商店里过于泛化、几乎无区分力的词
DOMAIN_STOPWORDS = {
    "single", "player", "singleplayer", "multi", "multiplayer",
    "online", "co", "op", "coop", "shared", "split", "screen",
    "family", "sharing", "steam", "cloud", "achievements",
    "leaderboards", "stats", "controller", "support", "full",
    "audio", "remote", "play", "together", "keyboard", "mouse",
    "custom", "volume", "controls", "color", "alternatives",
    "adjustable", "difficulty", "save", "anytime",
    "valve", "anti", "cheat", "enabled",
    "includes", "feature", "features", "experience", "game",
    "games", "edition", "bundle", "content", "new"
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
        "name", "short_description", "about_the_game", "genres",
        "categories", "supported_languages", "developers", "publishers"
    ]:
        if col in meta_df.columns:
            meta_df[col] = meta_df[col].fillna("").astype(str)
        else:
            meta_df[col] = ""

    # 更结构化的两路文本
    meta_df["tag_text"] = (
        meta_df["genres"].apply(clean_text) + " " +
        meta_df["genres"].apply(clean_text) + " " +
        meta_df["categories"].apply(clean_text) + " " +
        meta_df["categories"].apply(clean_text)
    ).str.strip()

    meta_df["desc_text"] = (
        meta_df["name"].apply(clean_text) + " " +
        meta_df["name"].apply(clean_text) + " " +
        meta_df["short_description"].apply(clean_text) + " " +
        meta_df["about_the_game"].apply(clean_text) + " " +
        meta_df["developers"].apply(clean_text) + " " +
        meta_df["publishers"].apply(clean_text)
    ).str.strip()

    meta_df["tag_text"] = meta_df["tag_text"].apply(remove_domain_stopwords)
    meta_df["desc_text"] = meta_df["desc_text"].apply(remove_domain_stopwords)

    keep_cols = [
        "app_id", "name", "genres", "categories",
        "short_description", "about_the_game",
        "developers", "publishers",
        "tag_text", "desc_text", "fetch_success"
    ]
    keep_cols = [c for c in keep_cols if c in meta_df.columns]
    return meta_df[keep_cols].drop_duplicates(subset=["app_id"])


def mmr_select(cand_df: pd.DataFrame, sim_matrix_subset: np.ndarray, topk: int, lambda_mmr: float = 0.80):
    """
    简单 MMR 选取，避免 topN 过于重复。
    cand_df 必须已经按主分数降序排列。
    sim_matrix_subset 是候选之间的相似度矩阵。
    """
    if len(cand_df) <= topk:
        return cand_df.copy()

    selected = []
    selected_idx = []

    candidate_indices = list(range(len(cand_df)))

    # 先取分最高的
    selected.append(candidate_indices[0])
    selected_idx.append(candidate_indices[0])
    remaining = candidate_indices[1:]

    while remaining and len(selected) < topk:
        best_i = None
        best_score = -1e9

        for i in remaining:
            rel = cand_df.iloc[i]["_base_rank_score"]
            div_penalty = max(sim_matrix_subset[i, j] for j in selected_idx) if selected_idx else 0.0
            mmr_score = lambda_mmr * rel - (1 - lambda_mmr) * div_penalty

            if mmr_score > best_score:
                best_score = mmr_score
                best_i = i

        selected.append(best_i)
        selected_idx.append(best_i)
        remaining.remove(best_i)

    return cand_df.iloc[selected].copy()


def main():
    print("========== 开始构建 region_recommendations_v3 ==========")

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
    for col in ["game_name", "tag_text", "desc_text", "genres", "categories"]:
        if col in df.columns:
            non_empty_ratio = (df[col].fillna("").astype(str).str.strip() != "").mean()
            print(f"{col}: 非空占比 = {non_empty_ratio:.4f}")

    # ========= 两路 TF-IDF =========
    print("\n构建 tag_text TF-IDF ...")
    tag_vectorizer = TfidfVectorizer(
        max_features=8000,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.9
    )
    tag_matrix = tag_vectorizer.fit_transform(df["tag_text"])

    print("构建 desc_text TF-IDF ...")
    desc_vectorizer = TfidfVectorizer(
        max_features=15000,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.9
    )
    desc_matrix = desc_vectorizer.fit_transform(df["desc_text"])

    print("计算两路相似度矩阵...")
    tag_sim = linear_kernel(tag_matrix, tag_matrix)
    desc_sim = linear_kernel(desc_matrix, desc_matrix)

    # 核心：结构化标签优先，描述语义次之
    hybrid_sim = 0.55 * tag_sim + 0.45 * desc_sim

    print("\n========== 相似度矩阵检查 ==========")
    print("hybrid_sim shape:", hybrid_sim.shape)
    print("hybrid_sim 对角线前5个值:", np.diag(hybrid_sim)[:5])
    print("hybrid_sim > 0 的占比:", float((hybrid_sim > 0).mean()))
    print("每行非零相似项数量（前20个）:", (hybrid_sim > 0).sum(axis=1)[:20])

    # ========= 质量与热度辅助特征 =========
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

        sim_scores = hybrid_sim[i].copy()
        sim_scores[i] = -1.0

        topn = min(TOPK_CANDIDATES, n - 1)
        candidate_idx = np.argpartition(sim_scores, -topn)[-topn:]
        candidate_idx = candidate_idx[np.argsort(sim_scores[candidate_idx])[::-1]]

        cand = df.iloc[candidate_idx].copy()
        cand["content_similarity"] = sim_scores[candidate_idx]

        # 这次过滤一个最低相似阈值
        cand = cand[cand["content_similarity"] > 0.05].copy()
        if len(cand) == 0:
            continue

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

            cand[f"{region}_score"] = (
                0.70 * cand["content_similarity_norm"] +
                0.20 * cand[f"{region}_alignment"] +
                0.07 * safe_series(cand, f"{region}_regional_quality_norm").values +
                0.03 * safe_series(cand, "popularity_score_norm").values
            )

        # 为 MMR 准备候选之间的相似矩阵
        cand_index_array = cand.index.to_numpy()
        cand_pairwise_sim = hybrid_sim[np.ix_(cand_index_array, cand_index_array)]

        for region in regions:
            ranked = cand.sort_values(
                by=[f"{region}_score", "content_similarity_norm"],
                ascending=False
            ).copy()

            ranked["_base_rank_score"] = ranked[f"{region}_score"].values
            diversified = mmr_select(ranked, cand_pairwise_sim, TOPK_FINAL, lambda_mmr=0.82)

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
                    "region_alignment": row[f"{region}_alignment"],
                    "regional_quality": row[f"{region}_regional_quality_norm"],
                    "popularity_score": row["popularity_score_norm"],
                    "genres": row.get("genres", ""),
                    "categories": row.get("categories", "")
                })

    rec_df = pd.DataFrame(records)

    if len(rec_df) == 0:
        raise ValueError("没有生成任何推荐结果，请检查 tag_text / desc_text / hybrid_sim。")

    rec_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总推荐记录数: {len(rec_df):,}")

    print("\n前10行预览:")
    print(rec_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()