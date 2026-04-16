import os
import json
import math
import pandas as pd
import numpy as np

REVIEW_NLP_PATH = r"review_nlp_features.csv"
REGION_PROFILE_PATH = r"region_review_profile_v2.csv"
RECOMMEND_PATH = r"region_recommendations_nlp_v1.csv"

EPS = 1e-6


def normalize_app_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def safe_json_loads(x, default):
    if pd.isna(x) or x == "":
        return default
    try:
        return json.loads(x)
    except Exception:
        return default


def print_section(title):
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)


def add_result(results, check_name, passed, detail):
    results.append({
        "check": check_name,
        "passed": bool(passed),
        "detail": detail
    })


def validate_review_nlp(path):
    results = []
    print_section("检查 1：review_nlp_features.csv")

    if not os.path.exists(path):
        add_result(results, "文件存在", False, f"文件不存在: {path}")
        return results

    df = pd.read_csv(path, low_memory=False)
    add_result(results, "文件存在", True, f"记录数: {len(df):,}")

    required_cols = [
        "app_id", "language", "region", "review",
        "sentiment_score", "sentiment_label",
        "matched_aspects", "aspect_sentiment_json", "keyword_hits"
    ]
    missing = [c for c in required_cols if c not in df.columns]
    add_result(results, "必要列齐全", len(missing) == 0, f"缺失列: {missing}" if missing else "ok")

    if len(df) == 0:
        add_result(results, "非空文件", False, "文件为空")
        return results
    else:
        add_result(results, "非空文件", True, "ok")

    if "app_id" in df.columns:
        df["app_id"] = normalize_app_id(df["app_id"])
        bad_appid = (~df["app_id"].str.fullmatch(r"\d+")).sum()
        add_result(results, "app_id 格式", bad_appid == 0, f"非纯数字 app_id 数量: {bad_appid}")

    if "region" in df.columns:
        valid_regions = {"cn", "jp", "en"}
        bad_region = (~df["region"].astype(str).isin(valid_regions)).sum()
        add_result(results, "region 合法性", bad_region == 0, f"非法 region 数量: {bad_region}")

    if "sentiment_score" in df.columns:
        bad_sent = ((df["sentiment_score"] < -1) | (df["sentiment_score"] > 1)).sum()
        add_result(results, "sentiment_score 范围", bad_sent == 0, f"越界数量: {bad_sent}")

    if "sentiment_label" in df.columns:
        valid_labels = {"positive", "neutral", "negative"}
        bad_label = (~df["sentiment_label"].astype(str).isin(valid_labels)).sum()
        add_result(results, "sentiment_label 合法性", bad_label == 0, f"非法标签数: {bad_label}")

        label_dist = df["sentiment_label"].value_counts(normalize=True).to_dict()
        detail = ", ".join([f"{k}={v:.2%}" for k, v in label_dist.items()])
        # 这里只做提示，不作为 hard fail
        add_result(results, "sentiment_label 分布可读", True, detail)

    if "review" in df.columns:
        empty_review = (df["review"].astype(str).str.strip() == "").sum()
        add_result(results, "review 非空率", empty_review == 0, f"空 review 数量: {empty_review}")

    if "aspect_sentiment_json" in df.columns:
        parse_fail = 0
        out_of_range = 0
        nonempty_aspect_rows = 0

        sample = df["aspect_sentiment_json"].head(min(len(df), 50000))
        for x in sample:
            obj = safe_json_loads(x, {})
            if not isinstance(obj, dict):
                parse_fail += 1
                continue
            if obj:
                nonempty_aspect_rows += 1
            for _, v in obj.items():
                try:
                    fv = float(v)
                    if fv < -1 or fv > 1:
                        out_of_range += 1
                except Exception:
                    out_of_range += 1

        add_result(results, "aspect_sentiment_json 可解析", parse_fail == 0, f"解析失败数量(抽样): {parse_fail}")
        add_result(results, "aspect_sentiment_json 数值范围", out_of_range == 0, f"越界数量(抽样): {out_of_range}")
        add_result(results, "aspect 命中率", nonempty_aspect_rows > 0, f"非空 aspect 行数(抽样): {nonempty_aspect_rows}")

    if "keyword_hits" in df.columns:
        parse_fail = 0
        sample = df["keyword_hits"].head(min(len(df), 50000))
        for x in sample:
            obj = safe_json_loads(x, [])
            if not isinstance(obj, list):
                parse_fail += 1
        add_result(results, "keyword_hits 可解析", parse_fail == 0, f"解析失败数量(抽样): {parse_fail}")

    if "voted_up" in df.columns and "vote_sentiment_consistency" in df.columns:
        cons = df["vote_sentiment_consistency"].dropna()
        if len(cons) > 0:
            bad_cons = ((cons < 0) | (cons > 1)).sum()
            mean_cons = cons.mean()
            add_result(results, "vote_sentiment_consistency 范围", bad_cons == 0, f"越界数量: {bad_cons}")
            add_result(results, "vote_sentiment_consistency 均值", True, f"均值: {mean_cons:.4f}")

    return results


