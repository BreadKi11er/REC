import pandas as pd
import tkinter as tk
from tkinter import filedialog
import os
import sys
from datetime import datetime

# ================= 配置 =================
# 任何一种语言低于此数量，该游戏的【所有语言】评论都将被删除
MIN_THRESHOLD = 15

REQUIRED_LANGS = ['schinese', 'japanese', 'english']


# =======================================

def get_timestamp():
    return datetime.now().strftime('%H:%M:%S')


def select_files():
    root = tk.Tk()
    root.withdraw()
    print(f"[{get_timestamp()}] 等待用户选择 CSV 文件...")
    file_paths = filedialog.askopenfilenames(
        title="请按住 Ctrl 选择所有需要合并的 CSV 文件",
        filetypes=[("CSV files", "*.csv")]
    )
    if not file_paths:
        print("未选择文件，程序退出。")
        sys.exit()
    return file_paths


def load_and_merge(file_paths):
    dfs = []
    print(f"[{get_timestamp()}] 开始读取 {len(file_paths)} 个文件...")

    total_rows_raw = 0

    for path in file_paths:
        try:
            # low_memory=False 防止混合类型警告
            df = pd.read_csv(path, low_memory=False)
            dfs.append(df)
            print(f"   -> 已加载: {os.path.basename(path)} (行数: {len(df)})")
            total_rows_raw += len(df)
        except Exception as e:
            print(f"   [Error] 读取 {os.path.basename(path)} 失败: {e}")

    if not dfs:
        print("没有有效的数据被加载。")
        sys.exit()

    print(f"[{get_timestamp()}] 正在合并并去重...")
    full_df = pd.concat(dfs, ignore_index=True)

    # 1. 根据 review_id 去重 (防止多次运行脚本导致的数据重复)
    before_dedup = len(full_df)
    full_df.drop_duplicates(subset=['review_id'], keep='first', inplace=True)
    after_dedup = len(full_df)

    print(f"   -> 去重完成。移除了 {before_dedup - after_dedup} 条重复评论。剩余: {after_dedup}")

    return full_df


def process_filtering(df):
    print(f"[{get_timestamp()}] 正在执行【三语平衡性检查】(每种语言需 >= {MIN_THRESHOLD} 条)...")

    # 1. 统计每个游戏、每种语言的评论数
    # 结果是一个矩阵：Index是app_id, Columns是language, Value是count
    counts = df.groupby(['app_id', 'app_name', 'language']).size().unstack(fill_value=0)

    # 确保三列都存在 (防止某种语言一条都没抓到的情况)
    for lang in REQUIRED_LANGS:
        if lang not in counts.columns:
            counts[lang] = 0

    # 2. 找出符合条件的游戏 ID
    # 逻辑：中>=15 AND 日>=15 AND 英>=15
    valid_mask = (
            (counts['schinese'] >= MIN_THRESHOLD) &
            (counts['japanese'] >= MIN_THRESHOLD) &
            (counts['english'] >= MIN_THRESHOLD)
    )

    valid_games = counts[valid_mask]
    dropped_games = counts[~valid_mask]

    valid_ids = valid_games.index.get_level_values('app_id').unique()

    # 3. 过滤原始数据
    clean_df = df[df['app_id'].isin(valid_ids)].copy()

    return clean_df, valid_games, dropped_games


def print_statistics(original_df, clean_df, valid_games, dropped_games):
    print("\n" + "=" * 30 + " 📊 数据清洗统计报告 " + "=" * 30)

    # 基础统计
    n_games_orig = original_df['app_id'].nunique()
    n_games_final = clean_df['app_id'].nunique()
    n_reviews_orig = len(original_df)
    n_reviews_final = len(clean_df)

    print(f"[1] 游戏数量变化:")
    print(f"    原始: {n_games_orig} 款 -> 清洗后: {n_games_final} 款")
    print(f"    ❌ 剔除: {n_games_orig - n_games_final} 款 (因某一种语言评论不足 {MIN_THRESHOLD} 条)")

    print(f"\n[2] 评论数量变化:")
    print(f"    原始: {n_reviews_orig} 条 -> 清洗后: {n_reviews_final} 条")
    print(f"    ❌ 剔除: {n_reviews_orig - n_reviews_final} 条")

    # 语言分布
    print(f"\n[3] 最终语言分布 (均摊):")
    lang_counts = clean_df['language'].value_counts()
    for lang in REQUIRED_LANGS:
        count = lang_counts.get(lang, 0)
        avg = count / n_games_final if n_games_final > 0 else 0
        print(f"    {lang}: {count} 条 (平均每款游戏 {avg:.1f} 条)")

    # 剔除详情
    if not dropped_games.empty:
        print(f"\n[4] 被剔除的游戏示例 (共 {len(dropped_games)} 款):")
        print("    (原因: 至少有一种语言的评论数 < 15)")
        print(f"    {'AppID':<10} | {'Game Name':<30} | {'CN':<5} | {'JP':<5} | {'EN':<5}")
        print("    " + "-" * 65)

        # 只打印前 10 个和后 5 个，防止刷屏
        display_rows = []
        rows = list(dropped_games.iterrows())
        if len(rows) > 15:
            display_rows = rows[:10] + [None] + rows[-5:]
        else:
            display_rows = rows

        for item in display_rows:
            if item is None:
                print("    ... (省略部分) ...")
                continue

            (aid, name), row = item
            cn = row.get('schinese', 0)
            jp = row.get('japanese', 0)
            en = row.get('english', 0)
            print(f"    {aid:<10} | {str(name)[:30]:<30} | {cn:<5} | {jp:<5} | {en:<5}")

    print("=" * 80 + "\n")


def main():
    # 1. 选择文件
    files = select_files()

    # 2. 加载与去重
    df = load_and_merge(files)

    if df.empty:
        print("合并后的数据为空，退出。")
        return

    # 3. 核心过滤
    clean_df, valid_stats, dropped_stats = process_filtering(df)

    if clean_df.empty:
        print("❌ 警告：所有游戏都被过滤掉了！请检查 MIN_THRESHOLD 是否设置过高，或者数据源是否有问题。")
        return

    # 4. 导出
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"Merged_Cleaned_Reviews_{timestamp}.csv"

    print(f"[{get_timestamp()}] 正在保存至 {output_filename} ...")
    clean_df.to_csv(output_filename, index=False, encoding='utf-8-sig')

    # 5. 打印报告
    print_statistics(df, clean_df, valid_stats, dropped_stats)

    print(f"✅ 处理完毕！最终文件: {os.path.abspath(output_filename)}")


if __name__ == "__main__":
    main()