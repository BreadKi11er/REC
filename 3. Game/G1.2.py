import pandas as pd
import requests
import time
import os
import csv
import sys
import threading
import tkinter as tk
from tkinter import filedialog
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import urllib.parse

# ================= 配置区域 =================
# 每个语言的目标抓取数量
TARGET_COUNT = 1000

# 并发处理的游戏数量
MAX_CONCURRENT_GAMES = 5

# 日语评论最低阈值 (低于此数跳过整个游戏)
MIN_JP_TOTAL_THRESHOLD = 15

# 代理配置
PROXY_PORT = 10809
PROXIES = {
    'http': f'http://127.0.0.1:{PROXY_PORT}',
    'https': f'http://127.0.0.1:{PROXY_PORT}'
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Referer': 'https://store.steampowered.com/'
}

# 线程锁
csv_lock = threading.Lock()
log_lock = threading.Lock()

# 全局日志文件名
LOG_FILE_NAME = None


# ================= 统计模块 =================
class GlobalStats:
    def __init__(self):
        self.lock = threading.Lock()
        # 记录每种语言抓取的总条数和游戏个数
        self.reviews = {
            'schinese': {'count': 0, 'games': 0},
            'japanese': {'count': 0, 'games': 0},
            'english': {'count': 0, 'games': 0}
        }
        # 记录策略使用次数
        self.strategies = {
            0: 0,  # 全量
            1: 0,  # 精选
            2: 0  # 严选
        }
        # 跳过的游戏列表
        self.skipped_games = []

    def add_review_stat(self, lang, count):
        with self.lock:
            if lang in self.reviews:
                self.reviews[lang]['count'] += count
                self.reviews[lang]['games'] += 1

    def add_strategy_stat(self, strategy_code):
        with self.lock:
            if strategy_code in self.strategies:
                self.strategies[strategy_code] += 1

    def add_skipped_game(self, game_name, app_id):
        with self.lock:
            self.skipped_games.append(f"{game_name} (ID:{app_id})")

    def get_report(self):
        report = []
        report.append("\n" + "=" * 30 + " 📊 最终统计报告 " + "=" * 30)

        # 1. 平均评论数
        report.append("\n[1] 平均抓取评论数:")
        flag_map = {'schinese': '🇨🇳', 'japanese': '🇯🇵', 'english': '🇬🇧'}
        for lang, data in self.reviews.items():
            avg = data['count'] / data['games'] if data['games'] > 0 else 0
            flag = flag_map.get(lang, '')
            report.append(f"   {flag} {lang}: 平均 {avg:.1f} 条 (共 {data['games']} 款游戏)")

        # 2. 策略分布
        report.append("\n[2] 抓取策略使用分布:")
        s0 = self.strategies[0]
        s1 = self.strategies[1]
        s2 = self.strategies[2]
        total_ops = s0 + s1 + s2
        report.append(f"   🌊 全量模式 (Strategy 0): {s0} 次")
        report.append(f"   🔥 精英/严选模式 (Strategy 1&2): {s1 + s2} 次")

        # 3. 跳过统计
        skipped_count = len(self.skipped_games)
        report.append(f"\n[3] 跳过游戏统计: 共 {skipped_count} 款")
        if skipped_count > 0:
            report.append("   📜 跳过列表:")
            for name in self.skipped_games:
                report.append(f"      - {name}")

        report.append("\n" + "=" * 76)
        return "\n".join(report)


STATS = GlobalStats()


# ===========================================

def get_timestamp():
    return datetime.now().strftime('%H:%M:%S')


def log(icon, msg):
    """统一日志输出"""
    timestamp = get_timestamp()
    formatted_msg = f"[{timestamp}] {icon} {msg}"

    with log_lock:
        print(formatted_msg)
        if LOG_FILE_NAME:
            try:
                with open(LOG_FILE_NAME, 'a', encoding='utf-8') as f:
                    f.write(formatted_msg + '\n')
            except Exception:
                pass


def log_raw(msg):
    """不带时间戳的纯文本日志 (用于输出统计报告)"""
    with log_lock:
        print(msg)
        if LOG_FILE_NAME:
            try:
                with open(LOG_FILE_NAME, 'a', encoding='utf-8') as f:
                    f.write(msg + '\n')
            except Exception:
                pass


def test_proxy_connection():
    log("🚀", f"正在测试代理连接 (端口 {PROXY_PORT})...")
    try:
        requests.get('https://httpbin.org/ip', proxies=PROXIES, timeout=5)
        log("✅", "代理连接成功")
        return True
    except Exception as e:
        log("⛔", f"代理连接失败: {e}")
        return False


def select_file():
    root = tk.Tk()
    root.withdraw()
    log("📂", "等待选择 CSV 文件...")
    file_path = filedialog.askopenfilename(title="请选择 games.csv", filetypes=[("CSV", "*.csv")])
    if not file_path: sys.exit()
    return file_path


