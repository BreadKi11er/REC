import json
import math
import os
import re
import time
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

try:
    import jieba
    HAS_JIEBA = True
except Exception:
    HAS_JIEBA = False


# ============================================================
# G4.1.2 mine_multilingual_term_candidates.py
# 目标：
# 1) 从 review_nlp_features_v2.csv 中自动挖掘中/日/英候选术语
# 2) 输出三语候选词表，供人工扩充 aspect 词典
# 3) 输出 aspect_lexicon_candidates.csv，便于直接筛词
# 4) 显示进度条 / 已耗时 / 速度 / ETA
#
# 输入：
# - review_nlp_features_v2.csv   （优先）
#   若没有，也可直接改成 review_nlp_features.csv
#
# 输出：
# - G4.1.2_term_candidates_cn.csv
# - G4.1.2_term_candidates_jp.csv
# - G4.1.2_term_candidates_en.csv
# - G4.1.2_aspect_lexicon_candidates.csv
# - G4.1.2_term_mining_report.md
# ============================================================

INPUT_PATH = r"review_nlp_features_v2.csv"

OUTPUT_CN = r"G4.1.2_term_candidates_cn.csv"
OUTPUT_JP = r"G4.1.2_term_candidates_jp.csv"
OUTPUT_EN = r"G4.1.2_term_candidates_en.csv"
OUTPUT_ASPECT = r"G4.1.2_aspect_lexicon_candidates.csv"
OUTPUT_REPORT = r"G4.1.2_term_mining_report.md"

# 是否只使用 keep_for_profile == 1 的评论
USE_KEEP_FOR_PROFILE_ONLY = True

# 如果存在 review_quality_score，低于此值的评论不参与术语挖掘
MIN_QUALITY_SCORE = 0.45

# 测试模式
TEST_MODE = False
TEST_MAX_ROWS = 200000
RANDOM_SEED = 42

# 分块大小
CHUNK_SIZE = 50000

# 进度显示
PROGRESS_EVERY_ROWS = 5000
PROGRESS_EVERY_SECONDS = 1.2

# 每种语言导出多少条候选术语
TOP_N_PER_LANG = 3000

# 每个 aspect + language 导出多少条候选
TOP_N_PER_ASPECT_LANG = 300

# 最小文档频次门槛
MIN_DF_BY_LANG = {
    "schinese": 20,
    "japanese": 15,
    "english": 25,
}

# 词长限制
MIN_LEN_BY_LANG = {
    "schinese": 2,
    "japanese": 2,
    "english": 3,
}

MAX_LEN_BY_LANG = {
    "schinese": 18,
    "japanese": 24,
    "english": 32,
}

# 英文是否生成 bigram 候选
ENABLE_EN_BIGRAM = True

# 中文/日文是否在 token_preview 为空时回退到 review 再切词
ENABLE_FALLBACK_TOKENIZE = True

# 已知 aspect 名（与 G4.1 对齐）
KNOWN_ASPECTS = [
    "story", "combat", "exploration", "horror", "performance",
    "price_value", "music", "art_visual", "replayability",
    "controls", "co_op", "atmosphere", "difficulty", "character"
]

# 少量停用词：只用于过滤明显无意义高频词，不追求覆盖一切
STOPWORDS_EN = {
    "the", "a", "an", "and", "or", "but", "for", "with", "this", "that",
    "these", "those", "it", "its", "is", "are", "was", "were", "be",
    "been", "being", "to", "of", "in", "on", "at", "by", "from", "as",
    "i", "me", "my", "we", "our", "you", "your", "they", "them",
    "he", "she", "his", "her", "their", "not", "very", "just", "really",
    "have", "has", "had", "do", "does", "did", "can", "could", "would",
    "should", "will", "game", "games", "player", "players", "steam"
}

STOPWORDS_ZH = {
    "这个", "那个", "真的", "就是", "感觉", "还是", "如果", "因为", "所以",
    "不是", "没有", "一个", "一种", "可以", "比较", "很多", "有点",
    "我们", "你们", "他们", "自己", "然后", "但是", "而且", "游戏"
}

