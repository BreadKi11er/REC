import ast
import json
import math
import os
import re
import time
from collections import Counter

import pandas as pd

# ============================================================
# G4.3.1_guardrail_rerank_recommendations.py
# 目标：
# 1) 读取 region_recommendations_nlp_v3.csv
# 2) 读取 steam_games_meta.csv
# 3) 用 genres/categories 结构重合 + meta/nlp 失衡度，做 guardrail 重排
# 4) 输出 region_recommendations_nlp_v4_guardrail.csv
# 5) 输出重排报告
# ============================================================

INPUT_RECOMMENDATION_CSV = r"region_recommendations_nlp_v3.csv"
INPUT_META_CSV = r"steam_games_meta.csv"

OUTPUT_RECOMMENDATION_CSV = r"region_recommendations_nlp_v4_guardrail.csv"
OUTPUT_REPORT_MD = r"G4.3.1_guardrail_rerank_report.md"

TEST_MODE = False
TEST_MAX_ROWS = 100000

PROGRESS_EVERY_ROWS = 3000
PROGRESS_EVERY_SECONDS = 1.2

# ========== Guardrail 参数 ==========
VERY_LOW_META = 0.03
LOW_META = 0.08
MID_LOW_META = 0.12

VERY_LOW_STRUCT = 0.05
LOW_STRUCT = 0.12

BIG_NLP_META_GAP = 0.75
MID_NLP_META_GAP = 0.60
SMALL_NLP_META_GAP = 0.45

GOOD_GENRE_JACCARD = 0.25
MID_GENRE_JACCARD = 0.12
GOOD_CATEGORY_JACCARD = 0.25
MID_CATEGORY_JACCARD = 0.12


def normalize_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    return x


def normalize_app_id(x):
    x = normalize_text(x)
    if not x:
        return ""
    x = x.replace(".0", "")
    if "." in x:
        x = x.split(".")[0]
    return x


def safe_float(x, default=0.0):
    try:
        v = float(pd.to_numeric(x, errors="coerce"))
        if math.isnan(v):
            return default
        return v
    except Exception:
        return default


def parse_list_like_cell(x):
    """
    兼容多种格式：
    - ["Action", "Adventure"]
    - ['Action', 'Adventure']
    - Action,Adventure
    - Action; Adventure
    - Action | Adventure
    """
    if pd.isna(x):
        return set()

    s = str(x).strip()
    if not s:
        return set()

    if s.startswith("[") and s.endswith("]"):
        try:
            vals = json.loads(s)
            if isinstance(vals, list):
                return {normalize_text(v).lower() for v in vals if normalize_text(v)}
        except Exception:
            pass
        try:
            vals = ast.literal_eval(s)
            if isinstance(vals, list):
                return {normalize_text(v).lower() for v in vals if normalize_text(v)}
        except Exception:
            pass

    parts = re.split(r"[;,|/]+", s)
    out = set()
    for p in parts:
        p = normalize_text(p).lower()
        if p:
            out.add(p)
    return out


def jaccard(a, b):
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    if union == 0:
        return 0.0
    return inter / union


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
            pct = self.processed_rows / self.total_rows * 100.0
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


def load_meta_lookup(meta_path):
    if not os.path.exists(meta_path):
        raise FileNotFoundError(f"找不到 steam meta 文件: {meta_path}")

    meta_df = pd.read_csv(meta_path, low_memory=False)

    needed = ["app_id", "genres", "categories", "name"]
    missing = [c for c in needed if c not in meta_df.columns]
    if missing:
        raise ValueError(f"steam_games_meta.csv 缺少必要列: {missing}")

    meta_df["app_id"] = meta_df["app_id"].map(normalize_app_id)

    lookup = {}
    for _, row in meta_df.iterrows():
        app_id = row["app_id"]
        if not app_id:
            continue
        lookup[app_id] = {
            "name": normalize_text(row.get("name", "")),
            "genres_set": parse_list_like_cell(row.get("genres", "")),
            "categories_set": parse_list_like_cell(row.get("categories", "")),
        }
    return lookup


