import json
import os
import random
import re
from collections import Counter, defaultdict

import pandas as pd

"""
PyCharm 直接运行版：
1. 把本文件放到你的项目目录中。
2. 修改下方【配置区】里的 INPUT_FILES。
3. 直接点击 PyCharm 的 Run 即可。

输出：
- csv_digests/*.digest.json
- csv_digests/*.digest.md

建议优先先跑：
- steam_games_meta.csv
- region_game_profile_v2.csv
- region_review_profile_v2.csv
- region_recommendations_nlp_v1.csv
"""

# =========================
# 配置区（PyCharm 直接改这里）
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INPUT_FILES = [
    # 下面填你要抽样的 CSV 文件名，支持相对路径或绝对路径
    # 例如：
    "region_recommendations_nlp_v5_filtered.csv   "
    # "steam_games_meta.csv",
    # "region_game_profile_v2.csv",
    # "region_review_profile_v2.csv",
    # "region_recommendations_nlp_v1.csv",
]

OUTPUT_DIR = os.path.join(BASE_DIR, "csv_digests")
MAX_SCAN_ROWS = 50000
CHUNK_SIZE = 5000
SAMPLE_ROWS = 12
GROUP_SAMPLE_ROWS = 2
SEED = 42

# 如果你只想跑一个文件，也可以在这里填：
# INPUT_FILES = ["Steam_Reviews.csv"]
# 并把 MAX_SCAN_ROWS 调小一点，例如 20000


DEFAULT_TEXT_COL_PATTERNS = [
    r"review", r"description", r"about", r"summary", r"content", r"text", r"json", r"keywords"
]

IMPORTANT_NAME_PATTERNS = [
    (r"(^|_)app_id$|(^|_)id$|uid$|source_.*id$|rec_.*id$", 100),
    (r"name|title", 90),
    (r"region|language|lang", 85),
    (r"rank|score|similarity|sentiment|approval|wilson|quality|popularity", 80),
    (r"genre|category|tag|theme|aspect|developer|publisher|studio|author|creator", 75),
    (r"review_count|count|ratio|delta|vector", 70),
    (r"description|about|summary|text|json|keywords", 60),
]

GROUP_KEYS_CANDIDATES = [
    ["app_id", "region"],
    ["app_id", "language"],
    ["source_app_id", "region"],
    ["source_app_id"],
    ["app_id"],
    ["region"],
    ["language"],
]


def looks_like_text_col(col_name: str) -> bool:
    name = str(col_name).lower()
    return any(re.search(pattern, name) for pattern in DEFAULT_TEXT_COL_PATTERNS)



def compact_value(value, max_len=120):
    if pd.isna(value):
        return None
    text = str(value)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        return text[: max_len - 3] + "..."
    return text



def score_column(name: str, non_null_ratio: float, nunique_seen: int, avg_len: float) -> float:
    name_lower = str(name).lower()
    score = 0.0

    for pattern, bonus in IMPORTANT_NAME_PATTERNS:
        if re.search(pattern, name_lower):
            score += bonus
            break

    score += min(non_null_ratio, 1.0) * 20

    if 1 < nunique_seen < 5000:
        score += 12
    elif nunique_seen == 1:
        score -= 10

    if avg_len > 6:
        score += 6
    if avg_len > 50:
        score -= 4
    if name_lower.startswith("unnamed"):
        score -= 100

    return score


class Reservoir:
    def __init__(self, k, seed=42):
        self.k = k
        self.n = 0
        self.items = []
        self.rng = random.Random(seed)

    def add(self, item):
        self.n += 1
        if len(self.items) < self.k:
            self.items.append(item)
            return

        j = self.rng.randint(1, self.n)
        if j <= self.k:
            self.items[j - 1] = item



def choose_group_keys(columns):
    col_set = set(columns)
    for candidate in GROUP_KEYS_CANDIDATES:
        if all(col in col_set for col in candidate):
            return candidate
    return []



