import json
import os
import re
from collections import defaultdict

import pandas as pd

# ============================================================
# G4.1.4_build_compact_aspect_lexicon.py
# 目标：
# 1) 读取 G4.1.3_seed_lexicon_review.csv
# 2) 把 noisy surface forms 压缩成 canonical aspect terms
# 3) 输出一个更安全、更紧凑的 aspect 词典 JSON
# 4) 同时输出人工复核候选
# ============================================================

INPUT_REVIEW_CSV = r"G4.1.3_seed_lexicon_review.csv"

OUTPUT_COMPACT_JSON = r"G4.1.4_compact_aspect_keywords.json"
OUTPUT_COMPACT_CSV = r"G4.1.4_compact_aspect_terms.csv"
OUTPUT_MANUAL_REVIEW_CSV = r"G4.1.4_manual_review_candidates.csv"
OUTPUT_REPORT_MD = r"G4.1.4_compact_lexicon_report.md"

KEEP_LANGUAGES = {"schinese", "japanese", "english"}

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

# 最终词典只保留较短、安全的 canonical term
MAX_TERM_LEN = {
    "schinese": 10,
    "japanese": 16,
    "english": 24,
}

# 聚合后保留阈值（非常保守）
MIN_MAX_DF = {
    "schinese": 12,
    "japanese": 8,
    "english": 20,
}

MIN_MAX_APP_COVERAGE = {
    "schinese": 10,
    "japanese": 8,
    "english": 20,
}

# 无法 canonicalize 但值得人工看一眼的候选门槛
MANUAL_REVIEW_MIN_DF = {
    "schinese": 25,
    "japanese": 20,
    "english": 80,
}

MANUAL_REVIEW_MIN_TOP_ASPECT_RATIO = 0.40


# ============================================================
# 一些明显不应该进入最终词典的垃圾项
# ============================================================

GLOBAL_REJECT_EXACT = {
    "the", "and", "list", "part", "parts", "start", "started", "starting",
    "some", "most", "more", "little", "post", "said", "lost", "cost",
    "earth", "kart", "heart", "party", "partner", "apart", "smart",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "https", "http", "www", "com"
}

GLOBAL_REJECT_REGEX = [
    r"^h[1-6]$",
    r"^[0-9]+$",
    r"^[\W_]+$",
    r"^https?$",
    r"^www$",
    r"^com$",
    r"^.{1}$",
]

# 这些是“情感表达”，不适合并入 aspect 词典
PURE_SENTIMENT_TERMS = {
    "schinese": {
        "不错", "好玩", "喜欢", "推荐", "优秀", "很棒", "有趣", "神作", "垃圾"
    },
    "japanese": {
        "面白い", "最高", "神ゲー", "良い点", "悪い点", "良いところ"
    },
    "english": {
        "good", "great", "best", "amazing", "awesome", "nice", "love",
        "loved", "like", "fantastic", "beautiful", "wonderful", "enjoyed"
    }
}

# 英文里容易把 aspect 带歪的 generic token
EN_GENERIC_WORDS = {
    "great", "good", "best", "nice", "amazing", "awesome", "love", "loved",
    "like", "better", "favorite", "cool", "cute", "little", "some", "more",
    "ever", "pretty", "really", "very", "play", "playing", "played", "where",
    "start", "started", "starting", "part", "parts", "favorite", "best"
}


def normalize_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    return x


def normalize_lang(lang):
    lang = normalize_text(lang).lower()
    if lang in {"schinese", "chinese", "zh", "cn"}:
        return "schinese"
    if lang in {"japanese", "ja", "jp"}:
        return "japanese"
    if lang in {"english", "en"}:
        return "english"
    return lang


def normalize_term(term, lang):
    term = normalize_text(term)
    if lang == "english":
        term = term.lower()
    return term


