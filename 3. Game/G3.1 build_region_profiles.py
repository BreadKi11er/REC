import math
import os
import numpy as np
import pandas as pd

# =========================
# 1. 直接在这里改你的文件路径
# =========================
REVIEWS_PATH = r"Steam_Reviews.csv"
GAMES_PATH = r"games.csv"
OUTPUT_PATH = r"region_game_profile_v2.csv"

# 若你的文件不在当前项目根目录，就写绝对路径，例如：
# REVIEWS_PATH = r"D:\SteamProject\data\Steam_Reviews.csv"
# GAMES_PATH   = r"D:\SteamProject\data\games.csv"
# OUTPUT_PATH  = r"D:\SteamProject\data\region_game_profile_v2.csv"

LANGS = ["schinese", "japanese", "english"]
LANG_PREFIX = {
    "schinese": "cn",
    "japanese": "jp",
    "english": "en",
}


def clean_app_id(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.split(".").str[0]


def safe_bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["true", "1", "yes"])


def wilson_lower_bound(pos: int, total: int, z: float = 1.96) -> float:
    if total <= 0:
        return 0.0
    phat = pos / total
    denominator = 1 + z * z / total
    numerator = (
        phat
        + z * z / (2 * total)
        - z * math.sqrt((phat * (1 - phat) + z * z / (4 * total)) / total)
    )
    return numerator / denominator


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def build_games_meta(games_df: pd.DataFrame) -> pd.DataFrame:
    games_df = games_df.copy()

    app_id_col = pick_first_existing_col(games_df, ["app_id", "appid", "AppID"])
    if app_id_col is None:
        raise ValueError("games.csv 中找不到 app_id/appid/AppID 列")

    games_df["app_id"] = clean_app_id(games_df[app_id_col])

    name_col = pick_first_existing_col(games_df, ["app_name", "name", "title"])
    if name_col:
        games_df["app_name"] = games_df[name_col].astype(str)
    else:
        games_df["app_name"] = "Unknown Game"

    # 尽量兼容不同数据集字段名
    genres_col = pick_first_existing_col(games_df, ["genres", "Genres"])
    categories_col = pick_first_existing_col(games_df, ["categories", "Categories"])
    tags_col = pick_first_existing_col(games_df, ["tags", "Tags", "steamspy_tags"])

    for col_name, src in [("genres", genres_col), ("categories", categories_col), ("tags", tags_col)]:
        if src:
            games_df[col_name] = games_df[src].fillna("").astype(str)
        else:
            games_df[col_name] = ""

    # 合并成统一文本特征，供后续召回层使用
    games_df["content_tags"] = (
        games_df["genres"].fillna("") + " " +
        games_df["categories"].fillna("") + " " +
        games_df["tags"].fillna("")
    ).str.strip()

    keep_cols = ["app_id", "app_name", "genres", "categories", "tags", "content_tags"]
    games_meta = games_df[keep_cols].drop_duplicates(subset=["app_id"])
    return games_meta


def summarize_language(group: pd.DataFrame, lang: str):
    sub = group[group["language"] == lang]
    prefix = LANG_PREFIX[lang]

    total = int(len(sub))
    pos = int(sub["voted_up"].sum()) if total > 0 else 0
    approval = pos / total if total > 0 else np.nan
    wilson = wilson_lower_bound(pos, total) if total > 0 else np.nan

    playtime = sub["playtime_forever"].dropna()
    median_playtime = float(playtime.median()) if len(playtime) > 0 else np.nan
    p75_playtime = float(playtime.quantile(0.75)) if len(playtime) > 0 else np.nan

    return {
        f"{prefix}_review_count": total,
        f"{prefix}_positive_count": pos,
        f"{prefix}_approval_rate": approval,
        f"{prefix}_wilson_lb": wilson,
        f"{prefix}_median_playtime": median_playtime,
        f"{prefix}_p75_playtime": p75_playtime,
    }


