from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent

DOMAIN_CONFIG = {
    "game": {
        "source_col": "source_app_id",
        "rec_col": "rec_app_id",
        "region_col": "region",
        "versions": [
            ("v1_content", PROJECT_ROOT / "region_recommendations_v1.csv"),
            ("v2_content_norm", PROJECT_ROOT / "region_recommendations_v2.csv"),
            ("v3_content_plus_tags", PROJECT_ROOT / "region_recommendations_v3.csv"),
            ("v4_content_semantic", PROJECT_ROOT / "region_recommendations_v4.csv"),
            ("v1_nlp", PROJECT_ROOT / "region_recommendations_nlp_v1.csv"),
            ("v3", PROJECT_ROOT / "3. Game" / "region_recommendations_nlp_v3.csv"),
            ("v4_guardrail", PROJECT_ROOT / "3. Game" / "region_recommendations_nlp_v4_guardrail.csv"),
            ("v5_filtered", PROJECT_ROOT / "3. Game" / "region_recommendations_nlp_v5_filtered.csv"),
        ],
    },
    "anime": {
        "source_col": "source_anime_uid",
        "rec_col": "rec_anime_uid",
        "region_col": "region",
        "versions": [
            ("v4", PROJECT_ROOT / "1. Anime" / "anime_recommendations_v4.csv"),
            ("v5_structured", PROJECT_ROOT / "1. Anime" / "anime_recommendations_v5_structured.csv"),
            ("v6_metadata", PROJECT_ROOT / "1. Anime" / "anime_recommendations_v6_metadata.csv"),
            ("v7_taxonomy", PROJECT_ROOT / "1. Anime" / "anime_recommendations_v7_taxonomy.csv"),
            ("v8_filtered", PROJECT_ROOT / "1. Anime" / "anime_recommendations_v8_filtered.csv"),
        ],
    },
    "manga": {
        "source_col": "source_manga_uid",
        "rec_col": "rec_manga_uid",
        "region_col": "region",
        "versions": [
            ("v1", PROJECT_ROOT / "2. Comic" / "manga_recommendations_v1.csv"),
            ("v2", PROJECT_ROOT / "2. Comic" / "manga_recommendations_v2.csv"),
            ("v3_clean", PROJECT_ROOT / "2. Comic" / "manga_recommendations_v3_clean.csv"),
            ("v4_filtered", PROJECT_ROOT / "2. Comic" / "manga_recommendations_v4_filtered.csv"),
        ],
    },
}


def infer_rank_col(df: pd.DataFrame) -> str:
    for candidate in ["rank", "rank_v5", "rank_v4", "rank_old", "rank_old_v7", "rank_old_v6", "rank_old_v5", "rank_old_v4"]:
        if candidate in df.columns:
            return candidate
    raise ValueError("rank_column_not_found")


def safe_float(value: Any) -> float:
    try:
        return float(value)
    except Exception:
        return 0.0


def build_topk_map(
    df: pd.DataFrame,
    source_col: str,
    region_col: str,
    rec_col: str,
    rank_col: str,
    k: int,
) -> dict[tuple[str, str], list[str]]:
    work = df[[source_col, region_col, rec_col, rank_col]].copy()
    work = work.dropna(subset=[source_col, region_col, rec_col, rank_col])
    work[rank_col] = pd.to_numeric(work[rank_col], errors="coerce")
    work = work.dropna(subset=[rank_col])
    work[rank_col] = work[rank_col].astype(float)
    work = work.sort_values([source_col, region_col, rank_col], ascending=[True, True, True])

    topk_map: dict[tuple[str, str], list[str]] = {}
    for (source_id, region), group in work.groupby([source_col, region_col], sort=False):
        recs = [str(v) for v in group[rec_col].head(k).tolist()]
        topk_map[(str(source_id), str(region))] = recs
    return topk_map


