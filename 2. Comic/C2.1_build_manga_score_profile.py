import os
import numpy as np
import pandas as pd


# =========================
# 1. 路径
# =========================
INPUT_PATH = r"manga_base_profile.csv"
OUTPUT_PATH = r"manga_score_profile.csv"


# =========================
# 2. 工具函数
# =========================
def safe_float(x, default=0.0):
    try:
        if pd.isna(x) or x == "":
            return default
        return float(x)
    except Exception:
        return default


def safe_int(x, default=0):
    try:
        if pd.isna(x) or x == "":
            return default
        return int(float(x))
    except Exception:
        return default


def normalize_log_signal(series: pd.Series) -> pd.Series:
    s = series.fillna(0).astype(float).clip(lower=0)
    s = np.log1p(s)
    if s.max() == s.min():
        return pd.Series([0.0] * len(s), index=series.index)
    return (s - s.min()) / (s.max() - s.min())


def normalize_score_z(series: pd.Series) -> pd.Series:
    s = series.fillna(np.nan).astype(float)
    mean = s.mean()
    std = s.std(ddof=0)
    if pd.isna(std) or std == 0:
        return pd.Series([0.0] * len(s), index=series.index)
    return (s - mean) / std


def normalize_rank_signal(series: pd.Series) -> pd.Series:
    """
    rank 越小越好，转成 0~1，越大越好
    """
    s = series.copy().astype(float)
    s = s.replace(0, np.nan)
    mask = s.notna()

    out = pd.Series([0.0] * len(series), index=series.index, dtype=float)
    if mask.sum() == 0:
        return out

    valid = s[mask]
    inv = 1.0 / valid
    if inv.max() == inv.min():
        out.loc[mask] = 1.0
    else:
        out.loc[mask] = (inv - inv.min()) / (inv.max() - inv.min())
    return out


def normalize_popularity_signal(series: pd.Series) -> pd.Series:
    """
    MAL popularity 越小越热门，因此也是反向 rank
    """
    return normalize_rank_signal(series)


def score_agreement(*cols):
    """
    分站 z-score 一致性：std 越小越一致
    """
    arr = np.vstack(cols).T
    out = []
    for row in arr:
        vals = [v for v in row if not pd.isna(v)]
        if len(vals) <= 1:
            out.append(0.5)
        else:
            std = np.std(vals)
            out.append(1.0 / (1.0 + std))
    return pd.Series(out)