def compute_region_deltas(df: pd.DataFrame, cols, suffix):
    row_mean = df[cols].mean(axis=1, skipna=True)
    for col in cols:
        prefix = col.split("_")[0]
        df[f"{prefix}_{suffix}"] = df[col] - row_mean
    return df


def compute_global_zscores(df: pd.DataFrame, cols):
    for col in cols:
        mu = df[col].mean(skipna=True)
        sigma = df[col].std(skipna=True)
        z_col = f"{col}_z"
        if pd.isna(sigma) or sigma == 0:
            df[z_col] = 0.0
        else:
            df[z_col] = (df[col] - mu) / sigma
    return df


def main():
    print("========== 开始构建跨地区游戏画像 ==========")

    if not os.path.exists(REVIEWS_PATH):
        raise FileNotFoundError(f"找不到评论文件: {REVIEWS_PATH}")
    if not os.path.exists(GAMES_PATH):
        raise FileNotFoundError(f"找不到游戏条目文件: {GAMES_PATH}")

    print(f"读取评论文件: {REVIEWS_PATH}")
    reviews_df = pd.read_csv(REVIEWS_PATH, low_memory=False)

    print(f"读取游戏条目文件: {GAMES_PATH}")
    games_df = pd.read_csv(GAMES_PATH, low_memory=False)

    # ========= 评论表字段兼容 =========
    review_appid_col = pick_first_existing_col(reviews_df, ["app_id", "appid", "AppID"])
    if review_appid_col is None:
        raise ValueError("Steam_Reviews.csv 中找不到 app_id/appid/AppID 列")

    review_name_col = pick_first_existing_col(reviews_df, ["app_name", "name", "title"])
    review_lang_col = pick_first_existing_col(reviews_df, ["language", "lang"])
    review_vote_col = pick_first_existing_col(reviews_df, ["voted_up", "vote", "recommended"])
    review_playtime_col = pick_first_existing_col(
        reviews_df,
        ["playtime_forever", "playtime_forever_min", "author.playtime_forever"]
    )

    if review_lang_col is None:
        raise ValueError("Steam_Reviews.csv 中找不到 language/lang 列")
    if review_vote_col is None:
        raise ValueError("Steam_Reviews.csv 中找不到 voted_up/vote/recommended 列")
    if review_playtime_col is None:
        raise ValueError("Steam_Reviews.csv 中找不到 playtime_forever 相关列")

    reviews_df["app_id"] = clean_app_id(reviews_df[review_appid_col])
    reviews_df["app_name"] = (
        reviews_df[review_name_col].astype(str)
        if review_name_col else "Unknown Game"
    )
    reviews_df["language"] = reviews_df[review_lang_col].astype(str).str.lower().str.strip()
    reviews_df["voted_up"] = safe_bool(reviews_df[review_vote_col])
    reviews_df["playtime_forever"] = pd.to_numeric(reviews_df[review_playtime_col], errors="coerce")

    reviews_df = reviews_df[reviews_df["language"].isin(LANGS)].copy()

    print(f"评论总数: {len(reviews_df):,}")
    print(f"涉及游戏数: {reviews_df['app_id'].nunique():,}")

    games_meta = build_games_meta(games_df)
    print(f"games.csv 可用游戏条目数: {len(games_meta):,}")

    rows = []
    grouped = reviews_df.groupby("app_id", sort=False)

    for i, (app_id, group) in enumerate(grouped, start=1):
        if i % 500 == 0:
            print(f"已处理 {i:,} 个游戏...")

        row = {
            "app_id": app_id,
            "app_name": group["app_name"].iloc[0] if "app_name" in group.columns else "Unknown Game",
            "total_review_count": int(len(group)),
        }

        for lang in LANGS:
            row.update(summarize_language(group, lang))

        total_pos = int(group["voted_up"].sum())
        total_cnt = int(len(group))
        all_play = group["playtime_forever"].dropna()

        row["global_positive_count"] = total_pos
        row["global_approval_rate"] = total_pos / total_cnt if total_cnt > 0 else np.nan
        row["global_wilson_lb"] = wilson_lower_bound(total_pos, total_cnt) if total_cnt > 0 else np.nan
        row["global_median_playtime"] = float(all_play.median()) if len(all_play) > 0 else np.nan

        lang_counts = np.array([
            row["cn_review_count"],
            row["jp_review_count"],
            row["en_review_count"]
        ], dtype=float)

        row["language_coverage_count"] = int((lang_counts > 0).sum())
        row["language_balance_std"] = float(np.std(lang_counts)) if lang_counts.sum() > 0 else np.nan
        row["coverage_score"] = float((lang_counts >= 5).mean())

        rows.append(row)

    out_df = pd.DataFrame(rows)

    # 合并 games.csv 元数据
    out_df = out_df.merge(games_meta, on="app_id", how="left", suffixes=("", "_game"))

    if "app_name_game" in out_df.columns:
        out_df["app_name"] = out_df["app_name"].replace("Unknown Game", np.nan)
        out_df["app_name"] = out_df["app_name"].fillna(out_df["app_name_game"])
        out_df.drop(columns=["app_name_game"], inplace=True)

    # 对时长做 log1p 稳定化
    playtime_cols = [
        "cn_median_playtime", "jp_median_playtime", "en_median_playtime",
        "cn_p75_playtime", "jp_p75_playtime", "en_p75_playtime",
        "global_median_playtime"
    ]
    for col in playtime_cols:
        out_df[f"{col}_log1p"] = np.log1p(out_df[col].fillna(0))

    # 地区偏差：相对同一游戏三地区平均值
    out_df = compute_region_deltas(
        out_df,
        ["cn_approval_rate", "jp_approval_rate", "en_approval_rate"],
        "approval_delta"
    )
    out_df = compute_region_deltas(
        out_df,
        ["cn_wilson_lb", "jp_wilson_lb", "en_wilson_lb"],
        "wilson_delta"
    )
    out_df = compute_region_deltas(
        out_df,
        [
            "cn_median_playtime_log1p",
            "jp_median_playtime_log1p",
            "en_median_playtime_log1p"
        ],
        "playtime_delta"
    )

    # 全库标准化
    z_cols = [
        "cn_approval_rate", "jp_approval_rate", "en_approval_rate",
        "cn_wilson_lb", "jp_wilson_lb", "en_wilson_lb",
        "cn_median_playtime_log1p", "jp_median_playtime_log1p", "en_median_playtime_log1p",
        "global_approval_rate", "global_wilson_lb", "global_median_playtime_log1p"
    ]
    out_df = compute_global_zscores(out_df, z_cols)

    # 缺失处理
    count_cols = [c for c in out_df.columns if c.endswith("_count")]
    out_df[count_cols] = out_df[count_cols].fillna(0).astype(int)

    zero_fill_cols = [
        c for c in out_df.columns
        if c.endswith("_delta") or c.endswith("_z") or c.endswith("_log1p")
    ]
    zero_fill_cols += ["coverage_score", "language_balance_std"]
    zero_fill_cols = [c for c in zero_fill_cols if c in out_df.columns]
    out_df[zero_fill_cols] = out_df[zero_fill_cols].fillna(0.0)

    # 排序输出
    out_df = out_df.sort_values(
        ["total_review_count", "global_wilson_lb"],
        ascending=[False, False]
    ).reset_index(drop=True)

    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"画像表行数: {len(out_df):,}")
    print("前5行预览:")
    preview_cols = [
        "app_id", "app_name",
        "cn_review_count", "jp_review_count", "en_review_count",
        "cn_approval_rate", "jp_approval_rate", "en_approval_rate",
        "cn_approval_delta", "jp_approval_delta", "en_approval_delta",
        "genres", "categories", "tags"
    ]
    preview_cols = [c for c in preview_cols if c in out_df.columns]
    print(out_df[preview_cols].head().to_string(index=False))


if __name__ == "__main__":
    main()