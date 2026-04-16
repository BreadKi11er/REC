import os
import json
import numpy as np
import pandas as pd

from tqdm import tqdm


# =========================
# 1. 路径
# =========================
INPUT_REVIEW_FEATURES_PATH = r"manga_review_nlp_features.csv"
INPUT_BASE_PROFILE_PATH = r"manga_base_profile.csv"
OUTPUT_PATH = r"manga_region_review_profile.csv"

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
        if isinstance(obj, dict):
            return obj
        return {}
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
        if isinstance(obj, list):
            return obj
        return []
    except Exception:
        return []


def round_or_zero(x, nd=4):
    try:
        if pd.isna(x):
            return 0.0
        return round(float(x), nd)
    except Exception:
        return 0.0


# =========================
# 3. 主流程
# =========================
def main():
    print("========== 开始构建 manga_region_review_profile.csv ==========")

    if not os.path.exists(INPUT_REVIEW_FEATURES_PATH):
        raise FileNotFoundError(f"找不到文件: {INPUT_REVIEW_FEATURES_PATH}")
    if not os.path.exists(INPUT_BASE_PROFILE_PATH):
        raise FileNotFoundError(f"找不到文件: {INPUT_BASE_PROFILE_PATH}")

    review_df = pd.read_csv(INPUT_REVIEW_FEATURES_PATH, low_memory=False)
    base_df = pd.read_csv(INPUT_BASE_PROFILE_PATH, low_memory=False)

    print(f"输入评论记录数: {len(review_df):,}")
    print(f"涉及漫画数: {review_df['manga_uid'].nunique():,}")

    # 标题映射
    title_map = dict(zip(base_df["manga_uid"].astype(str), base_df["title_display"].astype(str)))

    # 预解析 JSON，减少循环内反复 loads
    review_df["aspect_sent_dict"] = review_df["aspect_sentiment_json"].apply(parse_json_dict)
    review_df["keyword_hits_list"] = review_df["keyword_hits"].apply(parse_json_list)

    groups = review_df.groupby(["manga_uid", "region"], sort=False)
    print(f"待聚合 group 数: {len(groups):,}")

    rows = []

    for (manga_uid, region), sub in tqdm(groups, total=len(groups), desc="聚合地区评论画像"):
        row = {
            "manga_uid": str(manga_uid),
            "title_display": title_map.get(str(manga_uid), ""),
            "region": str(region)
        }

        # =========================
        # 1) 基础统计
        # =========================
        review_count = len(sub)
        positive_count = int((sub["sentiment_label"] == "positive").sum())
        neutral_count = int((sub["sentiment_label"] == "neutral").sum())
        negative_count = int((sub["sentiment_label"] == "negative").sum())

        row["review_count"] = review_count
        row["positive_count"] = positive_count
        row["neutral_count"] = neutral_count
        row["negative_count"] = negative_count

        row["avg_sentiment_score"] = round_or_zero(sub["sentiment_score"].mean())
        row["positive_ratio"] = round_or_zero(positive_count / review_count if review_count else 0.0)
        row["neutral_ratio"] = round_or_zero(neutral_count / review_count if review_count else 0.0)
        row["negative_ratio"] = round_or_zero(negative_count / review_count if review_count else 0.0)

        row["raw_score_mean"] = round_or_zero(sub["raw_rating"].apply(lambda x: safe_float(x, np.nan)).dropna().mean())
        row["text_sentiment_mean"] = round_or_zero(sub["text_sentiment_score"].mean())
        row["score_sentiment_mean"] = round_or_zero(sub["rating_sentiment_score"].mean())
        row["vote_sentiment_consistency"] = round_or_zero(sub["vote_sentiment_consistency"].mean())

        # 用户数
        unique_users = sub["user_id"].astype(str).replace("", np.nan).dropna().nunique()
        row["unique_user_count"] = int(unique_users)

        # =========================
        # 2) 方面统计
        # =========================
        top_aspects = []
        keyword_counter = {}

        for aspect in ASPECTS:
            mention_count = 0
            sent_values = []

            for _, r in sub.iterrows():
                aspect_dict = r["aspect_sent_dict"]
                if aspect in aspect_dict:
                    mention_count += 1
                    sent_values.append(safe_float(aspect_dict.get(aspect, 0.0)))

            mention_ratio = mention_count / review_count if review_count else 0.0

            if sent_values:
                avg_sent = float(np.mean(sent_values))
                pos_strength = float(np.mean([max(v, 0.0) for v in sent_values]))
                neg_strength = float(np.mean([abs(min(v, 0.0)) for v in sent_values]))
            else:
                avg_sent = 0.0
                pos_strength = 0.0
                neg_strength = 0.0

            row[f"{aspect}_mention_count"] = mention_count
            row[f"{aspect}_mention_ratio"] = round_or_zero(mention_ratio)
            row[f"{aspect}_avg_sentiment"] = round_or_zero(avg_sent)
            row[f"{aspect}_positive_strength"] = round_or_zero(pos_strength)
            row[f"{aspect}_negative_strength"] = round_or_zero(neg_strength)

            if mention_count > 0:
                top_aspects.append({
                    "aspect": aspect,
                    "mention_count": mention_count,
                    "avg_sentiment": round_or_zero(avg_sent)
                })

            # keyword 统计
            for _, r in sub.iterrows():
                hits = r["keyword_hits_list"]
                if not isinstance(hits, list):
                    continue
                for item in hits:
                    if not isinstance(item, dict):
                        continue
                    if item.get("aspect", "") != aspect:
                        continue
                    kws = item.get("keywords", [])
                    if not isinstance(kws, list):
                        continue
                    for kw in kws:
                        kw = str(kw).strip()
                        if not kw:
                            continue
                        key = (aspect, kw)
                        keyword_counter[key] = keyword_counter.get(key, 0) + 1

        top_aspects = sorted(top_aspects, key=lambda x: x["mention_count"], reverse=True)[:8]
        row["top_aspects_json"] = json.dumps(top_aspects, ensure_ascii=False)

        top_keywords = []
        for (aspect, kw), cnt in sorted(keyword_counter.items(), key=lambda x: x[1], reverse=True)[:20]:
            top_keywords.append({
                "aspect": aspect,
                "keyword": kw,
                "count": cnt
            })
        row["top_keywords_json"] = json.dumps(top_keywords, ensure_ascii=False)

        aspect_vector = {}
        mention_vector = {}
        for aspect in ASPECTS:
            mr = row.get(f"{aspect}_mention_ratio", 0.0)
            av = row.get(f"{aspect}_avg_sentiment", 0.0)
            if mr > 0:
                mention_vector[aspect] = round_or_zero(mr)
                aspect_vector[aspect] = round_or_zero(av)

        row["aspect_vector_json"] = json.dumps(aspect_vector, ensure_ascii=False)
        row["mention_vector_json"] = json.dumps(mention_vector, ensure_ascii=False)

        rows.append(row)

    out_df = pd.DataFrame(rows)

    # =========================
    # 4) 计算 region delta
    # 对每部漫画，某地区值 - 该漫画跨地区均值
    # =========================
    delta_base_cols = [
        "avg_sentiment_score",
        "positive_ratio",
        "negative_ratio",
        "raw_score_mean"
    ]

    for aspect in ASPECTS:
        delta_base_cols.append(f"{aspect}_avg_sentiment")
    for aspect in ASPECTS:
        delta_base_cols.append(f"{aspect}_mention_ratio")

    for col in delta_base_cols:
        if col not in out_df.columns:
            continue

        mean_map = out_df.groupby("manga_uid")[col].mean().to_dict()
        out_df[f"{col}_region_delta"] = out_df.apply(
            lambda r: round_or_zero(safe_float(r[col]) - safe_float(mean_map.get(r["manga_uid"], 0.0))),
            axis=1
        )

    # =========================
    # 5) 输出
    # =========================
    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    preview_cols = [
        "manga_uid",
        "title_display",
        "region",
        "review_count",
        "avg_sentiment_score",
        "positive_ratio",
        "negative_ratio",
        "story_mention_ratio",
        "character_mention_ratio",
        "art_mention_ratio",
        "top_aspects_json"
    ]
    preview_cols = [c for c in preview_cols if c in out_df.columns]

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out_df):,}")
    print(f"覆盖漫画数: {out_df['manga_uid'].nunique():,}")

    print("\n前5行预览：")
    print(out_df[preview_cols].head(5).to_string(index=False))


if __name__ == "__main__":
    main()