# =========================
# 3. 主流程
# =========================
def main():
    print("========== 开始构建 manga_score_profile.csv ==========")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_PATH}")

    df = pd.read_csv(INPUT_PATH, low_memory=False)
    print(f"输入底表行数: {len(df):,}")

    out = pd.DataFrame()
    out["manga_uid"] = df["manga_uid"].astype(str).str.strip()
    out["title_display"] = df["title_display"].astype(str).fillna("")

    # 保留站点主键
    for c in ["bgm_id", "mal_id", "cs_id"]:
        if c in df.columns:
            out[c] = df[c]

    # =========================
    # 4. 原始分数字段
    # =========================
    score_cols = [
        "bgm_score", "bgm_vote_count", "bgm_rank",
        "mal_score", "mal_vote_count", "mal_ranked", "mal_popularity", "mal_members", "mal_favorited",
        "cs_rating", "cs_points", "cs_vote_count",
        "bgm_behavior_total", "site_coverage_count", "site_coverage_ratio"
    ]

    for c in score_cols:
        if c in df.columns:
            out[c] = df[c].apply(safe_float)
        else:
            out[c] = 0.0

    # =========================
    # 5. 分站 z-score
    # =========================
    out["bgm_score_z"] = normalize_score_z(out["bgm_score"])
    out["mal_score_z"] = normalize_score_z(out["mal_score"])
    out["cs_score_z"] = normalize_score_z(out["cs_rating"])

    # =========================
    # 6. 投票 / 热度 / 收藏信号
    # =========================
    out["bgm_vote_signal"] = normalize_log_signal(out["bgm_vote_count"])
    out["mal_vote_signal"] = normalize_log_signal(out["mal_vote_count"])
    out["cs_vote_signal"] = normalize_log_signal(out["cs_vote_count"])

    out["mal_member_signal"] = normalize_log_signal(out["mal_members"])
    out["mal_favorited_signal"] = normalize_log_signal(out["mal_favorited"])
    out["bgm_behavior_signal"] = normalize_log_signal(out["bgm_behavior_total"])
    out["cs_points_signal"] = normalize_log_signal(out["cs_points"])

    # =========================
    # 7. 排名信号
    # =========================
    out["bgm_rank_signal"] = normalize_rank_signal(out["bgm_rank"])
    out["mal_rank_signal"] = normalize_rank_signal(out["mal_ranked"])
    out["mal_popularity_signal"] = normalize_popularity_signal(out["mal_popularity"])

    # =========================
    # 8. 是否可用
    # =========================
    out["bgm_available"] = ((out["bgm_score"] > 0) | (out["bgm_vote_count"] > 0)).astype(int)
    out["mal_available"] = ((out["mal_score"] > 0) | (out["mal_vote_count"] > 0)).astype(int)
    out["cs_available"] = ((out["cs_rating"] > 0) | (out["cs_vote_count"] > 0)).astype(int)

    # =========================
    # 9. 分站权重
    # =========================
    # 站点自身的“可信度”由投票量 + 热度决定
    out["bgm_site_weight_raw"] = (
        0.55 * out["bgm_vote_signal"] +
        0.25 * out["bgm_rank_signal"] +
        0.20 * out["bgm_behavior_signal"]
    ) * out["bgm_available"]

    out["mal_site_weight_raw"] = (
        0.40 * out["mal_vote_signal"] +
        0.20 * out["mal_rank_signal"] +
        0.20 * out["mal_popularity_signal"] +
        0.20 * out["mal_favorited_signal"]
    ) * out["mal_available"]

    out["cs_site_weight_raw"] = (
        0.50 * out["cs_vote_signal"] +
        0.30 * out["cs_points_signal"] +
        0.20 * normalize_score_z(out["cs_rating"]).fillna(0)
    ) * out["cs_available"]

    raw_sum = (
        out["bgm_site_weight_raw"] +
        out["mal_site_weight_raw"] +
        out["cs_site_weight_raw"]
    )

    out["bgm_weight"] = np.where(raw_sum > 0, out["bgm_site_weight_raw"] / raw_sum, 0.0)
    out["mal_weight"] = np.where(raw_sum > 0, out["mal_site_weight_raw"] / raw_sum, 0.0)
    out["cs_weight"] = np.where(raw_sum > 0, out["cs_site_weight_raw"] / raw_sum, 0.0)

    # =========================
    # 10. 跨站质量融合
    # =========================
    out["cross_site_score_z_mean"] = (
        out["bgm_score_z"].fillna(0) * out["bgm_weight"] +
        out["mal_score_z"].fillna(0) * out["mal_weight"] +
        out["cs_score_z"].fillna(0) * out["cs_weight"]
    )

    out["cross_site_score_z_std"] = score_agreement(
        out["bgm_score_z"].replace(0, np.nan),
        out["mal_score_z"].replace(0, np.nan),
        out["cs_score_z"].replace(0, np.nan)
    )

    # 压到 0~1
    zmin = out["cross_site_score_z_mean"].min()
    zmax = out["cross_site_score_z_mean"].max()
    if zmax == zmin:
        out["cross_site_score_norm"] = 0.0
    else:
        out["cross_site_score_norm"] = (
            out["cross_site_score_z_mean"] - zmin
        ) / (zmax - zmin)

    # =========================
    # 11. 综合投票/热度信号
    # =========================
    out["vote_signal_mean"] = (
        0.25 * out["bgm_vote_signal"] +
        0.25 * out["mal_vote_signal"] +
        0.15 * out["cs_vote_signal"] +
        0.15 * out["mal_favorited_signal"] +
        0.10 * out["mal_member_signal"] +
        0.10 * out["bgm_behavior_signal"]
    )

    # 分数一致性
    out["score_agreement"] = out["cross_site_score_z_std"]

    # 站点覆盖与可信度
    out["quality_confidence"] = (
        0.45 * out["site_coverage_ratio"] +
        0.35 * out["vote_signal_mean"] +
        0.20 * out["score_agreement"]
    )

    # =========================
    # 12. 最终质量分
    # =========================
    out["quality_score"] = (
        0.55 * out["cross_site_score_norm"] +
        0.25 * out["vote_signal_mean"] +
        0.20 * out["quality_confidence"]
    )

    # =========================
    # 13. 站点信号汇总（便于前端或 debug）
    # =========================
    out["bgm_site_signal"] = (
        0.45 * out["bgm_vote_signal"] +
        0.25 * out["bgm_rank_signal"] +
        0.30 * out["bgm_behavior_signal"]
    )

    out["mal_site_signal"] = (
        0.30 * out["mal_vote_signal"] +
        0.25 * out["mal_rank_signal"] +
        0.20 * out["mal_popularity_signal"] +
        0.15 * out["mal_favorited_signal"] +
        0.10 * out["mal_member_signal"]
    )

    out["cs_site_signal"] = (
        0.40 * out["cs_vote_signal"] +
        0.35 * out["cs_points_signal"] +
        0.25 * out["cs_available"]
    )

    # =========================
    # 14. 输出
    # =========================
    preview_cols = [
        "manga_uid",
        "title_display",
        "bgm_score",
        "mal_score",
        "cs_rating",
        "bgm_score_z",
        "mal_score_z",
        "cs_score_z",
        "vote_signal_mean",
        "score_agreement",
        "quality_confidence",
        "quality_score",
        "site_coverage_count",
        "bgm_weight",
        "mal_weight",
        "cs_weight"
    ]

    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out):,}")
    print(f"质量分 > 0.7 的条目数: {(out['quality_score'] > 0.7).sum():,}")
    print(f"三站都可用的条目数: {((out['bgm_available'] + out['mal_available'] + out['cs_available']) == 3).sum():,}")

    print("\n前5行预览：")
    print(out[preview_cols].head(5).to_string(index=False))


if __name__ == "__main__":
    main()