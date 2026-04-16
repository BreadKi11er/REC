import ast
import json
import math
import os
import re
import time
from collections import Counter, defaultdict

import pandas as pd

# ============================================================
# A5.5.1_rerank_anime_recommendations_with_structure.py
# 目标：
# 1) 在 anime_recommendations_v4.csv 基础上做结构化重排
# 2) 充分利用 anime_creator_profile.csv 中的 creator/studio/source 信息
# 3) 输出 anime_recommendations_v5_structured.csv
# ============================================================

INPUT_RECOMMENDATION_CSV = r"anime_recommendations_v4.csv"
INPUT_CREATOR_PROFILE_CSV = r"anime_creator_profile.csv"

OUTPUT_RECOMMENDATION_CSV = r"anime_recommendations_v5_structured.csv"
OUTPUT_REPORT_MD = r"A5.5.1_structured_rerank_report.md"

TEST_MODE = False
TEST_MAX_ROWS = 100000

PROGRESS_EVERY_ROWS = 3000
PROGRESS_EVERY_SECONDS = 1.2

# =========================
# rerank 参数
# =========================

# bonus
BONUS_CORE_CREATOR_OVERLAP = 0.060
BONUS_DIRECTOR_SCRIPT_OVERLAP = 0.040
BONUS_STUDIO_OVERLAP = 0.035
BONUS_SOURCE_OVERLAP = 0.020

# penalty
PENALTY_THEME_ONLY_NO_STRUCTURE = 0.070
PENALTY_HIGH_NLP_NO_STRUCTURE = 0.050
PENALTY_LOW_CLUSTER_NO_STRUCTURE = 0.020

# 规则阈值
HIGH_THEME_NORM = 0.55
HIGH_NLP_NORM = 0.60
LOW_CREATOR_NORM = 0.04
LOW_CLUSTER = 0.40

# 最终结构分权重
STRUCTURAL_SCORE_WEIGHT = 0.10

# =========================
# 字段白名单
# =========================

STRUCTURE_FIELDS = [
    "creator_core_list_json",
    "director_list_json",
    "series_composition_list_json",
    "script_list_json",
    "character_design_list_json",
    "studios_list_json",
    "source_list_json",
    "animation_production_list_json",
    "original_work_list_json",
]

# =========================
# 噪声词
# =========================

DROP_EXACT = {
    "",
    "add some",
    "nan",
    "none",
    "null",
    "[]",
    "{}"
}

DROP_REGEX = [
    r"^\d+$",
    r"^\d+\)$",
    r"^\(\d+\)$",
    r"^[\W_]+$",
    r"^h[1-6]$",
]


def normalize_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    return x


def normalize_id(x):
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


def safe_json_loads(x, default):
    if pd.isna(x) or x == "":
        return default
    try:
        return json.loads(x)
    except Exception:
        return default


def parse_list_like_cell(x):
    """
    兼容：
    - JSON list
    - python list string
    - 普通字符串
    """
    if pd.isna(x):
        return []

    s = str(x).strip()
    if not s:
        return []

    if s.startswith("[") and s.endswith("]"):
        try:
            vals = json.loads(s)
            if isinstance(vals, list):
                return vals
        except Exception:
            pass
        try:
            vals = ast.literal_eval(s)
            if isinstance(vals, list):
                return vals
        except Exception:
            pass

    return [s]


def clean_person_like_token(x):
    x = normalize_text(x)

    if not x:
        return ""

    # 去掉前缀说明词：如 协力：xxx / 副：xxx / 动作分镜：xxx
    if "：" in x:
        right = x.split("：")[-1].strip()
        if right:
            x = right

    # 去掉括号中的集数/说明
    x = re.sub(r"\([^)]*\)", "", x)
    x = re.sub(r"（[^）]*）", "", x)

    x = normalize_text(x)
    x_l = x.lower()

    if x_l in DROP_EXACT:
        return ""

    for p in DROP_REGEX:
        if re.fullmatch(p, x_l):
            return ""

    # 去掉纯数字碎片
    if re.fullmatch(r"[0-9\s|/,\-]+", x):
        return ""

    return x_l


