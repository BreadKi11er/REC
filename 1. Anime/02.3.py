import pandas as pd
import tkinter as tk
from tkinter import filedialog
import os
import csv
from datetime import datetime

# ================= 完整表头定义 =================
FINAL_HEADERS = [
    "Chinese_title", "bangumi_url", "anikore_url", "mal_url", "myanimelist_id",
    "title", "description", "image", "Type", "Episodes", "Status", "Premiered",
    "Released_Season", "Released_Year", "Source", "Genres", "Themes", "Studios",
    "Producers", "Demographic", "Duration", "Rating", "Score", "Ranked",
    "Popularity", "Members", "Favorites", "characters", "source_url",
    "BGM加权评分", "BGM加权排名", "ANK加权评分", "ANK加权排名", "ADB加权评分",
    "ADB加权排名", "中文名[CN]", "日文名[JP]", "英文名[EN]", "罗马音[JPTR]",
    "类型", "话数", "单集时长", "预估总时长", "开播日期", "完结日期", "制作公司",
    "季度", "标签（标记量前十）", "官方标签", "Genre", "MAL热度排名",
    "bangumi_id", "bangumi_title_cn", "bangumi_title_jp", "bangumi_score",
    "bangumi_votes", "bangumi_rank", "bangumi_type", "bangumi_tags",
    "bangumi_category", "bangumi_source", "bangumi_genre", "bangumi_region",
    "bangumi_audience", "bangumi_cast", "bangumi_episodes", "bangumi_start_date",
    "bangumi_end_date", "bangumi_duration", "bangumi_broadcaster",
    "bangumi_director", "bangumi_series_composition", "bangumi_script",
    "bangumi_storyboard", "bangumi_episode_director",
    "bangumi_character_original_design", "bangumi_character_design",
    "bangumi_mechanical_design", "bangumi_chief_animation_director",
    "bangumi_animation_director", "bangumi_art_director", "bangumi_color_design",
    "bangumi_photography_director", "bangumi_music", "bangumi_sound_director",
    "bangumi_sound_effects", "bangumi_original_work", "bangumi_planning",
    "bangumi_producer", "bangumi_production_cooperation", "bangumi_production",
    "bangumi_animation_production",
    "anikore_id", "anikore_score_comprehensive", "anikore_score_star",
    "anikore_rank", "anikore_members_shelf", "anikore_review_count",
    "anikore_score_story", "anikore_score_art", "anikore_score_voice",
    "anikore_score_music", "anikore_score_character"
]


def load_data(file_path):
    """安全读取 CSV 或 Excel"""
    if not file_path: return None
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext in ['.xlsx', '.xls']:
            return pd.read_excel(file_path)
        else:
            try:
                return pd.read_csv(file_path, encoding='utf-8-sig')
            except:
                return pd.read_csv(file_path, encoding='gbk')
    except Exception as e:
        print(f"读取文件失败: {e}")
        return None


def normalize_title(t):
    """标准化标题用于比对 (去除首尾空格，转字符串)"""
    if pd.isna(t): return ""
    return str(t).strip()


