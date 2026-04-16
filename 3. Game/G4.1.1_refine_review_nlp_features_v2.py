import json
import math
import os
import re
import time
from collections import Counter

import numpy as np
import pandas as pd

# ============================================================
# G4.1.1 refine_review_nlp_features_v2.py
# 目标：
# 1) 对 review_nlp_features.csv 做去噪
# 2) 过滤低质量评论
# 3) 保守型情感纠偏
# 4) 显示进度条 / 已耗时 / 速度 / ETA
#
# 输出：
# - review_nlp_features_v2.csv
# - review_nlp_features_v2_report.md
# ============================================================

INPUT_PATH = r"review_nlp_features.csv"
OUTPUT_PATH = r"review_nlp_features_v2.csv"
REPORT_PATH = r"review_nlp_features_v2_report.md"

KEEP_REGIONS = {"cn", "jp", "en"}
QUALITY_THRESHOLD = 0.45
VERY_SHORT_TEXT_LEN = 4
SHORT_TEXT_LEN = 8
MIN_TEXT_LEN = 2
ENABLE_SENTIMENT_RECALIBRATION = True

# 如果只想先做小样本试跑，改成 True
TEST_MODE = False
TEST_SAMPLE_ROWS = 30000
RANDOM_SEED = 42

# 分块读取大小
CHUNK_SIZE = 50000

# 进度显示刷新频率
PROGRESS_EVERY_ROWS = 5000
PROGRESS_EVERY_SECONDS = 1.2

# =========================
# 多语言强情感词（保守、少量）
# =========================
STRONG_POSITIVE_CUES = [
    "好玩", "神作", "喜欢", "推荐", "不错", "优秀", "棒", "爽", "有趣", "值得",
    "great", "excellent", "amazing", "love", "fun", "masterpiece", "recommend", "awesome",
    "面白い", "最高", "好き", "良い", "素晴らしい", "神ゲー"
]

STRONG_NEGATIVE_CUES = [
    "垃圾", "差评", "劝退", "坐牢", "卡顿", "崩溃", "无聊", "失望", "恶心", "傻逼", "孤儿",
    "bad", "terrible", "awful", "worst", "hate", "boring", "trash", "uninstall", "cash grab",
    "つまらない", "最悪", "ひどい", "嫌い", "微妙", "ゴミ"
]

# =========================
# 明显低质量 / 非游戏体验类噪声模式
# =========================
LOW_QUALITY_PATTERNS = {
    "points_farming": [
        r"奖励这条评论", r"给我点赞", r"求赞", r"求奖励", r"点数", r"牛子", r"头像和背景",
        r"award this review", r"give me awards", r"please award", r"like this review"
    ],
    "store_ui_protest": [
        r"购买按钮", r"purchase button", r"put back the purchase button", r"商店按钮"
    ],
    "connection_spam": [
        r"尝试连接中\s*\(\d+/\d+\)", r"connecting\s*\(\d+/\d+\)", r"接続中"
    ],
    "ascii_art_or_symbol_spam": [
        r"[⠁-⣿]{8,}", r"[█▓▒░■□◆◇◣◤◥◢]{6,}", r"[/\\_|\-]{10,}"
    ],
    "pure_emotion_low_info": [
        r"^[:;xX8][-^]?[)D(P/\\(|]+$", r"^:+\($", r"^w+$", r"^z+$"
    ]
}

GAMEPLAY_RELATED_HINTS = [
    "剧情", "画面", "音乐", "美术", "玩法", "联机", "优化", "bug", "卡顿", "难", "操作", "战斗", "探索",
    "story", "plot", "music", "graphics", "visual", "gameplay", "combat", "co-op", "coop", "performance",
    "difficulty", "controls", "exploration", "content", "character", "multiplayer", "fps", "lag", "bug",
    "ストーリー", "音楽", "グラフィック", "戦闘", "探索", "協力", "難しい", "操作", "最適化"
]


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


def lowercase_text(text):
    return normalize_text(text).lower()


def has_any_pattern(text, patterns):
    for p in patterns:
        if re.search(p, text, flags=re.IGNORECASE):
            return True
    return False