def validate_region_profile(path):
    results = []
    print_section("检查 2：region_review_profile_v2.csv")

    if not os.path.exists(path):
        add_result(results, "文件存在", False, f"文件不存在: {path}")
        return results

    df = pd.read_csv(path, low_memory=False)
    add_result(results, "文件存在", True, f"记录数: {len(df):,}")

    required_cols = [
        "app_id", "region", "review_count",
        "positive_count", "neutral_count", "negative_count",
        "avg_sentiment_score", "positive_ratio", "neutral_ratio", "negative_ratio"
    ]
    missing = [c for c in required_cols if c not in df.columns]
    add_result(results, "必要列齐全", len(missing) == 0, f"缺失列: {missing}" if missing else "ok")

    if len(df) == 0:
        add_result(results, "非空文件", False, "文件为空")
        return results
    else:
        add_result(results, "非空文件", True, "ok")

    df["app_id"] = normalize_app_id(df["app_id"])

    bad_appid = (~df["app_id"].str.fullmatch(r"\d+")).sum()
    add_result(results, "app_id 格式", bad_appid == 0, f"非纯数字 app_id 数量: {bad_appid}")

    valid_regions = {"cn", "jp", "en"}
    bad_region = (~df["region"].astype(str).isin(valid_regions)).sum()
    add_result(results, "region 合法性", bad_region == 0, f"非法 region 数量: {bad_region}")

    dup_cnt = df.duplicated(subset=["app_id", "region"]).sum()
    add_result(results, "app_id+region 唯一", dup_cnt == 0, f"重复行数量: {dup_cnt}")

    if {"review_count", "positive_count", "neutral_count", "negative_count"}.issubset(df.columns):
        lhs = df["review_count"].fillna(0).astype(int)
        rhs = (
            df["positive_count"].fillna(0).astype(int) +
            df["neutral_count"].fillna(0).astype(int) +
            df["negative_count"].fillna(0).astype(int)
        )
        mismatch = (lhs != rhs).sum()
        add_result(results, "评论数守恒", mismatch == 0, f"review_count != 三类评论数之和 的行数: {mismatch}")

    ratio_cols = ["positive_ratio", "neutral_ratio", "negative_ratio"]
    bad_ratio = 0
    for c in ratio_cols:
        if c in df.columns:
            bad_ratio += ((df[c] < -EPS) | (df[c] > 1 + EPS)).sum()
    add_result(results, "比例范围", bad_ratio == 0, f"越界数量: {bad_ratio}")

    if set(ratio_cols).issubset(df.columns):
        ratio_sum = df[ratio_cols].sum(axis=1)
        mismatch = ((ratio_sum - 1.0).abs() > 0.02).sum()
        add_result(results, "比例和接近 1", mismatch == 0, f"偏差超过 0.02 的行数: {mismatch}")

    if "avg_sentiment_score" in df.columns:
        bad_sent = ((df["avg_sentiment_score"] < -1) | (df["avg_sentiment_score"] > 1)).sum()
        add_result(results, "avg_sentiment_score 范围", bad_sent == 0, f"越界数量: {bad_sent}")

    # 方面列检查
    mention_ratio_cols = [c for c in df.columns if c.endswith("_mention_ratio")]
    avg_sent_cols = [c for c in df.columns if c.endswith("_avg_sentiment")]

    if mention_ratio_cols:
        bad = 0
        for c in mention_ratio_cols:
            bad += ((df[c] < -EPS) | (df[c] > 1 + EPS)).sum()
        add_result(results, "方面 mention_ratio 范围", bad == 0, f"越界数量: {bad}")

    if avg_sent_cols:
        bad = 0
        for c in avg_sent_cols:
            bad += ((df[c] < -1 - EPS) | (df[c] > 1 + EPS)).sum()
        add_result(results, "方面 avg_sentiment 范围", bad == 0, f"越界数量: {bad}")

    if "top_aspects_json" in df.columns:
        parse_fail = 0
        sample = df["top_aspects_json"].head(min(len(df), 50000))
        for x in sample:
            obj = safe_json_loads(x, [])
            if not isinstance(obj, list):
                parse_fail += 1
        add_result(results, "top_aspects_json 可解析", parse_fail == 0, f"解析失败数量(抽样): {parse_fail}")

    if "aspect_vector_json" in df.columns:
        parse_fail = 0
        sample = df["aspect_vector_json"].head(min(len(df), 50000))
        for x in sample:
            obj = safe_json_loads(x, {})
            if not isinstance(obj, dict):
                parse_fail += 1
        add_result(results, "aspect_vector_json 可解析", parse_fail == 0, f"解析失败数量(抽样): {parse_fail}")

    region_counts = df["region"].value_counts().to_dict()
    add_result(results, "地区分布可读", True, str(region_counts))

    return results