def get_user_range():
    print("\n[交互] 输入 '1-50' 可抓取排名前 50 的游戏")
    user_input = input("请输入抓取排名范围: ").strip()
    try:
        if '-' in user_input:
            s, e = map(int, user_input.split('-'))
            return s, e
        return 1, int(user_input)
    except:
        return 1, 5


def clean_number(x):
    try:
        if pd.isna(x): return 0
        return int(str(x).replace(',', '').replace(' ', ''))
    except:
        return 0


def load_and_sort_games(csv_path, start_rank, end_rank):
    log("🔄", "正在读取并清洗数据...")
    try:
        df = pd.read_csv(csv_path, on_bad_lines='skip', low_memory=False, index_col=False)
    except Exception as e:
        log("⛔", f"读取失败: {e}")
        sys.exit()

    df.columns = [c.strip() for c in df.columns]

    id_col = next((c for c in df.columns if 'AppID' in c), df.columns[0])
    pos_col = next((c for c in df.columns if 'Positive' in c), None)
    neg_col = next((c for c in df.columns if 'Negative' in c), None)

    if not pos_col or not neg_col:
        log("⛔", "CSV 中找不到 Positive 或 Negative 列，无法计算真实热度！")
        sys.exit()

    df[id_col] = pd.to_numeric(df[id_col], errors='coerce').dropna().astype(int)

    df['clean_pos'] = df[pos_col].apply(clean_number)
    df['clean_neg'] = df[neg_col].apply(clean_number)
    df['total_reviews_calc'] = df['clean_pos'] + df['clean_neg']

    df_sorted = df.sort_values(by='total_reviews_calc', ascending=False).reset_index(drop=True)

    print("\n" + "=" * 60)
    # print("【按真实评论量 (Pos+Neg) 排序前 5 名】")
    # for i in range(min(5, len(df_sorted))):
    #     row = df_sorted.iloc[i]
    #     name = row.get('Name', 'Unknown')
    #     total = row['total_reviews_calc']
    #     print(f"Rank {i + 1}: {name} (ID: {row[id_col]}) - Total: {total}")
    # print("=" * 60 + "\n")

    final_df = df_sorted.iloc[start_rank - 1:end_rank].copy()
    final_df = final_df.rename(columns={id_col: 'AppID'})
    if 'Name' not in final_df.columns:
        name_col = next((c for c in final_df.columns if 'Name' in c), None)
        if name_col:
            final_df = final_df.rename(columns={name_col: 'Name'})
        else:
            final_df['Name'] = final_df['AppID']
    return final_df


def fetch_page_data(url):
    try:
        response = requests.get(url, headers=HEADERS, proxies=PROXIES, timeout=15)
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return None


def parse_review_item(r, app_id, app_name, language):
    author = r.get('author', {})
    create_ts = r.get('timestamp_created', 0)
    acq_type = "Key/Gift"
    if r.get('steam_purchase'):
        acq_type = "Steam Purchase"
    elif r.get('received_for_free'):
        acq_type = "Free License"

    return {
        'app_id': app_id,
        'app_name': app_name,
        'review_id': r.get('recommendationid'),
        'language': language,
        'review_text': r.get('review', '').replace('\n', ' ').replace('\r', '').replace(',', '，'),
        'voted_up': r.get('voted_up'),
        'score': 1 if r.get('voted_up') else 0,
        'timestamp_created': create_ts,
        'date_posted': datetime.fromtimestamp(create_ts).strftime('%Y-%m-%d %H:%M:%S'),
        'author_steamid': author.get('steamid'),
        'playtime_forever_min': author.get('playtime_forever', 0),
        'playtime_at_review_min': author.get('playtime_at_review', 0),
        'author_num_reviews': author.get('num_reviews', 0),
        'acquisition_type': acq_type,
        'votes_up': r.get('votes_up', 0),
        'votes_funny': r.get('votes_funny', 0)
    }


