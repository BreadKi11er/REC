
import json
import os
import re
from collections import defaultdict

import pandas as pd


# ============================================================
# G4.1.3_build_seed_lexicon_from_candidates.py
# 目标：
# 1) 清洗 G4.1.2 挖出来的 aspect 候选词
# 2) 自动分为 accept / review / reject
# 3) 输出可人工审核的种子词典
# 4) 生成后续可直接并入 G4.1 的 JSON 草案
# ============================================================

INPUT_ASPECT_CANDIDATES = r"G4.1.2_aspect_lexicon_candidates.csv"

OUTPUT_REVIEW_CSV = r"G4.1.3_seed_lexicon_review.csv"
OUTPUT_ACCEPT_JSON = r"G4.1.3_seed_aspect_keywords.json"
OUTPUT_REJECT_CSV = r"G4.1.3_rejected_terms.csv"
OUTPUT_REPORT_MD = r"G4.1.3_seed_lexicon_report.md"

# 是否只保留指定语言
KEEP_LANGUAGES = {"schinese", "japanese", "english"}

# 自动 accept 的最低阈值
MIN_DF_ACCEPT = {
    "schinese": 120,
    "japanese": 80,
    "english": 150,
}

MIN_TOP_ASPECT_RATIO_ACCEPT = 0.42
MIN_APP_COVERAGE_ACCEPT = {
    "schinese": 60,
    "japanese": 40,
    "english": 80,
}

# review 的底线
MIN_DF_REVIEW = {
    "schinese": 40,
    "japanese": 25,
    "english": 60,
}

MIN_TOP_ASPECT_RATIO_REVIEW = 0.30

# 是否允许极少数带空格短语进入 accept
ALLOW_PHRASE_ACCEPT = True

# ============================================================
# 现有 aspect 集
# ============================================================

KNOWN_ASPECTS = [
    "story",
    "combat",
    "exploration",
    "horror",
    "performance",
    "price_value",
    "music",
    "art_visual",
    "replayability",
    "controls",
    "co_op",
    "atmosphere",
    "difficulty",
    "character",
]

# ============================================================
# 各 aspect 的“锚词”
# 作用：
# - 候选词如果本身就很贴合 aspect，可自动 accept
# - 不是为了覆盖所有词，只是为了给“明显对”的词放行
# ============================================================

ASPECT_ANCHORS = {
    "story": {
        "schinese": {"剧情", "故事", "叙事", "文本", "角色", "世界观"},
        "japanese": {"ストーリー", "物語", "シナリオ", "世界観", "キャラ"},
        "english": {"story", "plot", "narrative", "writing", "character", "characters", "dialogue", "lore"},
    },
    "combat": {
        "schinese": {"战斗", "打击", "打击感", "武器", "枪感", "动作"},
        "japanese": {"戦闘", "アクション", "武器", "バトル"},
        "english": {"combat", "battle", "battles", "fight", "fighting", "weapon", "weapons", "gunplay"},
    },
    "exploration": {
        "schinese": {"探索", "发现", "开放世界", "地图", "解密"},
        "japanese": {"探索", "発見", "オープンワールド"},
        "english": {"exploration", "explore", "discover", "open world", "puzzle", "puzzles"},
    },
    "horror": {
        "schinese": {"恐怖", "惊悚", "吓人", "压迫感"},
        "japanese": {"ホラー", "怖い", "不気味"},
        "english": {"horror", "scary", "creepy", "terror", "spooky"},
    },
    "performance": {
        "schinese": {"崩溃", "卡顿", "掉帧", "优化", "bug", "闪退"},
        "japanese": {"クラッシュ", "最適化", "重い", "不具合"},
        "english": {"performance", "fps", "stutter", "lag", "optimization", "bug", "bugs", "crash", "crashes"},
    },
    "price_value": {
        "schinese": {"值", "值得", "不值", "性价比", "便宜", "贵"},
        "japanese": {"価格", "コスパ", "安い", "高い"},
        "english": {"worth", "value", "price", "cheap", "expensive"},
    },
    "music": {
        "schinese": {"音乐", "配乐", "音效", "bgm", "ost"},
        "japanese": {"音楽", "サウンド", "bgm", "ost"},
        "english": {"music", "soundtrack", "audio", "ost", "bgm"},
    },
    "art_visual": {
        "schinese": {"画面", "画风", "美术", "建模", "风格", "视觉"},
        "japanese": {"グラフィック", "ビジュアル", "アート", "作画"},
        "english": {"graphics", "visual", "visuals", "art", "artwork", "style", "stylish"},
    },
    "replayability": {
        "schinese": {"耐玩", "重复玩", "后期内容", "内容量", "刷", "周目"},
        "japanese": {"やりこみ", "リプレイ", "ボリューム"},
        "english": {"replay", "replayability", "endgame", "content", "grind", "hours"},
    },
    "controls": {
        "schinese": {"操作", "手感", "按键", "控制"},
        "japanese": {"操作", "操作性", "キー操作"},
        "english": {"controls", "control", "controller", "input", "movement", "controller support"},
    },
    "co_op": {
        "schinese": {"联机", "多人", "合作", "pvp", "pve"},
        "japanese": {"協力", "マルチ", "対戦", "co-op"},
        "english": {"co-op", "coop", "multiplayer", "multiplayer", "couch", "teamwork", "online multiplayer", "local co-op"},
    },
    "atmosphere": {
        "schinese": {"氛围", "沉浸", "代入感"},
        "japanese": {"雰囲気", "没入感"},
        "english": {"atmosphere", "mood", "vibe", "vibes", "immersive"},
    },
    "difficulty": {
        "schinese": {"难度", "简单", "困难", "高难度", "难"},
        "japanese": {"難易度", "難しい", "簡単"},
        "english": {"difficulty", "easy", "hard", "challenging", "difficult", "harder"},
    },
    "character": {
        "schinese": {"角色", "人物", "人设"},
        "japanese": {"キャラ", "キャラクター", "登場人物"},
        "english": {"character", "characters", "cast"},
    },
}