def count_matches(text, cues):
    text_l = lowercase_text(text)
    return sum(1 for cue in cues if cue.lower() in text_l)


def get_text_metrics(text):
    text = normalize_text(text)
    visible_chars = [ch for ch in text if not ch.isspace()]
    length = len(visible_chars)
    if length == 0:
        return {
            "char_len": 0,
            "alpha_num_len": 0,
            "unique_ratio": 0.0,
            "symbol_ratio": 1.0,
            "digit_ratio": 0.0,
        }

    alpha_num_len = sum(ch.isalnum() for ch in visible_chars)
    symbol_len = sum((not ch.isalnum()) for ch in visible_chars)
    digit_len = sum(ch.isdigit() for ch in visible_chars)
    unique_ratio = len(set(visible_chars)) / max(length, 1)

    return {
        "char_len": length,
        "alpha_num_len": alpha_num_len,
        "unique_ratio": unique_ratio,
        "symbol_ratio": symbol_len / max(length, 1),
        "digit_ratio": digit_len / max(length, 1),
    }


def repetition_penalty(text):
    text_l = lowercase_text(text)

    # 例如“尝试连接中(1/9)...尝试连接中(2/9)...”这类片段重复
    repeated_chunks = re.findall(r"(.{2,12}?)\1{2,}", text_l)
    if repeated_chunks:
        return 0.35

    # 常见短 token 重复过多
    tokens = re.findall(r"[a-zA-Z0-9\u3040-\u30ff\u4e00-\u9fff]+", text_l)
    if len(tokens) >= 8:
        c = Counter(tokens)
        most_common = c.most_common(1)[0][1]
        if most_common / len(tokens) >= 0.45:
            return 0.18

    return 0.0


def gameplay_hint_count(text):
    text_l = lowercase_text(text)
    return sum(1 for hint in GAMEPLAY_RELATED_HINTS if hint.lower() in text_l)


def evaluate_review_quality(row):
    text = normalize_text(row.get("review", ""))
    matched_aspects = str(row.get("matched_aspects", "") or "").strip()
    aspect_json = safe_json_loads(row.get("aspect_sentiment_json", "{}"), {})
    sentiment_label = str(row.get("sentiment_label", "") or "").strip().lower()
    vote_consistency = float(pd.to_numeric(row.get("vote_sentiment_consistency", np.nan), errors="coerce"))

    metrics = get_text_metrics(text)
    score = 1.0
    reasons = []

    if metrics["char_len"] <= 0:
        return 0.0, ["empty_review"]

    if metrics["char_len"] < MIN_TEXT_LEN:
        score -= 0.80
        reasons.append("too_short")
    elif metrics["char_len"] < VERY_SHORT_TEXT_LEN:
        score -= 0.55
        reasons.append("very_short")
    elif metrics["char_len"] < SHORT_TEXT_LEN:
        score -= 0.22
        reasons.append("short_text")

    if metrics["alpha_num_len"] <= 1:
        score -= 0.40
        reasons.append("almost_no_text")

    if metrics["symbol_ratio"] >= 0.55:
        score -= 0.30
        reasons.append("too_many_symbols")

    if metrics["unique_ratio"] <= 0.22 and metrics["char_len"] >= 10:
        score -= 0.20
        reasons.append("low_character_diversity")

    rep_pen = repetition_penalty(text)
    if rep_pen > 0:
        score -= rep_pen
        reasons.append("high_repetition")

    for reason_name, patterns in LOW_QUALITY_PATTERNS.items():
        if has_any_pattern(text, patterns):
            if reason_name == "points_farming":
                score -= 0.75
            elif reason_name == "store_ui_protest":
                score -= 0.55
            elif reason_name == "connection_spam":
                score -= 0.75
            elif reason_name == "ascii_art_or_symbol_spam":
                score -= 0.65
            elif reason_name == "pure_emotion_low_info":
                score -= 0.60
            reasons.append(reason_name)

    if sentiment_label == "neutral" and matched_aspects == "" and not aspect_json and metrics["char_len"] < 12:
        score -= 0.18
        reasons.append("neutral_and_no_aspect_short")

    if matched_aspects == "" and not aspect_json and gameplay_hint_count(text) == 0 and metrics["char_len"] < 18:
        score -= 0.18
        reasons.append("low_gameplay_signal")

    if not math.isnan(vote_consistency) and vote_consistency == 0:
        score -= 0.12
        reasons.append("vote_sentiment_inconsistent")

    score = max(0.0, min(1.0, score))
    return score, sorted(set(reasons))