def process_language_task(app_id, app_name, language, writer, csvfile, rank_prefix, jp_check_mode=False):
    flag_map = {'schinese': '🇨🇳', 'japanese': '🇯🇵', 'english': '🇬🇧'}
    flag = flag_map.get(language, '🌐')

    cursor = '*'

    init_url = (f"https://store.steampowered.com/appreviews/{app_id}"
                f"?json=1&language={language}&filter=recent&purchase_type=all"
                f"&num_per_page=100&cursor={urllib.parse.quote(cursor)}")

    init_data = fetch_page_data(init_url)
    if not init_data or init_data.get('success') != 1:
        return 0

    total_reviews = init_data.get('query_summary', {}).get('total_reviews', 0)

    # 检测模式直接返回，不记录统计
    if jp_check_mode:
        return total_reviews

    # 策略判断
    strategy = 0
    strategy_desc = "全量"
    if total_reviews > 5000:
        strategy = 2
        strategy_desc = "严选(>1)"
    elif total_reviews > 3000:
        strategy = 1
        strategy_desc = "精选(>0)"

    # 记录策略统计
    STATS.add_strategy_stat(strategy)

    log("⏳", f"{rank_prefix} {flag} {app_name[:15]}.. | 评论总数: {total_reviews} | 策略: {strategy_desc}")

    final_list = []
    backup_list = []
    scanned_count = 0
    start_time = time.time()

    while len(final_list) < TARGET_COUNT:
        url = (f"https://store.steampowered.com/appreviews/{app_id}"
               f"?json=1&language={language}&filter=recent&purchase_type=all"
               f"&num_per_page=100&cursor={urllib.parse.quote(cursor)}")

        data = fetch_page_data(url)
        if not data: break

        reviews = data.get('reviews', [])
        if not reviews: break

        for r in reviews:
            votes = r.get('votes_up', 0)
            item = parse_review_item(r, app_id, app_name, language)

            if strategy == 2:
                if votes > 1:
                    final_list.append(item)
                elif votes == 1 and len(backup_list) < TARGET_COUNT:
                    backup_list.append(item)
            elif strategy == 1:
                if votes > 0: final_list.append(item)
            else:
                final_list.append(item)

            if len(final_list) >= TARGET_COUNT: break

        scanned_count += len(reviews)
        new_cursor = data.get('cursor')

        if not new_cursor or new_cursor == cursor: break
        cursor = new_cursor

        if scanned_count > TARGET_COUNT * 15:
            break

    if strategy == 2 and len(final_list) < TARGET_COUNT:
        needed = TARGET_COUNT - len(final_list)
        fill = min(needed, len(backup_list))
        if fill > 0:
            final_list.extend(backup_list[:fill])

    if final_list:
        with csv_lock:
            writer.writerows(final_list)
            csvfile.flush()

    # 记录数量统计
    STATS.add_review_stat(language, len(final_list))

    duration = time.time() - start_time
    speed = len(final_list) / duration if duration > 0 else 0

    log("✅",
        f"{rank_prefix} {flag} {app_name[:15]}.. | 存入: {len(final_list)} (扫描 {scanned_count}) | 速度: {speed:.1f}/s")

    return len(final_list)


def process_game_task(row, writer, csvfile, current_rank, end_rank):
    app_id = row['AppID']
    raw_name = row.get('Name', str(app_id))
    app_name = str(raw_name) if pd.notna(raw_name) else str(app_id)
    rank_prefix = f"[{current_rank}/{end_rank}]"

    # 日语熔断检测
    jp_total = process_language_task(app_id, app_name, 'japanese', writer, csvfile, rank_prefix, jp_check_mode=True)

    if jp_total < MIN_JP_TOTAL_THRESHOLD:
        log("⛔", f"{rank_prefix} {app_name} 日语评论不足 ({jp_total} < {MIN_JP_TOTAL_THRESHOLD}) -> 跳过")
        STATS.add_skipped_game(app_name, app_id)
        return

    # 正式抓取
    process_language_task(app_id, app_name, 'japanese', writer, csvfile, rank_prefix)
    time.sleep(0.5)
    process_language_task(app_id, app_name, 'schinese', writer, csvfile, rank_prefix)
    time.sleep(0.5)
    process_language_task(app_id, app_name, 'english', writer, csvfile, rank_prefix)


def main():
    global LOG_FILE_NAME
    session_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    LOG_FILE_NAME = f'steam_reviews_{session_ts}.log'

    if not test_proxy_connection(): return

    metadata_file = select_file()
    start_rank, end_rank = get_user_range()

    target_games_df = load_and_sort_games(metadata_file, start_rank, end_rank)
    if target_games_df.empty: return

    output_filename = f'steam_reviews_{session_ts}.csv'
    log("📁", f"数据文件: {output_filename}")
    log("📝", f"日志文件: {LOG_FILE_NAME}")

    fieldnames = [
        'app_id', 'app_name', 'review_id', 'language', 'review_text', 'voted_up', 'score',
        'timestamp_created', 'date_posted',
        'author_steamid', 'playtime_forever_min', 'playtime_at_review_min', 'author_num_reviews',
        'acquisition_type', 'votes_up', 'votes_funny'
    ]

    with open(output_filename, mode='w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        log("🚀", f"启动多游戏并发抓取 (并发数: {MAX_CONCURRENT_GAMES})...")

        with ThreadPoolExecutor(max_workers=MAX_CONCURRENT_GAMES) as executor:
            futures = []
            for i, (index, row) in enumerate(target_games_df.iterrows()):
                current_rank = start_rank + i
                f = executor.submit(process_game_task, row, writer, csvfile, current_rank, end_rank)
                futures.append(f)

            for f in futures:
                f.result()

    # 输出统计报告
    report = STATS.get_report()
    log_raw(report)

    log("🎉", f"所有任务结束 | 路径: {os.path.abspath(output_filename)}")


if __name__ == "__main__":
    main()