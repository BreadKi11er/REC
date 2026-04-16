import os
import re
import json
import jieba
import numpy as np
import pandas as pd

from nltk.sentiment import SentimentIntensityAnalyzer
from tqdm import tqdm


REVIEWS_PATH = r"Steam_Reviews.csv"
OUTPUT_PATH = r"review_nlp_features.csv"

# =========================
# 运行模式
# =========================
TEST_MODE = False          # True=小样本测试；False=全量跑
TEST_SAMPLE_SIZE = 5000   # 小样本条数
RANDOM_SEED = 42

# 是否只保留三语
ONLY_3_LANGS = True

ASPECT_KEYWORDS = {
    "puzzle": [
        "puzzle", "puzzles", "logic", "riddle", "brain teaser", "谜", "解谜", "谜题", "烧脑",
        "パズル", "謎解き", "謎"
    ],
    "story": [
        "story", "plot", "narrative", "writing", "dialogue", "character", "剧情", "叙事", "文案",
        "角色", "故事", "物語", "シナリオ", "ストーリー", "会話"
    ],
    "co_op": [
        "co-op", "coop", "co op", "cooperative", "multiplayer", "teamwork", "联机", "合作", "双人",
        "多人", "協力", "マルチ", "フレンド"
    ],
    "difficulty": [
        "difficult", "hard", "challenging", "easy", "难", "太难", "困难", "简单", "挑战",
        "難しい", "高難度", "簡単"
    ],
    "atmosphere": [
        "atmosphere", "immersive", "mood", "vibe", "氛围", "沉浸", "代入感",
        "雰囲気", "没入感"
    ],
    "controls": [
        "controls", "control", "input", "movement", "操作", "手感", "按键", "控制",
        "操作性", "キー操作"
    ],
    "combat": [
        "combat", "battle", "fight", "weapon", "gunplay", "战斗", "打击感", "武器",
        "戦闘", "アクション"
    ],
    "exploration": [
        "explore", "exploration", "discover", "open world", "探索", "开放世界", "发现",
        "オープンワールド"
    ],
    "horror": [
        "horror", "scary", "terror", "creepy", "惊悚", "恐怖", "吓人",
        "ホラー", "怖い", "不気味"
    ],
    "performance": [
        "performance", "fps", "stutter", "lag", "optimization", "bug", "bugs", "崩溃",
        "卡顿", "掉帧", "优化", "クラッシュ", "最適化", "重い", "不具合"
    ],
    "price_value": [
        "price", "value", "worth", "cheap", "expensive", "性价比", "值", "不值", "便宜", "贵",
        "価格", "コスパ", "高い", "安い"
    ],
    "music": [
        "music", "soundtrack", "audio", "ost", "音乐", "配乐", "音效",
        "音楽", "サウンド", "bgm"
    ],
    "art_visual": [
        "art", "visual", "graphics", "style", "画面", "美术", "画风", "建模",
        "グラフィック", "ビジュアル", "アート"
    ],
    "replayability": [
        "replay", "replayability", "endgame", "content", "重复玩", "耐玩", "后期内容",
        "やりこみ", "リプレイ"
    ]
}

ZH_POS_WORDS = ["好玩", "喜欢", "不错", "优秀", "有趣", "精彩", "惊艳", "值得", "推荐", "神作", "棒", "爽"]
ZH_NEG_WORDS = ["无聊", "糟糕", "垃圾", "崩溃", "卡顿", "差", "失望", "讨厌", "不值", "劝退", "坐牢"]

EN_POS_WORDS = ["good", "great", "excellent", "amazing", "fun", "enjoy", "love", "best", "well-made"]
EN_NEG_WORDS = ["bad", "boring", "terrible", "awful", "worse", "worst", "annoying", "hate", "poor"]

JA_POS_WORDS = ["良い", "素晴らしい", "好き", "面白い", "最高", "良作"]
JA_NEG_WORDS = ["悪い", "つまらない", "ひどい", "嫌い", "微妙", "最悪"]

NEGATION_WORDS = [
    "not", "no", "never", "without", "isn't", "wasn't", "don't", "didn't",
    "不", "没", "没有", "并不", "不是",
    "ない", "ぬ", "ん"
]


