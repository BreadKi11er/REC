from __future__ import annotations

import argparse
import os
import re
import sys
import time
from dataclasses import dataclass
from typing import List

import pandas as pd

from config import ANIME_MASTER_PATH, GAME_META_PATH, MANGA_MASTER_PATH
from translation_service import TranslationService
from utils import first_nonempty, safe_str


@dataclass
class FieldRule:
    zh_col: str
    cn_source_cols: List[str]
    foreign_source_cols: List[str]


@dataclass
class DatasetRule:
    name: str
    path: str
    fields: List[FieldRule]


# Only process 3 master tables and only intro/tags style fields.
DATASETS = [
    DatasetRule(
        name="game_meta",
        path=GAME_META_PATH,
        fields=[
            FieldRule(
                zh_col="short_description_zh",
                cn_source_cols=["short_description_zh", "description_zh", "short_description_cn"],
                foreign_source_cols=["short_description"],
            ),
            FieldRule(
                zh_col="genres_zh",
                cn_source_cols=["genres_zh", "tags_zh"],
                foreign_source_cols=["genres", "categories"],
            ),
        ],
    ),
    DatasetRule(
        name="anime_master",
        path=ANIME_MASTER_PATH,
        fields=[
            FieldRule(
                zh_col="description_zh",
                cn_source_cols=["bangumi_summary", "bgm_summary", "description_zh"],
                foreign_source_cols=["description", "mal_description"],
            ),
            FieldRule(
                zh_col="themes_zh",
                cn_source_cols=["bangumi_tags", "themes_zh"],
                foreign_source_cols=["Themes", "Genre"],
            ),
        ],
    ),
    DatasetRule(
        name="manga_master",
        path=MANGA_MASTER_PATH,
        fields=[
            FieldRule(
                zh_col="description_zh",
                cn_source_cols=["bgm_summary", "description_zh"],
                foreign_source_cols=["mal_description", "mal_background"],
            ),
            FieldRule(
                zh_col="tags_zh",
                cn_source_cols=["bgm_tags", "tags_zh"],
                foreign_source_cols=["mal_genres", "mal_themes"],
            ),
        ],
    ),
]


def out_path_for(path: str, inplace: bool) -> str:
    if inplace:
        return path
    base, ext = os.path.splitext(path)
    return f"{base}_zh_enriched{ext or '.csv'}"


def is_mostly_chinese(text: str) -> bool:
    s = safe_str(text).strip()
    if not s:
        return False
    cjk = len(re.findall(r"[\u4e00-\u9fff]", s))
    return cjk >= max(1, len(s) // 5)


def print_progress(prefix: str, current: int, total: int, start_ts: float):
    total = max(total, 1)
    ratio = min(max(current / total, 0.0), 1.0)
    bar_len = 28
    filled = int(bar_len * ratio)
    bar = "#" * filled + "-" * (bar_len - filled)
    elapsed = max(time.time() - start_ts, 1e-6)
    speed = current / elapsed
    remain = (total - current) / speed if speed > 1e-9 else 0.0
    sys.stdout.write(
        f"\r[{prefix}] [{bar}] {current}/{total} {ratio*100:6.2f}%  {speed:6.1f} row/s  ETA {remain:6.1f}s"
    )
    sys.stdout.flush()


def first_non_empty_from_row(row, cols: List[str]) -> str:
    return safe_str(first_nonempty(*[row.get(c) for c in cols])).strip()


def resolve_zh_value(rule: FieldRule, row, translator: TranslationService):
    current = safe_str(row.get(rule.zh_col)).strip()
    if current and is_mostly_chinese(current):
        return current, "keep"

    cn_src = first_non_empty_from_row(row, rule.cn_source_cols)
    if cn_src and is_mostly_chinese(cn_src):
        return cn_src, "copy_cn"

    foreign_src = first_non_empty_from_row(row, rule.foreign_source_cols)
    if not foreign_src:
        if current:
            return current, "keep_non_cn"
        return "", "empty"

    translated = safe_str(translator.translate_to_zh(foreign_src)).strip()
    if translated:
        return translated, "translate"
    return current or "", "fallback"


def fill_dataset(rule: DatasetRule, translator: TranslationService, max_rows: int, inplace: bool):
    if not os.path.exists(rule.path):
        print(f"[skip] {rule.name} file not found: {rule.path}")
        return

    print(f"[load] {rule.name}: {rule.path}")
    df = pd.read_csv(rule.path, low_memory=False)
    total_rows = len(df)
    edit_rows = min(total_rows, max_rows) if max_rows > 0 else total_rows

    for field in rule.fields:
        if field.zh_col not in df.columns:
            df[field.zh_col] = ""

    touched = 0
    copied_cn = 0
    translated = 0
    start_ts = time.time()
    print_progress(rule.name, 0, edit_rows, start_ts)

    for idx in range(edit_rows):
        row = df.iloc[idx]
        row_changed = False
        for f in rule.fields:
            resolved, action = resolve_zh_value(f, row, translator)
            current = safe_str(row.get(f.zh_col)).strip()
            if resolved and resolved != current:
                df.at[idx, f.zh_col] = resolved
                row_changed = True
            if action == "copy_cn":
                copied_cn += 1
            elif action == "translate":
                translated += 1
        if row_changed:
            touched += 1
        if (idx + 1) % 10 == 0 or (idx + 1) == edit_rows:
            print_progress(rule.name, idx + 1, edit_rows, start_ts)
    sys.stdout.write("\n")

    coverage = {}
    for field in rule.fields:
        series = df[field.zh_col].fillna("").astype(str).str.strip()
        non_empty = int(series.ne("").sum())
        chinese = int(series.apply(is_mostly_chinese).sum())
        coverage[field.zh_col] = {
            "filled": non_empty,
            "filled_ratio": round(non_empty / max(total_rows, 1), 4),
            "chinese": chinese,
            "chinese_ratio": round(chinese / max(total_rows, 1), 4),
        }

    out_path = out_path_for(rule.path, inplace=inplace)
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"[save] {rule.name}: {out_path}")
    print(
        f"[stat] rows_touched={touched}, copied_cn={copied_cn}, translated={translated}, coverage={coverage}"
    )


def main():
    parser = argparse.ArgumentParser(
        description="ETL for zh intro/tags: prioritize native CN fields, fallback to translating MAL foreign fields."
    )
    parser.add_argument("--max-rows", type=int, default=0, help="Rows to process per dataset, 0 = all")
    parser.add_argument("--inplace", action="store_true", help="Overwrite source CSV")
    parser.add_argument("--allow-online", action="store_true", help="Enable online translation calls")
    parser.add_argument("--dataset", type=str, default="all", help="all|game_meta|anime_master|manga_master")
    args = parser.parse_args()

    if args.allow_online:
        os.environ["TRANSLATION_ENABLE_ONLINE"] = "1"

    translator = TranslationService()
    print(f"[translator] llm={translator.has_llm_translator}, free={translator.has_free_translator}, cache={translator.cache_path}")

    selected = safe_str(args.dataset).strip().lower()
    rules = DATASETS if selected in {"", "all"} else [x for x in DATASETS if x.name == selected]
    if not rules:
        print(f"[error] unknown dataset: {selected}")
        return

    for rule in rules:
        fill_dataset(rule, translator, max(0, args.max_rows), bool(args.inplace))

    print("[done] zh ETL completed")


if __name__ == "__main__":
    main()