def looks_like_noise(term):
    if not term:
        return True
    tl = term.lower()
    if tl in GLOBAL_REJECT_EXACT:
        return True
    for p in GLOBAL_REJECT_REGEX:
        if re.fullmatch(p, tl):
            return True
    if "http" in tl or "www." in tl:
        return True
    return False


def is_pure_sentiment(term, lang):
    return term in PURE_SENTIMENT_TERMS.get(lang, set())


# ============================================================
# canonical 提取规则
# 核心思想：
# - 不是把表面短语直接收进去
# - 而是映射成“更稳定的核心词”
# ============================================================

def extract_cn_canonical(aspect, term):
    out = []

    def add(x):
        if x not in out:
            out.append(x)

    if aspect == "story":
        if "剧情" in term:
            add("剧情")
        if "故事" in term:
            add("故事")
        if "叙事" in term:
            add("叙事")
        if "对话" in term:
            add("对话")
    elif aspect == "combat":
        if "战斗" in term:
            add("战斗")
        if "武器" in term:
            add("武器")
        if "打击感" in term:
            add("打击感")
    elif aspect == "exploration":
        if "探索" in term:
            add("探索")
        if "发现" in term:
            add("发现")
        if "解密" in term or "解谜" in term:
            add("解谜")
        if "开放世界" in term:
            add("开放世界")
    elif aspect == "horror":
        if "恐怖" in term:
            add("恐怖")
        if "吓人" in term:
            add("吓人")
        if "惊悚" in term:
            add("惊悚")
    elif aspect == "performance":
        if "崩溃" in term:
            add("崩溃")
        if "卡顿" in term:
            add("卡顿")
        if "掉帧" in term:
            add("掉帧")
        if "优化" in term:
            add("优化")
        if "闪退" in term:
            add("闪退")
        if term.lower() == "bug" or "bug" in term.lower():
            add("bug")
    elif aspect == "price_value":
        if "性价比" in term:
            add("性价比")
        if "值得" in term:
            add("值得")
        if "不值" in term:
            add("不值")
        if "便宜" in term:
            add("便宜")
        if "贵" in term:
            add("贵")
    elif aspect == "music":
        if "音乐" in term:
            add("音乐")
        if "配乐" in term:
            add("配乐")
        if "音效" in term:
            add("音效")
        if term.lower() in {"bgm", "ost"} or "bgm" in term.lower() or "ost" in term.lower():
            add("bgm")
    elif aspect == "art_visual":
        if "画风" in term:
            add("画风")
        if "画面" in term:
            add("画面")
        if "美术" in term:
            add("美术")
        if "建模" in term:
            add("建模")
        if "视觉" in term:
            add("视觉")
    elif aspect == "replayability":
        if "耐玩" in term:
            add("耐玩")
        if "内容量" in term:
            add("内容量")
        if "周目" in term:
            add("周目")
    elif aspect == "controls":
        if "操作" in term:
            add("操作")
        if "手感" in term:
            add("手感")
        if "按键" in term:
            add("按键")
        if "控制" in term:
            add("控制")
    elif aspect == "co_op":
        if "联机" in term:
            add("联机")
        if "多人" in term:
            add("多人")
        if "合作" in term:
            add("合作")
        if "协作" in term:
            add("协作")
    elif aspect == "atmosphere":
        if "氛围" in term:
            add("氛围")
        if "沉浸" in term:
            add("沉浸")
        if "代入感" in term:
            add("代入感")
    elif aspect == "difficulty":
        if "难度" in term:
            add("难度")
        if "高难度" in term:
            add("高难度")
        if "困难" in term:
            add("困难")
        if "简单" in term:
            add("简单")
        if term == "难" or "很难" in term:
            add("难")
    elif aspect == "character":
        if "角色" in term:
            add("角色")
        if "人物" in term:
            add("人物")
        if "人设" in term:
            add("人设")

    return out


