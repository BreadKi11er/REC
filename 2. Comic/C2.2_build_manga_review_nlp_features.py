import os
import re
import json
import html
import math
import numpy as np
import pandas as pd

from tqdm import tqdm


# =========================
# 1. 输入输出路径
# =========================
BGM_REVIEW_PATH = r"bangumi_comic_reviews.csv"
CS_REVIEW_PATH = r"BGM&MAL&CS_CSreviews_FINAL.csv"
MAL_REVIEW_PATH = r"mal_reviews_comic.csv"
BASE_PROFILE_PATH = r"manga_base_profile.csv"

OUTPUT_PATH = r"manga_review_nlp_features.csv"

# 小样本测试模式：True 时每站最多抽 N 条
DEBUG_MODE = False
DEBUG_SAMPLE_PER_SOURCE = 3000


# =========================
# 2. 基础工具
# =========================
def clean_text(x):
    if pd.isna(x):
        return ""
    x = str(x)
    x = html.unescape(x)
    x = re.sub(r"<[^>]+>", " ", x)
    x = re.sub(r"&quot;|&amp;quot;", '"', x)
    x = re.sub(r"&amp;", "&", x)
    x = re.sub(r"[\r\n\t]+", " ", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x


def normalize_id(x):
    if pd.isna(x):
        return ""
    return str(x).strip().replace(".0", "")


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


def clip01(x):
    return max(0.0, min(1.0, x))


def clip11(x):
    return max(-1.0, min(1.0, x))


# =========================
# 3. 简易多语种情感词典
# =========================
POS_WORDS_EN = {
    "masterpiece", "amazing", "great", "excellent", "fantastic", "wonderful",
    "love", "loved", "like", "liked", "beautiful", "perfect", "awesome",
    "emotional", "smart", "interesting", "favorite", "impressive", "strong",
    "touching", "recommend", "recommended", "peak", "good", "best"
}
NEG_WORDS_EN = {
    "bad", "boring", "poor", "worst", "awful", "terrible", "mess", "weak",
    "disappointing", "disappointed", "confusing", "slow", "dragging", "waste",
    "hate", "hated", "mediocre", "generic", "annoying", "predictable", "dull"
}

POS_WORDS_CN = {
    "神作", "优秀", "好看", "精彩", "出色", "喜欢", "感动", "震撼", "推荐", "经典",
    "完美", "厉害", "不错", "上头", "治愈", "深刻", "牛", "棒", "顶", "强"
}
NEG_WORDS_CN = {
    "无聊", "烂", "难看", "拖沓", "失望", "糟糕", "垃圾", "无趣", "劝退", "崩",
    "普通", "一般", "可惜", "混乱", "看不懂", "尴尬", "俗套", "弱"
}

POS_WORDS_JP = {
    "最高", "面白い", "素晴らしい", "好き", "感動", "神", "傑作", "良い", "すごい",
    "おすすめ", "熱い", "泣ける", "上手い", "美しい", "最高傑作"
}
NEG_WORDS_JP = {
    "つまらない", "微妙", "残念", "駄作", "退屈", "ひどい", "弱い", "雑", "惜しい",
    "がっかり", "分かりにくい", "冗長", "普通"
}


# =========================
# 4. 方面词词典（漫画向）
# =========================
ASPECT_KEYWORDS = {
    "story": [
        "story", "plot", "narrative", "ending", "mystery", "剧情", "故事", "叙事", "结局", "展开",
        "ストーリー", "物語", "展開", "伏線", "結末"
    ],
    "character": [
        "character", "cast", "mc", "protagonist", "角色", "人物", "主角", "配角", "塑造",
        "キャラ", "人物", "主人公", "登場人物"
    ],
    "art": [
        "art", "artstyle", "drawing", "panel", "visual", "画风", "画工", "作画", "分镜", "画面",
        "絵", "作画", "画力", "絵柄", "コマ"
    ],
    "emotion": [
        "emotional", "feel", "touching", "tear", "感动", "催泪", "情绪", "共鸣", "虐",
        "感動", "泣ける", "エモい", "余韻"
    ],
    "pacing": [
        "pace", "pacing", "slow", "fast", "拖沓", "节奏", "过快", "过慢",
        "テンポ", "冗長", "展開が遅い"
    ],
    "worldbuilding": [
        "worldbuilding", "setting", "lore", "设定", "世界观", "背景设定",
        "世界観", "設定", "舞台"
    ],
    "theme_depth": [
        "theme", "message", "symbol", "depth", "立意", "主题", "内核", "深度", "表达",
        "テーマ", "メッセージ", "深み"
    ],
    "action": [
        "action", "fight", "battle", "combat", "战斗", "打斗", "动作", "热血",
        "バトル", "戦闘", "アクション"
    ],
    "comedy": [
        "funny", "humor", "comedy", "搞笑", "幽默", "整活",
        "ギャグ", "コメディ", "笑える"
    ],
    "romance": [
        "romance", "ship", "love", "cp", "恋爱", "感情线", "cp", "糖",
        "恋愛", "ラブ", "カップリング"
    ],
    "darkness": [
        "dark", "tragic", "violent", "gore", "黑暗", "压抑", "猎奇", "血腥", "致郁",
        "ダーク", "鬱", "グロ", "残酷"
    ],
    "readability": [
        "read", "readability", "easy to follow", "可读性", "易读", "看得懂", "阅读体验",
        "読みやすい", "読みにくい"
    ]
}


# =========================
# 5. 情感函数
# =========================
def score_text_sentiment(text, region):
    text = clean_text(text).lower()
    if not text:
        return 0.0

    if region == "cn":
        pos_words = POS_WORDS_CN
        neg_words = NEG_WORDS_CN
    elif region == "jp":
        pos_words = POS_WORDS_JP
        neg_words = NEG_WORDS_JP
    else:
        pos_words = POS_WORDS_EN
        neg_words = NEG_WORDS_EN

    pos_hits = 0
    neg_hits = 0

    for w in pos_words:
        if w.lower() in text:
            pos_hits += 1

    for w in neg_words:
        if w.lower() in text:
            neg_hits += 1

    if pos_hits == 0 and neg_hits == 0:
        return 0.0

    score = (pos_hits - neg_hits) / (pos_hits + neg_hits + 1e-6)
    return clip11(score)


def score_numeric_rating(value, source, region):
    """
    统一转到 [-1, 1]
    """
    v = safe_float(value, np.nan)
    if pd.isna(v):
        return 0.0

    # MAL: score 一般 1~10
    if source == "mal":
        norm = (v - 5.5) / 4.5
        return clip11(norm)

    # ComicSpace: rating 样例为 1~5
    if source == "cs":
        norm = (v - 3.0) / 2.0
        return clip11(norm)

    # Bangumi 用户 rate 常见 0~10；0 表示未评分
    if source == "bgm":
        if v <= 0:
            return 0.0
        norm = (v - 5.5) / 4.5
        return clip11(norm)

    return 0.0


def label_sentiment(score):
    if score >= 0.25:
        return "positive"
    if score <= -0.25:
        return "negative"
    return "neutral"


# =========================
# 6. 方面提取
# =========================
def extract_aspects(text):
    text_l = clean_text(text).lower()
    matched = []
    keyword_hits = []

    if not text_l:
        return matched, keyword_hits

    for aspect, keywords in ASPECT_KEYWORDS.items():
        hits = [kw for kw in keywords if kw.lower() in text_l]
        if hits:
            matched.append(aspect)
            keyword_hits.append({
                "aspect": aspect,
                "keywords": hits[:8]
            })

    return matched, keyword_hits


def build_aspect_sentiment(aspects, base_sentiment):
    result = {}
    for a in aspects:
        result[a] = round(base_sentiment, 4)
    return result


# =========================
# 7. 评论清洗
# =========================
def prepare_bgm_reviews(df_bgm, uid_map):
    rows = []

    # 只保留能映射到 manga_uid 的条目
    for _, row in tqdm(df_bgm.iterrows(), total=len(df_bgm), desc="清洗 Bangumi 评论"):
        subject_id = normalize_id(row.get("subject_id_bgm", "")) or normalize_id(row.get("subject_id_int", ""))
        manga_uid = uid_map.get(("bgm", subject_id), "")

        if not manga_uid:
            continue

        comment = clean_text(row.get("comment", ""))
        tags = clean_text(row.get("tags", ""))
        status = clean_text(row.get("status", ""))

        # 关键策略：
        # comment 为空时，不作为评论文本进入 NLP
        # 但保留 status / tags 信息，后面可单独做行为特征
        if not comment:
            continue

        full_text = comment
        if tags:
            full_text = f"{comment} {tags}"

        rows.append({
            "manga_uid": manga_uid,
            "source": "bgm",
            "region": "cn",
            "user_id": normalize_id(row.get("user_id_bgm", "")) or normalize_id(row.get("user_id_int", "")),
            "review_id": "",
            "raw_rating": safe_float(row.get("rate", np.nan), np.nan),
            "status": status,
            "progress": "",
            "date_text": clean_text(row.get("updated_at", "")),
            "tags_text": tags,
            "review_text": full_text,
            "source_text_only": comment
        })

    return pd.DataFrame(rows)


def prepare_cs_reviews(df_cs, uid_map):
    rows = []

    for _, row in tqdm(df_cs.iterrows(), total=len(df_cs), desc="清洗 ComicSpace 评论"):
        book_id = normalize_id(row.get("book_id", ""))
        manga_uid = uid_map.get(("cs", book_id), "")

        if not manga_uid:
            continue

        comment = clean_text(row.get("comment", ""))
        if not comment:
            continue

        progress = clean_text(row.get("progress", ""))
        full_text = comment
        if progress:
            full_text = f"{comment} {progress}"

        rows.append({
            "manga_uid": manga_uid,
            "source": "cs",
            "region": "jp",
            "user_id": normalize_id(row.get("user_id", "")),
            "review_id": "",
            "raw_rating": safe_float(row.get("rating", np.nan), np.nan),
            "status": "",
            "progress": progress,
            "date_text": clean_text(row.get("date", "")),
            "tags_text": "",
            "review_text": full_text,
            "source_text_only": comment
        })

    return pd.DataFrame(rows)


def prepare_mal_reviews(df_mal, uid_map):
    rows = []

    for _, row in tqdm(df_mal.iterrows(), total=len(df_mal), desc="清洗 MAL 评论"):
        mal_id = normalize_id(row.get("mal_id", ""))
        manga_uid = uid_map.get(("mal", mal_id), "")

        if not manga_uid:
            continue

        content = clean_text(row.get("content", ""))
        if not content:
            continue

        tags = clean_text(row.get("tags", ""))
        full_text = content
        if tags:
            full_text = f"{content} {tags}"

        rows.append({
            "manga_uid": manga_uid,
            "source": "mal",
            "region": "en",
            "user_id": normalize_id(row.get("username", "")),
            "review_id": normalize_id(row.get("review_id", "")),
            "raw_rating": safe_float(row.get("score", np.nan), np.nan),
            "status": "",
            "progress": "",
            "date_text": clean_text(row.get("date", "")),
            "tags_text": tags,
            "review_text": full_text,
            "source_text_only": content
        })

    return pd.DataFrame(rows)


# =========================
# 8. 主流程
# =========================
def main():
    print("========== 开始构建 manga_review_nlp_features.csv ==========")

    for path in [BGM_REVIEW_PATH, CS_REVIEW_PATH, MAL_REVIEW_PATH, BASE_PROFILE_PATH]:
        if not os.path.exists(path):
            raise FileNotFoundError(f"找不到文件: {path}")

    base_df = pd.read_csv(BASE_PROFILE_PATH, low_memory=False)
    bgm_df = pd.read_csv(BGM_REVIEW_PATH, low_memory=False)
    cs_df = pd.read_csv(CS_REVIEW_PATH, low_memory=False)
    mal_df = pd.read_csv(MAL_REVIEW_PATH, low_memory=False)

    print(f"底表行数: {len(base_df):,}")
    print(f"Bangumi 评论行数: {len(bgm_df):,}")
    print(f"ComicSpace 评论行数: {len(cs_df):,}")
    print(f"MAL 评论行数: {len(mal_df):,}")

    # 构造三站 ID -> manga_uid 映射
    uid_map = {}
    for _, row in base_df.iterrows():
        manga_uid = normalize_id(row.get("manga_uid", ""))
        bgm_id = normalize_id(row.get("bgm_id", ""))
        mal_id = normalize_id(row.get("mal_id", ""))
        cs_id = normalize_id(row.get("cs_id", ""))

        if manga_uid:
            if bgm_id:
                uid_map[("bgm", bgm_id)] = manga_uid
            if mal_id:
                uid_map[("mal", mal_id)] = manga_uid
            if cs_id:
                uid_map[("cs", cs_id)] = manga_uid

    bgm_clean = prepare_bgm_reviews(bgm_df, uid_map)
    cs_clean = prepare_cs_reviews(cs_df, uid_map)
    mal_clean = prepare_mal_reviews(mal_df, uid_map)

    review_df = pd.concat([bgm_clean, cs_clean, mal_clean], ignore_index=True)

    if DEBUG_MODE:
        print(f"当前为小样本测试模式，每站最多抽样 {DEBUG_SAMPLE_PER_SOURCE:,} 条")
        sampled_parts = []
        for source_name in ["bgm", "cs", "mal"]:
            part = review_df[review_df["source"] == source_name].head(DEBUG_SAMPLE_PER_SOURCE)
            sampled_parts.append(part)
        review_df = pd.concat(sampled_parts, ignore_index=True)

    print(f"\n清洗后评论总数: {len(review_df):,}")
    print(f"涉及漫画数: {review_df['manga_uid'].nunique():,}")

    # 合并标题
    title_map = dict(zip(base_df["manga_uid"].astype(str), base_df["title_display"].astype(str)))
    review_df["title_display"] = review_df["manga_uid"].astype(str).map(title_map).fillna("")

    # NLP 特征
    sentiment_scores = []
    sentiment_labels = []
    matched_aspects_all = []
    aspect_sent_json_all = []
    keyword_hits_all = []
    text_sent_scores = []
    rating_sent_scores = []
    vote_consistency_all = []

    for _, row in tqdm(review_df.iterrows(), total=len(review_df), desc="NLP处理中"):
        region = row["region"]
        source = row["source"]
        review_text = clean_text(row["review_text"])
        raw_rating = row["raw_rating"]

        text_sent = score_text_sentiment(review_text, region)
        rating_sent = score_numeric_rating(raw_rating, source, region)

        # 文本和数值评分融合
        if pd.isna(raw_rating):
            final_sent = text_sent
        elif not review_text:
            final_sent = rating_sent
        else:
            final_sent = 0.55 * text_sent + 0.45 * rating_sent

        final_sent = clip11(final_sent)

        aspects, keyword_hits = extract_aspects(review_text)
        aspect_sentiment = build_aspect_sentiment(aspects, final_sent)

        # 评分-文本一致性
        if pd.isna(raw_rating):
            consistency = 1
        else:
            consistency = 1 if abs(text_sent - rating_sent) <= 0.75 else 0

        sentiment_scores.append(round(final_sent, 4))
        sentiment_labels.append(label_sentiment(final_sent))
        matched_aspects_all.append(" | ".join(aspects))
        aspect_sent_json_all.append(json.dumps(aspect_sentiment, ensure_ascii=False))
        keyword_hits_all.append(json.dumps(keyword_hits, ensure_ascii=False))
        text_sent_scores.append(round(text_sent, 4))
        rating_sent_scores.append(round(rating_sent, 4))
        vote_consistency_all.append(consistency)

    review_df["text_sentiment_score"] = text_sent_scores
    review_df["rating_sentiment_score"] = rating_sent_scores
    review_df["sentiment_score"] = sentiment_scores
    review_df["sentiment_label"] = sentiment_labels
    review_df["matched_aspects"] = matched_aspects_all
    review_df["aspect_sentiment_json"] = aspect_sent_json_all
    review_df["keyword_hits"] = keyword_hits_all
    review_df["vote_sentiment_consistency"] = vote_consistency_all

    # 简短预览 token
    review_df["token_preview"] = review_df["review_text"].astype(str).apply(
        lambda x: json.dumps(clean_text(x).split()[:20], ensure_ascii=False)
    )

    # 输出字段顺序
    final_cols = [
        "manga_uid",
        "title_display",
        "source",
        "region",
        "user_id",
        "review_id",
        "raw_rating",
        "status",
        "progress",
        "date_text",
        "tags_text",
        "source_text_only",
        "review_text",
        "text_sentiment_score",
        "rating_sentiment_score",
        "sentiment_score",
        "sentiment_label",
        "matched_aspects",
        "aspect_sentiment_json",
        "keyword_hits",
        "token_preview",
        "vote_sentiment_consistency"
    ]

    review_df = review_df[final_cols]
    review_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总记录数: {len(review_df):,}")
    print(f"涉及漫画数: {review_df['manga_uid'].nunique():,}")

    print("\n评论来源分布：")
    print(review_df["source"].value_counts(dropna=False).to_string())

    print("\n情感标签分布：")
    print(review_df["sentiment_label"].value_counts(dropna=False).to_string())

    print("\n前5行预览：")
    print(review_df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()