def detect_strong_orientation(text):
    pos_hits = count_matches(text, STRONG_POSITIVE_CUES)
    neg_hits = count_matches(text, STRONG_NEGATIVE_CUES)
    if pos_hits == 0 and neg_hits == 0:
        return "none"
    if neg_hits >= pos_hits + 1:
        return "negative"
    if pos_hits >= neg_hits + 1:
        return "positive"
    return "mixed"


def recalibrate_sentiment(row):
    raw_score = float(pd.to_numeric(row.get("sentiment_score", 0.0), errors="coerce"))
    raw_label = str(row.get("sentiment_label", "neutral") or "neutral").strip().lower()
    voted_up = row.get("voted_up", np.nan)
    if pd.isna(voted_up):
        voted_up = None
    else:
        voted_up = bool(voted_up)

    text = normalize_text(row.get("review", ""))
    orientation = detect_strong_orientation(text)

    new_score = raw_score
    new_label = raw_label
    adjusted = False

    # 只做保守修正：强语义 + 投票方向一致时才改
    if ENABLE_SENTIMENT_RECALIBRATION:
        if raw_label == "neutral":
            if orientation == "negative" and voted_up is False:
                new_score = -0.65
                new_label = "negative"
                adjusted = True
            elif orientation == "positive" and voted_up is True:
                new_score = 0.65
                new_label = "positive"
                adjusted = True
        elif raw_label == "positive":
            if orientation == "negative" and voted_up is False and raw_score > -0.2:
                new_score = -0.65
                new_label = "negative"
                adjusted = True
        elif raw_label == "negative":
            if orientation == "positive" and voted_up is True and raw_score < 0.2:
                new_score = 0.65
                new_label = "positive"
                adjusted = True

    return new_score, new_label, adjusted


def adjust_aspect_sentiments(aspect_json_str, old_score, new_score):
    aspect_json = safe_json_loads(aspect_json_str, {})
    if not aspect_json:
        return json.dumps({}, ensure_ascii=False)

    delta = new_score - old_score
    if abs(delta) < 1e-9:
        return json.dumps(aspect_json, ensure_ascii=False)

    out = {}
    for aspect, value in aspect_json.items():
        try:
            v = float(value)
        except Exception:
            continue
        nv = float(np.clip(v + 0.50 * delta, -1.0, 1.0))
        out[aspect] = round(nv, 6)
    return json.dumps(out, ensure_ascii=False)


