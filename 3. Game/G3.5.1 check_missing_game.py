import pandas as pd

TARGET_APP_ID = "2676840"
TARGET_NAME = "No Case Should Remain Unsolved"

profile_df = pd.read_csv("region_game_profile_v2.csv", low_memory=False)
meta_df = pd.read_csv("steam_games_meta.csv", low_memory=False)
rec_df = pd.read_csv("region_recommendations_v3.csv", low_memory=False)

for df in [profile_df, meta_df, rec_df]:
    for col in ["app_id", "source_app_id", "rec_app_id"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(".0", "", regex=False)

print("========== 1) 画像表里有没有 ==========")
if "app_id" in profile_df.columns:
    x = profile_df[profile_df["app_id"] == TARGET_APP_ID]
    print("profile matches:", len(x))
    if len(x) > 0:
        print(x.head(3).to_string(index=False))

print("\n========== 2) 元数据表里有没有 ==========")
if "app_id" in meta_df.columns:
    x = meta_df[meta_df["app_id"] == TARGET_APP_ID]
    print("meta matches:", len(x))
    if len(x) > 0:
        cols = [c for c in ["app_id", "name", "fetch_success", "genres", "categories", "notes"] if c in x.columns]
        print(x[cols].head(3).to_string(index=False))

print("\n========== 3) 推荐结果里有没有作为 source 出现 ==========")
if "source_app_id" in rec_df.columns:
    x = rec_df[rec_df["source_app_id"] == TARGET_APP_ID]
    print("rec source matches:", len(x))
    if len(x) > 0:
        print(x.head(10).to_string(index=False))

print("\n========== 4) 按名称模糊查元数据 ==========")
name_cols = [c for c in ["name"] if c in meta_df.columns]
if name_cols:
    x = meta_df[meta_df["name"].astype(str).str.contains("No Case Should Remain Unsolved", case=False, na=False)]
    print("meta fuzzy name matches:", len(x))
    if len(x) > 0:
        cols = [c for c in ["app_id", "name", "fetch_success", "notes"] if c in x.columns]
        print(x[cols].head(10).to_string(index=False))