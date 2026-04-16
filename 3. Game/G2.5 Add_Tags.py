import pandas as pd
import tkinter as tk
from tkinter import filedialog
import os


def main():
    root = tk.Tk()
    root.withdraw()

    print("📂 1. 请选择包含标签的原始游戏列表 (通常叫 games.csv)...")
    games_file = filedialog.askopenfilename(title="选择 games.csv")
    if not games_file: return

    print("📂 2. 请选择你的特征库文件 (game_features_profile.csv)...")
    features_file = filedialog.askopenfilename(title="选择 game_features_profile.csv")
    if not features_file: return

    try:
        # 读取数据
        df_games = pd.read_csv(games_file, low_memory=False)
        df_features = pd.read_csv(features_file, low_memory=False)

        # 统一 AppID 格式
        df_games['AppID'] = df_games['AppID'].astype(str).str.split('.').str[0]
        df_features['app_id'] = df_features['app_id'].astype(str).str.split('.').str[0]

        # 寻找标签列
        tag_col = next((c for c in df_games.columns if 'Tags' in c or 'Genres' in c), None)
        if not tag_col:
            print("❌ 在 games.csv 中没有找到 Tags 列！")
            return

        # 提取 ID 和 标签
        df_tags = df_games[['AppID', tag_col]].rename(columns={'AppID': 'app_id', tag_col: 'tags'})

        # 合并到特征库
        df_merged = pd.merge(df_features, df_tags, on='app_id', how='left')
        df_merged['tags'] = df_merged['tags'].fillna('未知')

        # 覆盖保存
        df_merged.to_csv(features_file, index=False, encoding='utf-8-sig')
        print(f"✅ 成功将标签注入到特征库！共处理 {len(df_merged)} 条数据。")
        print("🚀 现在你可以去启动全新的 app.py 了！")

    except Exception as e:
        print(f"❌ 处理失败: {e}")


if __name__ == "__main__":
    main()