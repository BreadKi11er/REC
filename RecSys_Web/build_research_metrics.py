from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from openpyxl import load_workbook
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.nn import functional as F
from torch.optim import Adam
from torch_geometric.nn import MessagePassing
from torch_geometric.utils import degree


ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def ndcg_at_k(relevance: np.ndarray, k: int = 10) -> float:
    rel = np.asarray(relevance[:k], dtype=float)
    if rel.size == 0:
        return 0.0
    gains = (2 ** rel - 1) / np.log2(np.arange(2, rel.size + 2))
    dcg = float(gains.sum())
    ideal = np.sort(rel)[::-1]
    ideal_gains = (2 ** ideal - 1) / np.log2(np.arange(2, ideal.size + 2))
    idcg = float(ideal_gains.sum())
    return dcg / idcg if idcg > 0 else 0.0


def pct_gain(new_value: float, old_value: float, lower_is_better: bool) -> float:
    if old_value == 0:
        return 0.0
    if lower_is_better:
        return (old_value - new_value) / old_value * 100.0
    return (new_value - old_value) / old_value * 100.0


class LightGCNConv(MessagePassing):
    def __init__(self):
        super().__init__(aggr="add")

    def forward(self, x, edge_index):
        row, col = edge_index
        deg = degree(col, x.size(0), dtype=x.dtype)
        deg_inv_sqrt = deg.pow(-0.5)
        deg_inv_sqrt[deg_inv_sqrt == float("inf")] = 0
        norm = deg_inv_sqrt[row] * deg_inv_sqrt[col]
        return self.propagate(edge_index, x=x, norm=norm)

    def message(self, x_j, norm):
        return norm.view(-1, 1) * x_j


class RecSysLightGCN(nn.Module):
    def __init__(self, num_users: int, num_items: int, embedding_dim: int, num_layers: int):
        super().__init__()
        self.num_users = num_users
        self.num_items = num_items
        self.user_emb = nn.Embedding(num_users, embedding_dim)
        self.item_emb = nn.Embedding(num_items, embedding_dim)
        nn.init.normal_(self.user_emb.weight, std=0.1)
        nn.init.normal_(self.item_emb.weight, std=0.1)
        self.convs = nn.ModuleList([LightGCNConv() for _ in range(num_layers)])

    def forward(self, edge_index):
        x = torch.cat([self.user_emb.weight, self.item_emb.weight], dim=0)
        embs = [x]
        for conv in self.convs:
            x = conv(x, edge_index)
            embs.append(x)
        out = torch.stack(embs, dim=1).mean(dim=1)
        return torch.split(out, [self.num_users, self.num_items])


class RecSysFeatureGCN(nn.Module):
    def __init__(self, num_users: int, num_items: int, embedding_dim: int, num_layers: int, num_features: int):
        super().__init__()
        self.num_users = num_users
        self.num_items = num_items
        self.user_emb = nn.Embedding(num_users, embedding_dim)
        self.item_emb = nn.Embedding(num_items, embedding_dim)
        nn.init.normal_(self.user_emb.weight, std=0.1)
        nn.init.normal_(self.item_emb.weight, std=0.1)
        self.feature_proj = nn.Sequential(
            nn.Linear(num_features, embedding_dim),
            nn.LeakyReLU(),
            nn.Linear(embedding_dim, embedding_dim),
        )
        self.convs = nn.ModuleList([LightGCNConv() for _ in range(num_layers)])

    def forward(self, edge_index, item_features):
        fused_items = self.item_emb.weight + self.feature_proj(item_features)
        x = torch.cat([self.user_emb.weight, fused_items], dim=0)
        embs = [x]
        for conv in self.convs:
            x = conv(x, edge_index)
            embs.append(x)
        out = torch.stack(embs, dim=1).mean(dim=1)
        return torch.split(out, [self.num_users, self.num_items])