def count_file_rows(csv_path):
    total = 0
    with open(csv_path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            total += chunk.count(b"\n")
    return max(total - 1, 0)


class ProgressTracker:
    def __init__(self, total_rows):
        self.total_rows = max(int(total_rows), 0)
        self.start_time = time.time()
        self.last_print_time = self.start_time
        self.last_print_rows = 0
        self.processed_rows = 0

    @staticmethod
    def _fmt_seconds(seconds):
        seconds = max(float(seconds), 0.0)
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        return f"{m:02d}:{s:02d}"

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
            pct = self.processed_rows / self.total_rows * 100
            msg = (
                f"\r{self._bar()} {pct:6.2f}%  "
                f"{self.processed_rows:,}/{self.total_rows:,}  "
                f"elapsed={self._fmt_seconds(elapsed)}  "
                f"speed={speed:,.0f} rows/s  "
                f"eta={self._fmt_seconds(eta)}"
            )
        else:
            msg = (
                f"\r{self._bar()} rows={self.processed_rows:,}  "
                f"elapsed={self._fmt_seconds(elapsed)}  "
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


class SummaryStats:
    def __init__(self):
        self.input_rows = 0
        self.output_rows = 0
        self.adjusted_rows = 0
        self.quality_sum = 0.0
        self.quality_sq_sum = 0.0
        self.quality_min = None
        self.quality_max = None
        self.flag_counter = Counter()
        self.before_label_counter = Counter()
        self.after_label_counter = Counter()
        self.dropped_examples = []

    def add_quality(self, score):
        self.quality_sum += score
        self.quality_sq_sum += score * score
        self.quality_min = score if self.quality_min is None else min(self.quality_min, score)
        self.quality_max = score if self.quality_max is None else max(self.quality_max, score)

    def maybe_add_dropped_example(self, row, score, flags):
        if len(self.dropped_examples) >= 20:
            return
        self.dropped_examples.append({
            "app_id": row.get("app_id", ""),
            "language": row.get("language", ""),
            "region": row.get("region", ""),
            "sentiment_label": row.get("sentiment_label", ""),
            "voted_up": row.get("voted_up", ""),
            "review_quality_score": round(score, 6),
            "quality_flags": json.dumps(flags, ensure_ascii=False),
            "review": normalize_text(row.get("review", "")),
        })

    def quality_desc_text(self):
        if self.input_rows == 0:
            return "count    0"
        mean = self.quality_sum / self.input_rows
        var = max(self.quality_sq_sum / self.input_rows - mean * mean, 0.0)
        std = math.sqrt(var)
        lines = [
            f"count    {self.input_rows:.0f}",
            f"mean     {mean:.6f}",
            f"std      {std:.6f}",
            f"min      {0.0 if self.quality_min is None else self.quality_min:.6f}",
            f"max      {0.0 if self.quality_max is None else self.quality_max:.6f}",
        ]
        return "\n".join(lines)


def process_chunk(chunk_df, summary, tracker):
    if "region" in chunk_df.columns:
        chunk_df["region"] = chunk_df["region"].astype(str).str.lower().str.strip()
        chunk_df = chunk_df[chunk_df["region"].isin(KEEP_REGIONS)].copy()

    if len(chunk_df) == 0:
        return pd.DataFrame()

    if "aspect_sentiment_json" not in chunk_df.columns:
        chunk_df["aspect_sentiment_json"] = "{}"
    if "matched_aspects" not in chunk_df.columns:
        chunk_df["matched_aspects"] = ""
    if "vote_sentiment_consistency" not in chunk_df.columns:
        chunk_df["vote_sentiment_consistency"] = np.nan

    columns = list(chunk_df.columns)
    output_rows = []

    for values in chunk_df.itertuples(index=False, name=None):
        row = dict(zip(columns, values))

        summary.input_rows += 1
        raw_label = str(row.get("sentiment_label", ""))
        summary.before_label_counter[raw_label] += 1

        q_score, flags = evaluate_review_quality(row)
        summary.add_quality(q_score)
        for flag in flags:
            summary.flag_counter[flag] += 1

        old_score = float(pd.to_numeric(row.get("sentiment_score", 0.0), errors="coerce"))
        new_score, new_label, adjusted = recalibrate_sentiment(row)
        if adjusted:
            summary.adjusted_rows += 1

        row["review_quality_score"] = round(q_score, 6)
        row["quality_flags"] = json.dumps(flags, ensure_ascii=False)
        row["sentiment_score_raw"] = old_score
        row["sentiment_label_raw"] = raw_label
        row["sentiment_adjusted"] = int(adjusted)
        row["sentiment_score"] = round(float(new_score), 6)
        row["sentiment_label"] = new_label
        row["aspect_sentiment_json"] = adjust_aspect_sentiments(
            row.get("aspect_sentiment_json", "{}"), old_score, new_score
        )
        row["keep_for_profile"] = int(q_score >= QUALITY_THRESHOLD)

        if row["keep_for_profile"] == 1:
            output_rows.append(row)
            summary.output_rows += 1
            summary.after_label_counter[new_label] += 1
        else:
            summary.maybe_add_dropped_example(row, q_score, flags)

        tracker.add(1)

        if TEST_MODE and summary.input_rows >= TEST_SAMPLE_ROWS:
            break

    if output_rows:
        return pd.DataFrame(output_rows)

    return pd.DataFrame(columns=list(chunk_df.columns) + [
        "review_quality_score", "quality_flags", "sentiment_score_raw",
        "sentiment_label_raw", "sentiment_adjusted", "keep_for_profile"
    ])


def write_report(summary, output_path):
    kept_ratio = 0.0 if summary.input_rows == 0 else summary.output_rows / summary.input_rows

    lines = []
    lines.append("# G4.1.1 清洗报告\n")
    lines.append(f"- 输入行数: {summary.input_rows:,}")
    lines.append(f"- 输出行数: {summary.output_rows:,}")
    lines.append(f"- 保留比例: {kept_ratio:.2%}")
    lines.append(f"- 情感纠偏条数: {summary.adjusted_rows:,}\n")

    lines.append("## 质量分概览")
    lines.append(summary.quality_desc_text())
    lines.append("")

    lines.append("## 常见低质量原因 Top 20")
    for flag, cnt in summary.flag_counter.most_common(20):
        lines.append(f"- {flag}: {cnt:,}")
    lines.append("")

    lines.append("## 情感标签分布（清洗前）")
    if summary.before_label_counter:
        lines.append(pd.Series(summary.before_label_counter).sort_values(ascending=False).to_string())
    else:
        lines.append("无")
    lines.append("")

    lines.append("## 情感标签分布（清洗后）")
    if summary.after_label_counter:
        lines.append(pd.Series(summary.after_label_counter).sort_values(ascending=False).to_string())
    else:
        lines.append("无")
    lines.append("")

    lines.append("## 被过滤示例（前 20 条）")
    if summary.dropped_examples:
        show_cols = [
            "app_id", "language", "region", "sentiment_label", "voted_up",
            "review_quality_score", "quality_flags", "review"
        ]
        lines.append("\t".join(show_cols))
        for row in summary.dropped_examples:
            lines.append("\t".join(str(row.get(c, "")) for c in show_cols))
    else:
        lines.append("无")
    lines.append("")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    print("========== 开始执行 G4.1.1 review_nlp_features 去噪 ==========")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_PATH}")

    total_rows = count_file_rows(INPUT_PATH)
    print(f"预估待处理行数: {total_rows:,}")
    print(f"分块大小: {CHUNK_SIZE:,}")
    if TEST_MODE:
        print(f"当前为测试模式，最多处理: {TEST_SAMPLE_ROWS:,} 行")

    summary = SummaryStats()
    tracker = ProgressTracker(total_rows=TEST_SAMPLE_ROWS if TEST_MODE else total_rows)

    first_write = True
    processed_limit_reached = False

    reader = pd.read_csv(INPUT_PATH, low_memory=False, chunksize=CHUNK_SIZE)

    for chunk_idx, chunk_df in enumerate(reader, start=1):
        print(f"\n[Chunk {chunk_idx}] 读取到 {len(chunk_df):,} 行，开始处理...")
        out_chunk = process_chunk(chunk_df, summary, tracker)

        if len(out_chunk) > 0:
            out_chunk.to_csv(
                OUTPUT_PATH,
                mode="w" if first_write else "a",
                header=first_write,
                index=False,
                encoding="utf-8-sig"
            )
            first_write = False

        if TEST_MODE and summary.input_rows >= TEST_SAMPLE_ROWS:
            processed_limit_reached = True
            break

    tracker.finish()

    if first_write:
        pd.DataFrame().to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    write_report(summary, REPORT_PATH)

    print("\n========== 执行完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"报告文件: {REPORT_PATH}")
    print(f"输入行数: {summary.input_rows:,}")
    print(f"输出行数: {summary.output_rows:,}")
    print(f"保留比例: {summary.output_rows / max(summary.input_rows, 1):.2%}")
    print(f"情感纠偏条数: {summary.adjusted_rows:,}")

    if processed_limit_reached:
        print("提示: 因 TEST_MODE 达到上限而提前结束。")


if __name__ == "__main__":
    main()