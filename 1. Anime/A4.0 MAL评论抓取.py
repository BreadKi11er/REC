import csv
import os
import time
import requests
import tkinter as tk
import threading
from tkinter import filedialog
from datetime import datetime
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed
import re

# ================= 配置区域 =================
# 并发线程数
MAX_WORKERS = 3
# 429 冷却时间
RATE_LIMIT_COOLDOWN = 5

# ================= 全局变量 =================
csv_lock = threading.Lock()
pbar_lock = threading.Lock()
TARGET_TYPE = "manga"
MAX_PAGES = None


# ================= 工具函数 =================

def select_input_file():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    print("请选择 CSV 文件 (包含 mal_id)...")
    file_path = filedialog.askopenfilename(
        title="选择数据文件",
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
    )
    root.destroy()
    return file_path


def find_mal_id_key(fieldnames):
    if not fieldnames: return None
    for key in fieldnames:
        clean_key = re.sub(r'[^\w]', '', key)
        if clean_key == 'malid' or clean_key == 'mal_id':
            return key
    return None


def fetch_and_save_reviews(mal_id, writer, f_out, pbar):
    page = 1
    all_reviews_for_item = []

    while True:
        if MAX_PAGES and page > MAX_PAGES:
            break

        url = f"https://api.jikan.moe/v4/{TARGET_TYPE}/{mal_id}/reviews"
        params = {"page": page}

        try:
            response = requests.get(url, params=params, timeout=15)

            if response.status_code == 200:
                data = response.json()
                reviews_list = data.get('data', [])

                if not reviews_list: break

                for r in reviews_list:
                    # === 解析 Reactions ===
                    reactions = r.get('reactions', {})

                    # 获取总热度
                    vote_count = reactions.get('overall', 0)
                    if vote_count == 0:  # 兼容旧数据
                        vote_count = r.get('votes', 0)

                    item = {
                        'mal_id': mal_id,
                        'type': TARGET_TYPE,
                        'review_id': r.get('mal_id'),
                        'username': r.get('user', {}).get('username'),
                        'score': r.get('score'),
                        'date': r.get('date', '')[:10],

                        # 总热度
                        'votes_overall': vote_count,

                        # === 新增：细分 Reactions ===
                        'reaction_nice': reactions.get('nice', 0),
                        'reaction_love_it': reactions.get('love_it', 0),
                        'reaction_funny': reactions.get('funny', 0),
                        'reaction_confusing': reactions.get('confusing', 0),
                        'reaction_informative': reactions.get('informative', 0),
                        'reaction_well_written': reactions.get('well_written', 0),
                        'reaction_creative': reactions.get('creative', 0),

                        'is_spoiler': r.get('is_spoiler', False),
                        'is_preliminary': r.get('is_preliminary', False),
                        'tags': ", ".join(r.get('tags', [])),
                        'content': r.get('review', '').replace('\n', ' ').replace('\r', '')
                    }

                    # 类型特有字段
                    if TARGET_TYPE == 'anime':
                        item['episodes_watched'] = r.get('episodes_watched')
                    else:
                        item['chapters_read'] = r.get('chapters_read')

                    all_reviews_for_item.append(item)

                pagination = data.get('pagination', {})
                if not pagination.get('has_next_page'): break

                page += 1
                time.sleep(0.5)

            elif response.status_code == 429:
                time.sleep(RATE_LIMIT_COOLDOWN)
                continue

            elif response.status_code == 404:
                break

            else:
                break

        except Exception:
            break

    # 实时写入
    if all_reviews_for_item:
        with csv_lock:
            writer.writerows(all_reviews_for_item)
            f_out.flush()
            os.fsync(f_out.fileno())

    with pbar_lock:
        pbar.update(1)
        if len(all_reviews_for_item) > 0:
            pbar.set_postfix({"ID": mal_id, "Rev": len(all_reviews_for_item)})


# ================= 主程序 =================

