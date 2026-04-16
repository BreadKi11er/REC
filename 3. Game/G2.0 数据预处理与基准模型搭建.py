import pandas as pd
import numpy as np
from sklearn.decomposition import TruncatedSVD
import tkinter as tk
from tkinter import filedialog
import sys
import os


def select_file():
    root = tk.Tk()
    root.withdraw()
    print("📂 请选择合并后的 Steam 评论 CSV 文件...")
    file_path = filedialog.askopenfilename(title="选择数据源", filetypes=[("CSV", "*.csv")])
    if not file_path: sys.exit()
    return file_path


def create_composite_rating(row):
    """
    【特征工程核心】构建综合评分 (1-5分)
    """
    vote = row['score']
    playtime = row['playtime_forever_min']

    if vote == 1:
        if playtime > 1200:
            return 5.0
        elif playtime > 120:
            return 4.5
        else:
            return 4.0
    else:
        if playtime > 1200:
            return 2.5
        elif playtime > 120:
            return 2.0
        else:
            return 1.0


def main():
    file_path = select_file()
    print(f"\n🚀 正在读取数据集: {os.path.basename(file_path)} ...")

    df = pd.read_csv(file_path, low_memory=False)
    df = df.dropna(subset=['author_steamid', 'app_id'])

    print("\n🛠️ 正在进行特征工程与数据过滤...")
    df['rating'] = df.apply(create_composite_rating, axis=1)

    # K-Core 过滤：只保留至少评价过 3 款游戏的用户
    user_counts = df['author_steamid'].value_counts()
    active_users = user_counts[user_counts >= 3].index

    df_filtered = df[df['author_steamid'].isin(active_users)]

    print(f"   -> 原始数据量: {len(df)} 条")
    print(f"   -> 过滤后有效交互矩阵: {len(df_filtered)} 条 (涵盖 {len(active_users)} 名活跃用户)")

    if len(df_filtered) == 0:
        print("❌ 过滤后没有有效数据。")
        return

    # 保存干净的矩阵，供后续深度学习使用
    clean_output = "user_item_matrix_clean.csv"
    df_filtered[['author_steamid', 'app_id', 'rating', 'app_name']].to_csv(clean_output, index=False)
    print(f"💾 干净的交互矩阵已保存至: {clean_output}")

    # ================= 基于 sklearn 的 SVD 建模 =================
    print("\n🧠 正在构建 SVD 协同过滤推荐模型 (基于 scikit-learn)...")

    # 1. 构建 User-Item 评分矩阵 (Pivot Table)
    print("   -> 正在生成稀疏矩阵...")
    user_item_matrix = df_filtered.groupby(['author_steamid', 'app_id'])['rating'].mean().unstack(fill_value=0)

    # 2. 训练 SVD 模型 (降维并提取潜在特征)
    print("   -> 正在进行矩阵奇异值分解 (Truncated SVD)...")
    svd = TruncatedSVD(n_components=20, random_state=42)
    matrix_compressed = svd.fit_transform(user_item_matrix)

    # 3. 还原矩阵，得到预测评分
    matrix_reconstructed = svd.inverse_transform(matrix_compressed)
    predicted_ratings = pd.DataFrame(matrix_reconstructed, index=user_item_matrix.index,
                                     columns=user_item_matrix.columns)
    print("🏆 模型训练完成！")

    # ================= 实战演示 =================
    print("\n🎲 随机抽取一名活跃用户进行个性化推荐测试...")

    # 随便找一个评价过至少 5 款游戏的用户
    sample_users = user_counts[user_counts >= 5].index.tolist()
    target_user = sample_users[0]

    played_games = df_filtered[df_filtered['author_steamid'] == target_user]
    played_game_ids = played_games['app_id'].tolist()

    print(f"\n👤 目标用户 ID: {target_user}")
    print("🎮 他玩过并评价过的游戏:")
    for _, row in played_games.iterrows():
        print(f"   - {row['app_name']} (综合评分: {row['rating']})")

    print("\n🔮 正在为该用户预测未玩过游戏的喜好度...")
    # 获取该用户的所有预测评分
    user_predictions = predicted_ratings.loc[target_user]

    # 过滤掉已经玩过的游戏
    candidate_games = user_predictions.drop(labels=played_game_ids, errors='ignore')

    # 取预测得分最高的 Top 5
    top_5_ids = candidate_games.nlargest(5).index.tolist()

    # 映射回游戏名称
    app_id_to_name = df_filtered.drop_duplicates(subset=['app_id']).set_index('app_id')['app_name'].to_dict()

    print("🌟 专属推荐列表 Top 5:")
    for i, game_id in enumerate(top_5_ids):
        game_name = app_id_to_name.get(game_id, f"Unknown Game ({game_id})")
        score = candidate_games[game_id]
        print(f"   {i + 1}. {game_name} (预测拟合度: {score:.2f})")


if __name__ == "__main__":
    main()