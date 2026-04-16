import pandas as pd
import tkinter as tk
from tkinter import filedialog
import os
import re


# ================= 工具函数 =================

def select_file(title):
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    file_path = filedialog.askopenfilename(
        title=title,
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
    )
    root.destroy()
    return file_path


def clean_id(val):
    """标准化 ID 格式"""
    try:
        # 先转float处理 101.0 这种情况，再转int，最后转str
        return str(int(float(val)))
    except:
        return str(val).strip()


def normalize_string(s):
    """
    暴力清洗字符串：
    1. 去除 BOM (\ufeff)
    2. 去除所有非字母和数字的字符 (包括 _ - 空格)
    3. 转小写
    例如: 'mal_﻿id' (带隐藏字符) -> 'malid'
    """
    if not isinstance(s, str):
        return str(s)
    return re.sub(r'[^a-zA-Z0-9]', '', s).lower()


def find_id_column(columns, candidates):
    """
    模糊匹配列名
    """
    clean_map = {normalize_string(c): c for c in columns}

    print("\n[Debug] 识别到的 CSV 列名映射 (部分):")
    for clean_k, orig_v in list(clean_map.items())[:5]:  # 只打印前5个避免刷屏
        print(f"  (原始) '{orig_v}' -> (清洗后) '{clean_k}'")
    print("  ...")

    for cand in candidates:
        clean_cand = normalize_string(cand)
        if clean_cand in clean_map:
            found_col = clean_map[clean_cand]
            print(f"\n✅ 成功匹配: 目标 '{cand}' 对应列 '{found_col}'")
            return found_col

    return None


# ================= 主程序 =================

def main():
    print("=" * 50)
    print("通用评论数据覆盖率分析工具 (支持 Manga & Anime)")
    print("=" * 50)

    # 1. 加载源文件 (BOOKS/ANIME 主表)
    print("\n[1/2] 请选择源数据主表 (包含所有的动漫/漫画清单)...")
    source_path = select_file("选择源数据主表")
    if not source_path: return

    try:
        df_source = pd.read_csv(source_path, encoding='utf-8-sig', low_memory=False)
    except UnicodeDecodeError:
        print("UTF-8 解码失败，尝试 GBK...")
        df_source = pd.read_csv(source_path, encoding='gbk', low_memory=False)
    except Exception as e:
        print(f"读取源文件失败: {e}")
        return

    # 【核心修改区 1】：寻找源文件中的 ID 列，加入 'myanimelist_id' 适配 Anime 表
    print("\n正在寻找源文件 ID 列...")
    source_id_col = find_id_column(df_source.columns, ['myanimelist_id', 'mal_id', 'malid', 'id', 'bgm_id'])

    if not source_id_col:
        print("\n❌ 错误：源文件中找不到 ID 列。")
        print("请确认表头是否包含 myanimelist_id, mal_id 等字段。")
        return

    # 标准化源 ID
    df_source['clean_id'] = df_source[source_id_col].apply(clean_id)
    source_ids = set(df_source['clean_id'].unique())

    # 2. 加载评论文件 (REVIEWS)
    print("\n[2/2] 请选择抓取结果文件 (评论数据表)...")
    reviews_path = select_file("选择评论结果文件")
    if not reviews_path: return

    try:
        df_reviews = pd.read_csv(reviews_path, encoding='utf-8-sig', low_memory=False)
    except Exception as e:
        print(f"读取评论文件失败: {e}")
        return

    # 寻找评论文件中的 ID 列
    print("正在寻找评论文件 ID 列...")
    review_id_col = find_id_column(df_reviews.columns, ['book_id', 'anime_id', 'mal_id', 'malid'])
    if not review_id_col:
        print("错误：评论文件中找不到 ID 列。")
        return

    df_reviews['clean_id'] = df_reviews[review_id_col].apply(clean_id)

    # ================= 分析计算 =================

    print("\n" + "=" * 30)
    print("正在计算分析指标...")
    print("=" * 30)

    total_source_books = len(source_ids)
    reviews_per_book = df_reviews.groupby('clean_id').size()

    covered_ids = set(reviews_per_book.index)
    valid_covered_ids = source_ids.intersection(covered_ids)
    valid_covered_count = len(valid_covered_ids)
    missing_ids = source_ids - covered_ids

    # 指标
    coverage_rate = (valid_covered_count / total_source_books) * 100 if total_source_books > 0 else 0
    avg_reviews = len(df_reviews) / valid_covered_count if valid_covered_count > 0 else 0

    print(f"\n【总体概览】")
    print(f"源文件条目总数 : {total_source_books:,}")
    print(f"抓取到的评论总数: {len(df_reviews):,}")
    print(f"成功覆盖的条目数 : {valid_covered_count:,}")
    print(f"覆盖率 (Coverage): {coverage_rate:.2f}%\n")
    print(f"平均每部作品评论数: {avg_reviews:.2f}")

    # ================= 导出漏抓名单 =================

    if missing_ids:
        print(f"\n⚠️ 共有 {len(missing_ids):,} 部作品没有抓取到数据。")
        save_missing = input("是否导出 'missing_ids.csv' 用于后续补抓? (y/n): ").lower()
        if save_missing == 'y':
            missing_df = df_source[df_source['clean_id'].isin(missing_ids)].copy()
            out_file = os.path.join(os.path.dirname(reviews_path), "missing_ids.csv")

            cols_to_save = [source_id_col]
            # 【核心修改区 2】：自动查找标题列，加入 'Chinese_title' 和 'title' 适配 Anime 表
            title_col = find_id_column(df_source.columns,
                                       ['Chinese_title', 'title', 'name', 'mal_title_en', 'bgm_title_jp'])
            if title_col and title_col != source_id_col:
                cols_to_save.append(title_col)

            missing_df[cols_to_save].to_csv(out_file, index=False, encoding='utf-8-sig')
            print(f"导出完成: {out_file} (可以直接将此文件喂给爬虫进行补抓)")

    input("\n按回车键退出...")


if __name__ == "__main__":
    main()