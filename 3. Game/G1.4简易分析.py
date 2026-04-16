import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import tkinter as tk
from tkinter import filedialog
import sys
import os
import platform

# ================= 配置 =================
# 图表字体设置 (解决中文乱码问题)
system_name = platform.system()
if system_name == "Windows":
    plt.rcParams['font.sans-serif'] = ['SimHei']  # Windows 使用黑体
elif system_name == "Darwin":
    plt.rcParams['font.sans-serif'] = ['Arial Unicode MS']  # Mac 使用通用字体
else:
    plt.rcParams['font.sans-serif'] = ['DejaVu Sans']  # Linux Fallback

plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题


# =======================================

def select_file():
    root = tk.Tk()
    root.withdraw()
    print("📂 请选择【合并清洗后】的 CSV 文件...")
    file_path = filedialog.askopenfilename(title="选择 CSV 文件", filetypes=[("CSV files", "*.csv")])
    if not file_path:
        print("❌ 未选择文件")
        sys.exit()
    return file_path


def print_header(title):
    print(f"\n{'=' * 20} {title} {'=' * 20}")


def analyze_data(df):
    # === 1. 基础概览 ===
    print_header("1. 基础概览 (Overview)")
    total_reviews = len(df)
    total_games = df['app_id'].nunique()

    print(f"🎮 总游戏数 (Games): {total_games}")
    print(f"📝 总评论数 (Reviews): {total_reviews}")
    print(f"📊 平均每款游戏评论数: {total_reviews / total_games:.1f}")

    # === 2. 语言分布 ===
    print_header("2. 语言分布 (Language Distribution)")
    lang_counts = df['language'].value_counts()
    for lang, count in lang_counts.items():
        pct = (count / total_reviews) * 100
        print(f"   - {lang:<10}: {count:>6} 条 ({pct:.1f}%)")

    # === 3. 情感/好评率分析 ===
    print_header("3. 跨地域好评率分析 (Positive Rate)")
    # 计算每种语言的好评率
    # voted_up 在 CSV 里可能是 True/False 字符串或布尔值，统一转换
    df['voted_up_bool'] = df['voted_up'].astype(str).str.lower() == 'true'

    sentiment = df.groupby('language')['voted_up_bool'].mean() * 100
    for lang, rate in sentiment.items():
        print(f"   - {lang:<10} 好评率: {rate:.2f}%")

    # === 4. 游戏时长分析 (剔除异常值) ===
    print_header("4. 玩家硬核度分析 (Playtime Median)")
    # 将分钟转换为小时
    df['hours_forever'] = df['playtime_forever_min'] / 60

    # 使用中位数 (Median) 而不是平均数，因为平均数容易被挂机几万小时的玩家拉偏
    playtime_stats = df.groupby('language')['hours_forever'].median()
    for lang, hours in playtime_stats.items():
        print(f"   - {lang:<10} 中位时长: {hours:.1f} 小时")

    # === 5. 获取方式分析 ===
    print_header("5. 获取方式 (Acquisition)")
    acq_stats = df.groupby(['language', 'acquisition_type']).size().unstack(fill_value=0)
    print(acq_stats)

    return lang_counts, sentiment, playtime_stats


def plot_charts(df, lang_counts, sentiment, playtime_stats, output_filename):
    print_header("正在生成统计图表...")

    # 创建画布：2行2列
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))
    fig.suptitle(f'Steam Dataset Analysis Report\n(N={len(df)})', fontsize=16)

    # 图1: 语言分布饼图
    axes[0, 0].pie(lang_counts, labels=lang_counts.index, autopct='%1.1f%%', startangle=140,
                   colors=sns.color_palette("pastel"))
    axes[0, 0].set_title('Language Distribution')

    # 图2: 各语言好评率对比 (柱状图)
    sns.barplot(x=sentiment.index, y=sentiment.values, ax=axes[0, 1], palette="viridis")
    axes[0, 1].set_title('Positive Review Rate by Language (%)')
    axes[0, 1].set_ylim(0, 100)
    for i, v in enumerate(sentiment.values):
        axes[0, 1].text(i, v + 1, f"{v:.1f}%", ha='center')

    # 图3: 各语言中位游戏时长 (柱状图)
    sns.barplot(x=playtime_stats.index, y=playtime_stats.values, ax=axes[1, 0], palette="magma")
    axes[1, 0].set_title('Median Playtime by Language (Hours)')
    axes[1, 0].set_ylabel('Hours')
    for i, v in enumerate(playtime_stats.values):
        axes[1, 0].text(i, v + 0.5, f"{v:.1f}h", ha='center')

    # 图4: 评论数最多的 Top 10 游戏
    top_games = df['app_name'].value_counts().head(10)
    sns.barplot(y=top_games.index, x=top_games.values, ax=axes[1, 1], palette="coolwarm", orient='h')
    axes[1, 1].set_title('Top 10 Games by Review Volume')
    axes[1, 1].set_xlabel('Number of Reviews')

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])

    img_name = output_filename.replace('.csv', '_report.png')
    plt.savefig(img_name, dpi=300)
    print(f"📊 图表已保存至: {os.path.abspath(img_name)}")
    plt.show()


def main():
    file_path = select_file()

    print(f"正在加载数据: {os.path.basename(file_path)} ...")
    df = pd.read_csv(file_path, low_memory=False)

    # 执行分析
    lang_counts, sentiment, playtime_stats = analyze_data(df)

    # 绘制图表
    plot_charts(df, lang_counts, sentiment, playtime_stats, file_path)


if __name__ == "__main__":
    main()