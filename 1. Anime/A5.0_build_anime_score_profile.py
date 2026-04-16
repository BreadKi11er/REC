import os
import re
import numpy as np
import pandas as pd


# =========================
# 1. 修改这里的路径
# =========================
INPUT_PATH = r"BGM&MAL&ANK_Anime_Final.csv"
OUTPUT_PATH = r"anime_score_profile.csv"


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def clean_text(x):
    if pd.isna(x):
        return ""
    return str(x).strip()


def to_numeric_clean(series: pd.Series) -> pd.Series:
    """
    清洗形如:
    - '8.53'
    - '1,234'
    - '#123'
    - 'Ranked #57'
    - 空值
    """
    s = series.astype(str).str.strip()
    s = s.str.replace(",", "", regex=False)
    s = s.str.replace("，", "", regex=False)
    s = s.str.replace("#", "", regex=False)
    s = s.str.replace(r"[^\d\.\-]", "", regex=True)
    s = s.replace("", np.nan)
    return pd.to_numeric(s, errors="coerce")


def normalize_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def zscore_clip(s: pd.Series, clip_value: float = 3.0) -> pd.Series:
    x = pd.to_numeric(s, errors="coerce")
    mean = x.mean()
    std = x.std(ddof=0)

    if pd.isna(std) or std == 0:
        return pd.Series(np.zeros(len(x)), index=x.index)

    z = (x - mean) / std
    z = z.clip(-clip_value, clip_value)
    return z


def minmax_scale(s: pd.Series) -> pd.Series:
    x = pd.to_numeric(s, errors="coerce")
    min_v = x.min()
    max_v = x.max()

    if pd.isna(min_v) or pd.isna(max_v) or min_v == max_v:
        return pd.Series(np.zeros(len(x)), index=x.index)

    return (x - min_v) / (max_v - min_v)


def inverse_rank_score(rank_series: pd.Series) -> pd.Series:
    """
    排名越小越好，转换到 0~1，1 表示排名最好
    """
    rank_num = to_numeric_clean(rank_series)
    scaled = minmax_scale(rank_num)
    return 1 - scaled


def choose_best_title(row):
    candidates = [
        row.get("Chinese_title", ""),
        row.get("中文名[CN]", ""),
        row.get("bangumi_title_cn", ""),
        row.get("title", ""),
        row.get("英文名[EN]", ""),
        row.get("日文名[JP]", ""),
        row.get("bangumi_title_jp", "")
    ]
    for c in candidates:
        c = clean_text(c)
        if c:
            return c
    return ""


def build_unified_anime_id(df: pd.DataFrame) -> pd.Series:
    """
    优先用 MAL ID，其次 Bangumi ID，再其次 Anikore ID
    """
    mal_col = pick_first_existing_col(df, ["myanimelist_id"])
    bgm_col = pick_first_existing_col(df, ["bangumi_id"])
    ank_col = pick_first_existing_col(df, ["anikore_id"])

    unified = pd.Series([None] * len(df), index=df.index, dtype="object")

    if mal_col:
        x = normalize_id(df[mal_col])
        unified = unified.fillna(x)

    if bgm_col:
        x = normalize_id(df[bgm_col])
        unified = unified.fillna(x)

    if ank_col:
        x = normalize_id(df[ank_col])
        unified = unified.fillna(x)

    # 如果仍然没有，则退化到行号
    unified = unified.fillna(pd.Series([f"row_{i}" for i in range(len(df))], index=df.index))
    return unified


def weighted_mean_with_nan(values, weights):
    """
    values: list-like
    weights: list-like
    仅对非空值加权平均
    """
    vals = np.array(values, dtype=np.float64)
    w = np.array(weights, dtype=np.float64)

    mask = ~np.isnan(vals)
    if mask.sum() == 0:
        return np.nan

    vals = vals[mask]
    w = w[mask]

    if np.nansum(w) <= 0:
        return np.nanmean(vals)

    return np.nansum(vals * w) / np.nansum(w)


def weighted_std_with_nan(values, weights):
    vals = np.array(values, dtype=np.float64)
    w = np.array(weights, dtype=np.float64)

    mask = ~np.isnan(vals)
    if mask.sum() <= 1:
        return 0.0

    vals = vals[mask]
    w = w[mask]

    if np.nansum(w) <= 0:
        return float(np.nanstd(vals))

    mean = np.nansum(vals * w) / np.nansum(w)
    var = np.nansum(w * (vals - mean) ** 2) / np.nansum(w)
    return float(np.sqrt(var))