def main():
    global TARGET_TYPE, MAX_PAGES

    print("=" * 40)
    print("MyAnimeList 评论抓取 V8.0 (细分 Reactions 版)")
    print("=" * 40)

    # 1. 类型选择
    while True:
        print("\n请选择抓取类型 / Select Type:")
        print("1. 漫画 (Manga)")
        print("2. 动画 (Anime)")
        choice = input("请输入数字 (1/2): ").strip()
        if choice == '1':
            TARGET_TYPE = "manga"
            break
        elif choice == '2':
            TARGET_TYPE = "anime"
            break

    # 2. 翻页设置
    print("\n设置每个条目的最大翻页数:")
    print("输入 0 或回车: 抓取全部评论")
    page_input = input("请输入数字: ").strip()
    if not page_input or page_input == '0':
        MAX_PAGES = 0
    else:
        try:
            MAX_PAGES = int(page_input)
        except:
            MAX_PAGES = 1

    # 3. 文件选择
    input_path = select_input_file()
    if not input_path: return

    # 4. 读取并排序 ID
    all_ids = []
    print("正在读取并排序 ID...")
    with open(input_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        mal_id_key = find_mal_id_key(reader.fieldnames)

        if not mal_id_key:
            print("错误：未找到 mal_id 列。")
            return

        for row in reader:
            mid = row.get(mal_id_key)
            if mid and mid.strip():
                try:
                    all_ids.append(int(float(mid)))
                except:
                    pass

    all_ids = sorted(list(set(all_ids)))
    total_ids = len(all_ids)
    print(f"共找到 {total_ids} 个唯一 ID")

    # 5. 范围选择
    start_idx = 0
    end_idx = total_ids
    while True:
        print("-" * 30)
        print(f"ID 范围: {all_ids[0]} - {all_ids[-1]}")
        user_range = input("请输入范围 (例如 '1-100' 或回车全部): ").strip()
        if not user_range:
            break
        elif '-' in user_range:
            try:
                s, e = map(int, user_range.split('-'))
                if s < 1: s = 1
                if e > total_ids: e = total_ids
                start_idx = s - 1
                end_idx = e
                print(f"-> 已选择: 第 {s} 到 {e} 个")
                break
            except:
                print("格式错误")
        else:
            print("格式错误")

    target_ids = all_ids[start_idx:end_idx]

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    dir_name = os.path.dirname(input_path)
    output_filename = f"mal_{TARGET_TYPE}_reviews_{start_idx + 1}-{end_idx}_{timestamp}.csv"
    output_path = os.path.join(dir_name, output_filename)

    # 动态表头 (加入细分 Reaction)
    headers = [
        'mal_id', 'type', 'review_id', 'username', 'score', 'date',
        'votes_overall',
        'reaction_nice', 'reaction_love_it', 'reaction_funny', 'reaction_confusing',
        'reaction_informative', 'reaction_well_written', 'reaction_creative',
        'is_preliminary', 'is_spoiler', 'tags'
    ]

    if TARGET_TYPE == 'anime':
        headers.insert(headers.index('is_preliminary'), 'episodes_watched')
    else:
        headers.insert(headers.index('is_preliminary'), 'chapters_read')

    headers.append('content')

    print(f"\n开始抓取 {len(target_ids)} 个条目...")
    print(f"结果文件: {output_filename}")

    with open(output_path, 'w', encoding='utf-8-sig', newline='') as f_out:
        writer = csv.DictWriter(f_out, fieldnames=headers)
        writer.writeheader()
        f_out.flush()

        pbar = tqdm(total=len(target_ids), unit="item", desc=f"Fetching {TARGET_TYPE}")

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = []
            for mal_id in target_ids:
                futures.append(executor.submit(fetch_and_save_reviews, mal_id, writer, f_out, pbar))

            for f in as_completed(futures):
                pass

        pbar.close()

    print("\n" + "=" * 30)
    print(f"抓取完成！文件: {output_path}")


if __name__ == "__main__":
    main()