def clean_source_token(x):
    x = normalize_text(x).lower()
    if x in DROP_EXACT:
        return ""
    x = re.sub(r"\([^)]*\)", "", x)
    x = re.sub(r"（[^）]*）", "", x)
    x = normalize_text(x).lower()
    for p in DROP_REGEX:
        if re.fullmatch(p, x):
            return ""
    return x


def clean_list_field(values, cleaner):
    out = []
    seen = set()
    for v in values:
        cv = cleaner(v)
        if cv and cv not in seen:
            out.append(cv)
            seen.add(cv)
    return out


def jaccard(a, b):
    a = set(a)
    b = set(b)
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


def load_creator_profile(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到 creator profile 文件: {path}")

    df = pd.read_csv(path, low_memory=False)

    need = ["anime_uid", "title_display"] + STRUCTURE_FIELDS
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise ValueError(f"creator profile 缺少必要列: {missing}")

    df["anime_uid"] = df["anime_uid"].map(normalize_id)

    lookup = {}

    for _, row in df.iterrows():
        anime_uid = row["anime_uid"]
        if not anime_uid:
            continue

        creator_core = clean_list_field(
            parse_list_like_cell(row.get("creator_core_list_json", "[]")),
            clean_person_like_token
        )
        directors = clean_list_field(
            parse_list_like_cell(row.get("director_list_json", "[]")),
            clean_person_like_token
        )
        series_comp = clean_list_field(
            parse_list_like_cell(row.get("series_composition_list_json", "[]")),
            clean_person_like_token
        )
        scripts = clean_list_field(
            parse_list_like_cell(row.get("script_list_json", "[]")),
            clean_person_like_token
        )
        char_design = clean_list_field(
            parse_list_like_cell(row.get("character_design_list_json", "[]")),
            clean_person_like_token
        )
        studios = clean_list_field(
            parse_list_like_cell(row.get("studios_list_json", "[]")),
            clean_source_token
        )
        animation_prod = clean_list_field(
            parse_list_like_cell(row.get("animation_production_list_json", "[]")),
            clean_source_token
        )
        source_list = clean_list_field(
            parse_list_like_cell(row.get("source_list_json", "[]")),
            clean_source_token
        )
        original_work = clean_list_field(
            parse_list_like_cell(row.get("original_work_list_json", "[]")),
            clean_person_like_token
        )

        # 合并 studio 相关
        studio_all = sorted(set(studios + animation_prod))

        # 合并 director/script 主创集合
        creator_struct = sorted(set(creator_core + directors + series_comp + scripts + char_design + original_work))

        lookup[anime_uid] = {
            "title_display": normalize_text(row.get("title_display", "")),
            "creator_core": set(creator_core),
            "directors": set(directors),
            "series_comp": set(series_comp),
            "scripts": set(scripts),
            "char_design": set(char_design),
            "studio_all": set(studio_all),
            "source_list": set(source_list),
            "creator_struct": set(creator_struct),
        }

    return lookup


def compute_structure_features(src, rec):
    creator_core_overlap = jaccard(src["creator_core"], rec["creator_core"])

    director_script_src = src["directors"] | src["series_comp"] | src["scripts"]
    director_script_rec = rec["directors"] | rec["series_comp"] | rec["scripts"]
    director_script_overlap = jaccard(director_script_src, director_script_rec)

    char_design_overlap = jaccard(src["char_design"], rec["char_design"])
    studio_overlap = jaccard(src["studio_all"], rec["studio_all"])
    source_overlap = 1.0 if len(src["source_list"] & rec["source_list"]) > 0 and len(src["source_list"]) > 0 and len(rec["source_list"]) > 0 else 0.0
    creator_struct_overlap = jaccard(src["creator_struct"], rec["creator_struct"])

    structural_score = (
        0.35 * creator_core_overlap +
        0.20 * director_script_overlap +
        0.10 * char_design_overlap +
        0.20 * studio_overlap +
        0.15 * source_overlap
    )

    return {
        "creator_core_overlap": round(creator_core_overlap, 6),
        "director_script_overlap": round(director_script_overlap, 6),
        "char_design_overlap": round(char_design_overlap, 6),
        "studio_overlap": round(studio_overlap, 6),
        "source_overlap": round(source_overlap, 6),
        "creator_struct_overlap": round(creator_struct_overlap, 6),
        "structural_score": round(structural_score, 6),
    }


def rerank_row(row, creator_lookup, stats):
    source_id = normalize_id(row.get("source_anime_uid", ""))
    rec_id = normalize_id(row.get("rec_anime_uid", ""))

    src = creator_lookup.get(source_id)
    rec = creator_lookup.get(rec_id)

    final_score = safe_float(row.get("final_score", 0.0))
    theme_norm = safe_float(row.get("theme_similarity_norm", 0.0))
    creator_norm = safe_float(row.get("effective_creator_similarity_norm", 0.0))
    nlp_norm = safe_float(row.get("effective_nlp_similarity_norm", 0.0))
    cluster_alignment = safe_float(row.get("cluster_alignment", 0.0))

    if src is None or rec is None:
        return {
            "creator_core_overlap": 0.0,
            "director_script_overlap": 0.0,
            "char_design_overlap": 0.0,
            "studio_overlap": 0.0,
            "source_overlap": 0.0,
            "creator_struct_overlap": 0.0,
            "structural_score": 0.0,
            "structure_bonus": 0.0,
            "structure_penalty": 0.0,
            "rerank_score": final_score,
            "rerank_reasons": "missing_creator_profile"
        }

    feat = compute_structure_features(src, rec)

    bonus = 0.0
    penalty = 0.0
    reasons = []

    if feat["creator_core_overlap"] > 0:
        bonus += BONUS_CORE_CREATOR_OVERLAP * min(feat["creator_core_overlap"] / 0.20, 1.0)
        reasons.append("core_creator_overlap")
        stats["reason_counter"]["core_creator_overlap"] += 1

    if feat["director_script_overlap"] > 0:
        bonus += BONUS_DIRECTOR_SCRIPT_OVERLAP * min(feat["director_script_overlap"] / 0.20, 1.0)
        reasons.append("director_script_overlap")
        stats["reason_counter"]["director_script_overlap"] += 1

    if feat["studio_overlap"] > 0:
        bonus += BONUS_STUDIO_OVERLAP * min(feat["studio_overlap"] / 0.34, 1.0)
        reasons.append("studio_overlap")
        stats["reason_counter"]["studio_overlap"] += 1

    if feat["source_overlap"] > 0:
        bonus += BONUS_SOURCE_OVERLAP
        reasons.append("source_overlap")
        stats["reason_counter"]["source_overlap"] += 1

    # 主题强，但结构完全空：惩罚
    if theme_norm > HIGH_THEME_NORM and feat["structural_score"] == 0 and creator_norm < LOW_CREATOR_NORM:
        penalty += PENALTY_THEME_ONLY_NO_STRUCTURE
        reasons.append("theme_only_no_structure")
        stats["reason_counter"]["theme_only_no_structure"] += 1

    # NLP 强但结构仍空：惩罚
    if nlp_norm > HIGH_NLP_NORM and feat["structural_score"] == 0 and creator_norm < LOW_CREATOR_NORM:
        penalty += PENALTY_HIGH_NLP_NO_STRUCTURE
        reasons.append("high_nlp_no_structure")
        stats["reason_counter"]["high_nlp_no_structure"] += 1

    # cluster 也不强，进一步小惩罚
    if cluster_alignment < LOW_CLUSTER and feat["structural_score"] == 0:
        penalty += PENALTY_LOW_CLUSTER_NO_STRUCTURE
        reasons.append("low_cluster_no_structure")
        stats["reason_counter"]["low_cluster_no_structure"] += 1

    rerank_score = final_score + bonus - penalty + STRUCTURAL_SCORE_WEIGHT * feat["structural_score"]

    return {
        **feat,
        "structure_bonus": round(bonus, 6),
        "structure_penalty": round(penalty, 6),
        "rerank_score": round(rerank_score, 6),
        "rerank_reasons": "|".join(reasons) if reasons else ""
    }


def main():
    print("========== 开始执行 A5.5.1 动画结构化重排 ==========")

    if not os.path.exists(INPUT_RECOMMENDATION_CSV):
        raise FileNotFoundError(f"找不到输入推荐文件: {INPUT_RECOMMENDATION_CSV}")

    creator_lookup = load_creator_profile(INPUT_CREATOR_PROFILE_CSV)
    print(f"已加载 creator profile 数: {len(creator_lookup):,}")

    rec_df = pd.read_csv(INPUT_RECOMMENDATION_CSV, low_memory=False)

    if TEST_MODE:
        rec_df = rec_df.head(TEST_MAX_ROWS).copy()

    required_cols = {
        "source_anime_uid", "source_title_display", "region", "rank",
        "rec_anime_uid", "rec_title_display", "final_score",
        "theme_similarity_norm", "effective_creator_similarity_norm",
        "effective_nlp_similarity_norm", "cluster_alignment"
    }
    missing = [c for c in required_cols if c not in rec_df.columns]
    if missing:
        raise ValueError(f"recommendation 文件缺少必要列: {missing}")

    total_rows = len(rec_df)
    print(f"待处理推荐行数: {total_rows:,}")

    tracker = ProgressTracker(total_rows)
    stats = {"reason_counter": Counter()}

    extra_rows = []
    for _, row in rec_df.iterrows():
        extra_rows.append(rerank_row(row, creator_lookup, stats))
        tracker.add(1)

    tracker.finish()

    extra_df = pd.DataFrame(extra_rows)
    out_df = rec_df.copy()
    for col in extra_df.columns:
        out_df[col] = extra_df[col]

    out_df["rank_old_v4"] = out_df["rank"]

    out_df["source_anime_uid"] = out_df["source_anime_uid"].map(normalize_id)
    out_df["rec_anime_uid"] = out_df["rec_anime_uid"].map(normalize_id)
    out_df["region"] = out_df["region"].astype(str).str.strip().str.lower()

    out_df = out_df.sort_values(
        by=["source_anime_uid", "region", "rerank_score", "final_score", "theme_similarity_norm"],
        ascending=[True, True, False, False, False]
    ).reset_index(drop=True)

    out_df["rank"] = out_df.groupby(["source_anime_uid", "region"]).cumcount() + 1
    out_df["rank_delta"] = out_df["rank_old_v4"] - out_df["rank"]

    out_df.to_csv(OUTPUT_RECOMMENDATION_CSV, index=False, encoding="utf-8-sig")

    lines = []
    lines.append("# A5.5.1 结构化重排报告\n")
    lines.append(f"- 输入推荐行数: {len(rec_df):,}")
    lines.append(f"- 输出推荐行数: {len(out_df):,}")
    lines.append("")

    lines.append("## 结构化规则触发计数")
    if stats["reason_counter"]:
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        lines.append(reason_df.to_string(index=False))
    else:
        lines.append("无")
    lines.append("")

    show_cols = [
        "source_title_display", "region", "rec_title_display",
        "rank_old_v4", "rank", "rank_delta",
        "final_score", "rerank_score",
        "theme_similarity_norm", "effective_creator_similarity_norm", "effective_nlp_similarity_norm",
        "creator_core_overlap", "director_script_overlap", "char_design_overlap",
        "studio_overlap", "source_overlap", "structural_score",
        "structure_bonus", "structure_penalty", "rerank_reasons"
    ]
    show_cols = [c for c in show_cols if c in out_df.columns]

    moved_up = out_df.sort_values(
        by=["rank_delta", "rerank_score"],
        ascending=[False, False]
    )

    lines.append("## 排名前移最大 Top 100")
    lines.append(moved_up.head(100)[show_cols].to_string(index=False))
    lines.append("")

    moved_down = out_df.sort_values(
        by=["rank_delta", "rerank_score"],
        ascending=[True, False]
    )

    lines.append("## 排名后移最大 Top 100")
    lines.append(moved_down.head(100)[show_cols].to_string(index=False))
    lines.append("")

    with open(OUTPUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("\n========== A5.5.1 执行完成 ==========")
    print(f"输出推荐文件: {OUTPUT_RECOMMENDATION_CSV}")
    print(f"输出报告: {OUTPUT_REPORT_MD}")

    if stats["reason_counter"]:
        print("\n[Top 结构化规则触发]")
        reason_df = pd.DataFrame(
            [{"reason": k, "count": v} for k, v in stats["reason_counter"].items()]
        ).sort_values("count", ascending=False)
        print(reason_df.head(20).to_string(index=False))


if __name__ == "__main__":
    main()