def compute_guardrail(row, meta_lookup, stats):
    source_app_id = normalize_app_id(row.get("source_app_id", ""))
    rec_app_id = normalize_app_id(row.get("rec_app_id", ""))

    src_meta = meta_lookup.get(source_app_id, {})
    rec_meta = meta_lookup.get(rec_app_id, {})

    src_genres = src_meta.get("genres_set", set())
    src_categories = src_meta.get("categories_set", set())
    rec_genres = rec_meta.get("genres_set", set())
    rec_categories = rec_meta.get("categories_set", set())

    genre_jaccard = jaccard(src_genres, rec_genres)
    category_jaccard = jaccard(src_categories, rec_categories)
    struct_overlap = max(genre_jaccard, category_jaccard)

    final_score = safe_float(row.get("final_score", 0.0))
    meta_norm = safe_float(row.get("meta_similarity_norm", 0.0))
    nlp_norm = safe_float(row.get("nlp_similarity_norm", 0.0))
    region_stat_alignment = safe_float(row.get("region_stat_alignment", 0.0))
    regional_quality = safe_float(row.get("regional_quality", 0.0))

    gap = nlp_norm - meta_norm

    penalty = 0.0
    bonus = 0.0
    reasons = []

    if meta_norm < VERY_LOW_META:
        penalty += 0.08
        reasons.append("very_low_meta")
        stats["reason_counter"]["very_low_meta"] += 1
    elif meta_norm < LOW_META:
        penalty += 0.05
        reasons.append("low_meta")
        stats["reason_counter"]["low_meta"] += 1
    elif meta_norm < MID_LOW_META:
        penalty += 0.02
        reasons.append("mid_low_meta")
        stats["reason_counter"]["mid_low_meta"] += 1

    if gap > BIG_NLP_META_GAP:
        penalty += 0.08
        reasons.append("huge_nlp_meta_gap")
        stats["reason_counter"]["huge_nlp_meta_gap"] += 1
    elif gap > MID_NLP_META_GAP:
        penalty += 0.05
        reasons.append("mid_nlp_meta_gap")
        stats["reason_counter"]["mid_nlp_meta_gap"] += 1
    elif gap > SMALL_NLP_META_GAP:
        penalty += 0.02
        reasons.append("small_nlp_meta_gap")
        stats["reason_counter"]["small_nlp_meta_gap"] += 1

    if struct_overlap < VERY_LOW_STRUCT:
        penalty += 0.05
        reasons.append("very_low_struct_overlap")
        stats["reason_counter"]["very_low_struct_overlap"] += 1
    elif struct_overlap < LOW_STRUCT:
        penalty += 0.02
        reasons.append("low_struct_overlap")
        stats["reason_counter"]["low_struct_overlap"] += 1

    if meta_norm < LOW_META and struct_overlap < VERY_LOW_STRUCT and nlp_norm > 0.80:
        penalty += 0.06
        reasons.append("cross_topic_risk")
        stats["reason_counter"]["cross_topic_risk"] += 1

    if genre_jaccard >= GOOD_GENRE_JACCARD:
        bonus += 0.03
        reasons.append("good_genre_overlap")
        stats["reason_counter"]["good_genre_overlap"] += 1
    elif genre_jaccard >= MID_GENRE_JACCARD:
        bonus += 0.015
        reasons.append("mid_genre_overlap")
        stats["reason_counter"]["mid_genre_overlap"] += 1

    if category_jaccard >= GOOD_CATEGORY_JACCARD:
        bonus += 0.02
        reasons.append("good_category_overlap")
        stats["reason_counter"]["good_category_overlap"] += 1
    elif category_jaccard >= MID_CATEGORY_JACCARD:
        bonus += 0.01
        reasons.append("mid_category_overlap")
        stats["reason_counter"]["mid_category_overlap"] += 1

    anchor_bonus = 0.0
    if meta_norm >= 0.25 and nlp_norm >= 0.75:
        anchor_bonus += 0.01
    if region_stat_alignment >= 0.92 and regional_quality >= 0.80:
        anchor_bonus += 0.005

    guardrail_score = final_score - penalty + bonus + anchor_bonus

    suspicious = 1 if (
        meta_norm < LOW_META and
        struct_overlap < VERY_LOW_STRUCT and
        nlp_norm > 0.80
    ) else 0

    if suspicious:
        stats["suspicious_rows"] += 1

    return {
        "source_app_id": source_app_id,
        "rec_app_id": rec_app_id,
        "genre_jaccard": round(genre_jaccard, 6),
        "category_jaccard": round(category_jaccard, 6),
        "struct_overlap": round(struct_overlap, 6),
        "nlp_meta_gap": round(gap, 6),
        "guardrail_penalty": round(penalty, 6),
        "guardrail_bonus": round(bonus + anchor_bonus, 6),
        "guardrail_score": round(guardrail_score, 6),
        "suspicious_cross_topic": suspicious,
        "guardrail_reasons": "|".join(reasons)
    }