def main():
    print("========== 开始构建 anime_score_profile.csv ==========")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_PATH}")

    df = pd.read_csv(INPUT_PATH, low_memory=False)
    print(f"输入主表行数: {len(df):,}")

    # =========================
    # 2. 识别各站字段
    # =========================
    # Bangumi
    bgm_score_col = pick_first_existing_col(df, ["BGM加权评分", "bangumi_score"])
    bgm_rank_col = pick_first_existing_col(df, ["BGM加权排名", "bangumi_rank"])
    bgm_votes_col = pick_first_existing_col(df, ["bangumi_votes"])

    # Anikore
    ank_score_col = pick_first_existing_col(df, ["ANK加权评分", "anikore_score_comprehensive"])
    ank_rank_col = pick_first_existing_col(df, ["ANK加权排名", "anikore_rank"])
    ank_votes_col = pick_first_existing_col(df, ["anikore_review_count", "anikore_members_shelf"])

    # MAL
    # 你主表里一般是 Score / Ranked / Members / Favorites / Popularity
    mal_score_col = pick_first_existing_col(df, ["Score"])
    mal_rank_col = pick_first_existing_col(df, ["Ranked"])
    mal_votes_col = pick_first_existing_col(df, ["Members", "Favorites"])
    mal_popularity_col = pick_first_existing_col(df, ["Popularity", "MAL热度排名"])

    print("\n识别到的字段：")
    print(f"Bangumi score: {bgm_score_col}, rank: {bgm_rank_col}, votes: {bgm_votes_col}")
    print(f"Anikore score: {ank_score_col}, rank: {ank_rank_col}, votes: {ank_votes_col}")
    print(f"MAL score: {mal_score_col}, rank: {mal_rank_col}, votes: {mal_votes_col}, popularity: {mal_popularity_col}")

    out = pd.DataFrame()
    out["anime_uid"] = build_unified_anime_id(df)
    out["title_display"] = df.apply(choose_best_title, axis=1)

    # 保留原始站点 ID，便于回查
    for col in ["myanimelist_id", "bangumi_id", "anikore_id"]:
        if col in df.columns:
            out[col] = df[col]

    # =========================
    # 3. 提取原始评分 / 排名 / 人气
    # =========================
    out["bgm_score_raw"] = to_numeric_clean(df[bgm_score_col]) if bgm_score_col else np.nan
    out["bgm_rank_raw"] = to_numeric_clean(df[bgm_rank_col]) if bgm_rank_col else np.nan
    out["bgm_votes_raw"] = to_numeric_clean(df[bgm_votes_col]) if bgm_votes_col else np.nan

    out["ank_score_raw"] = to_numeric_clean(df[ank_score_col]) if ank_score_col else np.nan
    out["ank_rank_raw"] = to_numeric_clean(df[ank_rank_col]) if ank_rank_col else np.nan
    out["ank_votes_raw"] = to_numeric_clean(df[ank_votes_col]) if ank_votes_col else np.nan

    out["mal_score_raw"] = to_numeric_clean(df[mal_score_col]) if mal_score_col else np.nan
    out["mal_rank_raw"] = to_numeric_clean(df[mal_rank_col]) if mal_rank_col else np.nan
    out["mal_votes_raw"] = to_numeric_clean(df[mal_votes_col]) if mal_votes_col else np.nan
    out["mal_popularity_raw"] = to_numeric_clean(df[mal_popularity_col]) if mal_popularity_col else np.nan

    # =========================
    # 4. 做 Z-Score 标准化
    # =========================
    out["bgm_score_z"] = zscore_clip(out["bgm_score_raw"])
    out["ank_score_z"] = zscore_clip(out["ank_score_raw"])
    out["mal_score_z"] = zscore_clip(out["mal_score_raw"])

    # =========================
    # 5. 做 votes / members 归一化
    #    先 log1p 再 minmax
    # =========================
    out["bgm_vote_signal"] = minmax_scale(np.log1p(out["bgm_votes_raw"].fillna(0)))
    out["ank_vote_signal"] = minmax_scale(np.log1p(out["ank_votes_raw"].fillna(0)))
    out["mal_vote_signal"] = minmax_scale(np.log1p(out["mal_votes_raw"].fillna(0)))

    # =========================
    # 6. 排名信号（越靠前越好）
    # =========================
    out["bgm_rank_signal"] = inverse_rank_score(out["bgm_rank_raw"])
    out["ank_rank_signal"] = inverse_rank_score(out["ank_rank_raw"])
    out["mal_rank_signal"] = inverse_rank_score(out["mal_rank_raw"])

    # MAL popularity 也是辅助信号，排名越小越热门
    if mal_popularity_col:
        out["mal_popularity_signal"] = inverse_rank_score(out["mal_popularity_raw"])
    else:
        out["mal_popularity_signal"] = 0.0

    # =========================
    # 7. 站点覆盖度
    # =========================
    out["bgm_available"] = out["bgm_score_raw"].notna().astype(int)
    out["ank_available"] = out["ank_score_raw"].notna().astype(int)
    out["mal_available"] = out["mal_score_raw"].notna().astype(int)

    out["site_coverage_count"] = (
        out["bgm_available"] +
        out["ank_available"] +
        out["mal_available"]
    )
    out["site_coverage_ratio"] = out["site_coverage_count"] / 3.0

    # =========================
    # 8. 站点权重
    #    权重由可用性 + vote_signal 决定
    # =========================
    out["bgm_weight"] = out["bgm_available"] * (0.35 + 0.65 * out["bgm_vote_signal"])
    out["ank_weight"] = out["ank_available"] * (0.35 + 0.65 * out["ank_vote_signal"])
    out["mal_weight"] = out["mal_available"] * (0.35 + 0.65 * out["mal_vote_signal"])

    # =========================
    # 9. 跨站统一质量分（基于 Z-Score 加权）
    # =========================
    weighted_z_mean = []
    weighted_z_std = []

    for _, row in out.iterrows():
        vals = [
            row["bgm_score_z"],
            row["ank_score_z"],
            row["mal_score_z"]
        ]
        w = [
            row["bgm_weight"],
            row["ank_weight"],
            row["mal_weight"]
        ]
        weighted_z_mean.append(weighted_mean_with_nan(vals, w))
        weighted_z_std.append(weighted_std_with_nan(vals, w))

    out["cross_site_score_z_mean"] = weighted_z_mean
    out["cross_site_score_z_std"] = weighted_z_std

    # 映射到 0~1，便于后续推荐使用
    out["cross_site_score_norm"] = minmax_scale(out["cross_site_score_z_mean"])

    # =========================
    # 10. 置信度
    #     覆盖度 + 评价人数 + 一致性
    # =========================
    out["vote_signal_mean"] = (
        out[["bgm_vote_signal", "ank_vote_signal", "mal_vote_signal"]]
        .fillna(0)
        .mean(axis=1)
    )

    # 一致性：三站分数越接近越稳定
    std_scaled = minmax_scale(out["cross_site_score_z_std"].fillna(0))
    out["score_agreement"] = 1 - std_scaled

    out["quality_confidence"] = (
        0.40 * out["site_coverage_ratio"] +
        0.40 * out["vote_signal_mean"] +
        0.20 * out["score_agreement"]
    )

    # =========================
    # 11. 可解释辅助列
    # =========================
    # 一个简单综合质量分：质量 × 置信度
    out["quality_score"] = (
        0.70 * out["cross_site_score_norm"].fillna(0) +
        0.30 * out["quality_confidence"].fillna(0)
    )

    # 各站综合 signal，后面也可做特征
    out["bgm_site_signal"] = (
        0.60 * out["bgm_rank_signal"].fillna(0) +
        0.40 * out["bgm_vote_signal"].fillna(0)
    )
    out["ank_site_signal"] = (
        0.60 * out["ank_rank_signal"].fillna(0) +
        0.40 * out["ank_vote_signal"].fillna(0)
    )
    out["mal_site_signal"] = (
        0.45 * out["mal_rank_signal"].fillna(0) +
        0.35 * out["mal_vote_signal"].fillna(0) +
        0.20 * out["mal_popularity_signal"].fillna(0)
    )

    # 排序输出
    sort_cols = ["quality_score", "cross_site_score_norm", "quality_confidence"]
    out = out.sort_values(sort_cols, ascending=False).reset_index(drop=True)

    # 去重
    out = out.drop_duplicates(subset=["anime_uid"], keep="first").reset_index(drop=True)

    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out):,}")

    preview_cols = [
        "anime_uid",
        "title_display",
        "bgm_score_raw", "ank_score_raw", "mal_score_raw",
        "bgm_score_z", "ank_score_z", "mal_score_z",
        "site_coverage_count",
        "cross_site_score_z_mean",
        "cross_site_score_z_std",
        "cross_site_score_norm",
        "quality_confidence",
        "quality_score"
    ]
    preview_cols = [c for c in preview_cols if c in out.columns]

    print("\n前5行预览：")
    print(out[preview_cols].head(5).to_string(index=False))

    print("\n非空率检查：")
    for col in ["bgm_score_raw", "ank_score_raw", "mal_score_raw"]:
        if col in out.columns:
            non_null_ratio = out[col].notna().mean()
            print(f"{col}: {non_null_ratio:.4f}")


if __name__ == "__main__":
    main()