# ============================================================
# 明显无效 / 杂质词
# 这些词不是“情感词坏”，而是“不适合进入 aspect 词典”
# ============================================================

REJECT_EXACT = {
    "schinese": {
        "h1", "h2", "h3", "h4", "h5", "h6",
        "这个", "那个", "一款", "非常", "虽然", "作为", "来说", "整体",
        "不错", "好玩", "喜欢", "推荐", "优秀", "有趣", "很棒", "神作",
        "小时"
    },
    "japanese": {
        "h1", "h2", "h3", "h4", "h5", "h6",
        "ただ", "また", "しかし", "まず", "ただし", "追記", "以下", "でも", "あと",
        "良い点", "悪い点", "良かった点", "良いところ", "良い所", "概要", "総評",
        "the", "and", "list", "game", "com", "https", "spoiler"
    },
    "english": {
        "the", "and", "or", "a", "an", "to", "of", "in", "on", "at", "for",
        "part", "parts", "started", "starting", "start", "first", "most", "some", "more",
        "little", "well", "good", "great", "love", "loved", "like", "nice", "best",
        "amazing", "awesome", "fantastic", "pretty", "simple", "short", "played", "play",
        "enjoyed", "interesting", "heart", "smart", "partner", "party", "apart",
        "the", "list", "game", "games", "com", "https", "spoiler"
    }
}

REJECT_REGEX = [
    r"^h[1-6]$",
    r"^https?$",
    r"^www$",
    r"^com$",
    r"^[0-9]+$",
    r"^[\W_]+$",
    r"^.{1}$",
    r"^.{0,2}\.com$",
]

# 结构性元话语 / 评测格式词，不该进 aspect
META_REVIEW_WORDS = {
    "schinese": {"总评", "优点", "缺点", "剧透", "总结"},
    "japanese": {"良い点", "悪い点", "総評", "概要", "追記", "spoiler"},
    "english": {"spoiler", "pros", "cons", "summary", "overall"},
}

# ============================================================
# 一些“只适合作情感词，不适合作 aspect 词”的候选
# 这些词很有用，但应该留给后面 sentiment lexicon 扩展，而不是 aspect
# ============================================================