def normalize_input_path(path: str) -> str:
    if os.path.isabs(path):
        return path
    return os.path.join(BASE_DIR, path)



def summarize_csv(path, max_scan_rows=50000, chunk_size=5000, sample_rows=12, group_sample_rows=2, seed=42):
    first = pd.read_csv(path, nrows=1, low_memory=False)
    columns = list(first.columns)
    group_keys = choose_group_keys(columns)

    col_non_null = Counter()
    col_unique_seen = defaultdict(set)
    col_text_len_sum = Counter()
    col_text_len_cnt = Counter()
    col_examples = defaultdict(list)

    global_reservoir = Reservoir(sample_rows, seed=seed)
    group_reservoirs = defaultdict(lambda: Reservoir(group_sample_rows, seed=seed))

    scanned_rows = 0

    for chunk in pd.read_csv(path, chunksize=chunk_size, low_memory=False):
        if scanned_rows >= max_scan_rows:
            break

        remaining = max_scan_rows - scanned_rows
        if len(chunk) > remaining:
            chunk = chunk.head(remaining)

        scanned_rows += len(chunk)

        for col in columns:
            series = chunk[col]
            non_null_mask = series.notna()
            col_non_null[col] += int(non_null_mask.sum())

            preview_values = []
            for value in series[non_null_mask].head(80):
                short_value = compact_value(value, 60)
                if short_value is None:
                    continue
                preview_values.append(short_value)

            for short_value in preview_values:
                if len(col_unique_seen[col]) < 12:
                    col_unique_seen[col].add(short_value)
                if len(col_examples[col]) < 3 and short_value not in col_examples[col]:
                    col_examples[col].append(short_value)

            if looks_like_text_col(col):
                text_series = series[non_null_mask].astype(str).head(200)
                lengths = text_series.str.len()
                col_text_len_sum[col] += int(lengths.sum())
                col_text_len_cnt[col] += int(len(lengths))

        for _, row in chunk.iterrows():
            row_dict = {
                col: compact_value(row[col], 140 if looks_like_text_col(col) else 80)
                for col in columns
            }
            global_reservoir.add(row_dict)

            if group_keys:
                key = tuple(compact_value(row[key_col], 40) for key_col in group_keys)
                group_reservoirs[key].add(row_dict)

    column_rows = []
    for col in columns:
        non_null_ratio = col_non_null[col] / max(scanned_rows, 1)
        nunique_seen = len(col_unique_seen[col])
        avg_len = col_text_len_sum[col] / max(col_text_len_cnt[col], 1) if col_text_len_cnt[col] else 0.0

        column_rows.append({
            "column": col,
            "non_null_ratio": round(non_null_ratio, 4),
            "nunique_seen": nunique_seen,
            "avg_text_len": round(avg_len, 1),
            "examples": col_examples[col],
            "score": round(score_column(col, non_null_ratio, nunique_seen, avg_len), 2),
        })

    column_rows.sort(key=lambda item: (-item["score"], item["column"]))
    selected_columns = [item["column"] for item in column_rows[: min(18, len(column_rows))]]

    focused_rows = []
    for row in global_reservoir.items:
        focused_rows.append({col: row.get(col) for col in selected_columns})

    grouped_samples = []
    if group_keys:
        group_items = list(group_reservoirs.items())
        group_items.sort(key=lambda item: tuple("" if x is None else str(x) for x in item[0]))
        for group_key, reservoir in group_items[:12]:
            grouped_samples.append({
                "group": {group_keys[i]: group_key[i] for i in range(len(group_keys))},
                "rows": [{col: row.get(col) for col in selected_columns} for row in reservoir.items],
            })

    digest = {
        "file": os.path.basename(path),
        "full_path": path,
        "rows_scanned": scanned_rows,
        "all_columns": columns,
        "group_keys": group_keys,
        "recommended_columns": selected_columns,
        "column_summary": column_rows,
        "sample_rows": focused_rows,
        "grouped_samples": grouped_samples,
    }
    return digest