def validate_recommend(path):
    results = []
    print_section("检查 3：region_recommendations_nlp_v1.csv")

    if not os.path.exists(path):
        add_result(results, "文件存在", False, f"文件不存在: {path}")
        return results

    df = pd.read_csv(path, low_memory=False)
    add_result(results, "文件存在", True, f"记录数: {len(df):,}")

    required_cols = [
        "source_app_id", "source_game_name", "region", "rank",
        "rec_app_id", "rec_game_name", "final_score",
        "meta_similarity", "nlp_similarity"
    ]
    missing = [c for c in required_cols if c not in df.columns]
    add_result(results, "必要列齐全", len(missing) == 0, f"缺失列: {missing}" if missing else "ok")

    if len(df) == 0:
        add_result(results, "非空文件", False, "文件为空")
        return results
    else:
        add_result(results, "非空文件", True, "ok")

    df["source_app_id"] = normalize_app_id(df["source_app_id"])
    df["rec_app_id"] = normalize_app_id(df["rec_app_id"])

    bad_source = (~df["source_app_id"].str.fullmatch(r"\d+")).sum()
    bad_rec = (~df["rec_app_id"].str.fullmatch(r"\d+")).sum()
    add_result(results, "source_app_id 格式", bad_source == 0, f"非纯数字数量: {bad_source}")
    add_result(results, "rec_app_id 格式", bad_rec == 0, f"非纯数字数量: {bad_rec}")

    valid_regions = {"cn", "jp", "en"}
    bad_region = (~df["region"].astype(str).isin(valid_regions)).sum()
    add_result(results, "region 合法性", bad_region == 0, f"非法 region 数量: {bad_region}")

    # 不应推荐自己
    self_rec = (df["source_app_id"] == df["rec_app_id"]).sum()
    add_result(results, "不推荐自己", self_rec == 0, f"自推荐数量: {self_rec}")

    # rank 应为正整数
    bad_rank = (df["rank"].fillna(0) <= 0).sum()
    add_result(results, "rank 为正整数", bad_rank == 0, f"非法 rank 数量: {bad_rank}")

    # 每个 source_app_id + region 下 rank 不应重复
    dup_rank = df.duplicated(subset=["source_app_id", "region", "rank"]).sum()
    add_result(results, "同一 source+region 下 rank 唯一", dup_rank == 0, f"重复 rank 数量: {dup_rank}")

    # 每个 source_app_id + region 下 rec_app_id 不应重复
    dup_rec = df.duplicated(subset=["source_app_id", "region", "rec_app_id"]).sum()
    add_result(results, "同一 source+region 下推荐项唯一", dup_rec == 0, f"重复 rec_app_id 数量: {dup_rec}")

    # rank 连续性
    discontinuous = 0
    group_sizes = []
    for (_, _), sub in df.groupby(["source_app_id", "region"], sort=False):
        ranks = sorted(sub["rank"].astype(int).tolist())
        expected = list(range(1, len(ranks) + 1))
        if ranks != expected:
            discontinuous += 1
        group_sizes.append(len(ranks))
    add_result(results, "rank 连续", discontinuous == 0, f"不连续 group 数量: {discontinuous}")

    if group_sizes:
        add_result(results, "每组推荐数概览", True,
                   f"min={min(group_sizes)}, max={max(group_sizes)}, mean={np.mean(group_sizes):.2f}")

    # 分数范围与可读性
    score_cols = [
        "final_score", "meta_similarity", "meta_similarity_norm",
        "nlp_similarity", "nlp_similarity_norm",
        "mention_similarity", "aspect_sentiment_similarity",
        "avg_sentiment_alignment", "region_stat_alignment",
        "regional_quality", "popularity_score"
    ]
    for c in score_cols:
        if c in df.columns:
            null_cnt = df[c].isna().sum()
            add_result(results, f"{c} 非空", null_cnt == 0, f"缺失数量: {null_cnt}")

    if "final_score" in df.columns:
        add_result(results, "final_score 有方差", df["final_score"].std() > 0,
                   f"std={df['final_score'].std():.6f}")

    # 推荐多样性：同一个 rec_app 是否垄断过多
    rec_freq = df["rec_app_id"].value_counts(normalize=True)
    top_share = rec_freq.iloc[0] if len(rec_freq) > 0 else 0
    add_result(results, "推荐多样性提示", True, f"最常出现候选占比: {top_share:.2%}")

    return results


def print_results(results):
    passed_cnt = sum(1 for r in results if r["passed"])
    total_cnt = len(results)

    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"[{status}] {r['check']}: {r['detail']}")

    print(f"\n小结: {passed_cnt}/{total_cnt} 通过")


def main():
    all_results = []

    r1 = validate_review_nlp(REVIEW_NLP_PATH)
    print_results(r1)
    all_results.extend(r1)

    r2 = validate_region_profile(REGION_PROFILE_PATH)
    print_results(r2)
    all_results.extend(r2)

    r3 = validate_recommend(RECOMMEND_PATH)
    print_results(r3)
    all_results.extend(r3)

    print_section("总结果")
    total = len(all_results)
    passed = sum(1 for r in all_results if r["passed"])
    failed = total - passed
    print(f"总检查项: {total}")
    print(f"通过: {passed}")
    print(f"失败: {failed}")

    if failed > 0:
        print("\n失败项汇总：")
        for r in all_results:
            if not r["passed"]:
                print(f"- {r['check']}: {r['detail']}")
    else:
        print("\n所有自动检查通过。")


if __name__ == "__main__":
    main()