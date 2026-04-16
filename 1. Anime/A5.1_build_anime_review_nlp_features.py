import os
import re
import json
import math
import html
import jieba
import numpy as np
import pandas as pd

from tqdm import tqdm
from nltk.sentiment import SentimentIntensityAnalyzer

# 第一次运行前如未下载：
# import nltk
# nltk.download("vader_lexicon")

# =========================
# 1. 路径
# =========================
MASTER_PATH = r"BGM&MAL&ANK_Anime_Final.csv"
BANGUMI_REVIEW_PATH = r"bangumi_reviews.csv"
MAL_REVIEW_PATH = r"mal_anime_reviews.csv"
ANIKORE_REVIEW_PATH = r"anikore_reviews_final.csv"

OUTPUT_PATH = r"anime_review_nlp_features.csv"

# =========================
# 2. 运行模式
# =========================
TEST_MODE = True
STRATIFIED_TEST_MODE = True
MAX_SAMPLES_PER_ANIME_SITE = 20
TEST_SAMPLE_SIZE = 8000
RANDOM_SEED = 42

# =========================
# 3. 动画专用 aspect 词典
# =========================
ASPECT_KEYWORDS = {
    "story": [
        "story", "plot", "narrative", "writing", "script", "剧情", "故事", "叙事", "脚本",
        "物語", "シナリオ", "ストーリー", "脚本"
    ],
    "character": [
        "character", "cast", "development", "人设", "角色", "人物", "角色塑造",
        "キャラ", "キャラクター", "人物"
    ],
    "art": [
        "art", "visual", "animation", "graphics", "作画", "画风", "美术", "镜头", "分镜",
        "映像", "作画", "ビジュアル", "演出"
    ],
    "voice": [
        "voice", "voice acting", "va", "dub", "声优", "配音", "演技",
        "声優", "ボイス", "演技"
    ],
    "music": [
        "music", "soundtrack", "ost", "bgm", "op", "ed", "配乐", "音乐", "片头", "片尾",
        "音楽", "主題歌", "bgm"
    ],
    "pacing": [
        "pacing", "slow", "fast", "drag", "拖沓", "节奏", "太慢", "太快",
        "テンポ", "冗長", "だるい"
    ],
    "ending": [
        "ending", "finale", "conclusion", "结局", "收尾", "烂尾",
        "最終回", "結末", "終わり方"
    ],
    "emotion": [
        "emotional", "touching", "heartwarming", "sad", "cry", "治愈", "感动", "催泪", "致郁",
        "感動", "泣ける", "癒し", "鬱"
    ],
    "comedy": [
        "funny", "comedy", "humor", "joke", "搞笑", "欢乐", "沙雕",
        "コメディ", "ギャグ", "笑える"
    ],
    "action": [
        "action", "fight", "battle", "combat", "sakuga", "战斗", "打戏", "热血",
        "アクション", "戦闘", "バトル"
    ],
    "romance": [
        "romance", "love", "ship", "couple", "恋爱", "糖", "cp",
        "恋愛", "カップル", "ラブコメ"
    ],
    "adaptation": [
        "adaptation", "faithful", "source material", "改编", "原作", "魔改", "还原",
        "原作", "改変", "アニメ化"
    ],
    "production": [
        "production", "budget", "quality", "制作", "经费", "崩", "工期", "监督",
        "制作", "予算", "クオリティ", "崩壊"
    ],
    "watchability": [
        "binge", "rewatch", "watch", "recommend", "补番", "追番", "上头", "值得看", "推荐",
        "一気見", "見やすい", "おすすめ"
    ],
    "worldbuilding": [
        "worldbuilding", "setting", "lore", "世界观", "设定", "背景",
        "世界観", "設定"
    ]
}

# =========================
# 4. 情绪词（轻量版）
# =========================
ZH_POS_WORDS = [
    "好看", "喜欢", "不错", "优秀", "神作", "精彩", "感动", "推荐", "惊艳", "上头", "好笑", "好听"
]
ZH_NEG_WORDS = [
    "无聊", "糟糕", "垃圾", "烂尾", "崩", "失望", "难看", "拖沓", "尴尬", "劝退", "平庸"
]