def normalize_app_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def clean_text(text):
    if pd.isna(text):
        return ""
    text = str(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&quot;", '"').replace("&amp;", "&")
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_text_lower(text):
    return clean_text(text).lower()


def detect_region_from_language(lang: str):
    lang = str(lang).strip().lower()
    if lang == "schinese":
        return "cn"
    if lang == "japanese":
        return "jp"
    if lang == "english":
        return "en"
    return "other"


def language_family(lang: str):
    lang = str(lang).strip().lower()
    if lang == "schinese":
        return "zh"
    if lang == "japanese":
        return "ja"
    if lang == "english":
        return "en"
    return "other"


def english_sentiment_score(text: str, sia: SentimentIntensityAnalyzer):
    if not text.strip():
        return 0.0
    return float(sia.polarity_scores(text)["compound"])


def chinese_sentiment_score(text: str):
    text_l = normalize_text_lower(text)
    if not text_l:
        return 0.0
    pos = sum(1 for w in ZH_POS_WORDS if w in text_l)
    neg = sum(1 for w in ZH_NEG_WORDS if w in text_l)
    if pos == 0 and neg == 0:
        return 0.0
    return float(np.clip((pos - neg) / max(pos + neg, 1), -1.0, 1.0))


def japanese_sentiment_score(text: str):
    text_l = normalize_text_lower(text)
    if not text_l:
        return 0.0
    pos = sum(1 for w in JA_POS_WORDS if w in text_l)
    neg = sum(1 for w in JA_NEG_WORDS if w in text_l)
    if pos == 0 and neg == 0:
        return 0.0
    return float(np.clip((pos - neg) / max(pos + neg, 1), -1.0, 1.0))


def compute_sentiment(text: str, lang: str, sia: SentimentIntensityAnalyzer):
    fam = language_family(lang)
    if fam == "en":
        return english_sentiment_score(text, sia)
    if fam == "zh":
        return chinese_sentiment_score(text)
    if fam == "ja":
        return japanese_sentiment_score(text)
    return 0.0


def sentiment_label(score: float):
    if score >= 0.2:
        return "positive"
    if score <= -0.2:
        return "negative"
    return "neutral"


def extract_keyword_hits(text: str):
    text_l = normalize_text_lower(text)
    hits = []
    for aspect, kws in ASPECT_KEYWORDS.items():
        matched = [kw for kw in kws if kw.lower() in text_l]
        if matched:
            hits.append({
                "aspect": aspect,
                "keywords": list(dict.fromkeys(matched))
            })
    return hits


def has_negation_near(text: str, keyword: str, window: int = 18):
    text_l = normalize_text_lower(text)
    keyword = keyword.lower()
    idx = text_l.find(keyword)
    if idx == -1:
        return False
    left = text_l[max(0, idx - window):idx]
    return any(neg in left for neg in NEGATION_WORDS)


def local_sentiment_adjustment(text: str, matched_keywords: list):
    text_l = normalize_text_lower(text)

    pos_hit = (
        sum(1 for w in EN_POS_WORDS if w in text_l) +
        sum(1 for w in ZH_POS_WORDS if w in text_l) +
        sum(1 for w in JA_POS_WORDS if w in text_l)
    )
    neg_hit = (
        sum(1 for w in EN_NEG_WORDS if w in text_l) +
        sum(1 for w in ZH_NEG_WORDS if w in text_l) +
        sum(1 for w in JA_NEG_WORDS if w in text_l)
    )

    base = 0.0
    if pos_hit or neg_hit:
        base = (pos_hit - neg_hit) / max(pos_hit + neg_hit, 1)

    for kw in matched_keywords:
        if has_negation_near(text, kw):
            base -= 0.25

    return float(np.clip(base, -1.0, 1.0))


def compute_aspect_sentiment(text: str, overall_sentiment: float):
    text_l = normalize_text_lower(text)
    result = {}
    for aspect, kws in ASPECT_KEYWORDS.items():
        matched = [kw for kw in kws if kw.lower() in text_l]
        if not matched:
            continue
        local_adj = local_sentiment_adjustment(text, matched)
        score = float(np.clip(0.7 * overall_sentiment + 0.3 * local_adj, -1.0, 1.0))
        result[aspect] = score
    return result


def build_token_preview(text: str, lang: str, max_tokens: int = 12):
    fam = language_family(lang)
    text = clean_text(text)

    if fam == "zh":
        toks = [t.strip() for t in jieba.cut(text) if t.strip()]
        toks = [t for t in toks if len(t) > 1]
        return toks[:max_tokens]

    toks = re.findall(r"[A-Za-z0-9\u3040-\u30ff\u4e00-\u9fff\-]+", text.lower())
    toks = [t for t in toks if len(t) > 1]
    return toks[:max_tokens]


def process_row(row, sia):
    text = row["review"]
    lang = row["language"]

    region = detect_region_from_language(lang)
    s = compute_sentiment(text, lang, sia)
    s_label = sentiment_label(s)

    keyword_hits = extract_keyword_hits(text)
    aspect_sentiments = compute_aspect_sentiment(text, s)
    token_preview = build_token_preview(text, lang)

    return {
        "region": region,
        "sentiment_score": s,
        "sentiment_label": s_label,
        "keyword_hits": json.dumps(keyword_hits, ensure_ascii=False),
        "aspect_sentiment_json": json.dumps(aspect_sentiments, ensure_ascii=False),
        "token_preview": json.dumps(token_preview, ensure_ascii=False),
        "matched_aspects": " | ".join(aspect_sentiments.keys())
    }


def main():
    print("========== 开始构建 review_nlp_features.csv ==========")

    if not os.path.exists(REVIEWS_PATH):
        raise FileNotFoundError(f"找不到评论文件: {REVIEWS_PATH}")

    df = pd.read_csv(REVIEWS_PATH, low_memory=False)

    appid_col = pick_first_existing_col(df, ["app_id", "appid", "AppID"])
    lang_col = pick_first_existing_col(df, ["language", "lang"])
    review_col = pick_first_existing_col(df, ["review", "review_text", "text", "content"])
    voted_up_col = pick_first_existing_col(df, ["voted_up", "recommended", "vote"])

    if appid_col is None:
        raise ValueError("找不到 app_id/appid/AppID 列")
    if lang_col is None:
        raise ValueError("找不到 language/lang 列")
    if review_col is None:
        raise ValueError("找不到 review/review_text/text/content 列")

    df["app_id"] = normalize_app_id(df[appid_col])
    df["language"] = df[lang_col].astype(str).str.strip().str.lower()
    df["review"] = df[review_col].fillna("").astype(str).apply(clean_text)

    if voted_up_col:
        df["voted_up"] = df[voted_up_col].astype(str).str.lower().isin(["true", "1", "yes"])
    else:
        df["voted_up"] = np.nan

    if ONLY_3_LANGS:
        df = df[df["language"].isin(["schinese", "japanese", "english"])].copy()

    df = df[df["review"].str.strip() != ""].copy()

    print(f"清洗后评论数: {len(df):,}")
    print(f"涉及游戏数: {df['app_id'].nunique():,}")

    # =========================
    # 分层抽样测试：
    # 每个 app_id + language 最多抽固定条数
    # 比全局随机更适合检查单个游戏的地区画像
    # =========================
    #TEST_MODE = True
    STRATIFIED_TEST_MODE = True
    MAX_SAMPLES_PER_APP_LANG = 20  # 每个游戏-语言最多抽多少条

    if TEST_MODE:
        if STRATIFIED_TEST_MODE:
            sampled_parts = []
            grouped = df.groupby(["app_id", "language"], sort=False)

            for (_, _), sub in grouped:
                take_n = min(MAX_SAMPLES_PER_APP_LANG, len(sub))
                sampled_parts.append(sub.sample(n=take_n, random_state=RANDOM_SEED))

            df = pd.concat(sampled_parts, ignore_index=True)
            df = df.sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)

            print("当前为分层小样本测试模式。")
            print(f"每个 app_id + language 最多抽样: {MAX_SAMPLES_PER_APP_LANG}")
            print(f"抽样后评论数: {len(df):,}")
            print(f"抽样后游戏数: {df['app_id'].nunique():,}")
        else:
            sample_n = min(TEST_SAMPLE_SIZE, len(df))
            df = df.sample(n=sample_n, random_state=RANDOM_SEED).reset_index(drop=True)
            print(f"当前为全局随机小样本测试模式，抽样条数: {len(df):,}")
    else:
        df = df.reset_index(drop=True)
        print("当前为全量模式。")

    sia = SentimentIntensityAnalyzer()

    results = []
    for row in tqdm(df.to_dict(orient="records"), total=len(df), desc="NLP处理中"):
        results.append(process_row(row, sia))

    result_df = pd.DataFrame(results)
    out_df = pd.concat([df.reset_index(drop=True), result_df], axis=1)

    if "voted_up" in out_df.columns:
        def calc_consistency(row):
            if pd.isna(row["voted_up"]):
                return np.nan
            if (row["voted_up"] is True and row["sentiment_score"] >= 0) or \
               (row["voted_up"] is False and row["sentiment_score"] <= 0):
                return 1
            return 0

        out_df["vote_sentiment_consistency"] = out_df.apply(calc_consistency, axis=1)

    keep_cols = [
        "app_id",
        "language",
        "region",
        "review",
        "voted_up",
        "sentiment_score",
        "sentiment_label",
        "matched_aspects",
        "aspect_sentiment_json",
        "keyword_hits",
        "token_preview",
        "vote_sentiment_consistency"
    ]
    keep_cols = [c for c in keep_cols if c in out_df.columns]

    out_df = out_df[keep_cols]
    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总记录数: {len(out_df):,}")

    print("\n情感标签分布：")
    print(out_df["sentiment_label"].value_counts(dropna=False).to_string())

    print("\n前5行预览：")
    print(out_df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()