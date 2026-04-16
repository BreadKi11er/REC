import json
import math
import os
import re
import time
from collections import Counter, defaultdict

import pandas as pd

# ============================================================
# G4.1.5_augment_review_features_with_compact_lexicon.py
# 目标：
# 1) 读取 review_nlp_features_v2.csv
# 2) 读取 G4.1.4_compact_aspect_keywords.json
# 3) 在不重跑原始 G4.1 的前提下，给每条评论补充高置信 aspect 命中
# 4) 输出 review_nlp_features_v3.csv
# 5) 输出增强报告
#
# 适用场景：
# - 你已经跑完 G4.1.4
# - 想先验证 compact 词典能不能提升推荐
# - 不想回到 Steam_Reviews.csv 重跑整条 G4.1
# ============================================================

INPUT_FEATURES_PATH = r"review_nlp_features_v2.csv"
INPUT_COMPACT_LEXICON_JSON = r"G4.1.4_compact_aspect_keywords.json"

OUTPUT_FEATURES_PATH = r"review_nlp_features_v3.csv"
OUTPUT_REPORT_PATH = r"G4.1.5_compact_augmentation_report.md"

CHUNK_SIZE = 50000
PROGRESS_EVERY_ROWS = 5000
PROGRESS_EVERY_SECONDS = 1.2

TEST_MODE = False
TEST_MAX_ROWS = 200000

# 是否仅对 keep_for_profile == 1 的评论做增强
# 通常 review_nlp_features_v2.csv 本身已经是清洗后的保留集，可保持 False
ONLY_KEEP_FOR_PROFILE = False

# ============================================================
# 安全黑名单（建议保守）
# 这里先屏蔽你这轮结果里最容易误伤的项
# 你后续可以自己增删
# ============================================================

DISABLED_TERMS = {
    "schinese": {
        "发现",   # 太泛，容易出现在“发现自己/发现这个问题”之类句子里
    },
    "japanese": {
        "高い",   # 既可能是“贵”，也可能只是“高”，报告里已出现误导来源
        "物語",   # 容易被游戏标题误触发，如“牧場物語”
    },
    "english": {
        "content",   # 太泛
        "discover",  # 太泛
    }
}

# ============================================================
# 语言 / aspect 白名单
# ============================================================

SUPPORTED_LANGUAGES = {"schinese", "japanese", "english"}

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


def normalize_lang(lang):
    lang = normalize_text(lang).lower()
    if lang in {"schinese", "zh", "cn", "chinese"}:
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
# 词典编译
# ============================================================

