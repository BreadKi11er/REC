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
# 并发线程数 (Jikan API 建议不要超过 3)
MAX_WORKERS = 1

# 遇到 429 (限流) 时的冷却时间 (秒)
RATE_LIMIT_COOLDOWN = 5

# 每个条目最大抓取页数
MAX_PAGES_PER_MANGA = 30

# ================= 全局变量 =================
csv_lock = threading.Lock()  # 文件写入锁，防止多线程乱序
pbar_lock = threading.Lock()  # 进度条锁


# ================= 工具函数 =================

def select_input_file():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    print("请选择包含 mal_id 的 CSV 文件...")
    file_path = filedialog.askopenfilename(
        title="选择数据文件 (包含 mal_id)",
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
    )
    root.destroy()
    return file_path


def find_mal_id_key(fieldnames):
    """清洗表头，找到真正的 mal_id 列名"""
    if not fieldnames: return None
    for key in fieldnames:
        clean_key = re.sub(r'[^\w]', '', key)
        if clean_key == 'myanimelist_id' or clean_key == 'mal_id':
            return key
    return None


def fetch_reviews_for_id(mal_id, writer, f_out, pbar):
    """
    单个线程的任务函数：
    抓取指定 mal_id 的所有评论 -> 加锁写入文件 -> 更新进度
    """
    page = 1
    reviews_count = 0

    while page <= MAX_PAGES_PER_MANGA:
        url = f"https://api.jikan.moe/v4/manga/{mal_id}/reviews"
        params = {"page": page}

        try:
            # 发送请求 (设置较短超时，快速失败)
            response = requests.get(url, params=params, timeout=10)

            # --- 情况 1: 成功 ---
            if response.status_code == 200:
                data = response.json()
                reviews_list = data.get('data', [])

                if not reviews_list: break

                # 整理数据
                cleaned_reviews = []
                for r in reviews_list:
                    cleaned_reviews.append({
                        'mal_id': mal_id,
                        'review_id': r.get('mal_id'),
                        'username': r.get('user', {}).get('username'),
                        'score': r.get('score'),
                        'date': r.get('date', '')[:10],
                        'content': r.get('review', '').replace('\n', ' ').replace('\r', ''),
                        'is_spoiler': r.get('is_spoiler'),
                        'is_preliminary': r.get('is_preliminary'),
                        'tags': ", ".join(r.get('tags', []))
                    })

                # 【关键】加锁写入文件
                if cleaned_reviews:
                    with csv_lock:
                        writer.writerows(cleaned_reviews)
                        f_out.flush()  # 立即存盘
                    reviews_count += len(cleaned_reviews)

                # 检查翻页
                pagination = data.get('pagination', {})
                if not pagination.get('has_next_page'): break

                page += 1
                # 成功后稍微休息极短时间，给其他线程机会
                time.sleep(0.5)

            # --- 情况 2: 被限流 (429) ---
            elif response.status_code == 429:
                # 只有遇到限流才休息，平时全速跑
                # print(f"[429] 线程休息 {RATE_LIMIT_COOLDOWN}s...")
                time.sleep(RATE_LIMIT_COOLDOWN)
                continue  # 原地重试当前页

            # --- 情况 3: 404 不存在 ---
            elif response.status_code == 404:
                break

            # --- 其他错误 ---
            else:
                break

        except Exception:
            # 网络超时等，不再重试，直接跳过
            break

    # 更新进度条
    with pbar_lock:
        pbar.update(1)
        if reviews_count > 0:
            pbar.set_postfix({"Rev": reviews_count})


# ================= 主程序 =================

def main():
    input_path = select_input_file()
    if not input_path: return

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    dir_name = os.path.dirname(input_path)
    output_path = os.path.join(dir_name, f"mal_reviews_concurrent_{timestamp}.csv")

    headers = [
        'mal_id', 'review_id', 'username', 'score', 'date',
        'is_spoiler', 'is_preliminary', 'tags', 'content'
    ]

    # 1. 读取 ID 列表
    task_list = []
    with open(input_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        mal_id_key = find_mal_id_key(reader.fieldnames)
        if not mal_id_key:
            print("错误：未找到 mal_id 列")
            return

        for row in reader:
            mid = row.get(mal_id_key)
            if mid and mid.strip():
                try:
                    task_list.append(int(float(mid)))
                except:
                    pass

    # 去重并排序
    task_list = list(set(task_list))
    task_list.sort()
    total_tasks = len(task_list)

    print(f"待处理任务: {total_tasks} 条 | 并发线程: {MAX_WORKERS}")
    print(f"输出文件: {output_path}")

    # 2. 多线程执行
    with open(output_path, 'w', encoding='utf-8-sig', newline='') as f_out:
        writer = csv.DictWriter(f_out, fieldnames=headers)
        writer.writeheader()

        # 初始化进度条
        pbar = tqdm(total=total_tasks, unit="item", desc="Concurrent Fetching")

        # 线程池
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = []
            for mal_id in task_list:
                # 提交任务
                future = executor.submit(fetch_reviews_for_id, mal_id, writer, f_out, pbar)
                futures.append(future)

            # 等待所有任务完成
            for future in as_completed(futures):
                pass  # 这里可以捕获 future.exception()，但我们在函数内已经处理了

        pbar.close()

    print("\n" + "=" * 30)
    print("抓取完成！")
    print(f"评论附表已生成: {output_path}")


if __name__ == "__main__":
    main()