def extract_jp_canonical(aspect, term):
    out = []

    def add(x):
        if x not in out:
            out.append(x)

    if aspect == "story":
        if "ストーリー" in term:
            add("ストーリー")
        if "シナリオ" in term:
            add("シナリオ")
        if "物語" in term:
            add("物語")
    elif aspect == "combat":
        if "戦闘" in term:
            add("戦闘")
        if "アクション" in term:
            add("アクション")
        if "武器" in term:
            add("武器")
    elif aspect == "exploration":
        if "探索" in term:
            add("探索")
        if "オープンワールド" in term:
            add("オープンワールド")
        if "発見" in term:
            add("発見")
    elif aspect == "horror":
        if "ホラー" in term:
            add("ホラー")
        if "怖い" in term:
            add("怖い")
        if "不気味" in term:
            add("不気味")
        if "scary" == term:
            add("怖い")
    elif aspect == "performance":
        if "クラッシュ" in term:
            add("クラッシュ")
        if "不具合" in term:
            add("不具合")
        if "最適化" in term:
            add("最適化")
        if "重い" in term:
            add("重い")
        if "fps" in term.lower():
            add("fps")
        if "bug" in term.lower() or "buggy" in term.lower():
            add("bug")
    elif aspect == "price_value":
        if "コスパ" in term:
            add("コスパ")
        if "安い" in term:
            add("安い")
        if "高い" in term:
            add("高い")
    elif aspect == "music":
        if "音楽" in term:
            add("音楽")
        if "bgm" in term.lower():
            add("bgm")
        if "soundtrack" in term.lower():
            add("soundtrack")
    elif aspect == "art_visual":
        if "グラフィック" in term:
            add("グラフィック")
        if "ビジュアル" in term:
            add("ビジュアル")
        if "アート" in term:
            add("アート")
    elif aspect == "replayability":
        if "やりこみ" in term:
            add("やりこみ")
        if "ボリューム" in term:
            add("ボリューム")
        if "リプレイ" in term:
            add("リプレイ")
    elif aspect == "controls":
        if "操作性" in term:
            add("操作性")
        if "操作" in term:
            add("操作")
        if "controller" in term.lower():
            add("controller")
    elif aspect == "co_op":
        if "協力" in term:
            add("協力")
        if "マルチプレイ" in term:
            add("マルチプレイ")
        if "co-op" in term.lower():
            add("co-op")
        if "multiplayer" in term.lower():
            add("multiplayer")
    elif aspect == "atmosphere":
        if "雰囲気" in term:
            add("雰囲気")
        if "没入感" in term:
            add("没入感")
    elif aspect == "difficulty":
        if "難しい" in term:
            add("難しい")
        if "難易度" in term:
            add("難易度")
        if "簡単" in term:
            add("簡単")
        if term.lower() == "hard":
            add("hard")
        if term.lower() == "easy":
            add("easy")
    elif aspect == "character":
        if "キャラ" in term:
            add("キャラ")
        if "キャラクター" in term:
            add("キャラクター")
        if "登場人物" in term:
            add("登場人物")

    return out