SENTIMENT_ONLY_TERMS = {
    "schinese": {
        "不错", "好玩", "喜欢", "推荐", "优秀", "有趣", "很棒", "神作", "垃圾"
    },
    "japanese": {
        "面白い", "面白いです", "神ゲー"
    },
    "english": {
        "good", "great", "love", "best", "nice", "amazing", "awesome", "fantastic",
        "interesting", "enjoyed"
    }
}


def normalize_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    return x


def normalize_lang(lang):
    lang = normalize_text(lang).lower()
    if lang in {"zh", "cn", "chinese", "schinese"}:
        return "schinese"
    if lang in {"ja", "jp", "japanese"}:
        return "japanese"
    if lang in {"en", "english"}:
        return "english"
    return lang


def normalize_term(term, lang):
    term = normalize_text(term)
    if lang == "english":
        term = term.lower()
    return term


def hit_any_regex(term):
    for p in REJECT_REGEX:
        if re.fullmatch(p, term, flags=re.IGNORECASE):
            return True
    return False


def contains_url_or_html(term):
    term_l = term.lower()
    if "http" in term_l or "www." in term_l:
        return True
    if "<" in term_l or ">" in term_l:
        return True
    return False


def looks_like_noise(term):
    if hit_any_regex(term):
        return True
    if contains_url_or_html(term):
        return True
    if re.fullmatch(r"(.)\1{2,}", term):
        return True
    return False


def is_exact_reject(term, lang):
    return term in REJECT_EXACT.get(lang, set())


def is_meta_review_word(term, lang):
    return term in META_REVIEW_WORDS.get(lang, set())


def is_sentiment_only(term, lang):
    return term in SENTIMENT_ONLY_TERMS.get(lang, set())


def is_aspect_anchor(term, aspect, lang):
    anchors = ASPECT_ANCHORS.get(aspect, {}).get(lang, set())
    if term in anchors:
        return True

    # 英文允许短语中包含强锚词
    if lang == "english":
        for a in anchors:
            if a in term:
                return True

    return False


def contains_cross_aspect_conflict(term, aspect, lang):
    """
    一个非常保守的冲突检测：
    如果 term 更像别的 aspect 的锚词，则不要自动 accept。
    """
    hit_other = []
    for a, lang_map in ASPECT_ANCHORS.items():
        if a == aspect:
            continue
        anchors = lang_map.get(lang, set())
        for kw in anchors:
            if kw and kw in term:
                hit_other.append(a)
                break
    return hit_other


