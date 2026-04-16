import os
import json
import math
import random
from collections import Counter

import pandas as pd

# ============================================================
# A5.9_extract_anime_csv_digest_for_llm.py
# 目标：
# 1) 对动画链路中的大 CSV 生成适合发给 ChatGPT 的 digest
# 2) 输出 markdown 摘要，尽量省 token，但保留关键结构信息
# 3) 适合 PyCharm 直接运行
# ============================================================

# =========================
# 1. 这里直接填你要抽样的文件
# =========================
INPUT_FILES = [
    "anime_recommendations_v8_filtered.csv",

]

OUTPUT_DIR = "anime_csv_digests"

# =========================
# 2. 运行参数
# =========================
MAX_SCAN_ROWS = 30000          # 每个文件最多扫描多少行
RANDOM_SAMPLE_ROWS = 10        # 全局随机样例行
GROUP_SAMPLE_ROWS = 2          # 每个关键分组最多抽几行
MAX_EXAMPLE_VALUE_LEN = 120    # 列示例值截断长度
MAX_MARKDOWN_SAMPLE_CELL = 80  # markdown 样例表格中单元格截断长度
RANDOM_SEED = 42

# =========================
# 3. 优先识别的“关键字段”
# =========================
KEY_ID_CANDIDATES = [
    "anime_uid",
    "source_anime_uid",
    "rec_anime_uid",
    "myanimelist_id",
    "bangumi_id",
    "anikore_id",
]

KEY_GROUP_CANDIDATES = [
    "region",
    "site",
    "source_anime_uid",
    "anime_uid",
]

IMPORTANT_COLUMN_HINTS = [
    "title_display",
    "source_title_display",
    "rec_title_display",
    "quality_score",
    "final_score",
    "theme_similarity",
    "creator_similarity",
    "review_nlp_similarity",
    "effective_nlp_similarity",
    "cluster_alignment",
    "franchise_penalty",
    "matched_aspects",
    "sentiment_label",
    "sentiment_score",
    "top_aspects_json",
    "creator_text",
    "theme_text",
    "studio_text",
]


def safe_str(x):
    if pd.isna(x):
        return ""
    return str(x)


def trunc_text(x, n):
    s = safe_str(x).replace("\n", " ").replace("\r", " ")
    s = " ".join(s.split())
    if len(s) <= n:
        return s
    return s[:n] + "..."


def try_read_csv(path, nrows=None):
    return pd.read_csv(path, low_memory=False, nrows=nrows)


def pick_existing_columns(columns, candidates):
    return [c for c in candidates if c in columns]


def detect_recommended_columns(df):
    cols = list(df.columns)
    recommended = []

    for c in IMPORTANT_COLUMN_HINTS:
        if c in cols and c not in recommended:
            recommended.append(c)

    for c in cols:
        lc = c.lower()
        if (
            "score" in lc or
            "similarity" in lc or
            "ratio" in lc or
            "count" in lc or
            "json" in lc or
            "text" in lc or
            "year" in lc or
            "season" in lc or
            "studio" in lc or
            "creator" in lc or
            "theme" in lc or
            "rank" in lc
        ):
            if c not in recommended:
                recommended.append(c)

    return recommended[:30]


def column_profile(series: pd.Series):
    non_null = series.notna().sum()
    total = len(series)
    non_null_ratio = 0.0 if total == 0 else non_null / total

    examples = []
    uniq_counter = Counter()

    for v in series.dropna().head(200):
        sv = trunc_text(v, MAX_EXAMPLE_VALUE_LEN)
        if sv:
            uniq_counter[sv] += 1

    examples = [x for x, _ in uniq_counter.most_common(3)]

    dtype_name = str(series.dtype)

    return {
        "dtype": dtype_name,
        "non_null_ratio": round(non_null_ratio, 4),
        "examples": examples
    }


def sample_rows_global(df, n=10):
    if len(df) == 0:
        return df.head(0).copy()
    take = min(n, len(df))
    return df.sample(n=take, random_state=RANDOM_SEED).reset_index(drop=True)


def sample_rows_by_groups(df, n_per_group=2):
    if len(df) == 0:
        return df.head(0).copy()

    group_cols = [c for c in KEY_GROUP_CANDIDATES if c in df.columns]
    if not group_cols:
        return df.head(0).copy()

    use_cols = group_cols[:2]
    sampled_parts = []

    grouped = df.groupby(use_cols, dropna=False, sort=False)
    for _, sub in grouped:
        take = min(n_per_group, len(sub))
        sampled_parts.append(sub.sample(n=take, random_state=RANDOM_SEED))

    if not sampled_parts:
        return df.head(0).copy()

    out = pd.concat(sampled_parts, ignore_index=True)
    return out.reset_index(drop=True)


