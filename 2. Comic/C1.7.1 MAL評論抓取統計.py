import csv
import tkinter as tk
from tkinter import filedialog
from collections import defaultdict
import os


# ================= 工具函数 =================
def select_input_file():
    """弹出文件选择对话框"""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    print("请选择需要分析的 CSV 评论文件...")
    file_path = filedialog.askopenfilename(
        title="选择评论数据文件",
        filetypes=[("CSV/TSV Files", "*.csv *.tsv *.txt"), ("All Files", "*.*")]
    )
    root.destroy()
    return file_path


# ================= 主程序 =================
def main():
    file_path = select_input_file()
    if not file_path:
        print("未选择文件，程序退出。")
        return

    print(f"\n正在分析文件: {os.path.basename(file_path)}")
    print("-" * 40)

    # 初始化统计变量
    total_reviews = 0
    work_review_counts = defaultdict(int)
    total_characters = 0
    total_words = 0
    valid_scores = []

    try:
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            # 读取第一行用于嗅探分隔符 (处理逗号或制表符\t)
            sample = f.readline()
            f.seek(0)

            try:
                dialect = csv.Sniffer().sniff(sample)
                reader = csv.DictReader(f, dialect=dialect)
            except csv.Error:
                # 如果嗅探失败，退回默认的逗号分隔
                reader = csv.DictReader(f)

            for row in reader:
                # 获取关键字段（容错处理，去除可能的前后空格）
                mal_id = row.get('mal_id', '').strip()
                content = row.get('content', '')
                score_str = row.get('score', '').strip()

                if not mal_id:
                    continue  # 跳过空行或无效行

                # 1. 基础数量统计
                total_reviews += 1
                work_review_counts[mal_id] += 1

                # 2. 字数/词数统计
                total_characters += len(content)
                # 英文一般以空格分词，中文这里按空格分不完全准确，但作为估算指标足够
                total_words += len(content.split())

                # 3. 评分统计
                try:
                    if score_str:
                        valid_scores.append(float(score_str))
                except ValueError:
                    pass  # 如果评分不是数字，直接跳过

    except Exception as e:
        print(f"读取文件时发生错误: {e}")
        return

    # ================= 计算聚合数据 =================
    if total_reviews == 0:
        print("没有在文件中找到有效的评论数据。请检查文件格式。")
        return

    unique_works_count = len(work_review_counts)
    avg_reviews_per_work = total_reviews / unique_works_count

    # 找出评论最多和最少的作品
    sorted_works = sorted(work_review_counts.items(), key=lambda x: x[1], reverse=True)
    top_work_id, top_work_count = sorted_works[0]
    bottom_work_id, bottom_work_count = sorted_works[-1]

    avg_chars_per_review = total_characters / total_reviews
    avg_words_per_review = total_words / total_reviews
    avg_score = sum(valid_scores) / len(valid_scores) if valid_scores else 0

    # ================= 打印统计报告 =================
    print("📊 数据统计报告")
    print("=" * 40)
    print(f"📝 总评论数量:       {total_reviews:,} 条")
    print(f"🎬 涉及作品数量:     {unique_works_count:,} 部 (不同的 mal_id)")
    print("-" * 40)
    print(f"📈 平均每部作品评论: {avg_reviews_per_work:.2f} 条")
    print(f"🔥 评论最多的作品:   mal_id {top_work_id} ({top_work_count} 条评论)")
    print(f"❄️ 评论最少的作品:   mal_id {bottom_work_id} ({bottom_work_count} 条评论)")
    print("-" * 40)
    print(f"✍️ 平均字符数/评论:  {avg_chars_per_review:.0f} 字符")
    print(f"🔠 平均词汇数/评论:  {avg_words_per_review:.0f} 词 (按空格粗略切分)")
    print("-" * 40)
    print(f"⭐️ 包含有效评分数:   {len(valid_scores):,} 条")
    if valid_scores:
        print(f"📊 平均评分 (Score): {avg_score:.2f} / 10")
    print("=" * 40)


if __name__ == "__main__":
    main()