def decide_row(row):
    lang = normalize_lang(row.get("language", ""))
    aspect = normalize_text(row.get("aspect", ""))
    term = normalize_term(row.get("term", ""), lang)

    df_val = int(pd.to_numeric(row.get("df", 0), errors="coerce"))
    app_coverage = int(pd.to_numeric(row.get("app_coverage", 0), errors="coerce"))
    top_aspect_ratio = float(pd.to_numeric(row.get("top_aspect_ratio", 0.0), errors="coerce"))
    pos_rate = float(pd.to_numeric(row.get("positive_rate", 0.0), errors="coerce"))
    neg_rate = float(pd.to_numeric(row.get("negative_rate", 0.0), errors="coerce"))
    score = float(pd.to_numeric(row.get("score", 0.0), errors="coerce"))

    if lang not in KEEP_LANGUAGES:
        return "reject", "unsupported_language"

    if aspect not in KNOWN_ASPECTS:
        return "reject", "unknown_aspect"

    if not term:
        return "reject", "empty_term"

    if looks_like_noise(term):
        return "reject", "regex_or_url_noise"

    if is_exact_reject(term, lang):
        return "reject", "exact_blacklist"

    if is_meta_review_word(term, lang):
        return "reject", "meta_review_word"

    if is_sentiment_only(term, lang):
        return "review", "sentiment_only_candidate"

    if df_val < MIN_DF_REVIEW.get(lang, 0):
        return "reject", "df_too_low"

    if top_aspect_ratio < MIN_TOP_ASPECT_RATIO_REVIEW:
        return "reject", "aspect_purity_too_low"

    other_aspects = contains_cross_aspect_conflict(term, aspect, lang)

    anchor_hit = is_aspect_anchor(term, aspect, lang)
    is_phrase = (" " in term)

    # 自动 accept：高纯度 + 覆盖足够 + 有锚词
    if (
        anchor_hit
        and df_val >= MIN_DF_ACCEPT.get(lang, 0)
        and top_aspect_ratio >= MIN_TOP_ASPECT_RATIO_ACCEPT
        and app_coverage >= MIN_APP_COVERAGE_ACCEPT.get(lang, 0)
        and (ALLOW_PHRASE_ACCEPT or not is_phrase)
        and len(other_aspects) == 0
    ):
        return "accept", "strong_anchor_and_good_stats"

    # 自动 accept：几个特别稳定的方面允许短语直接放行
    if aspect in {"music", "co_op", "controls", "performance"}:
        if (
            anchor_hit
            and df_val >= MIN_DF_REVIEW.get(lang, 0)
            and top_aspect_ratio >= 0.40
            and app_coverage >= max(20, MIN_APP_COVERAGE_ACCEPT.get(lang, 0) // 2)
            and len(other_aspects) == 0
        ):
            return "accept", "stable_aspect_anchor"

    # 负面性能词也容易稳定
    if aspect == "performance":
        if neg_rate >= 0.55 and df_val >= MIN_DF_REVIEW.get(lang, 0) and top_aspect_ratio >= 0.40:
            return "accept", "performance_negative_signal"

    # 高纯度但无锚词：先 review
    if top_aspect_ratio >= 0.42 and app_coverage >= max(15, MIN_APP_COVERAGE_ACCEPT.get(lang, 0) // 3):
        if len(other_aspects) == 0:
            return "review", "high_purity_but_no_anchor"

    # 情感太强、又没有 aspect 锚词，通常不该进 aspect 词典
    if (pos_rate >= 0.90 or neg_rate >= 0.80) and not anchor_hit:
        return "reject", "pure_sentiment_without_anchor"

    # 默认 review
    return "review", "manual_check_needed"


def build_json_from_accept(df_accept):
    out = {}
    for aspect in KNOWN_ASPECTS:
        sub = df_accept[df_accept["aspect"] == aspect].copy()
        if sub.empty:
            continue

        aspect_map = {
            "schinese": [],
            "japanese": [],
            "english": [],
        }

        for _, row in sub.iterrows():
            lang = normalize_lang(row["language"])
            term = normalize_term(row["term"], lang)
            if term not in aspect_map[lang]:
                aspect_map[lang].append(term)

        # 去掉空语言
        aspect_map = {k: v for k, v in aspect_map.items() if v}
        if aspect_map:
            out[aspect] = aspect_map
    return out


def build_report(df_all, df_accept, df_review, df_reject):
    lines = []
    lines.append("# G4.1.3 种子词典净化报告\n")
    lines.append(f"- 输入候选总数: {len(df_all):,}")
    lines.append(f"- auto accept: {len(df_accept):,}")
    lines.append(f"- manual review: {len(df_review):,}")
    lines.append(f"- reject: {len(df_reject):,}\n")

    lines.append("## 各语言统计")
    if len(df_all) > 0:
        lang_stats = (
            df_all.groupby(["language", "auto_decision"])
            .size()
            .reset_index(name="count")
            .sort_values(["language", "auto_decision"])
        )
        lines.append(lang_stats.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    lines.append("## 各 aspect 的 accept 数")
    if len(df_accept) > 0:
        aspect_stats = (
            df_accept.groupby(["language", "aspect"])
            .size()
            .reset_index(name="count")
            .sort_values(["language", "aspect", "count"], ascending=[True, True, False])
        )
        lines.append(aspect_stats.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    lines.append("## Top accept 示例")
    if len(df_accept) > 0:
        show_cols = [
            "language", "aspect", "term", "df", "top_aspect_ratio",
            "app_coverage", "positive_rate", "negative_rate", "auto_reason"
        ]
        lines.append(df_accept.head(120)[show_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    lines.append("## Top review 示例")
    if len(df_review) > 0:
        show_cols = [
            "language", "aspect", "term", "df", "top_aspect_ratio",
            "app_coverage", "positive_rate", "negative_rate", "auto_reason"
        ]
        lines.append(df_review.head(120)[show_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    lines.append("## Top reject 示例")
    if len(df_reject) > 0:
        show_cols = [
            "language", "aspect", "term", "df", "top_aspect_ratio",
            "app_coverage", "auto_reason"
        ]
        lines.append(df_reject.head(120)[show_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    return "\n".join(lines)


def main():
    print("========== 开始执行 G4.1.3 种子词典净化 ==========")

    if not os.path.exists(INPUT_ASPECT_CANDIDATES):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_ASPECT_CANDIDATES}")

    df = pd.read_csv(INPUT_ASPECT_CANDIDATES, low_memory=False)
    print(f"输入候选条数: {len(df):,}")

    required_cols = {"language", "aspect", "term", "df", "positive_rate", "negative_rate", "top_aspect_ratio", "app_coverage", "score"}
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"输入文件缺少必要列: {missing}")

    df["language"] = df["language"].astype(str).map(normalize_lang)
    df["aspect"] = df["aspect"].astype(str).str.strip()
    df["term"] = df.apply(lambda r: normalize_term(r.get("term", ""), normalize_lang(r.get("language", ""))), axis=1)

    decisions = []
    reasons = []
    for _, row in df.iterrows():
        decision, reason = decide_row(row)
        decisions.append(decision)
        reasons.append(reason)

    df["auto_decision"] = decisions
    df["auto_reason"] = reasons

    # 排序：先 accept，再 review，再 reject；每组内按 score/df 排
    decision_order = {"accept": 0, "review": 1, "reject": 2}
    df["decision_rank"] = df["auto_decision"].map(decision_order).fillna(9).astype(int)

    df = df.sort_values(
        by=["decision_rank", "language", "aspect", "score", "df"],
        ascending=[True, True, True, False, False]
    ).reset_index(drop=True)

    # 去重：同 language + aspect + term 保留分数最高的一条
    df = df.drop_duplicates(subset=["language", "aspect", "term"], keep="first").reset_index(drop=True)

    df_accept = df[df["auto_decision"] == "accept"].copy()
    df_review = df[df["auto_decision"] == "review"].copy()
    df_reject = df[df["auto_decision"] == "reject"].copy()

    # 输出审核表
    review_cols = [
        "language", "aspect", "term",
        "auto_decision", "auto_reason",
        "df", "tf", "positive_rate", "negative_rate",
        "sentiment_skew", "suggested_polarity",
        "aspect_ratio", "top_aspect_ratio",
        "app_coverage", "score"
    ]
    review_cols = [c for c in review_cols if c in df.columns]

    df[review_cols].to_csv(OUTPUT_REVIEW_CSV, index=False, encoding="utf-8-sig")
    df_reject[review_cols].to_csv(OUTPUT_REJECT_CSV, index=False, encoding="utf-8-sig")

    # 输出 accept JSON（后续可并回 G4.1）
    accept_json = build_json_from_accept(df_accept)
    with open(OUTPUT_ACCEPT_JSON, "w", encoding="utf-8") as f:
        json.dump(accept_json, f, ensure_ascii=False, indent=2)

    # 输出报告
    report_text = build_report(df, df_accept, df_review, df_reject)
    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write(report_text)

    print("\n========== G4.1.3 执行完成 ==========")
    print(f"审核总表: {OUTPUT_REVIEW_CSV}")
    print(f"自动 accept JSON: {OUTPUT_ACCEPT_JSON}")
    print(f"reject 明细: {OUTPUT_REJECT_CSV}")
    print(f"报告: {OUTPUT_REPORT_MD}")

    print(f"\n总候选数: {len(df):,}")
    print(f"accept: {len(df_accept):,}")
    print(f"review: {len(df_review):,}")
    print(f"reject: {len(df_reject):,}")

    if len(df_accept) > 0:
        print("\n[Top accept 示例]")
        show_cols = [c for c in ["language", "aspect", "term", "df", "top_aspect_ratio", "app_coverage", "auto_reason"] if c in df_accept.columns]
        print(df_accept[show_cols].head(60).to_string(index=False))

    if len(df_review) > 0:
        print("\n[Top review 示例]")
        show_cols = [c for c in ["language", "aspect", "term", "df", "top_aspect_ratio", "app_coverage", "auto_reason"] if c in df_review.columns]
        print(df_review[show_cols].head(60).to_string(index=False))


if __name__ == "__main__":
    main()