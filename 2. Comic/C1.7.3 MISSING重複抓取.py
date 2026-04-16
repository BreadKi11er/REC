import csv
import os
import time
import requests
import tkinter as tk
from tkinter import filedialog
from datetime import datetime

# ================= 配置区域 =================
# 基础请求间隔（秒），建议不要低于 2 秒
BASE_DELAY = 2.5
# 遇到 429 时的初始惩罚等待时间（秒）
PENALTY_DELAY = 15
# 单个 ID 最大重试次数
MAX_RETRIES = 5

# 输出文件名
OUTPUT_FILE = "MAL_Reviews_Recovery_V3.csv"

# 强制规定的新表头
HEADERS = [
    'mal_id', 'review_id', 'username', 'score', 'date',
    'is_spoiler', 'is_preliminary', 'tags', 'content'
]


# ===========================================

def select_input_file():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    print("等待选择包含 missing_ids 的 CSV 文件...")
    file_path = filedialog.askopenfilename(
        title="选择漏抓名单 (missing_ids.csv)",
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
    )
    root.destroy()
    return file_path


def get_already_processed_ids(filepath):
    """读取已经成功抓取或确认无数据的 ID，实现断点续传"""
    processed = set()
    if not os.path.exists(filepath):
        return processed

    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            mid = row.get('mal_id')
            if mid:
                processed.add(str(mid).strip())
    return processed


def fetch_reviews(mal_id, media_type="manga"):
    """执行单个 ID 的抓取，包含指数退避重试逻辑与关闭过滤器"""
    # 强制加上 preliminary=true&spoilers=true 防止 API 屏蔽数据
    url = f"https://api.jikan.moe/v4/{media_type}/{mal_id}/reviews?preliminary=true&spoilers=true"

    retries = 0
    current_penalty = PENALTY_DELAY

    while retries < MAX_RETRIES:
        try:
            response = requests.get(url, timeout=15)
            status = response.status_code

            if status == 200:
                data = response.json().get('data', [])
                return status, data

            elif status == 429:
                print(f"    [!] 触发限流 (429)，休眠 {current_penalty} 秒后重试... ({retries + 1}/{MAX_RETRIES})")
                time.sleep(current_penalty)
                current_penalty *= 2  # 指数退避：15秒 -> 30秒 -> 60秒
                retries += 1

            elif status == 404:
                return status, []

            else:
                print(f"    [!] 异常状态码 {status}，2秒后重试... ({retries + 1}/{MAX_RETRIES})")
                time.sleep(2)
                retries += 1

        except requests.exceptions.RequestException as e:
            print(f"    [!] 网络异常 ({type(e).__name__})，2秒后重试... ({retries + 1}/{MAX_RETRIES})")
            time.sleep(2)
            retries += 1

    return "FAILED", []


def main():
    print("=" * 50)
    print("🚀 MAL 强力补抓器 (适配全新表头版)")
    print("=" * 50)

    # 1. 选择媒体类型
    print("请选择要抓取的媒体类型：")
    print("1: Manga (漫画)")
    print("2: Anime (动画)")
    while True:
        choice = input("输入 1 或 2: ").strip()
        if choice == '1':
            media_type = "manga"
            break
        elif choice == '2':
            media_type = "anime"
            break
        print("输入无效，请重新输入。")

    # 2. 选择文件
    input_file = select_input_file()
    if not input_file: return

    # 3. 智能探测编码并读取待抓取名单
    target_ids = []
    file_encoding = 'utf-8-sig'
    try:
        with open(input_file, 'r', encoding='utf-8-sig') as test_f:
            test_f.readline()
    except UnicodeDecodeError:
        file_encoding = 'gbk'
        print(f"⚠️ 检测到文件不是标准 UTF-8 编码，已自动切换为 GBK 解析。")

    with open(input_file, 'r', encoding=file_encoding) as f:
        reader = csv.DictReader(f)
        id_col = None
        for col in ['clean_id', 'mal_id', 'myanimelist_id', 'book_id', 'id']:
            if col in reader.fieldnames:
                id_col = col
                break

        if not id_col:
            print(f"❌ 找不到有效的 ID 列，当前表头: {reader.fieldnames}")
            return

        for row in reader:
            mid = row.get(id_col)
            if mid and str(mid).strip():
                try:
                    target_ids.append(str(int(float(mid))))
                except:
                    pass

    target_ids = list(set(target_ids))
    print(f"\n📁 成功读取 {len(target_ids)} 个待抓取目标。")

    # 4. 初始化输出文件与断点续传
    output_path = os.path.join(os.path.dirname(input_file), OUTPUT_FILE)
    processed_ids = get_already_processed_ids(output_path)

    file_exists = os.path.exists(output_path)

    tasks_to_run = [tid for tid in target_ids if tid not in processed_ids]

    if len(tasks_to_run) == 0:
        print("🎉 所有任务均已完成！无需继续抓取。")
        return

    print(f"🔍 发现历史进度，已跳过 {len(processed_ids)} 个。")
    print(f"⏳ 实际剩余抓取任务: {len(tasks_to_run)} 个。\n")
    print("-" * 50)

    with open(output_path, 'a', encoding='utf-8-sig', newline='') as f_out:
        writer = csv.DictWriter(f_out, fieldnames=HEADERS)
        if not file_exists or os.path.getsize(output_path) == 0:
            writer.writeheader()

        success_count = 0

        # 5. 开始缓慢而坚定的抓取循环
        for index, current_mal_id in enumerate(tasks_to_run):
            current_time = datetime.now().strftime('%H:%M:%S')
            print(f"[{current_time}] ({index + 1}/{len(tasks_to_run)}) 正在抓取 ID: {current_mal_id} ... ", end="",
                  flush=True)

            status, reviews = fetch_reviews(current_mal_id, media_type)

            if status == 200:
                print(f"✅ 成功! 获得 {len(reviews)} 条评论。")
                for rev in reviews:
                    reviewer = rev.get('user', {})
                    # 处理 tags 列表，转为逗号分隔的字符串
                    tags = rev.get('tags', [])
                    tags_str = ", ".join(tags) if isinstance(tags, list) else str(tags)

                    writer.writerow({
                        'mal_id': current_mal_id,
                        'review_id': rev.get('mal_id', ''),  # 评论本身的 ID
                        'username': reviewer.get('username', ''),
                        'score': rev.get('score', ''),
                        'date': rev.get('date', ''),
                        'is_spoiler': rev.get('is_spoiler', False),
                        'is_preliminary': rev.get('is_preliminary', False),
                        'tags': tags_str,
                        'content': rev.get('review', '')
                    })

                # 若无评论，打上占位符防止重复抓取
                if len(reviews) == 0:
                    writer.writerow({'mal_id': current_mal_id, 'content': 'NO_REVIEWS_FOUND'})

                success_count += 1

            elif status == 404:
                print("❌ 404 不存在! 已标记跳过。")
                writer.writerow({'mal_id': current_mal_id, 'content': 'NOT_FOUND_404'})
            else:
                print("⚠️ 彻底失败，将留待下次重试。")

            # 强制刷新缓冲区，确保实时写入硬盘
            f_out.flush()
            os.fsync(f_out.fileno())

            # 基础延迟，保护 IP
            time.sleep(BASE_DELAY)

    print("\n" + "=" * 50)
    print(f"🏁 补抓任务结束！")
    print(f"本次成功处理: {success_count} 个条目")
    print(f"数据已追加保存至: {output_path}")
    print("=" * 50)


if __name__ == "__main__":
    main()