@dataclass
class BenchmarkData:
    train_df: pd.DataFrame
    test_df: pd.DataFrame
    num_users: int
    num_items: int
    features: np.ndarray
    rating_min: float
    rating_max: float
    sample_meta: dict[str, Any]


def load_sampled_interactions(max_users: int, min_interactions: int, seed: int, test_size: float) -> BenchmarkData:
    path = PROJECT_ROOT / "user_item_matrix_clean.csv"
    feat_path = ROOT / "game_features_profile.csv"
    df = pd.read_csv(path)
    user_counts = df.groupby("author_steamid").size()
    eligible_users = user_counts[user_counts >= min_interactions].index.to_numpy()
    rng = np.random.default_rng(seed)
    if max_users and len(eligible_users) > max_users:
        sample_users = rng.choice(eligible_users, size=max_users, replace=False)
    else:
        sample_users = eligible_users
    sample_df = df[df["author_steamid"].isin(sample_users)].copy()

    unique_users = sample_df["author_steamid"].drop_duplicates().tolist()
    unique_items = sample_df["app_id"].drop_duplicates().tolist()
    user_map = {value: idx for idx, value in enumerate(unique_users)}
    item_map = {value: idx for idx, value in enumerate(unique_items)}
    sample_df["user_idx"] = sample_df["author_steamid"].map(user_map)
    sample_df["item_idx"] = sample_df["app_id"].map(item_map)

    train_df, test_df = train_test_split(sample_df, test_size=test_size, random_state=seed)
    seen_users = set(train_df["user_idx"].tolist())
    seen_items = set(train_df["item_idx"].tolist())
    test_df = test_df[test_df["user_idx"].isin(seen_users) & test_df["item_idx"].isin(seen_items)].copy()

    feat_df = pd.read_csv(feat_path)
    feat_df = feat_df.set_index("app_id")
    feature_cols = [
        "cn_approval_rate",
        "jp_approval_rate",
        "en_approval_rate",
        "cn_median_playtime",
        "jp_median_playtime",
        "en_median_playtime",
    ]
    features = np.zeros((len(unique_items), len(feature_cols)), dtype=np.float32)
    for app_id, item_idx in item_map.items():
        if app_id in feat_df.index:
            values = feat_df.loc[app_id, feature_cols]
            values = np.nan_to_num(np.asarray(values, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
            features[item_idx] = values
    scaler = StandardScaler()
    features[:, 3:] = scaler.fit_transform(features[:, 3:])

    return BenchmarkData(
        train_df=train_df,
        test_df=test_df,
        num_users=len(unique_users),
        num_items=len(unique_items),
        features=features,
        rating_min=float(sample_df["rating"].min()),
        rating_max=float(sample_df["rating"].max()),
        sample_meta={
            "sample_users": int(len(unique_users)),
            "sample_items": int(len(unique_items)),
            "sample_interactions": int(len(sample_df)),
            "train_interactions": int(len(train_df)),
            "test_interactions": int(len(test_df)),
            "min_interactions_per_user": int(min_interactions),
            "sampling_seed": int(seed),
            "test_size": float(test_size),
        },
    )


def run_svd(data: BenchmarkData, factors: int, seed: int) -> dict[str, Any]:
    start = time.time()
    train = data.train_df
    test = data.test_df
    n_users, n_items = data.num_users, data.num_items
    global_mean = float(train["rating"].mean())

    user_bias_series = train.groupby("user_idx")["rating"].mean() - global_mean
    item_bias_series = train.groupby("item_idx")["rating"].mean() - global_mean
    user_bias = np.zeros(n_users, dtype=np.float32)
    item_bias = np.zeros(n_items, dtype=np.float32)
    user_bias[user_bias_series.index.to_numpy()] = user_bias_series.to_numpy(dtype=np.float32)
    item_bias[item_bias_series.index.to_numpy()] = item_bias_series.to_numpy(dtype=np.float32)

    residual = (
        train["rating"].to_numpy(dtype=np.float32)
        - global_mean
        - user_bias[train["user_idx"].to_numpy()]
        - item_bias[train["item_idx"].to_numpy()]
    )
    matrix = csr_matrix(
        (residual, (train["user_idx"].to_numpy(), train["item_idx"].to_numpy())),
        shape=(n_users, n_items),
        dtype=np.float32,
    )
    n_components = max(8, min(factors, n_items - 1, n_users - 1))
    svd = TruncatedSVD(n_components=n_components, random_state=seed)
    user_factors = svd.fit_transform(matrix)
    item_factors = svd.components_.T

    u = test["user_idx"].to_numpy()
    i = test["item_idx"].to_numpy()
    pred = global_mean + user_bias[u] + item_bias[i] + np.sum(user_factors[u] * item_factors[i], axis=1)
    pred = np.clip(pred, data.rating_min, data.rating_max)
    truth = test["rating"].to_numpy(dtype=np.float32)
    return {
        "rmse": float(math.sqrt(mean_squared_error(truth, pred))),
        "mae": float(mean_absolute_error(truth, pred)),
        "runtime_sec": round(time.time() - start, 2),
        "components": int(n_components),
    }


def build_graph_tensors(data: BenchmarkData):
    train_df = data.train_df
    train_u = train_df["user_idx"].to_numpy(dtype=np.int64)
    train_i = train_df["item_idx"].to_numpy(dtype=np.int64) + data.num_users
    edges = np.array([np.concatenate([train_u, train_i]), np.concatenate([train_i, train_u])], dtype=np.int64)
    edge_index = torch.tensor(edges, dtype=torch.long, device=DEVICE)
    train_users = torch.tensor(train_df["user_idx"].to_numpy(), dtype=torch.long, device=DEVICE)
    train_items = torch.tensor(train_df["item_idx"].to_numpy(), dtype=torch.long, device=DEVICE)
    train_ratings = torch.tensor(train_df["rating"].to_numpy(dtype=np.float32), dtype=torch.float32, device=DEVICE)
    test_users = torch.tensor(data.test_df["user_idx"].to_numpy(), dtype=torch.long, device=DEVICE)
    test_items = torch.tensor(data.test_df["item_idx"].to_numpy(), dtype=torch.long, device=DEVICE)
    test_ratings = torch.tensor(data.test_df["rating"].to_numpy(dtype=np.float32), dtype=torch.float32, device=DEVICE)
    return edge_index, train_users, train_items, train_ratings, test_users, test_items, test_ratings


def evaluate_embeddings(users_emb, items_emb, user_idx, item_idx, ratings, rating_min, rating_max):
    pred = (users_emb[user_idx] * items_emb[item_idx]).sum(dim=1)
    pred = pred.clamp(min=rating_min, max=rating_max)
    rmse = torch.sqrt(F.mse_loss(pred, ratings)).item()
    mae = F.l1_loss(pred, ratings).item()
    return rmse, mae


def run_graph_models(data: BenchmarkData, embedding_dim: int, num_layers: int, epochs: int, lr: float, weight_decay: float) -> dict[str, Any]:
    edge_index, train_users, train_items, train_ratings, test_users, test_items, test_ratings = build_graph_tensors(data)
    item_features = torch.tensor(data.features, dtype=torch.float32, device=DEVICE)
    results: dict[str, Any] = {}

    for name, model in {
        "LightGCN": RecSysLightGCN(data.num_users, data.num_items, embedding_dim, num_layers).to(DEVICE),
        "FeatureGCN": RecSysFeatureGCN(data.num_users, data.num_items, embedding_dim, num_layers, item_features.size(1)).to(DEVICE),
    }.items():
        start = time.time()
        optimizer = Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
        best = {"rmse": float("inf"), "mae": float("inf"), "epoch": 0}
        for epoch in range(1, epochs + 1):
            model.train()
            optimizer.zero_grad()
            if name == "FeatureGCN":
                users_emb, items_emb = model(edge_index, item_features)
            else:
                users_emb, items_emb = model(edge_index)
            pred = (users_emb[train_users] * items_emb[train_items]).sum(dim=1)
            loss = F.mse_loss(pred, train_ratings)
            loss.backward()
            optimizer.step()

            model.eval()
            with torch.no_grad():
                if name == "FeatureGCN":
                    users_emb, items_emb = model(edge_index, item_features)
                else:
                    users_emb, items_emb = model(edge_index)
                rmse, mae = evaluate_embeddings(
                    users_emb,
                    items_emb,
                    test_users,
                    test_items,
                    test_ratings,
                    data.rating_min,
                    data.rating_max,
                )
                if rmse < best["rmse"]:
                    best = {"rmse": rmse, "mae": mae, "epoch": epoch}
        best["runtime_sec"] = round(time.time() - start, 2)
        results[name] = best
    return results


def _mean_std(values: list[float]) -> tuple[float, float]:
    if not values:
        return 0.0, 0.0
    if len(values) == 1:
        return float(values[0]), 0.0
    return float(statistics.mean(values)), float(statistics.stdev(values))


def _aggregate_model_runs(runs: list[dict[str, Any]]) -> dict[str, Any]:
    model_names = ["SVD", "LightGCN", "FeatureGCN"]
    output: dict[str, Any] = {}
    for name in model_names:
        rmse_values = [float(item["model_benchmarks"][name]["rmse"]) for item in runs]
        mae_values = [float(item["model_benchmarks"][name]["mae"]) for item in runs]
        runtime_values = [float(item["model_benchmarks"][name].get("runtime_sec", 0.0) or 0.0) for item in runs]
        rmse_mean, rmse_std = _mean_std(rmse_values)
        mae_mean, mae_std = _mean_std(mae_values)
        runtime_mean, runtime_std = _mean_std(runtime_values)
        output[name] = {
            "rmse": rmse_mean,
            "rmse_std": rmse_std,
            "mae": mae_mean,
            "mae_std": mae_std,
            "runtime_sec": runtime_mean,
            "runtime_sec_std": runtime_std,
            "runs": int(len(runs)),
        }
        if name == "SVD":
            components = [int(item["model_benchmarks"][name].get("components", 0) or 0) for item in runs]
            output[name]["components"] = int(round(statistics.mean(components))) if components else 0
        else:
            best_epochs = [int(item["model_benchmarks"][name].get("epoch", 0) or 0) for item in runs]
            output[name]["best_epoch_mean"] = float(statistics.mean(best_epochs)) if best_epochs else 0.0
            output[name]["best_epoch_std"] = float(statistics.stdev(best_epochs)) if len(best_epochs) > 1 else 0.0
    return output


def _summarize_sample(sample_runs: list[dict[str, Any]], repeat_count: int, base_seed: int, test_size: float) -> dict[str, Any]:
    def _vals(key: str) -> list[int]:
        return [int(item.get(key, 0) or 0) for item in sample_runs]

    users = _vals("sample_users")
    items = _vals("sample_items")
    interactions = _vals("sample_interactions")
    train_interactions = _vals("train_interactions")
    test_interactions = _vals("test_interactions")
    seeds = [int(item.get("sampling_seed", 0) or 0) for item in sample_runs]

    return {
        "sample_users": int(round(statistics.mean(users))) if users else 0,
        "sample_items": int(round(statistics.mean(items))) if items else 0,
        "sample_interactions": int(round(statistics.mean(interactions))) if interactions else 0,
        "train_interactions": int(round(statistics.mean(train_interactions))) if train_interactions else 0,
        "test_interactions": int(round(statistics.mean(test_interactions))) if test_interactions else 0,
        "sample_interactions_min": int(min(interactions)) if interactions else 0,
        "sample_interactions_max": int(max(interactions)) if interactions else 0,
        "train_interactions_min": int(min(train_interactions)) if train_interactions else 0,
        "train_interactions_max": int(max(train_interactions)) if train_interactions else 0,
        "test_interactions_min": int(min(test_interactions)) if test_interactions else 0,
        "test_interactions_max": int(max(test_interactions)) if test_interactions else 0,
        "min_interactions_per_user": int(sample_runs[0].get("min_interactions_per_user", 0) if sample_runs else 0),
        "sampling_seed": int(base_seed),
        "sampling_seeds": seeds,
        "repeat_count": int(repeat_count),
        "test_size": float(test_size),
    }


def _run_repeated_benchmarks(args) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for run_idx in range(args.repeat_count):
        run_seed = int(args.seed + run_idx * args.seed_step)
        sampled = load_sampled_interactions(
            args.max_users,
            args.min_interactions,
            run_seed,
            args.test_size,
        )
        svd_result = run_svd(sampled, args.factors, run_seed)
        graph_results = run_graph_models(
            sampled,
            args.embedding_dim,
            args.num_layers,
            args.epochs,
            args.lr,
            args.weight_decay,
        )
        runs.append(
            {
                "run": int(run_idx + 1),
                "seed": int(run_seed),
                "sample": sampled.sample_meta,
                "model_benchmarks": {
                    "SVD": svd_result,
                    "LightGCN": graph_results["LightGCN"],
                    "FeatureGCN": graph_results["FeatureGCN"],
                },
            }
        )
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    aggregated_models = _aggregate_model_runs(runs)
    sample_summary = _summarize_sample([item["sample"] for item in runs], args.repeat_count, args.seed, args.test_size)
    return runs, aggregated_models, sample_summary


def load_manual_eval_df() -> pd.DataFrame:
    path = PROJECT_ROOT / "manual_evaluation_sheet.xlsx"
    wb = load_workbook(path, data_only=True, read_only=True)
    ws = wb["evaluation_sheet"] if "evaluation_sheet" in wb.sheetnames else wb[wb.sheetnames[0]]
    rows = list(ws.iter_rows(values_only=True))
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df = df.dropna(subset=["source_app_id", "rec_app_id"]).copy()
    df["source_app_id"] = df["source_app_id"].astype(int)
    df["rec_app_id"] = df["rec_app_id"].astype(int)
    df["region"] = df["region"].astype(str)
    df["human_score_raw"] = pd.to_numeric(df["human_score"], errors="coerce")
    df["human_score"] = df["human_score_raw"].fillna(0).clip(0, 2)
    for col in ["final_score", "meta_similarity", "nlp_similarity", "region_stat_alignment", "struct_overlap", "genre_jaccard", "category_jaccard"]:
        if col not in df.columns:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df


def load_hybrid_files() -> tuple[pd.DataFrame, pd.DataFrame]:
    guardrail = pd.read_csv(PROJECT_ROOT / "3. Game" / "region_recommendations_nlp_v4_guardrail.csv")
    filtered = pd.read_csv(PROJECT_ROOT / "3. Game" / "region_recommendations_nlp_v5_filtered.csv")
    key_cols = ["source_app_id", "region", "rec_app_id"]
    guardrail = guardrail[key_cols + ["guardrail_score", "rank"]].rename(columns={"rank": "rank_v4"})
    filtered = filtered[key_cols + ["rank", "hard_filter_flag"]].rename(columns={"rank": "rank_v5"})
    return guardrail, filtered


def evaluate_rankings(df: pd.DataFrame, order_col: str, ascending: bool = False, keep_only_ranked: bool = False) -> dict[str, float]:
    metrics = []
    for _, group in df.groupby(["source_app_id", "region"], dropna=False):
        work = group.copy()
        if keep_only_ranked:
            work = work[work[order_col].notna()].copy()
        work = work.sort_values(order_col, ascending=ascending, na_position="last")
        rel = work["human_score"].to_numpy(dtype=float)[:10]
        if rel.size == 0:
            continue
        metrics.append(
            {
                "precision_at_10": float(np.mean(rel >= 1)),
                "hit_rate_at_10": float(np.any(rel >= 1)),
                "ndcg_at_10": ndcg_at_k(rel, 10),
                "avg_human_score": float(rel.mean()),
                "high_relevance_ratio": float(np.mean(rel >= 2)),
            }
        )
    out: dict[str, float] = {}
    if not metrics:
        return {
            "precision_at_10": 0.0,
            "hit_rate_at_10": 0.0,
            "ndcg_at_10": 0.0,
            "avg_human_score": 0.0,
            "high_relevance_ratio": 0.0,
            "queries": 0,
        }
    for key in metrics[0].keys():
        out[key] = float(np.mean([item[key] for item in metrics])) if metrics else 0.0
    out["queries"] = int(len(metrics))
    return out


def evaluate_proxy_rankings(df: pd.DataFrame, order_col: str, ascending: bool = False) -> dict[str, float]:
    metrics = []
    for _, group in df.groupby(["source_app_id", "region"], dropna=False):
        top = group.sort_values(order_col, ascending=ascending, na_position="last").head(10)
        if top.empty:
            continue
        metrics.append(
            {
                "avg_struct_overlap_top10": float(top["struct_overlap"].mean()),
                "avg_genre_overlap_top10": float(top["genre_jaccard"].mean()),
                "avg_category_overlap_top10": float(top["category_jaccard"].mean()),
                "cross_topic_ratio_top10": float(top["suspicious_cross_topic"].mean()),
                "avg_meta_norm_top10": float(top["meta_similarity_norm"].mean()),
                "avg_nlp_norm_top10": float(top["nlp_similarity_norm"].mean()),
            }
        )
    if not metrics:
        return {
            "avg_struct_overlap_top10": 0.0,
            "avg_genre_overlap_top10": 0.0,
            "avg_category_overlap_top10": 0.0,
            "cross_topic_ratio_top10": 0.0,
            "avg_meta_norm_top10": 0.0,
            "avg_nlp_norm_top10": 0.0,
            "queries": 0,
        }
    out: dict[str, float] = {}
    for key in metrics[0].keys():
        out[key] = float(np.mean([item[key] for item in metrics]))
    out["queries"] = int(len(metrics))
    return out


def run_hybrid_ablation() -> dict[str, Any]:
    manual_df = load_manual_eval_df()
    guardrail_df, filtered_df = load_hybrid_files()
    human_labels_available = int(manual_df["human_score_raw"].notna().sum())
    v4 = pd.read_csv(PROJECT_ROOT / "3. Game" / "region_recommendations_nlp_v4_guardrail.csv")
    v5 = pd.read_csv(PROJECT_ROOT / "3. Game" / "region_recommendations_nlp_v5_filtered.csv")
    metrics = {
        "meta_only": evaluate_proxy_rankings(v4, "meta_similarity", ascending=False),
        "nlp_only": evaluate_proxy_rankings(v4, "nlp_similarity", ascending=False),
        "hybrid_v3": evaluate_proxy_rankings(v4, "final_score", ascending=False),
        "guardrail_v4": evaluate_proxy_rankings(v4, "guardrail_score", ascending=False),
        "current_filtered_v5": evaluate_proxy_rankings(v5, "rank", ascending=True),
    }
    current = metrics["current_filtered_v5"]
    meta = metrics["meta_only"]
    nlp = metrics["nlp_only"]
    guardrail = metrics["guardrail_v4"]
    hybrid_v3 = metrics["hybrid_v3"]
    return {
        "manual_rows": int(len(manual_df)),
        "human_labels_available": human_labels_available,
        "methods": metrics,
        "highlights": {
            "vs_meta_struct_gain_pct": pct_gain(current["avg_struct_overlap_top10"], meta["avg_struct_overlap_top10"], False),
            "vs_meta_genre_gain_pct": pct_gain(current["avg_genre_overlap_top10"], meta["avg_genre_overlap_top10"], False),
            "vs_nlp_cross_topic_drop_pct": pct_gain(current["cross_topic_ratio_top10"], nlp["cross_topic_ratio_top10"], True),
            "guardrail_vs_v3_cross_topic_drop_pct": pct_gain(guardrail["cross_topic_ratio_top10"], hybrid_v3["cross_topic_ratio_top10"], True),
            "current_vs_v3_cross_topic_drop_pct": pct_gain(current["cross_topic_ratio_top10"], hybrid_v3["cross_topic_ratio_top10"], True),
            "guardrail_vs_v3_struct_gain_pct": pct_gain(guardrail["avg_struct_overlap_top10"], hybrid_v3["avg_struct_overlap_top10"], False),
        },
    }


def build_payload(args) -> dict[str, Any]:
    runs, aggregated_models, sample_summary = _run_repeated_benchmarks(args)
    hybrid = run_hybrid_ablation()
    svd_result = aggregated_models["SVD"]
    lightgcn_result = aggregated_models["LightGCN"]
    featuregcn_result = aggregated_models["FeatureGCN"]
    return {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "device": str(DEVICE),
        "sampling_note": "模型对比采用 5 次随机 70/30 切分重复实验并汇总均值±标准差；混合算法消融基于手工评测表与 v4/v5 候选文件全量计算。",
        "evaluation_protocol": {
            "repeat_count": int(args.repeat_count),
            "train_ratio": float(1.0 - args.test_size),
            "test_ratio": float(args.test_size),
            "seed_start": int(args.seed),
            "seed_step": int(args.seed_step),
            "seeds": [int(item["seed"]) for item in runs],
            "aggregate": "mean±std",
        },
        "sample": sample_summary,
        "benchmark_runs": runs,
        "model_benchmarks": {
            "SVD": svd_result,
            "LightGCN": lightgcn_result,
            "FeatureGCN": featuregcn_result,
        },
        "model_highlights": {
            "lightgcn_vs_svd_rmse_gain_pct": pct_gain(lightgcn_result["rmse"], svd_result["rmse"], True),
            "featuregcn_vs_lightgcn_rmse_gain_pct": pct_gain(featuregcn_result["rmse"], lightgcn_result["rmse"], True),
            "featuregcn_vs_svd_rmse_gain_pct": pct_gain(featuregcn_result["rmse"], svd_result["rmse"], True),
            "featuregcn_vs_lightgcn_mae_gain_pct": pct_gain(featuregcn_result["mae"], lightgcn_result["mae"], True),
        },
        "hybrid_ablation": hybrid,
        "midterm_alignment": [
            {"title": "多模型对比（SVD / LightGCN / FeatureGCN）", "status": "已跑通采样实验并输出 RMSE/MAE。"},
            {"title": "混合算法对单一算法收益", "status": "已基于 v4/v5 候选文件计算结构一致率、类型重合度与跨题材风险；待人工评分补齐后可再补 Precision@10 / NDCG@10。"},
            {"title": "KGAT", "status": "当前仓库仍缺知识图谱构建与 KGAT 训练脚本，可作为后续扩展项。"},
            {"title": "新闻推送与论坛联动", "status": "已落成门户接口与前端入口，新闻源支持 RSS/WordPress/HTML 多级回退。"},
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-users", type=int, default=30000)
    parser.add_argument("--min-interactions", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--seed-step", type=int, default=1)
    parser.add_argument("--repeat-count", type=int, default=5)
    parser.add_argument("--test-size", type=float, default=0.3)
    parser.add_argument("--factors", type=int, default=64)
    parser.add_argument("--embedding-dim", type=int, default=64)
    parser.add_argument("--num-layers", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--lr", type=float, default=0.005)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    args = parser.parse_args()

    payload = build_payload(args)
    out_path = ROOT / "research_metrics.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