def to_markdown(digest):
    lines = []
    lines.append(f"# CSV Digest: {digest['file']}")
    lines.append("")
    lines.append(f"- 文件路径: {digest['full_path']}")
    lines.append(f"- 扫描行数: {digest['rows_scanned']}")
    lines.append(f"- 总列数: {len(digest['all_columns'])}")
    lines.append(f"- 建议保留列: {', '.join(digest['recommended_columns'])}")
    if digest["group_keys"]:
        lines.append(f"- 分层键: {', '.join(digest['group_keys'])}")
    lines.append("")

    lines.append("## 1. 全部表头")
    lines.append("")
    lines.append(", ".join(digest["all_columns"]))
    lines.append("")

    lines.append("## 2. 列概览（按重要度排序）")
    lines.append("")
    for row in digest["column_summary"][:20]:
        examples = " | ".join([example for example in row["examples"] if example])
        lines.append(
            f"- {row['column']}: non_null={row['non_null_ratio']}, "
            f"nunique_seen={row['nunique_seen']}, "
            f"avg_text_len={row['avg_text_len']}, "
            f"examples={examples}"
        )
    lines.append("")

    lines.append("## 3. 推荐你发给 ChatGPT 的列")
    lines.append("")
    lines.append(", ".join(digest["recommended_columns"]))
    lines.append("")

    lines.append("## 4. 样例行（已截断长文本）")
    lines.append("")
    for idx, row in enumerate(digest["sample_rows"], start=1):
        lines.append(f"### sample_row_{idx}")
        lines.append("```json")
        lines.append(json.dumps(row, ensure_ascii=False, indent=2))
        lines.append("```")
        lines.append("")

    if digest["grouped_samples"]:
        lines.append("## 5. 分层样例")
        lines.append("")
        for item in digest["grouped_samples"][:8]:
            lines.append(f"### group: {json.dumps(item['group'], ensure_ascii=False)}")
            for row in item["rows"]:
                lines.append("```json")
                lines.append(json.dumps(row, ensure_ascii=False, indent=2))
                lines.append("```")
            lines.append("")

    return "\n".join(lines)



def run_batch():
    if not INPUT_FILES:
        raise ValueError(
            "请先在脚本顶部的 INPUT_FILES 中填写要处理的 CSV 文件名，例如：\n"
            "INPUT_FILES = ['steam_games_meta.csv', 'region_review_profile_v2.csv']"
        )

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    index = []
    for input_file in INPUT_FILES:
        csv_path = normalize_input_path(input_file)
        if not os.path.exists(csv_path):
            print(f"[SKIP] 文件不存在: {csv_path}")
            continue

        print(f"[RUN] 正在处理: {csv_path}")
        digest = summarize_csv(
            path=csv_path,
            max_scan_rows=MAX_SCAN_ROWS,
            chunk_size=CHUNK_SIZE,
            sample_rows=SAMPLE_ROWS,
            group_sample_rows=GROUP_SAMPLE_ROWS,
            seed=SEED,
        )

        base_name = os.path.splitext(os.path.basename(csv_path))[0]
        json_path = os.path.join(OUTPUT_DIR, f"{base_name}.digest.json")
        md_path = os.path.join(OUTPUT_DIR, f"{base_name}.digest.md")

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(digest, f, ensure_ascii=False, indent=2)

        with open(md_path, "w", encoding="utf-8") as f:
            f.write(to_markdown(digest))

        index.append({
            "file": csv_path,
            "json": json_path,
            "markdown": md_path,
            "recommended_columns": digest["recommended_columns"],
        })

        print(f"[OK] 已输出: {md_path}")

    index_path = os.path.join(OUTPUT_DIR, "index.json")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    print(f"[DONE] 汇总索引: {index_path}")


if __name__ == "__main__":
    run_batch()