def main():
    print("========== 开始执行 G4.3.1 guardrail 重排 ==========")

    if not os.path.exists(INPUT_RECOMMENDATION_CSV):
        raise FileNotFoundError(f"找不到推荐文件: {INPUT_RECOMMENDATION_CSV}")

    meta_lookup = load_meta_lookup(INPUT_META_CSV)
    print(f"已加载 meta app 数: {len(meta_lookup):,}")

    rec_df = pd.read_csv(INPUT_RECOMMENDATION_CSV, low_memory=False)
    if TEST_MODE:
        rec_df = rec_df.head(TEST_MAX_ROWS).copy()

    required_cols = {
        "source_app_id", "source_game_name", "region", "rank",
        "rec_app_id", "rec_game_name", "final_score",
        "meta_similarity_norm", "nlp_similarity_norm",
        "nlp_similarity", "region_stat_alignment",
        "regional_quality", "popularity_score"
    }
    missing = [c for c in required_cols if c not in rec_df.columns]
    if missing:
        raise ValueError(f"推荐文件缺少必要列: {missing}")

    total_rows = len(rec_df)
    print(f"待处理推荐行数: {total_rows:,}")

    tracker = ProgressTracker(total_rows)

    stats = {
        "reason_counter": Counter(),
        "suspicious_rows": 0
    }

    extra_rows = []
    for _, row in rec_df.iterrows():
        extra_rows.append(compute_guardrail(row, meta_lookup, stats))
        tracker.add(1)

    tracker.finish()

    extra_df = pd.DataFrame(extra_rows)
    out_df = rec_df.copy()

    for col in extra_df.columns:
        if col in {"source_app_id", "rec_app_id"}:
            continue
        out_df[col] = extra_df[col]

    out_df["rank_old"] = out_df["rank"]
    out_df["source_app_id"] = out_df["source_app_id"].map(normalize_app_id)
    out_df["rec_app_id"] = out_df["rec_app_id"].map(normalize_app_id)
    out_df["region"] = out_df["region"].astype(str).str.strip().str.lower()

    out_df = out_df.sort_values(
        by=["source_app_id", "region", "guardrail_score", "final_score", "nlp_similarity_norm"],
        ascending=[True, True, False, False, False]
    ).reset_index(drop=True)

    out_df["rank"] = out_df.groupby(["source_app_id", "region"]).cumcount() + 1
    out_df["rank_delta"] = out_df["rank_old"] - out_df["rank"]

    out_df.to_csv(OUTPUT_RECOMMENDATION_CSV, index=False, encoding="utf-8-sig")

    lines = []
    lines.append("# G4.3.1 guardrail 重排报告\n")
    lines.append(f"- 输入推荐行数: {len(rec_df):,}")
    lines.append(f"- 输出推荐行数: {len(out_df):,}")
    lines.append(f"- suspicious_cross_topic 行数: {stats['suspicious_rows']:,}")
    lines.append("")

    lines.append("## Guardrail 原因计数")
    if stats["reason_counter"]:
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        lines.append(reason_df.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    show_cols = [
        "source_game_name", "region", "rec_game_name",
        "rank_old", "rank", "rank_delta",
        "final_score", "guardrail_score",
        "meta_similarity_norm", "nlp_similarity_norm",
        "genre_jaccard", "category_jaccard",
        "guardrail_penalty", "guardrail_bonus",
        "guardrail_reasons"
    ]
    show_cols = [c for c in show_cols if c in out_df.columns]

    moved_up = out_df.sort_values(
        by=["rank_delta", "guardrail_score"],
        ascending=[False, False]
    )

    lines.append("## 排名前移最大 Top 80")
    lines.append(moved_up.head(80)[show_cols].to_string(index=False))
    lines.append("")

    moved_down = out_df.sort_values(
        by=["rank_delta", "guardrail_score"],
        ascending=[True, False]
    )

    lines.append("## 排名后移最大 Top 80")
    lines.append(moved_down.head(80)[show_cols].to_string(index=False))
    lines.append("")

    suspicious_df = out_df[out_df["suspicious_cross_topic"] == 1].copy()
    suspicious_df = suspicious_df.sort_values(
        by=["guardrail_penalty", "nlp_meta_gap", "guardrail_score"],
        ascending=[False, False, False]
    )

    lines.append("## suspicious_cross_topic Top 100")
    if len(suspicious_df) > 0:
        suspicious_show_cols = [c for c in show_cols if c in suspicious_df.columns]
        extra_cols = ["nlp_meta_gap", "struct_overlap", "suspicious_cross_topic"]
        for c in extra_cols:
            if c in suspicious_df.columns and c not in suspicious_show_cols:
                suspicious_show_cols.append(c)
        lines.append(suspicious_df.head(100)[suspicious_show_cols].to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("\n========== G4.3.1 执行完成 ==========")
    print(f"输出推荐文件: {OUTPUT_RECOMMENDATION_CSV}")
    print(f"输出报告: {OUTPUT_REPORT_MD}")

    print(f"\n总推荐行数: {len(out_df):,}")
    print(f"suspicious_cross_topic 行数: {stats['suspicious_rows']:,}")

    if stats["reason_counter"]:
        print("\n[Top Guardrail 原因]")
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        print(reason_df.head(20).to_string(index=False))


if __name__ == "__main__":
    main()