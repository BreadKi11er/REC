import pandas as pd
import tkinter as tk
from tkinter import filedialog
import os


def main():
    root = tk.Tk()
    root.withdraw()
    print("📂 请选择你抓取的巨大原始评论 CSV 文件 (例如 steam_reviews_xxx.csv)...")
    file_path = filedialog.askopenfilename(title="选择原始评论数据", filetypes=[("CSV", "*.csv")])
    if not file_path:
        return

    print(f"\n🚀 正在启动分块扫描引擎，检索文件: {os.path.basename(file_path)}")
    print("🔍 目标: 寻找 DOTA 2 (AppID: 570) 的踪迹...")

    chunk_size = 100000  # 每次读取 10 万行，防内存爆炸
    dota2_chunks = []
    total_rows = 0

    try:
        # 分块遍历整个超大文件
        for chunk in pd.read_csv(file_path, chunksize=chunk_size, low_memory=False):
            total_rows += len(chunk)
            # 处理 AppID 可能的浮点数格式
            chunk['app_id'] = chunk['app_id'].astype(str).str.split('.').str[0]

            # 筛选 DOTA 2
            dota_data = chunk[chunk['app_id'] == '570']
            if not dota_data.empty:
                dota2_chunks.append(dota_data)

            # 打印进度条
            print(f"\r已扫描 {total_rows} 行数据...", end="")

        print("\n\n📊 扫描完毕！生成诊断报告：")
        print("=" * 40)

        if not dota2_chunks:
            print("❌ 结论：在整个原始爬取数据中【完全没有】找到 DOTA 2！")
            print(
                "👉 推测原因：在运行 G1.A5.2_build_anime_region_review_profile.py 爬虫时，DOTA 2 触发了【日语评论熔断检测】(<15条)，导致该游戏被直接跳过，连中文和英文都没爬。")
        else:
            dota_df = pd.concat(dota2_chunks)
            print("✅ 结论：在原始数据中【找到了】DOTA 2！")
            print(f"总计找到评论数: {len(dota_df)} 条")
            print("\n各语言数量分布如下:")
            lang_counts = dota_df['language'].value_counts()
            for lang, count in lang_counts.items():
                print(f" - {lang}: {count} 条")

            print("\n👉 推测原因：")
            if lang_counts.get('japanese', 0) < 15:
                print("虽然爬到了数据，但因为【日语评论数 < 15】，在运行 G1.3合并.py 时被【三区平衡检查】无情删除了！")
            else:
                print("数据量看起来非常健康。它可能是由于被判定为免费游戏或者其他未知清洗规则被误杀了。")

    except Exception as e:
        print(f"\n❌ 扫描出错: {e}")


if __name__ == "__main__":
    main()