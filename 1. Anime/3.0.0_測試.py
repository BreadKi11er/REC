import pandas as pd

REVIEWS_PATH = r"Steam_Reviews.csv"
GAMES_PATH = r"games.csv"


def normalize_app_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


reviews_df = pd.read_csv(REVIEWS_PATH, low_memory=False)
games_df = pd.read_csv(GAMES_PATH, low_memory=False)

review_appid_col = pick_first_existing_col(reviews_df, ["app_id", "appid", "AppID"])
games_appid_col = pick_first_existing_col(games_df, ["AppID", "app_id", "appid"])

if review_appid_col is None:
    raise ValueError("Steam_Reviews.csv 找不到 app_id/appid/AppID 列")
if games_appid_col is None:
    raise ValueError("games.csv 找不到 AppID/app_id/appid 列")

reviews_df["app_id_norm"] = normalize_app_id(reviews_df[review_appid_col])
games_df["app_id_norm"] = normalize_app_id(games_df[games_appid_col])

review_ids = set(reviews_df["app_id_norm"].dropna().unique())
game_ids = set(games_df["app_id_norm"].dropna().unique())

overlap_ids = review_ids & game_ids

print("========== AppID 重合检查 ==========")
print(f"评论集唯一 app_id 数: {len(review_ids):,}")
print(f"games.csv 唯一 AppID 数: {len(game_ids):,}")
print(f"两边重合 app_id 数: {len(overlap_ids):,}")

if len(review_ids) > 0:
    print(f"评论集对 games.csv 的覆盖率: {len(overlap_ids) / len(review_ids):.4%}")
if len(game_ids) > 0:
    print(f"games.csv 对评论集的覆盖率: {len(overlap_ids) / len(game_ids):.4%}")

# 看哪些评论里的游戏不在 games.csv
missing_in_games = sorted(list(review_ids - game_ids))[:30]
print("\n评论集中存在但 games.csv 中不存在的前 30 个 app_id:")
print(missing_in_games)

# 看哪些 games.csv 的游戏没评论
missing_in_reviews = sorted(list(game_ids - review_ids))[:30]
print("\ngames.csv 中存在但评论集中不存在的前 30 个 app_id:")
print(missing_in_reviews)

# 抽样看重合项
overlap_sample = sorted(list(overlap_ids))[:30]
print("\n两边都存在的前 30 个 app_id:")
print(overlap_sample)

# 再做一次 merge 检查
games_name_col = pick_first_existing_col(games_df, ["Name", "name", "app_name"])
if games_name_col is not None:
    games_meta = games_df[["app_id_norm", games_name_col]].drop_duplicates("app_id_norm")
    merged = (
        reviews_df[["app_id_norm"]]
        .drop_duplicates()
        .merge(games_meta, on="app_id_norm", how="left")
    )
    matched = merged[games_name_col].notna().sum()
    print(f"\n按规范化 app_id merge 后匹配到名称的游戏数: {matched:,}")
    print(f"匹配率: {matched / len(merged):.4%}")