STOPWORDS_JA = {
    "これ", "それ", "あれ", "ここ", "そこ", "あそこ", "こと", "もの", "ため",
    "よう", "かな", "です", "ます", "した", "して", "いる", "ある", "ない",
    "なる", "れる", "られる", "する", "できる", "ゲーム"
}

# 过滤垃圾项 / 短噪声 / 符号串
NOISE_PATTERNS = [
    r"^[\W_]+$",
    r"^[0-9]+$",
    r"^(.)\1{2,}$",              # aaa / ㅋㅋㅋ / www / zzz
    r"^[a-z]{1,2}$",             # 英文太短
    r"^[ぁ-んァ-ンー]{1}$",      # 日文单字符
    r"^[\u4e00-\u9fff]{1}$",     # 中文单字
]

# 低质量评论噪声提示，用于进一步跳过
LOW_QUALITY_TEXT_PATTERNS = [
    r"尝试连接中\s*\(\d+/\d+\)",
    r"connecting\s*\(\d+/\d+\)",
    r"接続中",
    r"请奖励这条评论",
    r"give me awards",
    r"purchase button",
    r"购买按钮",
]

# ============================================================
# 工具函数
# ============================================================

def safe_json_loads(x, default):
    if pd.isna(x) or x == "":
        return default
    try:
        return json.loads(x)
    except Exception:
        return default