def extract_en_canonical(aspect, term):
    """
    英文用更严格：
    - 尽量保留 noun / technical phrase
    - 尽量丢掉“great xxx / love xxx / best xxx”这类表面评价短语
    """
    term_l = term.lower().strip()

    if looks_like_noise(term_l):
        return []

    toks = term_l.split()
    if any(t in GLOBAL_REJECT_EXACT for t in toks):
        return []

    # 如果全是纯情感/修饰词，直接丢
    if all(t in EN_GENERIC_WORDS for t in toks):
        return []

    out = []

    def add(x):
        if x not in out:
            out.append(x)

    def has(*ws):
        return all(w in term_l for w in ws)

    if aspect == "story":
        if "storyline" in term_l:
            add("storyline")
        if re.search(r"\bplot\b", term_l):
            add("plot")
        if "dialogue" in term_l or "dialogues" in term_l:
            add("dialogue")
        if "writing" in term_l:
            add("writing")
        if "character development" in term_l:
            add("character development")
        if re.search(r"\bstory\b", term_l):
            add("story")
        if re.search(r"\bcharacters\b", term_l):
            add("characters")
        elif re.search(r"\bcharacter\b", term_l):
            add("character")

    elif aspect == "combat":
        if re.search(r"\bcombat\b", term_l):
            add("combat")
        if re.search(r"\bbattles\b", term_l):
            add("battles")
        elif re.search(r"\bbattle\b", term_l):
            add("battle")
        if re.search(r"\bfighting\b", term_l):
            add("fighting")
        elif re.search(r"\bfight\b", term_l):
            add("fight")
        if re.search(r"\bweapons\b", term_l):
            add("weapons")
        elif re.search(r"\bweapon\b", term_l):
            add("weapon")
        if "gunplay" in term_l:
            add("gunplay")
        if "battle royale" in term_l:
            add("battle royale")

    elif aspect == "exploration":
        if "exploration" in term_l:
            add("exploration")
        if re.search(r"\bdiscover\b", term_l):
            add("discover")
        if "discovery" in term_l:
            add("discovery")
        if "open world" in term_l:
            add("open world")
        if re.search(r"\bpuzzles\b", term_l):
            add("puzzles")
        elif re.search(r"\bpuzzle\b", term_l):
            add("puzzle")

    elif aspect == "horror":
        if re.search(r"\bhorror\b", term_l):
            add("horror")
        if re.search(r"\bscary\b", term_l):
            add("scary")
        if re.search(r"\bcreepy\b", term_l):
            add("creepy")

    elif aspect == "performance":
        if re.search(r"\bfps\b", term_l):
            add("fps")
        if re.search(r"\bperformance\b", term_l):
            add("performance")
        if "optimization" in term_l:
            add("optimization")
        if "stuttering" in term_l:
            add("stuttering")
        elif "stutter" in term_l:
            add("stutter")
        if "laggy" in term_l:
            add("laggy")
        elif re.search(r"\blag\b", term_l):
            add("lag")
        if re.search(r"\bbuggy\b", term_l):
            add("buggy")
        elif re.search(r"\bbugged\b", term_l):
            add("bugged")
        elif re.search(r"\bbugs\b", term_l):
            add("bugs")
        elif re.search(r"\bbug\b", term_l):
            add("bug")
        if re.search(r"\bcrashes\b", term_l):
            add("crashes")
        elif re.search(r"\bcrash\b", term_l):
            add("crash")

    elif aspect == "price_value":
        if re.search(r"\bworth\b", term_l):
            add("worth")
        if re.search(r"\bprice\b", term_l):
            add("price")
        if re.search(r"\bvalue\b", term_l):
            add("value")
        if re.search(r"\bcheap\b", term_l):
            add("cheap")
        if re.search(r"\bexpensive\b", term_l):
            add("expensive")
        if re.search(r"\boverpriced\b", term_l):
            add("overpriced")
        if re.search(r"\bsale\b", term_l):
            add("sale")

    elif aspect == "music":
        if "soundtrack" in term_l:
            add("soundtrack")
        if re.search(r"\bsoundtracks\b", term_l):
            add("soundtracks")
        if re.search(r"\bmusic\b", term_l):
            add("music")
        if re.search(r"\bost\b", term_l):
            add("ost")
        if re.search(r"\bbgm\b", term_l):
            add("bgm")
        if re.search(r"\baudio\b", term_l):
            add("audio")

    elif aspect == "art_visual":
        if re.search(r"\bgraphics\b", term_l):
            add("graphics")
        if re.search(r"\bvisuals\b", term_l):
            add("visuals")
        elif re.search(r"\bvisual\b", term_l):
            add("visual")
        if re.search(r"\bartwork\b", term_l):
            add("artwork")
        if re.search(r"\bcartoon\b", term_l):
            add("cartoon")
        # 注意：style 太泛，只接受更明确的短语
        if "art style" in term_l:
            add("art style")
        if "visual style" in term_l:
            add("visual style")
        if "pixel art" in term_l:
            add("pixel art")

    elif aspect == "replayability":
        if "replayability" in term_l:
            add("replayability")
        if "replayable" in term_l:
            add("replayable")
        if re.search(r"\bcontent\b", term_l):
            add("content")
        if "endgame" in term_l:
            add("endgame")

    elif aspect == "controls":
        if re.search(r"\bcontrols\b", term_l):
            add("controls")
        elif re.search(r"\bcontrol\b", term_l):
            add("control")
        if "controller support" in term_l:
            add("controller support")
        elif re.search(r"\bcontroller\b", term_l):
            add("controller")

    elif aspect == "co_op":
        if "couch co-op" in term_l:
            add("couch co-op")
        if "local co-op" in term_l:
            add("local co-op")
        if "online multiplayer" in term_l:
            add("online multiplayer")
        if "local multiplayer" in term_l:
            add("local multiplayer")
        if re.search(r"\bco-op\b", term_l):
            add("co-op")
        elif re.search(r"\bcoop\b", term_l):
            add("coop")
        if re.search(r"\bmultiplayer\b", term_l):
            add("multiplayer")
        if re.search(r"\bteamwork\b", term_l):
            add("teamwork")

    elif aspect == "atmosphere":
        if re.search(r"\batmosphere\b", term_l):
            add("atmosphere")
        if re.search(r"\bvibes\b", term_l):
            add("vibes")
        elif re.search(r"\bvibe\b", term_l):
            add("vibe")
        if re.search(r"\bmood\b", term_l):
            add("mood")
        if "immersive" in term_l:
            add("immersive")

    elif aspect == "difficulty":
        if re.search(r"\bdifficulty\b", term_l):
            add("difficulty")
        if re.search(r"\beasy mode\b", term_l):
            add("easy mode")
        if "difficulty curve" in term_l:
            add("difficulty curve")
        if re.search(r"\bchallenging\b", term_l):
            add("challenging")
        if re.search(r"\bdifficult\b", term_l):
            add("difficult")
        if re.search(r"\bhardest\b", term_l):
            add("hardest")
        elif re.search(r"\bharder\b", term_l):
            add("harder")
        elif re.search(r"\bhard\b", term_l):
            add("hard")
        if re.search(r"\beasy\b", term_l):
            add("easy")

    elif aspect == "character":
        if re.search(r"\bcharacters\b", term_l):
            add("characters")
        elif re.search(r"\bcharacter\b", term_l):
            add("character")
        if re.search(r"\bcast\b", term_l):
            add("cast")

    # 过滤纯情感 canonical
    out = [x for x in out if x not in PURE_SENTIMENT_TERMS["english"]]
    return list(dict.fromkeys(out))


