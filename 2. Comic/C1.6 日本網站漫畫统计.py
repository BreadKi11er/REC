import pandas as pd
import tkinter as tk
from tkinter import filedialog
import os

# 设置 pandas 显示选项，防止打印时列被折叠
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 1000)
pd.set_option('display.float_format', '{:.2f}'.format)


def select_file(title):
    """通用文件选择函数"""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    print(f"请选择 {title} ...")
    file_path = filedialog.askopenfilename(
        title=title,
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
    )
    root.destroy()
    return file_path


def analyze_data(book_path, review_path):
    print("\n" + "=" * 50)
    print("正在加载数据，请稍候...")
    print("=" * 50)

    # 1. 读取数据
    try:
        df_books = pd.read_csv(book_path, encoding='utf-8-sig', dtype={'cs_id': str, 'bgm_id': str})
        df_reviews = pd.read_csv(review_path, encoding='utf-8-sig', dtype={'book_id': str})
    except Exception as e:
        print(f"读取文件失败: {e}")
        return

    # ================= 1. Books 主表分析 =================
    print("\n【1. Books 主表 (元数据) 分析】")
    print("-" * 30)

    total_books = len(df_books)
    print(f"输入条目总数: {total_books}")

    # 抓取状态统计
    if 'scrape_status' in df_books.columns:
        status_counts = df_books['scrape_status'].value_counts(dropna=False)
        print("\n[抓取状态分布]")
        print(status_counts)

        success_count = status_counts.get('success', 0)
        missing_count = total_books - success_count
        print(f"\n-> 成功抓取 (Success): {success_count} ({success_count / total_books:.2%})")
        print(f"-> 缺失/失败 (Missing): {missing_count} ({missing_count / total_books:.2%})")
    else:
        print("警告：未找到 'scrape_status' 列，无法统计成功率。")

    # 评分统计
    if 'cs_rating' in df_books.columns:
        # 将空值或0视为无效评分
        valid_ratings = pd.to_numeric(df_books['cs_rating'], errors='coerce')
        valid_ratings = valid_ratings[valid_ratings > 0]
        print(f"\n[评分统计]")
        print(f"有评分的条目数: {len(valid_ratings)}")
        print(f"平均分: {valid_ratings.mean():.2f}")
        print(f"中位数: {valid_ratings.median():.2f}")

    # ================= 2. Reviews 评论表分析 =================
    print("\n\n【2. Reviews 评论表分析】")
    print("-" * 30)

    total_reviews = len(df_reviews)
    print(f"评论总数: {total_reviews}")

    # 评论长度分析
    if 'comment' in df_reviews.columns:
        df_reviews['length'] = df_reviews['comment'].astype(str).str.len()
        print(f"\n[评论字数统计]")
        print(f"平均字数: {df_reviews['length'].mean():.1f}")
        print(f"最长评论: {df_reviews['length'].max()} 字")
        print(f"最短评论: {df_reviews['length'].min()} 字")

    # ================= 3. 关联分析 (最重要) =================
    print("\n\n【3. 关联分析 (Books vs Reviews)】")
    print("-" * 30)

    # 统计每本书有多少评论
    # group by book_id
    reviews_per_book = df_reviews.groupby('book_id').size()

    # 将统计结果合并回 books 表以便分析 (即使某些书评论数为0)
    # 假设主表的 ID 列名为 'cs_id'，评论表的关联列为 'book_id'
    # 先过滤出抓取成功的书
    success_books = df_books[df_books['scrape_status'] == 'success'].copy()
    success_books = success_books.set_index('cs_id')

    # 映射评论数，fillna(0) 表示没有评论
    success_books['review_count'] = reviews_per_book
    success_books['review_count'] = success_books['review_count'].fillna(0)

    # 核心指标
    books_with_reviews = len(success_books[success_books['review_count'] > 0])
    books_without_reviews = len(success_books[success_books['review_count'] == 0])
    avg_reviews = success_books['review_count'].mean()
    max_reviews = success_books['review_count'].max()

    print(f"抓取成功的作品数: {len(success_books)}")
    print(f"-> 有至少1条评论的作品: {books_with_reviews} ({books_with_reviews / len(success_books):.2%})")
    print(f"-> 0条评论的作品 (僵尸条目): {books_without_reviews} ({books_without_reviews / len(success_books):.2%})")
    print(f"\n[评论密度]")
    print(f"平均每部作品评论数: {avg_reviews:.2f}")
    print(f"单部作品最多评论数: {int(max_reviews)}")

    # 评论数量分布 (长尾效应检查)
    print("\n[评论数量分布区间]")
    bins = [0, 1, 5, 10, 50, 100, 1000, 99999]
    labels = ['0条', '1-4条', '5-9条', '10-49条', '50-99条', '100-999条', '1000+条']
    # 使用 cut 进行分桶
    # 注意：right=False 表示左闭右开，但我们需要处理0的情况
    # 这里简单处理：先统计 value_counts

    # 这种统计方法更直观：
    dist = pd.cut(success_books['review_count'], bins=[-1, 0, 4, 9, 49, 99, 999, 99999], labels=labels)
    print(dist.value_counts().sort_index())

    print("\n" + "=" * 50)
    print("分析完成")


if __name__ == "__main__":
    # 1. 选择 Books CSV
    book_file = select_file("Books 主表 (元数据) CSV")
    if not book_file: exit()

    # 2. 选择 Reviews CSV
    review_file = select_file("Reviews 评论表 CSV")
    if not review_file: exit()

    analyze_data(book_file, review_file)