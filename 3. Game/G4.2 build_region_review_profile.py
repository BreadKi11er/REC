import os
import json
import numpy as np
import pandas as pd
from collections import Counter, defaultdict
from tqdm import tqdm


INPUT_PATH = r"review_nlp_features_v3.csv"
OUTPUT_PATH = r"region_review_profile_v4.csv"

# 仅用于方面统计输出时控制列顺序
ALL_ASPECTS = [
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


def safe_json_loads(x, default):
    if pd.isna(x) or x == "":
        return default
    try:
        return json.loads(x)
    except Exception:
        return default


def mean_or_zero(vals):
    if not vals:
        return 0.0
    return float(np.mean(vals))


def build_group_profile(group: pd.DataFrame):
    """
    对单个 app_id + region 的评论组做聚合
    """
    review_count = len(group)

    pos_cnt = int((group["sentiment_label"] == "positive").sum())
    neu_cnt = int((group["sentiment_label"] == "neutral").sum())
    neg_cnt = int((group["sentiment_label"] == "negative").sum())

    avg_sentiment = float(group["sentiment_score"].mean()) if review_count > 0 else 0.0
    pos_ratio = pos_cnt / review_count if review_count > 0 else 0.0
    neg_ratio = neg_cnt / review_count if review_count > 0 else 0.0
    neu_ratio = neu_cnt / review_count if review_count > 0 else 0.0

    if "vote_sentiment_consistency" in group.columns:
        consistency_vals = group["vote_sentiment_consistency"].dropna().tolist()
        vote_sentiment_consistency = mean_or_zero(consistency_vals)
    else:
        vote_sentiment_consistency = 0.0

    # 聚合 aspect sentiment
    aspect_scores = defaultdict(list)
    aspect_positive_scores = defaultdict(list)
    aspect_negative_scores = defaultdict(list)
    aspect_mention_count = Counter()

    keyword_counter = Counter()

    for _, row in group.iterrows():
        aspect_json = safe_json_loads(row.get("aspect_sentiment_json", ""), {})
        keyword_hits = safe_json_loads(row.get("keyword_hits", ""), [])

        for aspect, score in aspect_json.items():
            score = float(score)
            aspect_scores[aspect].append(score)
            aspect_mention_count[aspect] += 1

            if score > 0:
                aspect_positive_scores[aspect].append(score)
            elif score < 0:
                aspect_negative_scores[aspect].append(score)

        for item in keyword_hits:
            aspect = item.get("aspect", "")
            kws = item.get("keywords", [])
            for kw in kws:
                keyword_counter[(aspect, kw)] += 1

    row_out = {
        "app_id": group["app_id"].iloc[0],
        "region": group["region"].iloc[0],
        "review_count": review_count,
        "positive_count": pos_cnt,
        "neutral_count": neu_cnt,
        "negative_count": neg_cnt,
        "avg_sentiment_score": avg_sentiment,
        "positive_ratio": pos_ratio,
        "neutral_ratio": neu_ratio,
        "negative_ratio": neg_ratio,
        "vote_sentiment_consistency": vote_sentiment_consistency,
    }

    # 每个方面展开成列
    for aspect in ALL_ASPECTS:
        scores = aspect_scores.get(aspect, [])
        pos_scores = aspect_positive_scores.get(aspect, [])
        neg_scores = aspect_negative_scores.get(aspect, [])

        row_out[f"{aspect}_mention_count"] = int(aspect_mention_count.get(aspect, 0))
        row_out[f"{aspect}_mention_ratio"] = (
            aspect_mention_count.get(aspect, 0) / review_count if review_count > 0 else 0.0
        )
        row_out[f"{aspect}_avg_sentiment"] = mean_or_zero(scores)
        row_out[f"{aspect}_positive_strength"] = mean_or_zero(pos_scores)
        row_out[f"{aspect}_negative_strength"] = mean_or_zero(neg_scores)

    # top aspects
    top_aspects = [
        {
            "aspect": aspect,
            "mention_count": int(cnt),
            "avg_sentiment": round(mean_or_zero(aspect_scores.get(aspect, [])), 4)
        }
        for aspect, cnt in aspect_mention_count.most_common(8)
    ]
    row_out["top_aspects_json"] = json.dumps(top_aspects, ensure_ascii=False)

    # top keywords
    top_keywords = [
        {
            "aspect": aspect,
            "keyword": kw,
            "count": int(cnt)
        }
        for (aspect, kw), cnt in keyword_counter.most_common(15)
    ]
    row_out["top_keywords_json"] = json.dumps(top_keywords, ensure_ascii=False)

    # 一个紧凑版 aspect 向量，方便后面推荐读取
    compact_aspect_vector = {
        aspect: round(mean_or_zero(aspect_scores.get(aspect, [])), 4)
        for aspect in ALL_ASPECTS
        if aspect_mention_count.get(aspect, 0) > 0
    }
    row_out["aspect_vector_json"] = json.dumps(compact_aspect_vector, ensure_ascii=False)

    return row_out


def main():
    print("========== 开始构建 region_review_profile_v2.csv ==========")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_PATH}")

    df = pd.read_csv(INPUT_PATH, low_memory=False)
    df["app_id"] = normalize_app_id(df["app_id"])
    df["region"] = df["region"].astype(str).str.lower().str.strip()

    # 只保留三地区
    df = df[df["region"].isin(["cn", "jp", "en"])].copy()

    print(f"输入评论记录数: {len(df):,}")
    print(f"涉及游戏数: {df['app_id'].nunique():,}")

    grouped = list(df.groupby(["app_id", "region"], sort=False))
    print(f"待聚合 group 数: {len(grouped):,}")

    rows = []
    for (_, _), group in tqdm(grouped, total=len(grouped), desc="聚合地区评论画像"):
        rows.append(build_group_profile(group))

    out_df = pd.DataFrame(rows)

    # 再做一层“每个 app 的跨地区差值”
    # 例如同一游戏在 cn/jp/en 的 story_avg_sentiment 哪个更高
    base_delta_cols = (
        ["avg_sentiment_score", "positive_ratio", "negative_ratio"] +
        [f"{a}_avg_sentiment" for a in ALL_ASPECTS] +
        [f"{a}_mention_ratio" for a in ALL_ASPECTS]
    )

    for col in base_delta_cols:
        if col not in out_df.columns:
            continue

        out_df[f"{col}_region_delta"] = 0.0

    # 逐 app 计算 region_delta
    for app_id, sub in out_df.groupby("app_id"):
        idxs = sub.index.tolist()
        for col in base_delta_cols:
            if col not in out_df.columns:
                continue
            vals = out_df.loc[idxs, col].astype(float)
            mean_val = vals.mean()
            out_df.loc[idxs, f"{col}_region_delta"] = vals - mean_val

    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out_df):,}")

    print("\n前5行预览：")
    preview_cols = [
        "app_id", "region", "review_count",
        "avg_sentiment_score", "positive_ratio", "negative_ratio",
        "puzzle_mention_ratio", "story_mention_ratio", "co_op_mention_ratio",
        "puzzle_avg_sentiment", "story_avg_sentiment", "co_op_avg_sentiment",
        "top_aspects_json"
    ]
    preview_cols = [c for c in preview_cols if c in out_df.columns]
    print(out_df[preview_cols].head(5).to_string(index=False))


if __name__ == "__main__":
    main()