def compare_topk(old_map: dict[tuple[str, str], list[str]], new_map: dict[tuple[str, str], list[str]], k: int) -> dict[str, Any]:
    shared = sorted(set(old_map.keys()) & set(new_map.keys()))
    if not shared:
        return {
            "shared_queries": 0,
            "overlap_at_k": 0.0,
            "jaccard_at_k": 0.0,
            "position_match_ratio": 0.0,
        }

    overlap_scores: list[float] = []
    jaccard_scores: list[float] = []
    pos_match_scores: list[float] = []

    for key in shared:
        old_items = old_map[key][:k]
        new_items = new_map[key][:k]

        old_set = set(old_items)
        new_set = set(new_items)
        inter = len(old_set & new_set)
        union = len(old_set | new_set)

        overlap_scores.append(inter / float(k))
        jaccard_scores.append((inter / union) if union else 0.0)

        width = min(len(old_items), len(new_items), k)
        if width <= 0:
            pos_match_scores.append(0.0)
        else:
            same_pos = sum(1 for idx in range(width) if old_items[idx] == new_items[idx])
            pos_match_scores.append(same_pos / float(width))

    return {
        "shared_queries": int(len(shared)),
        "overlap_at_k": round(sum(overlap_scores) / len(overlap_scores), 4),
        "jaccard_at_k": round(sum(jaccard_scores) / len(jaccard_scores), 4),
        "position_match_ratio": round(sum(pos_match_scores) / len(pos_match_scores), 4),
    }


def summarize_dataset(
    df: pd.DataFrame,
    source_col: str,
    rec_col: str,
    region_col: str,
    rank_col: str,
    score_col: str,
    k: int,
) -> dict[str, Any]:
    topk = build_topk_map(df, source_col, region_col, rec_col, rank_col, k)
    score_mean = None
    if score_col in df.columns:
        score_mean = round(pd.to_numeric(df[score_col], errors="coerce").mean(), 6)

    return {
        "rows": int(len(df)),
        "sources": int(df[source_col].nunique(dropna=True)),
        "recommended_items": int(df[rec_col].nunique(dropna=True)),
        "regions": sorted([str(v) for v in df[region_col].dropna().unique().tolist()]),
        "avg_score": score_mean,
        "topk_map": topk,
    }


def run_domain(domain: str, config: dict[str, Any], k: int) -> dict[str, Any]:
    source_col = config["source_col"]
    rec_col = config["rec_col"]
    region_col = config["region_col"]

    loaded: list[dict[str, Any]] = []
    for version_name, file_path in config["versions"]:
        if not file_path.exists():
            raise FileNotFoundError(f"missing_file:{file_path}")

        df = pd.read_csv(file_path)
        rank_col = infer_rank_col(df)
        score_col = "guardrail_score" if "guardrail_score" in df.columns else "final_score"

        loaded.append(
            {
                "version": version_name,
                "file": str(file_path),
                "rank_col": rank_col,
                "score_col": score_col,
                "summary": summarize_dataset(df, source_col, rec_col, region_col, rank_col, score_col, k),
            }
        )

    pairwise: list[dict[str, Any]] = []
    for idx in range(1, len(loaded)):
        prev_info = loaded[idx - 1]
        curr_info = loaded[idx]
        pairwise.append(
            {
                "from": prev_info["version"],
                "to": curr_info["version"],
                **compare_topk(prev_info["summary"]["topk_map"], curr_info["summary"]["topk_map"], k),
            }
        )

    baseline = loaded[0]
    latest = loaded[-1]
    baseline_vs_latest = compare_topk(baseline["summary"]["topk_map"], latest["summary"]["topk_map"], k)

    versions_output = []
    for info in loaded:
        summary = dict(info["summary"])
        summary.pop("topk_map", None)
        versions_output.append(
            {
                "version": info["version"],
                "file": info["file"],
                "rank_col": info["rank_col"],
                "score_col": info["score_col"],
                **summary,
            }
        )

    return {
        "domain": domain,
        "topk": k,
        "versions": versions_output,
        "pairwise": pairwise,
        "baseline_vs_latest": {
            "from": baseline["version"],
            "to": latest["version"],
            **baseline_vs_latest,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare recommendation CSV versions across game/anime/manga.")
    parser.add_argument("--topk", type=int, default=10)
    parser.add_argument("--output", default=str(ROOT / "algorithm_version_comparison.json"))
    args = parser.parse_args()

    payload = {
        "generated_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        "topk": int(args.topk),
        "domains": [run_domain(name, cfg, int(args.topk)) for name, cfg in DOMAIN_CONFIG.items()],
    }

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = (ROOT / output_path).resolve()
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