def extract_canonical_terms(aspect, lang, term):
    lang = normalize_lang(lang)
    aspect = normalize_text(aspect)
    term = normalize_term(term, lang)

    if looks_like_noise(term):
        return []
    if is_pure_sentiment(term, lang):
        return []

    if lang == "schinese":
        return extract_cn_canonical(aspect, term)
    if lang == "japanese":
        return extract_jp_canonical(aspect, term)
    if lang == "english":
        return extract_en_canonical(aspect, term)
    return []


def keep_canonical_term(lang, aspect, canonical_term, agg):
    if not canonical_term:
        return False

    if len(canonical_term) > MAX_TERM_LEN.get(lang, 24):
        return False

    if looks_like_noise(canonical_term):
        return False

    if canonical_term in PURE_SENTIMENT_TERMS.get(lang, set()):
        return False

    if agg["max_df"] < MIN_MAX_DF.get(lang, 1):
        return False

    if agg["max_app_coverage"] < MIN_MAX_APP_COVERAGE.get(lang, 1):
        return False

    return True


def main():
    print("========== 开始执行 G4.1.4 压缩式词典构建 ==========")

    if not os.path.exists(INPUT_REVIEW_CSV):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_REVIEW_CSV}")

    df = pd.read_csv(INPUT_REVIEW_CSV, low_memory=False)
    print(f"输入行数: {len(df):,}")

    required_cols = {
        "language", "aspect", "term", "df", "top_aspect_ratio", "app_coverage"
    }
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"输入文件缺少必要列: {missing}")

    df["language"] = df["language"].astype(str).map(normalize_lang)
    df["aspect"] = df["aspect"].astype(str).str.strip()
    df["term"] = df.apply(lambda r: normalize_term(r["term"], normalize_lang(r["language"])), axis=1)

    df = df[df["language"].isin(KEEP_LANGUAGES)].copy()
    df = df[df["aspect"].isin(KNOWN_ASPECTS)].copy()
    df = df[df["term"].astype(str).str.len() > 0].copy()

    # 聚合 canonical 词
    agg_map = defaultdict(lambda: {
        "evidence_rows": 0,
        "max_df": 0,
        "max_app_coverage": 0,
        "max_top_aspect_ratio": 0.0,
        "source_terms": set(),
        "source_decisions": set(),
        "score_max": 0.0,
    })

    manual_rows = []

    for _, row in df.iterrows():
        lang = row["language"]
        aspect = row["aspect"]
        term = row["term"]

        df_val = int(pd.to_numeric(row.get("df", 0), errors="coerce"))
        app_coverage = int(pd.to_numeric(row.get("app_coverage", 0), errors="coerce"))
        top_aspect_ratio = float(pd.to_numeric(row.get("top_aspect_ratio", 0.0), errors="coerce"))
        score = float(pd.to_numeric(row.get("score", 0.0), errors="coerce"))
        auto_decision = normalize_text(row.get("auto_decision", ""))

        canonical_terms = extract_canonical_terms(aspect, lang, term)

        if canonical_terms:
            for ct in canonical_terms:
                key = (lang, aspect, ct)
                agg_map[key]["evidence_rows"] += 1
                agg_map[key]["max_df"] = max(agg_map[key]["max_df"], df_val)
                agg_map[key]["max_app_coverage"] = max(agg_map[key]["max_app_coverage"], app_coverage)
                agg_map[key]["max_top_aspect_ratio"] = max(agg_map[key]["max_top_aspect_ratio"], top_aspect_ratio)
                agg_map[key]["score_max"] = max(agg_map[key]["score_max"], score)
                agg_map[key]["source_terms"].add(term)
                if auto_decision:
                    agg_map[key]["source_decisions"].add(auto_decision)
        else:
            # 不能 canonicalize 的高价值项，留给人工看
            if (
                df_val >= MANUAL_REVIEW_MIN_DF.get(lang, 0)
                and top_aspect_ratio >= MANUAL_REVIEW_MIN_TOP_ASPECT_RATIO
                and not looks_like_noise(term)
                and not is_pure_sentiment(term, lang)
            ):
                manual_rows.append({
                    "language": lang,
                    "aspect": aspect,
                    "term": term,
                    "df": df_val,
                    "app_coverage": app_coverage,
                    "top_aspect_ratio": round(top_aspect_ratio, 6),
                    "score": score,
                    "auto_decision": auto_decision,
                    "manual_note": "no_safe_canonical_mapping"
                })

    compact_rows = []
    final_json = {}

    for (lang, aspect, canonical_term), agg in agg_map.items():
        if not keep_canonical_term(lang, aspect, canonical_term, agg):
            continue

        compact_rows.append({
            "language": lang,
            "aspect": aspect,
            "canonical_term": canonical_term,
            "evidence_rows": agg["evidence_rows"],
            "max_df": agg["max_df"],
            "max_app_coverage": agg["max_app_coverage"],
            "max_top_aspect_ratio": round(agg["max_top_aspect_ratio"], 6),
            "score_max": round(agg["score_max"], 6),
            "source_decisions": "|".join(sorted(agg["source_decisions"])),
            "source_terms_preview": " | ".join(sorted(list(agg["source_terms"]))[:12]),
        })

        final_json.setdefault(aspect, {}).setdefault(lang, []).append(canonical_term)

    compact_df = pd.DataFrame(compact_rows)
    if not compact_df.empty:
        compact_df = compact_df.sort_values(
            by=["language", "aspect", "max_df", "evidence_rows", "canonical_term"],
            ascending=[True, True, False, False, True]
        ).reset_index(drop=True)

    # 去重排序 JSON
    for aspect in list(final_json.keys()):
        for lang in list(final_json[aspect].keys()):
            terms = sorted(set(final_json[aspect][lang]))
            final_json[aspect][lang] = terms
        if not final_json[aspect]:
            del final_json[aspect]

    manual_df = pd.DataFrame(manual_rows)
    if not manual_df.empty:
        manual_df = manual_df.drop_duplicates(
            subset=["language", "aspect", "term"], keep="first"
        ).sort_values(
            by=["language", "aspect", "df", "app_coverage", "term"],
            ascending=[True, True, False, False, True]
        ).reset_index(drop=True)

    compact_df.to_csv(OUTPUT_COMPACT_CSV, index=False, encoding="utf-8-sig")
    manual_df.to_csv(OUTPUT_MANUAL_REVIEW_CSV, index=False, encoding="utf-8-sig")

    with open(OUTPUT_COMPACT_JSON, "w", encoding="utf-8") as f:
        json.dump(final_json, f, ensure_ascii=False, indent=2)

    report_lines = []
    report_lines.append("# G4.1.4 紧凑词典构建报告\n")
    report_lines.append(f"- 输入候选总行数: {len(df):,}")
    report_lines.append(f"- 最终 compact term 数: {len(compact_df):,}")
    report_lines.append(f"- 人工复核候选数: {len(manual_df):,}\n")

    if not compact_df.empty:
        report_lines.append("## 各语言 / aspect compact term 数")
        stats = (
            compact_df.groupby(["language", "aspect"])
            .size()
            .reset_index(name="count")
            .sort_values(["language", "aspect", "count"], ascending=[True, True, False])
        )
        report_lines.append(stats.to_string(index=False))
        report_lines.append("")

        report_lines.append("## Top compact 示例")
        show_cols = [
            "language", "aspect", "canonical_term",
            "evidence_rows", "max_df", "max_app_coverage", "source_terms_preview"
        ]
        report_lines.append(compact_df.head(150)[show_cols].to_string(index=False))
        report_lines.append("")

    if not manual_df.empty:
        report_lines.append("## 人工复核候选 Top 120")
        report_lines.append(manual_df.head(120).to_string(index=False))
        report_lines.append("")

    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    print("\n========== G4.1.4 执行完成 ==========")
    print(f"紧凑词典 JSON: {OUTPUT_COMPACT_JSON}")
    print(f"紧凑词典 CSV: {OUTPUT_COMPACT_CSV}")
    print(f"人工复核候选: {OUTPUT_MANUAL_REVIEW_CSV}")
    print(f"报告: {OUTPUT_REPORT_MD}")

    print(f"\n最终 compact term 数: {len(compact_df):,}")
    print(f"人工复核候选数: {len(manual_df):,}")

    if not compact_df.empty:
        print("\n[Top compact terms]")
        show_cols = [c for c in [
            "language", "aspect", "canonical_term", "max_df",
            "max_app_coverage", "source_terms_preview"
        ] if c in compact_df.columns]
        print(compact_df.head(80)[show_cols].to_string(index=False))


if __name__ == "__main__":
    main()