EN_POS_WORDS = [
    "good", "great", "excellent", "amazing", "love", "enjoy", "favorite", "beautiful", "well written"
]
EN_NEG_WORDS = [
    "bad", "boring", "terrible", "awful", "hate", "poor", "mess", "disappointing", "dragging"
]

JA_POS_WORDS = [
    "良い", "素晴らしい", "好き", "面白い", "最高", "神", "感動", "おすすめ"
]
JA_NEG_WORDS = [
    "悪い", "つまらない", "ひどい", "嫌い", "微妙", "最悪", "退屈", "残念"
]

NEGATION_WORDS = [
    "not", "no", "never", "without", "isn't", "wasn't", "don't", "didn't",
    "不", "没", "没有", "并不", "不是",
    "ない", "ぬ", "ん"
]


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def normalize_id_value(x):
    if pd.isna(x):
        return ""
    return str(x).strip().replace(".0", "").split(".")[0]


def normalize_id_series(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def clean_text(text):
    if pd.isna(text):
        return ""
    text = str(text)
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_text_lower(text):
    return clean_text(text).lower()


def detect_region(site: str):
    site = str(site).strip().lower()
    if site == "bangumi":
        return "cn"
    if site == "anikore":
        return "jp"
    if site == "mal":
        return "en"
    return "other"


def language_family_by_region(region: str):
    if region == "cn":
        return "zh"
    if region == "jp":
        return "ja"
    if region == "en":
        return "en"
    return "other"


def to_numeric_clean(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.strip()
    s = s.str.replace(",", "", regex=False)
    s = s.str.replace("，", "", regex=False)
    s = s.str.replace("#", "", regex=False)
    s = s.str.replace(r"[^\d\.\-]", "", regex=True)
    s = s.replace("", np.nan)
    return pd.to_numeric(s, errors="coerce")


def build_unified_anime_id(master_df: pd.DataFrame) -> pd.Series:
    mal_col = pick_first_existing_col(master_df, ["myanimelist_id"])
    bgm_col = pick_first_existing_col(master_df, ["bangumi_id"])
    ank_col = pick_first_existing_col(master_df, ["anikore_id"])

    unified = pd.Series([None] * len(master_df), index=master_df.index, dtype="object")

    if mal_col:
        unified = unified.fillna(normalize_id_series(master_df[mal_col]))
    if bgm_col:
        unified = unified.fillna(normalize_id_series(master_df[bgm_col]))
    if ank_col:
        unified = unified.fillna(normalize_id_series(master_df[ank_col]))

    unified = unified.fillna(pd.Series([f"row_{i}" for i in range(len(master_df))], index=master_df.index))
    return unified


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


def build_master_id_maps(master_df: pd.DataFrame):
    master_df = master_df.copy()
    master_df["anime_uid"] = build_unified_anime_id(master_df)
    master_df["title_display"] = master_df.apply(choose_best_title, axis=1)

    mal_map = {}
    bgm_map = {}
    ank_map = {}
    title_map = {}

    if "myanimelist_id" in master_df.columns:
        for _, row in master_df.iterrows():
            key = normalize_id_value(row["myanimelist_id"])
            if key:
                mal_map[key] = row["anime_uid"]

    if "bangumi_id" in master_df.columns:
        for _, row in master_df.iterrows():
            key = normalize_id_value(row["bangumi_id"])
            if key:
                bgm_map[key] = row["anime_uid"]

    if "anikore_id" in master_df.columns:
        for _, row in master_df.iterrows():
            key = normalize_id_value(row["anikore_id"])
            if key:
                ank_map[key] = row["anime_uid"]

    for _, row in master_df.iterrows():
        title_map[row["anime_uid"]] = row["title_display"]

    return mal_map, bgm_map, ank_map, title_map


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


def text_sentiment_by_region(text: str, region: str, sia: SentimentIntensityAnalyzer):
    fam = language_family_by_region(region)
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


def score_to_sentiment(raw_score, scale_hint="10"):
    """
    映射到 [-1, 1]
    """
    if pd.isna(raw_score):
        return np.nan

    x = float(raw_score)

    if scale_hint == "5":
        x = x / 5.0 * 10.0
    elif scale_hint == "100":
        x = x / 100.0 * 10.0

    # 假设统一到 10 分制，再映射到 [-1,1]
    return float(np.clip((x - 5.0) / 5.0, -1.0, 1.0))


def infer_anikore_total_score_scale(x):
    if pd.isna(x):
        return "10"
    v = float(x)
    if v > 20:
        return "100"
    if v > 5:
        return "10"
    return "5"


def infer_anikore_subscore_scale(x):
    if pd.isna(x):
        return "5"
    v = float(x)
    if v > 20:
        return "100"
    if v > 5:
        return "10"
    return "5"


def extract_keyword_hits(text: str, extra_tag_text: str = ""):
    text_l = normalize_text_lower(text + " " + extra_tag_text)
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


def compute_text_aspect_sentiment(text: str, overall_sentiment: float, extra_tag_text: str = ""):
    text_l = normalize_text_lower(text + " " + extra_tag_text)
    result = {}

    for aspect, kws in ASPECT_KEYWORDS.items():
        matched = [kw for kw in kws if kw.lower() in text_l]
        if not matched:
            continue

        local_adj = local_sentiment_adjustment(text + " " + extra_tag_text, matched)
        score = float(np.clip(0.7 * overall_sentiment + 0.3 * local_adj, -1.0, 1.0))
        result[aspect] = score

    return result


def merge_aspect_scores(base_dict, new_dict, w_base=0.5, w_new=0.5):
    out = dict(base_dict)
    for k, v in new_dict.items():
        if k in out:
            out[k] = float(np.clip(w_base * out[k] + w_new * v, -1.0, 1.0))
        else:
            out[k] = float(np.clip(v, -1.0, 1.0))
    return out


def parse_bangumi_tags(x):
    text = clean_text(x)
    if not text:
        return ""
    return text.replace("|", " ").replace(",", " ").replace("/", " ")


def parse_mal_tags(x):
    text = clean_text(x)
    if not text:
        return ""
    return text.replace("|", " ").replace(",", " ").replace("/", " ")


def build_mal_reaction_signal(row):
    positive_keys = [
        "reaction_nice", "reaction_love_it", "reaction_informative",
        "reaction_well_written", "reaction_creative"
    ]
    mixed_keys = ["reaction_funny"]
    negative_keys = ["reaction_confusing"]

    pos = sum(float(row.get(k, 0) or 0) for k in positive_keys if k in row)
    mid = sum(float(row.get(k, 0) or 0) for k in mixed_keys if k in row)
    neg = sum(float(row.get(k, 0) or 0) for k in negative_keys if k in row)

    total = pos + mid + neg
    if total <= 0:
        return np.nan

    score = (pos + 0.3 * mid - neg) / total
    return float(np.clip(score, -1.0, 1.0))


def build_token_preview(text: str, region: str, max_tokens: int = 12):
    fam = language_family_by_region(region)
    text = clean_text(text)

    if fam == "zh":
        toks = [t.strip() for t in jieba.cut(text) if t.strip()]
        toks = [t for t in toks if len(t) > 1]
        return toks[:max_tokens]

    toks = re.findall(r"[A-Za-z0-9\u3040-\u30ff\u4e00-\u9fff\-]+", text.lower())
    toks = [t for t in toks if len(t) > 1]
    return toks[:max_tokens]


def load_bangumi_reviews(bgm_map, title_map):
    if not os.path.exists(BANGUMI_REVIEW_PATH):
        print(f"[WARN] 找不到 Bangumi 评论文件，跳过: {BANGUMI_REVIEW_PATH}")
        return pd.DataFrame()

    df = pd.read_csv(BANGUMI_REVIEW_PATH, low_memory=False)

    id_col = pick_first_existing_col(df, ["subject_id_bgm", "subject_id_int"])
    user_col = pick_first_existing_col(df, ["user_id_bgm", "user_id_int"])
    rate_col = pick_first_existing_col(df, ["rate"])
    status_col = pick_first_existing_col(df, ["status"])
    comment_col = pick_first_existing_col(df, ["comment"])
    tags_col = pick_first_existing_col(df, ["tags"])

    if id_col is None:
        raise ValueError("Bangumi 评论表缺少 subject_id_bgm / subject_id_int")

    df["site"] = "bangumi"
    df["region"] = "cn"
    df["site_item_id"] = normalize_id_series(df[id_col])
    df["anime_uid"] = df["site_item_id"].map(bgm_map)
    df["user_id"] = df[user_col].astype(str) if user_col else ""
    df["raw_score"] = to_numeric_clean(df[rate_col]) if rate_col else np.nan
    df["status_raw"] = df[status_col].astype(str) if status_col else ""
    df["comment"] = df[comment_col].fillna("").astype(str).apply(clean_text) if comment_col else ""
    df["tag_text"] = df[tags_col].fillna("").astype(str).apply(parse_bangumi_tags) if tags_col else ""
    df["title_display"] = df["anime_uid"].map(title_map)

    df = df[df["anime_uid"].notna()].copy()
    return df[[
        "anime_uid", "title_display", "site", "region",
        "site_item_id", "user_id", "raw_score", "status_raw",
        "comment", "tag_text"
    ]]


def load_mal_reviews(mal_map, title_map):
    if not os.path.exists(MAL_REVIEW_PATH):
        print(f"[WARN] 找不到 MAL 评论文件，跳过: {MAL_REVIEW_PATH}")
        return pd.DataFrame()

    df = pd.read_csv(MAL_REVIEW_PATH, low_memory=False)

    id_col = pick_first_existing_col(df, ["mal_id"])
    user_col = pick_first_existing_col(df, ["username"])
    score_col = pick_first_existing_col(df, ["score"])
    status_col = pick_first_existing_col(df, ["is_preliminary"])
    comment_col = pick_first_existing_col(df, ["content"])
    tags_col = pick_first_existing_col(df, ["tags"])

    if id_col is None:
        raise ValueError("MAL 评论表缺少 mal_id")

    df["site"] = "mal"
    df["region"] = "en"
    df["site_item_id"] = normalize_id_series(df[id_col])
    df["anime_uid"] = df["site_item_id"].map(mal_map)
    df["user_id"] = df[user_col].astype(str) if user_col else ""
    df["raw_score"] = to_numeric_clean(df[score_col]) if score_col else np.nan
    df["status_raw"] = df[status_col].astype(str) if status_col else ""
    df["comment"] = df[comment_col].fillna("").astype(str).apply(clean_text) if comment_col else ""
    df["tag_text"] = df[tags_col].fillna("").astype(str).apply(parse_mal_tags) if tags_col else ""
    df["title_display"] = df["anime_uid"].map(title_map)

    # reactions
    for c in [
        "reaction_nice", "reaction_love_it", "reaction_funny",
        "reaction_confusing", "reaction_informative",
        "reaction_well_written", "reaction_creative",
        "episodes_watched"
    ]:
        if c in df.columns:
            df[c] = to_numeric_clean(df[c])
        else:
            df[c] = np.nan

    df = df[df["anime_uid"].notna()].copy()
    return df[[
        "anime_uid", "title_display", "site", "region",
        "site_item_id", "user_id", "raw_score", "status_raw",
        "comment", "tag_text",
        "reaction_nice", "reaction_love_it", "reaction_funny",
        "reaction_confusing", "reaction_informative",
        "reaction_well_written", "reaction_creative",
        "episodes_watched"
    ]]


def load_anikore_reviews(ank_map, title_map):
    if not os.path.exists(ANIKORE_REVIEW_PATH):
        print(f"[WARN] 找不到 Anikore 评论文件，跳过: {ANIKORE_REVIEW_PATH}")
        return pd.DataFrame()

    df = pd.read_csv(ANIKORE_REVIEW_PATH, low_memory=False)

    id_col = pick_first_existing_col(df, ["anime_id"])
    user_col = pick_first_existing_col(df, ["user_id", "user_name"])
    score_col = pick_first_existing_col(df, ["total_score"])
    status_col = pick_first_existing_col(df, ["status"])
    comment_col = pick_first_existing_col(df, ["content"])

    if id_col is None:
        raise ValueError("Anikore 评论表缺少 anime_id")

    df["site"] = "anikore"
    df["region"] = "jp"
    df["site_item_id"] = normalize_id_series(df[id_col])
    df["anime_uid"] = df["site_item_id"].map(ank_map)
    df["user_id"] = df[user_col].astype(str) if user_col else ""
    df["raw_score"] = to_numeric_clean(df[score_col]) if score_col else np.nan
    df["status_raw"] = df[status_col].astype(str) if status_col else ""
    df["comment"] = df[comment_col].fillna("").astype(str).apply(clean_text) if comment_col else ""
    df["tag_text"] = ""
    df["title_display"] = df["anime_uid"].map(title_map)

    for c in ["story", "art", "voice", "music", "character"]:
        if c in df.columns:
            df[c] = to_numeric_clean(df[c])
        else:
            df[c] = np.nan

    df = df[df["anime_uid"].notna()].copy()
    return df[[
        "anime_uid", "title_display", "site", "region",
        "site_item_id", "user_id", "raw_score", "status_raw",
        "comment", "tag_text",
        "story", "art", "voice", "music", "character"
    ]]


def process_one_row(row, sia):
    site = row["site"]
    region = row["region"]
    comment = clean_text(row.get("comment", ""))
    tag_text = clean_text(row.get("tag_text", ""))

    # 1) 文本情感
    text_sent = text_sentiment_by_region(comment, region, sia)

    # 2) 显式评分情感
    raw_score = row.get("raw_score", np.nan)
    score_sent = np.nan

    if site in ["bangumi", "mal"]:
        score_sent = score_to_sentiment(raw_score, scale_hint="10")
    elif site == "anikore":
        scale_hint = infer_anikore_total_score_scale(raw_score)
        score_sent = score_to_sentiment(raw_score, scale_hint=scale_hint)

    # 3) MAL reactions 信号
    reaction_sent = np.nan
    if site == "mal":
        reaction_sent = build_mal_reaction_signal(row)

    # 4) 合成 overall 情感
    parts = []
    weights = []

    if not pd.isna(text_sent):
        parts.append(text_sent)
        weights.append(0.45)

    if not pd.isna(score_sent):
        parts.append(score_sent)
        weights.append(0.35)

    if not pd.isna(reaction_sent):
        parts.append(reaction_sent)
        weights.append(0.20)

    if not parts:
        overall_sent = 0.0
    else:
        overall_sent = float(np.average(parts, weights=weights))

    overall_sent = float(np.clip(overall_sent, -1.0, 1.0))
    label = sentiment_label(overall_sent)

    # 5) 文本抽 aspect
    keyword_hits = extract_keyword_hits(comment, tag_text)
    aspect_scores = compute_text_aspect_sentiment(comment, overall_sent, tag_text)

    # 6) Anikore 五维子评分强行注入
    if site == "anikore":
        anikore_aspects = {}
        mapping = {
            "story": "story",
            "art": "art",
            "voice": "voice",
            "music": "music",
            "character": "character"
        }
        for raw_col, aspect_name in mapping.items():
            val = row.get(raw_col, np.nan)
            if not pd.isna(val):
                scale_hint = infer_anikore_subscore_scale(val)
                anikore_aspects[aspect_name] = score_to_sentiment(val, scale_hint=scale_hint)

        aspect_scores = merge_aspect_scores(aspect_scores, anikore_aspects, w_base=0.4, w_new=0.6)

    token_preview = build_token_preview(comment if comment else tag_text, region)
    matched_aspects = " | ".join(aspect_scores.keys())

    return {
        "sentiment_score": overall_sent,
        "sentiment_label": label,
        "matched_aspects": matched_aspects,
        "aspect_sentiment_json": json.dumps(aspect_scores, ensure_ascii=False),
        "keyword_hits": json.dumps(keyword_hits, ensure_ascii=False),
        "token_preview": json.dumps(token_preview, ensure_ascii=False),
        "text_sentiment_score": text_sent if not pd.isna(text_sent) else 0.0,
        "score_sentiment_score": score_sent if not pd.isna(score_sent) else 0.0,
        "reaction_sentiment_score": reaction_sent if not pd.isna(reaction_sent) else 0.0
    }


def main():
    print("========== 开始构建 anime_review_nlp_features.csv ==========")

    if not os.path.exists(MASTER_PATH):
        raise FileNotFoundError(f"找不到主表: {MASTER_PATH}")

    master_df = pd.read_csv(MASTER_PATH, low_memory=False)
    print(f"主表行数: {len(master_df):,}")

    mal_map, bgm_map, ank_map, title_map = build_master_id_maps(master_df)

    print("加载三站评论数据...")
    bgm_df = load_bangumi_reviews(bgm_map, title_map)
    mal_df = load_mal_reviews(mal_map, title_map)
    ank_df = load_anikore_reviews(ank_map, title_map)

    print(f"Bangumi 评论数: {len(bgm_df):,}")
    print(f"MAL 评论数: {len(mal_df):,}")
    print(f"Anikore 评论数: {len(ank_df):,}")

    all_df = pd.concat([bgm_df, mal_df, ank_df], ignore_index=True)

    if len(all_df) == 0:
        raise ValueError("三站评论都为空，无法构建评论 NLP 特征。")

    # 去掉 comment 和 tag 都为空的
    all_df = all_df[
        ~(
            all_df["comment"].fillna("").astype(str).str.strip().eq("") &
            all_df["tag_text"].fillna("").astype(str).str.strip().eq("")
        )
    ].copy()

    print(f"清洗后评论总数: {len(all_df):,}")
    print(f"涉及动画数: {all_df['anime_uid'].nunique():,}")

    if TEST_MODE:
        if STRATIFIED_TEST_MODE:
            sampled_parts = []
            grouped = all_df.groupby(["anime_uid", "site"], sort=False)
            for (_, _), sub in grouped:
                take_n = min(MAX_SAMPLES_PER_ANIME_SITE, len(sub))
                sampled_parts.append(sub.sample(n=take_n, random_state=RANDOM_SEED))
            all_df = pd.concat(sampled_parts, ignore_index=True)
            all_df = all_df.sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)
            print("当前为分层小样本测试模式。")
            print(f"每个 anime_uid + site 最多抽样: {MAX_SAMPLES_PER_ANIME_SITE}")
            print(f"抽样后评论数: {len(all_df):,}")
        else:
            sample_n = min(TEST_SAMPLE_SIZE, len(all_df))
            all_df = all_df.sample(n=sample_n, random_state=RANDOM_SEED).reset_index(drop=True)
            print(f"当前为全局随机小样本模式，抽样后评论数: {len(all_df):,}")
    else:
        all_df = all_df.reset_index(drop=True)
        print("当前为全量模式。")

    sia = SentimentIntensityAnalyzer()

    processed_rows = []
    for row in tqdm(all_df.to_dict(orient="records"), total=len(all_df), desc="动画评论NLP处理中"):
        processed_rows.append(process_one_row(row, sia))

    feat_df = pd.DataFrame(processed_rows)
    out_df = pd.concat([all_df.reset_index(drop=True), feat_df], axis=1)

    keep_cols = [
        "anime_uid", "title_display",
        "site", "region", "site_item_id", "user_id",
        "raw_score", "status_raw", "comment", "tag_text",
        "sentiment_score", "sentiment_label",
        "text_sentiment_score", "score_sentiment_score", "reaction_sentiment_score",
        "matched_aspects", "aspect_sentiment_json", "keyword_hits", "token_preview"
    ]
    keep_cols = [c for c in keep_cols if c in out_df.columns]
    out_df = out_df[keep_cols]

    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总记录数: {len(out_df):,}")

    print("\n情感标签分布：")
    print(out_df["sentiment_label"].value_counts(dropna=False).to_string())

    print("\n站点分布：")
    print(out_df["site"].value_counts(dropna=False).to_string())

    print("\n前5行预览：")
    print(out_df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()