def normalize_text(text):
    if pd.isna(text):
        return ""
    text = str(text)
    text = text.replace("&quot;", '"').replace("&amp;", "&")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_app_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def count_file_rows(csv_path):
    total = 0
    with open(csv_path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            total += chunk.count(b"\n")
    return max(total - 1, 0)


def pretty_seconds(seconds):
    seconds = max(float(seconds), 0.0)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


class ProgressTracker:
    def __init__(self, total_rows):
        self.total_rows = max(int(total_rows), 0)
        self.start_time = time.time()
        self.last_print_time = self.start_time
        self.last_print_rows = 0
        self.processed_rows = 0

    def _bar(self, width=28):
        if self.total_rows <= 0:
            return "[" + ("=" * width) + "]"
        ratio = min(max(self.processed_rows / self.total_rows, 0.0), 1.0)
        filled = int(width * ratio)
        return "[" + ("=" * filled) + ("-" * (width - filled)) + "]"

    def maybe_print(self, force=False):
        now = time.time()
        delta_rows = self.processed_rows - self.last_print_rows
        delta_time = now - self.last_print_time

        if not force and delta_rows < PROGRESS_EVERY_ROWS and delta_time < PROGRESS_EVERY_SECONDS:
            return

        elapsed = now - self.start_time
        speed = self.processed_rows / elapsed if elapsed > 0 else 0.0

        if self.total_rows > 0:
            remaining = max(self.total_rows - self.processed_rows, 0)
            eta = remaining / speed if speed > 0 else 0.0
            pct = self.processed_rows / self.total_rows * 100.0
            msg = (
                f"\r{self._bar()} {pct:6.2f}%  "
                f"{self.processed_rows:,}/{self.total_rows:,}  "
                f"elapsed={pretty_seconds(elapsed)}  "
                f"speed={speed:,.0f} rows/s  "
                f"eta={pretty_seconds(eta)}"
            )
        else:
            msg = (
                f"\r{self._bar()} rows={self.processed_rows:,}  "
                f"elapsed={pretty_seconds(elapsed)}  "
                f"speed={speed:,.0f} rows/s"
            )
        print(msg, end="", flush=True)
        self.last_print_time = now
        self.last_print_rows = self.processed_rows

    def add(self, n=1):
        self.processed_rows += n
        self.maybe_print(force=False)

    def finish(self):
        self.maybe_print(force=True)
        print()


# ============================================================
# 语言与切词
# ============================================================

def language_family(lang: str):
    lang = str(lang).strip().lower()
    if lang == "schinese":
        return "zh"
    if lang == "japanese":
        return "ja"
    if lang == "english":
        return "en"
    return "other"


def parse_token_preview(x):
    vals = safe_json_loads(x, [])
    if not isinstance(vals, list):
        return []
    out = []
    for t in vals:
        t = normalize_text(t)
        if t:
            out.append(t)
    return out


def tokenize_fallback(text: str, lang: str):
    text = normalize_text(text)
    fam = language_family(lang)

    if fam == "en":
        toks = re.findall(r"[a-zA-Z][a-zA-Z0-9_\-']{1,}", text.lower())
        return toks

    if fam == "zh":
        if HAS_JIEBA:
            toks = [t.strip() for t in jieba.cut(text) if t.strip()]
            toks = [t for t in toks if re.search(r"[\u4e00-\u9fffA-Za-z0-9]", t)]
            return toks
        # 没有 jieba 时，退化到中文连续片段
        toks = re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9_\-']{1,}", text)
        return toks

    if fam == "ja":
        # 不依赖外部分词器时，用日文连续片段 + 英数词
        toks = re.findall(r"[\u3040-\u30ff\u4e00-\u9fffー]{2,}|[A-Za-z][A-Za-z0-9_\-']{1,}", text)
        return toks

    return []


def get_base_tokens(row):
    lang = str(row.get("language", "")).strip().lower()
    toks = parse_token_preview(row.get("token_preview", "[]"))

    # token_preview 优先，可显著减少二次分词成本
    if toks:
        return toks

    if ENABLE_FALLBACK_TOKENIZE:
        return tokenize_fallback(row.get("review", ""), lang)

    return []


# ============================================================
# 过滤与规范化
# ============================================================

def has_noise_pattern(text):
    text = normalize_text(text)
    for p in LOW_QUALITY_TEXT_PATTERNS:
        if re.search(p, text, flags=re.IGNORECASE):
            return True
    return False


def normalize_term(term, lang):
    term = normalize_text(term)

    # 英文统一小写；中日文保留原样，但去掉多余空格
    if language_family(lang) == "en":
        term = term.lower()

    term = re.sub(r"\s+", " ", term).strip(" .,;:!?，。！？、'\"`()[]{}<>|/\\")
    return term


def is_stopword(term, lang):
    fam = language_family(lang)
    t = term.lower() if fam == "en" else term

    if fam == "en":
        return t in STOPWORDS_EN
    if fam == "zh":
        return t in STOPWORDS_ZH
    if fam == "ja":
        return t in STOPWORDS_JA
    return False


def repeated_char_ratio(term):
    chars = [c for c in term if not c.isspace()]
    if not chars:
        return 1.0
    most = Counter(chars).most_common(1)[0][1]
    return most / len(chars)


def is_valid_term(term, lang):
    term = normalize_term(term, lang)
    if not term:
        return False

    min_len = MIN_LEN_BY_LANG.get(lang, 2)
    max_len = MAX_LEN_BY_LANG.get(lang, 24)

    visible_len = len([c for c in term if not c.isspace()])
    if visible_len < min_len or visible_len > max_len:
        return False

    if is_stopword(term, lang):
        return False

    for p in NOISE_PATTERNS:
        if re.fullmatch(p, term, flags=re.IGNORECASE):
            return False

    if repeated_char_ratio(term) >= 0.72 and visible_len >= 4:
        return False

    # 必须包含至少一个字母/汉字/日文字符
    if not re.search(r"[A-Za-z\u3040-\u30ff\u4e00-\u9fff]", term):
        return False

    # 过滤太泛的英文短词
    if language_family(lang) == "en" and visible_len <= 3 and term.lower() not in {"fps", "pvp", "pve"}:
        return False

    return True


def build_terms_from_tokens(tokens, lang):
    fam = language_family(lang)
    terms = []

    cleaned = []
    for tok in tokens:
        tok = normalize_term(tok, lang)
        if is_valid_term(tok, lang):
            cleaned.append(tok)

    # unigram
    terms.extend(cleaned)

    # 英文 bigram
    if fam == "en" and ENABLE_EN_BIGRAM and len(cleaned) >= 2:
        for i in range(len(cleaned) - 1):
            a = cleaned[i]
            b = cleaned[i + 1]
            # 避免两个都很泛
            if a in STOPWORDS_EN or b in STOPWORDS_EN:
                continue
            phrase = f"{a} {b}"
            if is_valid_term(phrase, lang):
                terms.append(phrase)

    # 去重但保留顺序
    seen = set()
    out = []
    for t in terms:
        if t not in seen:
            out.append(t)
            seen.add(t)
    return out


def parse_aspects(row):
    matched_aspects = str(row.get("matched_aspects", "") or "").strip()
    items = []
    if matched_aspects:
        items.extend([x.strip() for x in matched_aspects.split("|") if x.strip()])

    keyword_hits = safe_json_loads(row.get("keyword_hits", "[]"), [])
    if isinstance(keyword_hits, list):
        for item in keyword_hits:
            if isinstance(item, dict):
                aspect = str(item.get("aspect", "")).strip()
                if aspect:
                    items.append(aspect)

    items = [x for x in items if x in KNOWN_ASPECTS]
    return list(dict.fromkeys(items))


# ============================================================
# 统计容器
# ============================================================

class TermAccumulator:
    def __init__(self):
        self.tf = 0
        self.df = 0
        self.pos_df = 0
        self.neg_df = 0
        self.neu_df = 0
        self.cn_df = 0
        self.jp_df = 0
        self.en_df = 0
        self.aspect_review_df = 0
        self.aspect_counter = Counter()
        self.app_counter = Counter()

    def update_review(self, sentiment_label, region, app_id, aspects):
        self.df += 1

        s = str(sentiment_label).strip().lower()
        if s == "positive":
            self.pos_df += 1
        elif s == "negative":
            self.neg_df += 1
        else:
            self.neu_df += 1

        r = str(region).strip().lower()
        if r == "cn":
            self.cn_df += 1
        elif r == "jp":
            self.jp_df += 1
        elif r == "en":
            self.en_df += 1

        if aspects:
            self.aspect_review_df += 1
            for a in aspects:
                self.aspect_counter[a] += 1

        if app_id:
            self.app_counter[app_id] += 1


# ============================================================
# 主逻辑
# ============================================================

def select_relevant_columns(df):
    wanted = [
        "app_id", "language", "region", "review",
        "sentiment_label", "sentiment_score",
        "matched_aspects", "aspect_sentiment_json", "keyword_hits",
        "token_preview", "voted_up",
        "keep_for_profile", "review_quality_score",
        "quality_flags"
    ]
    keep = [c for c in wanted if c in df.columns]
    return df[keep].copy()


def filter_chunk(df):
    df = select_relevant_columns(df)

    if "language" not in df.columns or "review" not in df.columns:
        raise ValueError("输入文件缺少必要列：至少需要 language 和 review")

    df["language"] = df["language"].astype(str).str.strip().str.lower()
    df = df[df["language"].isin(["schinese", "japanese", "english"])].copy()

    if "region" in df.columns:
        df["region"] = df["region"].astype(str).str.strip().str.lower()

    if "app_id" in df.columns:
        df["app_id"] = normalize_app_id(df["app_id"])
    else:
        df["app_id"] = ""

    df["review"] = df["review"].fillna("").astype(str).map(normalize_text)
    df = df[df["review"].str.len() > 0].copy()

    if USE_KEEP_FOR_PROFILE_ONLY and "keep_for_profile" in df.columns:
        df = df[pd.to_numeric(df["keep_for_profile"], errors="coerce").fillna(0).astype(int) == 1].copy()

    if "review_quality_score" in df.columns:
        score = pd.to_numeric(df["review_quality_score"], errors="coerce").fillna(0.0)
        df = df[score >= MIN_QUALITY_SCORE].copy()

    # 再过滤一遍明显垃圾评论
    df = df[~df["review"].map(has_noise_pattern)].copy()

    return df


def compute_term_score(acc: TermAccumulator):
    pos_rate = acc.pos_df / max(acc.df, 1)
    neg_rate = acc.neg_df / max(acc.df, 1)
    aspect_ratio = acc.aspect_review_df / max(acc.df, 1)
    app_diversity = len(acc.app_counter)
    region_diversity = sum(int(x > 0) for x in [acc.cn_df, acc.jp_df, acc.en_df])

    # 倾向性：越偏正/偏负，绝对值越高
    sentiment_skew = pos_rate - neg_rate

    # 分数偏向：
    # - 文档频次足够
    # - 覆盖更多游戏而不是集中单一游戏
    # - 在 aspect 评论中更常见
    # - 有一定情感区分度
    score = (
        math.log1p(acc.df) *
        (1.0 + 0.35 * min(app_diversity / 8.0, 1.0)) *
        (1.0 + 0.40 * aspect_ratio) *
        (1.0 + 0.35 * abs(sentiment_skew)) *
        (1.0 + 0.10 * max(region_diversity - 1, 0))
    )
    return score


def polarity_from_rates(pos_rate, neg_rate, neutral_rate):
    if pos_rate >= max(neg_rate + 0.15, 0.60):
        return "positive_leaning"
    if neg_rate >= max(pos_rate + 0.15, 0.60):
        return "negative_leaning"
    if neutral_rate >= 0.55:
        return "neutral_leaning"
    return "mixed"


def build_dataframe_for_lang(lang, stats_dict):
    rows = []
    min_df = MIN_DF_BY_LANG.get(lang, 10)

    for term, acc in stats_dict.items():
        if acc.df < min_df:
            continue

        pos_rate = acc.pos_df / max(acc.df, 1)
        neg_rate = acc.neg_df / max(acc.df, 1)
        neutral_rate = acc.neu_df / max(acc.df, 1)
        aspect_ratio = acc.aspect_review_df / max(acc.df, 1)

        top_aspect = ""
        top_aspect_hits = 0
        top_aspect_ratio = 0.0
        if acc.aspect_counter:
            top_aspect, top_aspect_hits = acc.aspect_counter.most_common(1)[0]
            top_aspect_ratio = top_aspect_hits / max(sum(acc.aspect_counter.values()), 1)

        score = compute_term_score(acc)

        rows.append({
            "language": lang,
            "term": term,
            "df": acc.df,
            "tf": acc.tf,
            "positive_df": acc.pos_df,
            "negative_df": acc.neg_df,
            "neutral_df": acc.neu_df,
            "positive_rate": round(pos_rate, 6),
            "negative_rate": round(neg_rate, 6),
            "neutral_rate": round(neutral_rate, 6),
            "sentiment_skew": round(pos_rate - neg_rate, 6),
            "suggested_polarity": polarity_from_rates(pos_rate, neg_rate, neutral_rate),
            "aspect_review_df": acc.aspect_review_df,
            "aspect_ratio": round(aspect_ratio, 6),
            "top_aspect": top_aspect,
            "top_aspect_hits": top_aspect_hits,
            "top_aspect_ratio": round(top_aspect_ratio, 6),
            "app_coverage": len(acc.app_counter),
            "region_coverage": int(sum(int(x > 0) for x in [acc.cn_df, acc.jp_df, acc.en_df])),
            "score": round(score, 6),
        })

    if not rows:
        return pd.DataFrame(columns=[
            "language", "term", "df", "tf", "positive_df", "negative_df", "neutral_df",
            "positive_rate", "negative_rate", "neutral_rate", "sentiment_skew",
            "suggested_polarity", "aspect_review_df", "aspect_ratio", "top_aspect",
            "top_aspect_hits", "top_aspect_ratio", "app_coverage", "region_coverage", "score"
        ])

    df = pd.DataFrame(rows)
    df = df.sort_values(
        by=["score", "df", "aspect_ratio", "app_coverage"],
        ascending=[False, False, False, False]
    ).reset_index(drop=True)

    # 去掉明显重复变体：大小写或空格差异
    dedup_seen = set()
    kept_rows = []
    for _, row in df.iterrows():
        key = re.sub(r"\s+", " ", str(row["term"]).strip().lower())
        if key in dedup_seen:
            continue
        dedup_seen.add(key)
        kept_rows.append(row)

    df = pd.DataFrame(kept_rows).reset_index(drop=True)
    return df.head(TOP_N_PER_LANG).copy()


def build_aspect_candidates(df_lang):
    if df_lang.empty:
        return df_lang

    out_rows = []
    for aspect in KNOWN_ASPECTS:
        sub = df_lang[
            (df_lang["top_aspect"] == aspect) &
            (df_lang["top_aspect_ratio"] >= 0.40) &
            (df_lang["aspect_ratio"] >= 0.20)
        ].copy()

        if sub.empty:
            continue

        sub = sub.sort_values(
            by=["score", "top_aspect_hits", "df"],
            ascending=[False, False, False]
        ).head(TOP_N_PER_ASPECT_LANG)

        for _, row in sub.iterrows():
            out_rows.append({
                "language": row["language"],
                "aspect": aspect,
                "term": row["term"],
                "df": row["df"],
                "tf": row["tf"],
                "positive_rate": row["positive_rate"],
                "negative_rate": row["negative_rate"],
                "sentiment_skew": row["sentiment_skew"],
                "suggested_polarity": row["suggested_polarity"],
                "aspect_ratio": row["aspect_ratio"],
                "top_aspect_ratio": row["top_aspect_ratio"],
                "app_coverage": row["app_coverage"],
                "score": row["score"],
            })

    if not out_rows:
        return pd.DataFrame(columns=[
            "language", "aspect", "term", "df", "tf", "positive_rate", "negative_rate",
            "sentiment_skew", "suggested_polarity", "aspect_ratio", "top_aspect_ratio",
            "app_coverage", "score"
        ])

    out_df = pd.DataFrame(out_rows).sort_values(
        by=["language", "aspect", "score", "df"],
        ascending=[True, True, False, False]
    ).reset_index(drop=True)

    return out_df


def write_report(df_cn, df_jp, df_en, df_aspect, report_path, meta_info):
    lines = []
    lines.append("# G4.1.2 多语言候选术语挖掘报告\n")
    lines.append(f"- 输入文件: {meta_info['input_path']}")
    lines.append(f"- 实际参与挖掘评论数: {meta_info['used_rows']:,}")
    lines.append(f"- 测试模式: {meta_info['test_mode']}")
    lines.append(f"- 使用 keep_for_profile: {meta_info['use_keep_for_profile']}")
    lines.append("")

    def append_lang_block(title, df):
        lines.append(f"## {title}")
        if df.empty:
            lines.append("无结果\n")
            return
        show_cols = [
            "term", "df", "positive_rate", "negative_rate", "suggested_polarity",
            "top_aspect", "top_aspect_ratio", "app_coverage", "score"
        ]
        lines.append(df[show_cols].head(40).to_string(index=False))
        lines.append("")

    append_lang_block("中文候选术语 Top 40", df_cn)
    append_lang_block("日文候选术语 Top 40", df_jp)
    append_lang_block("英文候选术语 Top 40", df_en)

    lines.append("## Aspect 候选词 Top 120")
    if df_aspect.empty:
        lines.append("无结果\n")
    else:
        show_cols = [
            "language", "aspect", "term", "df", "positive_rate", "negative_rate",
            "suggested_polarity", "top_aspect_ratio", "app_coverage", "score"
        ]
        lines.append(df_aspect.head(120)[show_cols].to_string(index=False))
        lines.append("")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    print("========== 开始执行 G4.1.2 多语言候选术语挖掘 ==========")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_PATH}")

    total_rows = count_file_rows(INPUT_PATH)
    target_total_rows = min(total_rows, TEST_MAX_ROWS) if TEST_MODE else total_rows

    print(f"输入文件: {INPUT_PATH}")
    print(f"预估总行数: {total_rows:,}")
    print(f"本次目标处理行数: {target_total_rows:,}")
    print(f"分块大小: {CHUNK_SIZE:,}")
    print(f"使用 keep_for_profile: {USE_KEEP_FOR_PROFILE_ONLY}")
    print(f"最小质量分: {MIN_QUALITY_SCORE}")
    print(f"测试模式: {TEST_MODE}")
    print(f"jieba 可用: {HAS_JIEBA}")

    tracker = ProgressTracker(total_rows=target_total_rows)

    # 每种语言一个词项统计表
    lang_term_stats = {
        "schinese": defaultdict(TermAccumulator),
        "japanese": defaultdict(TermAccumulator),
        "english": defaultdict(TermAccumulator),
    }

    used_rows = 0
    reader = pd.read_csv(INPUT_PATH, low_memory=False, chunksize=CHUNK_SIZE)

    for chunk_idx, chunk_df in enumerate(reader, start=1):
        print(f"\n[Chunk {chunk_idx}] 原始读取 {len(chunk_df):,} 行")
        chunk_df = filter_chunk(chunk_df)
        print(f"[Chunk {chunk_idx}] 过滤后剩余 {len(chunk_df):,} 行")

        if TEST_MODE and used_rows >= TEST_MAX_ROWS:
            break

        for row in chunk_df.to_dict(orient="records"):
            if TEST_MODE and used_rows >= TEST_MAX_ROWS:
                break

            lang = str(row.get("language", "")).strip().lower()
            if lang not in lang_term_stats:
                tracker.add(1)
                continue

            tokens = get_base_tokens(row)
            terms = build_terms_from_tokens(tokens, lang)
            if not terms:
                tracker.add(1)
                used_rows += 1
                continue

            aspects = parse_aspects(row)
            sentiment_label = str(row.get("sentiment_label", "")).strip().lower()
            region = str(row.get("region", "")).strip().lower()
            app_id = str(row.get("app_id", "")).strip()

            unique_terms = set(terms)

            for t in terms:
                lang_term_stats[lang][t].tf += 1

            for t in unique_terms:
                lang_term_stats[lang][t].update_review(
                    sentiment_label=sentiment_label,
                    region=region,
                    app_id=app_id,
                    aspects=aspects
                )

            used_rows += 1
            tracker.add(1)

    tracker.finish()

    print("\n========== 开始生成候选表 ==========")

    df_cn = build_dataframe_for_lang("schinese", lang_term_stats["schinese"])
    df_jp = build_dataframe_for_lang("japanese", lang_term_stats["japanese"])
    df_en = build_dataframe_for_lang("english", lang_term_stats["english"])

    df_cn.to_csv(OUTPUT_CN, index=False, encoding="utf-8-sig")
    df_jp.to_csv(OUTPUT_JP, index=False, encoding="utf-8-sig")
    df_en.to_csv(OUTPUT_EN, index=False, encoding="utf-8-sig")

    df_aspect = pd.concat([
        build_aspect_candidates(df_cn),
        build_aspect_candidates(df_jp),
        build_aspect_candidates(df_en),
    ], ignore_index=True)

    if len(df_aspect) > 0:
        df_aspect = df_aspect.sort_values(
            by=["language", "aspect", "score", "df"],
            ascending=[True, True, False, False]
        ).reset_index(drop=True)

    df_aspect.to_csv(OUTPUT_ASPECT, index=False, encoding="utf-8-sig")

    write_report(
        df_cn=df_cn,
        df_jp=df_jp,
        df_en=df_en,
        df_aspect=df_aspect,
        report_path=OUTPUT_REPORT,
        meta_info={
            "input_path": INPUT_PATH,
            "used_rows": used_rows,
            "test_mode": TEST_MODE,
            "use_keep_for_profile": USE_KEEP_FOR_PROFILE_ONLY,
        }
    )

    print("\n========== G4.1.2 执行完成 ==========")
    print(f"中文候选输出: {OUTPUT_CN}  ({len(df_cn):,} rows)")
    print(f"日文候选输出: {OUTPUT_JP}  ({len(df_jp):,} rows)")
    print(f"英文候选输出: {OUTPUT_EN}  ({len(df_en):,} rows)")
    print(f"Aspect 候选输出: {OUTPUT_ASPECT}  ({len(df_aspect):,} rows)")
    print(f"报告输出: {OUTPUT_REPORT}")
    print(f"实际参与挖掘评论数: {used_rows:,}")

    if len(df_cn) > 0:
        print("\n[中文 Top 20]")
        print(df_cn[["term", "df", "top_aspect", "suggested_polarity", "score"]].head(20).to_string(index=False))

    if len(df_jp) > 0:
        print("\n[日文 Top 20]")
        print(df_jp[["term", "df", "top_aspect", "suggested_polarity", "score"]].head(20).to_string(index=False))

    if len(df_en) > 0:
        print("\n[英文 Top 20]")
        print(df_en[["term", "df", "top_aspect", "suggested_polarity", "score"]].head(20).to_string(index=False))


if __name__ == "__main__":
    main()