def term_is_ascii_like(term: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9 _\-\+']+", term))


def build_term_patterns(compact_lexicon):
    """
    输出结构：
    patterns = {
        lang: {
            "ascii_regex": compiled_regex or None,
            "cjk_regex": compiled_regex or None,
            "ascii_term_to_aspects": {term_norm: set(aspects)},
            "cjk_term_to_aspects": {term_norm: set(aspects)},
        }
    }
    """
    patterns = {}

    for lang in SUPPORTED_LANGUAGES:
        ascii_term_to_aspects = defaultdict(set)
        cjk_term_to_aspects = defaultdict(set)

        for aspect, lang_map in compact_lexicon.items():
            if aspect not in KNOWN_ASPECTS:
                continue
            if lang not in lang_map:
                continue

            for raw_term in lang_map[lang]:
                term = normalize_term(raw_term, lang)
                if not term:
                    continue
                if term in DISABLED_TERMS.get(lang, set()):
                    continue

                if term_is_ascii_like(term):
                    ascii_term_to_aspects[term].add(aspect)
                else:
                    cjk_term_to_aspects[term].add(aspect)

        # 为了减少“短词抢长词”，按长度降序
        ascii_terms_sorted = sorted(ascii_term_to_aspects.keys(), key=lambda x: (-len(x), x))
        cjk_terms_sorted = sorted(cjk_term_to_aspects.keys(), key=lambda x: (-len(x), x))

        ascii_regex = None
        cjk_regex = None

        if ascii_terms_sorted:
            ascii_parts = []
            for t in ascii_terms_sorted:
                esc = re.escape(t)
                # 空格放宽为 \s+
                esc = esc.replace(r"\ ", r"\s+")
                # ascii-like term 加边界，减少误匹配
                part = rf"(?<![A-Za-z0-9]){esc}(?![A-Za-z0-9])"
                ascii_parts.append(part)
            ascii_regex = re.compile("|".join(ascii_parts), flags=re.IGNORECASE)

        if cjk_terms_sorted:
            cjk_parts = []
            for t in cjk_terms_sorted:
                esc = re.escape(t)
                esc = esc.replace(r"\ ", r"\s+")
                cjk_parts.append(esc)
            cjk_regex = re.compile("|".join(cjk_parts), flags=re.IGNORECASE)

        patterns[lang] = {
            "ascii_regex": ascii_regex,
            "cjk_regex": cjk_regex,
            "ascii_term_to_aspects": ascii_term_to_aspects,
            "cjk_term_to_aspects": cjk_term_to_aspects,
        }

    return patterns


def find_compact_hits(text, lang, patterns):
    """
    返回：
    [
      {"term": "...", "aspect": "...", "source": "compact_lexicon"}
    ]
    """
    out = []
    if lang not in patterns:
        return out

    text_norm = normalize_text(text).lower()
    if not text_norm:
        return out

    lang_pack = patterns[lang]

    seen_pairs = set()

    # ascii-like terms
    ascii_regex = lang_pack["ascii_regex"]
    if ascii_regex is not None:
        for m in ascii_regex.finditer(text_norm):
            hit = normalize_text(m.group(0)).lower()
            hit = re.sub(r"\s+", " ", hit)
            if hit in lang_pack["ascii_term_to_aspects"]:
                for aspect in lang_pack["ascii_term_to_aspects"][hit]:
                    key = (hit, aspect)
                    if key not in seen_pairs:
                        out.append({
                            "term": hit,
                            "aspect": aspect,
                            "source": "compact_lexicon"
                        })
                        seen_pairs.add(key)

    # cjk terms
    cjk_regex = lang_pack["cjk_regex"]
    if cjk_regex is not None:
        for m in cjk_regex.finditer(text_norm):
            hit = normalize_text(m.group(0))
            if hit in lang_pack["cjk_term_to_aspects"]:
                for aspect in lang_pack["cjk_term_to_aspects"][hit]:
                    key = (hit, aspect)
                    if key not in seen_pairs:
                        out.append({
                            "term": hit,
                            "aspect": aspect,
                            "source": "compact_lexicon"
                        })
                        seen_pairs.add(key)

    return out


# ============================================================
# 行级增强
# ============================================================

def parse_existing_aspects(x):
    x = normalize_text(x)
    if not x:
        return []
    return [p.strip() for p in x.split("|") if p.strip()]


def parse_keyword_hits(x):
    vals = safe_json_loads(x, [])
    if isinstance(vals, list):
        return vals
    return []


def parse_aspect_sentiment_json(x):
    vals = safe_json_loads(x, {})
    if isinstance(vals, dict):
        return vals
    return {}


def keyword_hit_key(item):
    if not isinstance(item, dict):
        return None
    aspect = normalize_text(item.get("aspect", ""))
    keyword = normalize_text(item.get("keyword", ""))
    source = normalize_text(item.get("source", ""))
    return aspect, keyword, source


def augment_row(row, patterns, stats):
    lang = normalize_lang(row.get("language", ""))
    if lang not in SUPPORTED_LANGUAGES:
        return row

    if ONLY_KEEP_FOR_PROFILE and "keep_for_profile" in row:
        try:
            if int(float(row["keep_for_profile"])) != 1:
                return row
        except Exception:
            pass

    review_text = row.get("review", "")
    compact_hits = find_compact_hits(review_text, lang, patterns)

    existing_aspects = parse_existing_aspects(row.get("matched_aspects", ""))
    existing_aspect_set = set(existing_aspects)

    keyword_hits = parse_keyword_hits(row.get("keyword_hits", "[]"))
    existing_hit_keys = set()
    for item in keyword_hits:
        k = keyword_hit_key(item)
        if k is not None:
            existing_hit_keys.add(k)

    aspect_sentiment = parse_aspect_sentiment_json(row.get("aspect_sentiment_json", "{}"))

    try:
        sentiment_score = float(pd.to_numeric(row.get("sentiment_score", 0.0), errors="coerce"))
    except Exception:
        sentiment_score = 0.0

    added_aspects = []
    added_terms = []

    for hit in compact_hits:
        aspect = hit["aspect"]
        term = hit["term"]
        source = hit["source"]

        # aspect 增补
        if aspect not in existing_aspect_set:
            existing_aspects.append(aspect)
            existing_aspect_set.add(aspect)
            added_aspects.append(aspect)

            # 给新增 aspect 一个保守的 aspect_sentiment 值
            # 这里直接用当前评论 sentiment_score，保证 G4.2 聚合时可用
            if aspect not in aspect_sentiment:
                aspect_sentiment[aspect] = round(float(sentiment_score), 6)

        # keyword_hits 增补
        k = (aspect, term, source)
        if k not in existing_hit_keys:
            keyword_hits.append({
                "aspect": aspect,
                "keyword": term,
                "source": source
            })
            existing_hit_keys.add(k)
            added_terms.append(term)

    if added_aspects:
        stats["rows_augmented"] += 1
        stats["total_added_aspects"] += len(added_aspects)
        stats["lang_augmented"][lang] += 1

        for a in added_aspects:
            stats["aspect_additions"][a] += 1

        for t in added_terms:
            stats["term_hits"][(lang, t)] += 1

    row["matched_aspects"] = "|".join(sorted(existing_aspect_set))
    row["keyword_hits"] = json.dumps(keyword_hits, ensure_ascii=False)
    row["aspect_sentiment_json"] = json.dumps(aspect_sentiment, ensure_ascii=False)

    row["compact_hit_terms"] = json.dumps(sorted(set(added_terms)), ensure_ascii=False)
    row["added_aspects_compact_lexicon"] = "|".join(sorted(set(added_aspects)))
    row["aspect_augmentation_count"] = len(set(added_aspects))
    row["compact_lexicon_augmented"] = 1 if added_aspects else 0

    return row


# ============================================================
# 报告
# ============================================================

def write_report(stats, report_path):
    lines = []
    lines.append("# G4.1.5 compact 词典增补报告\n")
    lines.append(f"- 输入总行数: {stats['input_rows']:,}")
    lines.append(f"- 输出总行数: {stats['output_rows']:,}")
    lines.append(f"- 被增补的评论数: {stats['rows_augmented']:,}")
    lines.append(f"- 新增 aspect 命中总数: {stats['total_added_aspects']:,}")
    lines.append("")

    lines.append("## 各语言被增补评论数")
    if stats["lang_augmented"]:
        lang_df = pd.DataFrame(
            [{"language": k, "rows_augmented": v} for k, v in stats["lang_augmented"].items()]
        ).sort_values("rows_augmented", ascending=False)
        lines.append(lang_df.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    lines.append("## 各 aspect 新增命中数")
    if stats["aspect_additions"]:
        asp_df = pd.DataFrame(
            [{"aspect": k, "added_count": v} for k, v in stats["aspect_additions"].items()]
        ).sort_values("added_count", ascending=False)
        lines.append(asp_df.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    lines.append("## Top 80 compact 命中词")
    if stats["term_hits"]:
        term_rows = []
        for (lang, term), cnt in stats["term_hits"].items():
            term_rows.append({
                "language": lang,
                "term": term,
                "hit_count": cnt
            })
        term_df = pd.DataFrame(term_rows).sort_values(
            ["hit_count", "language", "term"], ascending=[False, True, True]
        )
        lines.append(term_df.head(80).to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ============================================================
# 主流程
# ============================================================

def main():
    print("========== 开始执行 G4.1.5 compact 词典增补 ==========")

    if not os.path.exists(INPUT_FEATURES_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_FEATURES_PATH}")
    if not os.path.exists(INPUT_COMPACT_LEXICON_JSON):
        raise FileNotFoundError(f"找不到词典文件: {INPUT_COMPACT_LEXICON_JSON}")

    with open(INPUT_COMPACT_LEXICON_JSON, "r", encoding="utf-8") as f:
        compact_lexicon = json.load(f)

    patterns = build_term_patterns(compact_lexicon)

    total_rows = count_file_rows(INPUT_FEATURES_PATH)
    target_total_rows = min(total_rows, TEST_MAX_ROWS) if TEST_MODE else total_rows

    print(f"输入评论特征文件: {INPUT_FEATURES_PATH}")
    print(f"输入 compact 词典: {INPUT_COMPACT_LEXICON_JSON}")
    print(f"预估总行数: {total_rows:,}")
    print(f"本次目标处理行数: {target_total_rows:,}")
    print(f"分块大小: {CHUNK_SIZE:,}")
    print(f"测试模式: {TEST_MODE}")
    print(f"ONLY_KEEP_FOR_PROFILE: {ONLY_KEEP_FOR_PROFILE}")

    tracker = ProgressTracker(target_total_rows)

    stats = {
        "input_rows": 0,
        "output_rows": 0,
        "rows_augmented": 0,
        "total_added_aspects": 0,
        "lang_augmented": Counter(),
        "aspect_additions": Counter(),
        "term_hits": Counter(),
    }

    first_write = True
    processed_limit_reached = False

    reader = pd.read_csv(INPUT_FEATURES_PATH, low_memory=False, chunksize=CHUNK_SIZE)

    for chunk_idx, chunk_df in enumerate(reader, start=1):
        print(f"\n[Chunk {chunk_idx}] 原始读取 {len(chunk_df):,} 行")

        output_rows = []

        for row in chunk_df.to_dict(orient="records"):
            if TEST_MODE and stats["input_rows"] >= TEST_MAX_ROWS:
                processed_limit_reached = True
                break

            stats["input_rows"] += 1
            new_row = augment_row(row, patterns, stats)
            output_rows.append(new_row)
            stats["output_rows"] += 1
            tracker.add(1)

        out_df = pd.DataFrame(output_rows)
        if len(out_df) > 0:
            out_df.to_csv(
                OUTPUT_FEATURES_PATH,
                mode="w" if first_write else "a",
                header=first_write,
                index=False,
                encoding="utf-8-sig"
            )
            first_write = False

        if processed_limit_reached:
            break

    tracker.finish()
    write_report(stats, OUTPUT_REPORT_PATH)

    print("\n========== G4.1.5 执行完成 ==========")
    print(f"输出评论特征文件: {OUTPUT_FEATURES_PATH}")
    print(f"报告文件: {OUTPUT_REPORT_PATH}")
    print(f"输入总行数: {stats['input_rows']:,}")
    print(f"输出总行数: {stats['output_rows']:,}")
    print(f"被增补评论数: {stats['rows_augmented']:,}")
    print(f"新增 aspect 命中总数: {stats['total_added_aspects']:,}")

    if stats["aspect_additions"]:
        print("\n[Top 新增 aspect]")
        asp_df = pd.DataFrame(
            [{"aspect": k, "added_count": v} for k, v in stats["aspect_additions"].items()]
        ).sort_values("added_count", ascending=False)
        print(asp_df.head(20).to_string(index=False))

    if processed_limit_reached:
        print("\n提示: 因 TEST_MODE 达到上限而提前结束。")


if __name__ == "__main__":
    main()