def dataframe_to_markdown_table(df, max_rows=12):
    if len(df) == 0:
        return "（无）"

    df = df.head(max_rows).copy()
    for c in df.columns:
        df[c] = df[c].map(lambda x: trunc_text(x, MAX_MARKDOWN_SAMPLE_CELL))

    cols = list(df.columns)
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    rows = []
    for _, row in df.iterrows():
        rows.append("| " + " | ".join(safe_str(row[c]) for c in cols) + " |")

    return "\n".join([header, sep] + rows)


def build_digest_for_file(path):
    preview_df = try_read_csv(path, nrows=MAX_SCAN_ROWS)

    info = {}
    info["file_name"] = os.path.basename(path)
    info["rows_scanned"] = len(preview_df)
    info["columns"] = list(preview_df.columns)
    info["recommended_columns"] = detect_recommended_columns(preview_df)

    # 列画像
    col_profiles = {}
    for c in preview_df.columns:
        col_profiles[c] = column_profile(preview_df[c])

    # 分组分布
    group_summaries = {}
    for c in ["site", "region", "sentiment_label"]:
        if c in preview_df.columns:
            vc = preview_df[c].fillna("<<NA>>").astype(str).value_counts(dropna=False)
            group_summaries[c] = vc.head(20).to_dict()

    # 关键 id 覆盖
    id_stats = {}
    for c in KEY_ID_CANDIDATES:
        if c in preview_df.columns:
            id_stats[c] = int(preview_df[c].astype(str).nunique(dropna=True))

    # 样例行
    global_sample = sample_rows_global(preview_df, RANDOM_SAMPLE_ROWS)
    group_sample = sample_rows_by_groups(preview_df, GROUP_SAMPLE_ROWS)

    return {
        "meta": info,
        "column_profiles": col_profiles,
        "group_summaries": group_summaries,
        "id_stats": id_stats,
        "global_sample": global_sample,
        "group_sample": group_sample,
    }


def write_digest_md(out_path, digest):
    meta = digest["meta"]
    col_profiles = digest["column_profiles"]
    group_summaries = digest["group_summaries"]
    id_stats = digest["id_stats"]
    global_sample = digest["global_sample"]
    group_sample = digest["group_sample"]

    lines = []
    lines.append(f"# {meta['file_name']} digest")
    lines.append("")
    lines.append("## 1. 基本信息")
    lines.append(f"- 扫描行数: {meta['rows_scanned']:,}")
    lines.append(f"- 列数: {len(meta['columns'])}")
    lines.append(f"- 全部列名: {', '.join(meta['columns'])}")
    lines.append(f"- 推荐重点列: {', '.join(meta['recommended_columns']) if meta['recommended_columns'] else '（无）'}")
    lines.append("")

    if id_stats:
        lines.append("## 2. 关键 ID 覆盖")
        for k, v in id_stats.items():
            lines.append(f"- {k}: {v:,} 个唯一值")
        lines.append("")

    if group_summaries:
        lines.append("## 3. 关键分布")
        for gcol, dist in group_summaries.items():
            lines.append(f"### {gcol}")
            for k, v in dist.items():
                lines.append(f"- {k}: {v:,}")
            lines.append("")
    else:
        lines.append("## 3. 关键分布")
        lines.append("（无可统计字段）")
        lines.append("")

    lines.append("## 4. 列画像")
    for c in meta["columns"]:
        prof = col_profiles[c]
        ex_text = " | ".join(prof["examples"]) if prof["examples"] else "（无非空示例）"
        lines.append(
            f"- `{c}` | dtype={prof['dtype']} | non_null_ratio={prof['non_null_ratio']:.4f} | examples={ex_text}"
        )
    lines.append("")

    lines.append("## 5. 全局随机样例行")
    lines.append(dataframe_to_markdown_table(global_sample[meta["recommended_columns"]] if meta["recommended_columns"] else global_sample))
    lines.append("")

    lines.append("## 6. 分层样例行")
    if len(group_sample) > 0:
        use_cols = meta["recommended_columns"] if meta["recommended_columns"] else list(group_sample.columns)
        lines.append(dataframe_to_markdown_table(group_sample[use_cols]))
    else:
        lines.append("（无分层样例）")
    lines.append("")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    print("========== 开始执行 A5.9 动画 CSV digest 抽样 ==========")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for path in INPUT_FILES:
        print(f"\n处理文件: {path}")
        if not os.path.exists(path):
            print(f"[WARN] 文件不存在，跳过: {path}")
            continue

        digest = build_digest_for_file(path)

        base_name = os.path.splitext(os.path.basename(path))[0]
        out_md = os.path.join(OUTPUT_DIR, f"{base_name}.digest.md")

        write_digest_md(out_md, digest)
        print(f"[OK] 输出: {out_md}")

    print("\n========== A5.9 执行完成 ==========")


if __name__ == "__main__":
    main()