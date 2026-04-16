import os
import re
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from sklearn.preprocessing import MinMaxScaler


# =========================
# 1. 在这里改路径
# =========================
PROFILE_PATH = r"region_game_profile_v2.csv"
GAMES_PATH = r"games.csv"
OUTPUT_PATH = r"region_recommendations_v1.csv"

TOPK_CANDIDATES = 120
TOPK_FINAL = 20


def normalize_app_id(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.split(".").str[0]


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def clean_text(x):
    if pd.isna(x):
        return ""
    x = str(x)
    x = re.sub(r"<[^>]+>", " ", x)      # 去 HTML
    x = re.sub(r"[\r\n\t]+", " ", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x.lower()


def build_games_text_meta(games_df: pd.DataFrame) -> pd.DataFrame:
    games_df = games_df.copy()

    appid_col = pick_first_existing_col(games_df, ["AppID", "app_id", "appid"])
    if appid_col is None:
        raise ValueError("games.csv 中找不到 AppID/app_id/appid 列")

    name_col = pick_first_existing_col(games_df, ["Name", "name", "app_name"])
    short_desc_col = pick_first_existing_col(
        games_df,
        ["Short description", "short_description", "short description"]
    )
    about_col = pick_first_existing_col(
        games_df,
        ["About the game", "about_the_game", "about game"]
    )
    lang_col = pick_first_existing_col(
        games_df,
        ["Supported languages", "supported_languages"]
    )
    release_col = pick_first_existing_col(
        games_df,
        ["Release date", "release_date"]
    )
    price_col = pick_first_existing_col(
        games_df,
        ["Price", "price"]
    )
    peak_col = pick_first_existing_col(
        games_df,
        ["Peak CCU", "peak_ccu"]
    )

    games_df["app_id"] = normalize_app_id(games_df[appid_col])

    games_df["game_name"] = games_df[name_col].astype(str) if name_col else "Unknown Game"
    games_df["short_description"] = games_df[short_desc_col].apply(clean_text) if short_desc_col else ""
    games_df["about_the_game"] = games_df[about_col].apply(clean_text) if about_col else ""
    games_df["supported_languages"] = games_df[lang_col].apply(clean_text) if lang_col else ""
    games_df["release_date"] = games_df[release_col].astype(str) if release_col else ""
    games_df["price"] = pd.to_numeric(games_df[price_col], errors="coerce") if price_col else np.nan
    games_df["peak_ccu"] = pd.to_numeric(games_df[peak_col], errors="coerce") if peak_col else np.nan

    # 文本内容：标题 + 简介 + 游戏详情 + 支持语言
    # 标题重复两次，让名称权重更高
    games_df["content_text"] = (
        games_df["game_name"].fillna("") + " " +
        games_df["game_name"].fillna("") + " " +
        games_df["short_description"].fillna("") + " " +
        games_df["about_the_game"].fillna("") + " " +
        games_df["supported_languages"].fillna("")
    ).apply(clean_text)

    keep_cols = [
        "app_id", "game_name", "short_description", "about_the_game",
        "supported_languages", "release_date", "price", "peak_ccu", "content_text"
    ]
    return games_df[keep_cols].drop_duplicates(subset=["app_id"])


def safe_series(df: pd.DataFrame, col: str, fill_value=0.0):
    if col in df.columns:
        return df[col].fillna(fill_value)
    return pd.Series([fill_value] * len(df), index=df.index)


def scale_column(s: pd.Series) -> pd.Series:
    vals = s.fillna(0).values.reshape(-1, 1)
    scaler = MinMaxScaler()
    return pd.Series(scaler.fit_transform(vals).reshape(-1), index=s.index)


def main():
    print("========== 开始构建三区推荐索引 ==========")

    if not os.path.exists(PROFILE_PATH):
        raise FileNotFoundError(f"找不到画像表: {PROFILE_PATH}")
    if not os.path.exists(GAMES_PATH):
        raise FileNotFoundError(f"找不到 games.csv: {GAMES_PATH}")

    profile_df = pd.read_csv(PROFILE_PATH, low_memory=False)
    games_df = pd.read_csv(GAMES_PATH, low_memory=False)

    profile_df["app_id"] = normalize_app_id(profile_df["app_id"])
    games_meta = build_games_text_meta(games_df)

    df = profile_df.merge(games_meta, on="app_id", how="left")
    print("\n========== 文本字段检查 ==========")
    check_cols = [
        "game_name",
        "short_description",
        "about_the_game",
        "supported_languages",
        "content_text"
    ]

    for col in check_cols:
        if col in df.columns:
            non_empty_ratio = (df[col].fillna("").astype(str).str.strip() != "").mean()
            print(f"{col}: 非空占比 = {non_empty_ratio:.4f}")
        else:
            print(f"{col}: 不存在")

    print("\ncontent_text 示例前10条：")
    sample_text = df[["app_id", "game_name", "content_text"]].head(10)
    for _, row in sample_text.iterrows():
        print("-" * 80)
        print("app_id:", row["app_id"])
        print("game_name:", row["game_name"])
        print("content_text:", str(row["content_text"])[:500])

    print("\ngames.csv 原始列名：")
    print(list(games_df.columns))
    # 兜底名称
    if "app_name" in df.columns and "game_name" in df.columns:
        df["game_name"] = df["game_name"].fillna(df["app_name"])
    elif "app_name" in df.columns:
        df["game_name"] = df["app_name"]

    df["content_text"] = df["content_text"].fillna("")
    df["game_name"] = df["game_name"].fillna("Unknown Game")

    print(f"画像游戏数: {len(df):,}")

    # ========= 1) 文本向量 =========
    print("构建 TF-IDF 内容向量...")
    vectorizer = TfidfVectorizer(
        max_features=12000,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.85
    )
    tfidf_matrix = vectorizer.fit_transform(df["content_text"])

    print("计算内容相似度矩阵...")
    content_sim = linear_kernel(tfidf_matrix, tfidf_matrix)

    # ========= 2) 质量与流行度辅助特征 =========
    df["global_quality_score"] = (
        0.7 * safe_series(df, "global_wilson_lb") +
        0.3 * safe_series(df, "global_approval_rate")
    )

    df["popularity_score_raw"] = np.log1p(safe_series(df, "total_review_count"))
    if "peak_ccu" in df.columns:
        df["popularity_score_raw"] += 0.15 * np.log1p(df["peak_ccu"].fillna(0))

    df["global_quality_score_norm"] = scale_column(df["global_quality_score"])
    df["popularity_score_norm"] = scale_column(df["popularity_score_raw"])
    df["coverage_score_norm"] = scale_column(safe_series(df, "coverage_score"))

    # ========= 3) 为每个地区预计算区域质量分 =========
    regions = ["cn", "jp", "en"]
    for region in regions:
        df[f"{region}_regional_quality"] = (
            0.55 * safe_series(df, f"{region}_wilson_lb") +
            0.20 * safe_series(df, f"{region}_approval_rate") +
            0.15 * safe_series(df, "coverage_score") +
            0.10 * safe_series(df, "global_wilson_lb")
        )
        df[f"{region}_regional_quality_norm"] = scale_column(df[f"{region}_regional_quality"])

    # ========= 4) 逐游戏生成三区推荐 =========
    records = []
    n = len(df)

    print("开始逐游戏生成三区推荐结果...")
    for i in range(n):
        if (i + 1) % 300 == 0:
            print(f"已处理 {i + 1:,} / {n:,}")

        target = df.iloc[i]
        app_id = target["app_id"]

        sim_scores = content_sim[i].copy()
        sim_scores[i] = -1.0  # 排除自己

        # 先按内容相似取候选
        candidate_idx = np.argpartition(sim_scores, -TOPK_CANDIDATES)[-TOPK_CANDIDATES:]
        candidate_idx = candidate_idx[np.argsort(sim_scores[candidate_idx])[::-1]]

        cand = df.iloc[candidate_idx].copy()
        cand["content_similarity"] = sim_scores[candidate_idx]

        # 区域偏好一致性：候选与目标在该地区偏差是否接近
        for region in regions:
            approval_delta_col = f"{region}_approval_delta"
            wilson_delta_col = f"{region}_wilson_delta"
            playtime_delta_col = f"{region}_playtime_delta"

            target_approval_delta = target.get(approval_delta_col, 0.0)
            target_wilson_delta = target.get(wilson_delta_col, 0.0)
            target_playtime_delta = target.get(playtime_delta_col, 0.0)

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
                0.45 * approval_alignment +
                0.30 * wilson_alignment +
                0.25 * playtime_alignment
            )

            # 最终地区分数
            cand[f"{region}_score"] = (
                0.62 * cand["content_similarity"] +
                0.23 * cand[f"{region}_alignment"] +
                0.10 * safe_series(cand, f"{region}_regional_quality_norm").values +
                0.05 * safe_series(cand, "popularity_score_norm").values
            )

        # 分别取三区 topk
        for region in regions:
            top_region = cand.sort_values(
                by=[f"{region}_score", "content_similarity"],
                ascending=False
            ).head(TOPK_FINAL)

            for rank, (_, row) in enumerate(top_region.iterrows(), start=1):
                records.append({
                    "source_app_id": app_id,
                    "source_game_name": target["game_name"],
                    "region": region,
                    "rank": rank,
                    "rec_app_id": row["app_id"],
                    "rec_game_name": row["game_name"],
                    "final_score": row[f"{region}_score"],
                    "content_similarity": row["content_similarity"],
                    "region_alignment": row[f"{region}_alignment"],
                    "regional_quality": row[f"{region}_regional_quality_norm"],
                    "popularity_score": row["popularity_score_norm"],
                })

    rec_df = pd.DataFrame(records)
    rec_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总推荐记录数: {len(rec_df):,}")

    print("\n前10行预览:")
    print(rec_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()