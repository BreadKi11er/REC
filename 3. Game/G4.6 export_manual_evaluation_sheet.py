import os
import random
import pandas as pd

# =========================
# 1. 修改这里
# =========================
RECOMMEND_PATH = r"region_recommendations_nlp_v1.csv"
OUTPUT_XLSX = r"manual_evaluation_sheet_old.xlsx"

# 评测设置
TOPN_PER_REGION = 10
RANDOM_SEED = 42

# 模式 1：手动指定源游戏
USE_MANUAL_GAMES = True
MANUAL_GAMES = [
    "Portal 2",
    "No Case Should Remain Unsolved",
    "Hades",
    "Raft",
    "Sekiro",
    "Doki Doki Literature Club!"
]

# 模式 2：随机抽取若干源游戏（当 USE_MANUAL_GAMES=False 时启用）
RANDOM_GAME_COUNT = 12

# 是否导出所有地区
REGIONS = ["cn", "jp", "en"]


def normalize_app_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def pick_source_games(df: pd.DataFrame):
    """
    返回需要评测的源游戏名列表
    """
    source_names = (
        df[["source_app_id", "source_game_name"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    if USE_MANUAL_GAMES:
        selected = []
        existing_names_lower = {
            str(x).strip().lower(): x
            for x in source_names["source_game_name"].astype(str).tolist()
        }

        for g in MANUAL_GAMES:
            g_lower = g.strip().lower()
            if g_lower in existing_names_lower:
                selected.append(existing_names_lower[g_lower])
            else:
                # 模糊包含匹配
                candidates = source_names[
                    source_names["source_game_name"].astype(str).str.lower().str.contains(g_lower, na=False)
                ]["source_game_name"].tolist()

                if candidates:
                    selected.append(candidates[0])
                else:
                    print(f"[WARN] 未找到源游戏: {g}")

        selected = list(dict.fromkeys(selected))
        return selected

    # 随机模式
    random.seed(RANDOM_SEED)
    all_names = source_names["source_game_name"].astype(str).tolist()
    if len(all_names) <= RANDOM_GAME_COUNT:
        return all_names
    return random.sample(all_names, RANDOM_GAME_COUNT)


def build_evaluation_sheet(df: pd.DataFrame, selected_games: list):
    rows = []

    for game_name in selected_games:
        sub_game = df[df["source_game_name"].astype(str) == str(game_name)].copy()
        if len(sub_game) == 0:
            continue

        for region in REGIONS:
            sub_region = (
                sub_game[sub_game["region"].astype(str).str.lower() == region]
                .sort_values("rank", ascending=True)
                .head(TOPN_PER_REGION)
            )

            for _, row in sub_region.iterrows():
                rows.append({
                    "source_app_id": row.get("source_app_id", ""),
                    "source_game_name": row.get("source_game_name", ""),
                    "region": row.get("region", ""),
                    "rank": row.get("rank", ""),
                    "rec_app_id": row.get("rec_app_id", ""),
                    "rec_game_name": row.get("rec_game_name", ""),
                    "genres": row.get("genres", ""),
                    "categories": row.get("categories", ""),
                    "short_description": row.get("short_description", ""),
                    "final_score": row.get("final_score", ""),
                    "meta_similarity": row.get("meta_similarity", ""),
                    "nlp_similarity": row.get("nlp_similarity", ""),
                    "mention_similarity": row.get("mention_similarity", ""),
                    "aspect_sentiment_similarity": row.get("aspect_sentiment_similarity", ""),
                    "avg_sentiment_alignment": row.get("avg_sentiment_alignment", ""),
                    "region_stat_alignment": row.get("region_stat_alignment", ""),
                    # 人工评测列
                    "human_score": "",   # 你手工填 0 / 1 / 2
                    "comment": ""        # 你手工写备注
                })

    eval_df = pd.DataFrame(rows)
    return eval_df


def build_summary_sheet(eval_df: pd.DataFrame):
    if len(eval_df) == 0:
        return pd.DataFrame()

    summary = (
        eval_df.groupby(["source_game_name", "region"], as_index=False)
        .agg(
            row_count=("rec_game_name", "count"),
            avg_final_score=("final_score", "mean")
        )
        .sort_values(["source_game_name", "region"])
        .reset_index(drop=True)
    )
    return summary


def build_scoring_guide():
    guide_rows = [
        {
            "score": 2,
            "definition": "高度相关",
            "description": "推荐游戏在核心玩法、题材、玩家体验或被喜欢/吐槽的原因上都与源游戏明显接近。"
        },
        {
            "score": 1,
            "definition": "部分相关",
            "description": "推荐游戏与源游戏存在一定相似性，但不够核心，可能只是题材接近、标签接近或部分体验相似。"
        },
        {
            "score": 0,
            "definition": "明显不相关",
            "description": "推荐游戏与源游戏核心玩法、题材或评论画像差异较大，看起来不应作为前排推荐。"
        }
    ]
    return pd.DataFrame(guide_rows)


def main():
    print("========== 开始导出人工评测表 ==========")

    if not os.path.exists(RECOMMEND_PATH):
        raise FileNotFoundError(f"找不到推荐文件: {RECOMMEND_PATH}")

    df = pd.read_csv(RECOMMEND_PATH, low_memory=False)

    df["source_app_id"] = normalize_app_id(df["source_app_id"])
    df["rec_app_id"] = normalize_app_id(df["rec_app_id"])
    df["region"] = df["region"].astype(str).str.lower().str.strip()

    print(f"推荐记录数: {len(df):,}")
    print(f"源游戏数: {df['source_app_id'].nunique():,}")

    selected_games = pick_source_games(df)
    print(f"选中的源游戏数: {len(selected_games)}")
    print("源游戏列表:")
    for g in selected_games:
        print(" -", g)

    eval_df = build_evaluation_sheet(df, selected_games)
    summary_df = build_summary_sheet(eval_df)
    guide_df = build_scoring_guide()

    if len(eval_df) == 0:
        raise ValueError("没有导出任何评测行，请检查源游戏选择或推荐文件内容。")

    with pd.ExcelWriter(OUTPUT_XLSX, engine="openpyxl") as writer:
        eval_df.to_excel(writer, sheet_name="evaluation_sheet", index=False)
        summary_df.to_excel(writer, sheet_name="summary", index=False)
        guide_df.to_excel(writer, sheet_name="scoring_guide", index=False)

    print("\n========== 导出完成 ==========")
    print(f"输出文件: {OUTPUT_XLSX}")
    print(f"evaluation_sheet 行数: {len(eval_df):,}")
    print("\n前10行预览：")
    print(eval_df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()