def main():
    root = tk.Tk()
    root.withdraw()

    print("=== 步骤 1: 选择文件 ===")
    # 1. 选择最原始的网页链接文件 (Source of Truth)
    link_file_path = filedialog.askopenfilename(title="1. 请选择【原始网页链接文件】(作为标准)",
                                                filetypes=[("CSV/Excel", "*.csv *.xlsx")])
    if not link_file_path: return

    # 2. 选择当前处理中的文件 (Target to be fixed)
    processed_file_path = filedialog.askopenfilename(title="2. 请选择【当前处理中的数据文件】(待修复)",
                                                     filetypes=[("CSV", "*.csv")])
    if not processed_file_path: return

    print("正在读取文件...")
    df_links = load_data(link_file_path)
    df_processed = load_data(processed_file_path)

    # 验证关键列名
    # 有些原始文件的列名可能是 "Chinese_tile" (你的输入) 或 "Chinese_title"
    # 这里做一个简单的映射处理
    link_col_map = {}
    for col in df_links.columns:
        c_clean = col.strip()
        if c_clean in ['Chinese_tile', 'Chinese_title']:
            link_col_map['title'] = col
        elif 'bangumi_url' in c_clean:
            link_col_map['bgm'] = col
        elif 'anikore_url' in c_clean:
            link_col_map['ank'] = col
        elif 'mal_url' in c_clean:
            link_col_map['mal'] = col

    if 'title' not in link_col_map:
        print("错误：原始链接文件中未找到 Chinese_tile 或 Chinese_title 列")
        return

    # === 步骤 2: 建立标准字典 ===
    # Key: Chinese_tile, Value: {bgm, ank, mal}
    print("正在建立链接标准索引...")
    link_dict = {}
    for idx, row in df_links.iterrows():
        title = normalize_title(row[link_col_map['title']])
        if not title: continue

        link_dict[title] = {
            'bangumi_url': row.get(link_col_map.get('bgm')),
            'anikore_url': row.get(link_col_map.get('ank')),
            'mal_url': row.get(link_col_map.get('mal'))
        }

    # === 步骤 3: 修复现有数据 (覆盖 URL) ===
    print("正在修复现有数据的 URL...")
    # 将 DataFrame 转为字典列表处理，方便操作
    processed_records = df_processed.to_dict('records')

    # 记录已经处理过的标题
    processed_titles_set = set()

    updated_count = 0

    # 修正后的记录列表
    fixed_records = []

    for row in processed_records:
        # 兼容拼写: Chinese_tile 或 Chinese_title
        curr_title = normalize_title(row.get('Chinese_title') or row.get('Chinese_tile'))

        # 统一把这一列的名字定为 "Chinese_title" (符合 FINAL_HEADERS)
        row['Chinese_title'] = curr_title
        if 'Chinese_tile' in row: del row['Chinese_tile']  # 删除旧键名防止重复

        if curr_title in link_dict:
            # 核心逻辑：覆盖 URL
            std_links = link_dict[curr_title]

            # 只有当 URL 不一致时才覆盖 (或者直接覆盖保证一致性)
            # 这里直接覆盖，确保 MAL 能够正常抓取
            row['bangumi_url'] = std_links['bangumi_url']
            row['anikore_url'] = std_links['anikore_url']
            row['mal_url'] = std_links['mal_url']

            processed_titles_set.add(curr_title)
            updated_count += 1

        fixed_records.append(row)

    # === 步骤 4: 追加缺失行 ===
    # print("正在检查并追加缺失的行...")
    # added_count = 0
    #
    # for title, links in link_dict.items():
    #     if title not in processed_titles_set:
    #         # 这是一个新行
    #         new_row = {k: "" for k in FINAL_HEADERS}  # 初始化全空
    #         new_row['Chinese_title'] = title
    #         new_row['bangumi_url'] = links['bangumi_url']
    #         new_row['anikore_url'] = links['anikore_url']
    #         new_row['mal_url'] = links['mal_url']
    #
    #         fixed_records.append(new_row)
    #         added_count += 1

    # === 步骤 5: 保存文件 ===
    save_path = os.path.splitext(processed_file_path)[0] + f"_SYNCED_{datetime.now().strftime('%H%M')}.csv"
    print(f"处理完成！")
    print(f"- 已修复/确认链接: {updated_count} 条")
    #print(f"- 新增缺失行: {added_count} 条")
    print(f"正在保存至: {save_path}")

    try:
        with open(save_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=FINAL_HEADERS)
            writer.writeheader()
            writer.writerows(fixed_records)
        print("保存成功！")
    except Exception as e:
        print(f"保存失败: {e}")


if __name__ == "__main__":
    main()