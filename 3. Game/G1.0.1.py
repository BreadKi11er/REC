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
import numpy as np

# ================= 配置区域 =================
TARGET_COUNT = 1000
MAX_CONCURRENT_GAMES = 5
MIN_JP_TOTAL_THRESHOLD = 15
PROXY_PORT = 7890
PROXIES = {'http': f'http://127.0.0.1:{PROXY_PORT}', 'https': f'http://127.0.0.1:{PROXY_PORT}'}
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Referer': 'https://store.steampowered.com/'
}

csv_lock = threading.Lock()
log_lock = threading.Lock()
LOG_FILE_NAME = None


class GlobalStats:
    def __init__(self):
        self.lock = threading.Lock()
        self.reviews = {'schinese': {'count': 0, 'games': 0}, 'japanese': {'count': 0, 'games': 0},
                        'english': {'count': 0, 'games': 0}}
        self.strategies = {0: 0, 1: 0, 2: 0}
        self.skipped_games = []

    def add_review_stat(self, lang, count):
        with self.lock:
            if lang in self.reviews:
                self.reviews[lang]['count'] += count
                self.reviews[lang]['games'] += 1

    def add_strategy_stat(self, strategy_code):
        with self.lock:
            if strategy_code in self.strategies: self.strategies[strategy_code] += 1

    def add_skipped_game(self, game_name, app_id, reason=""):
        with self.lock: self.skipped_games.append(f"{game_name} (ID:{app_id}) - {reason}")

    def get_report(self):
        report = ["\n" + "=" * 30 + " 📊 统计报告 " + "=" * 30]
        for lang, data in self.reviews.items():
            avg = data['count'] / data['games'] if data['games'] > 0 else 0
            report.append(f"   {lang}: 平均 {avg:.1f} 条")
        return "\n".join(report)


STATS = GlobalStats()


def log(icon, msg):
    timestamp = datetime.now().strftime('%H:%M:%S')
    formatted_msg = f"[{timestamp}] {icon} {msg}"
    with log_lock:
        print(formatted_msg)
        if LOG_FILE_NAME:
            with open(LOG_FILE_NAME, 'a', encoding='utf-8') as f: f.write(formatted_msg + '\n')


def test_proxy_connection():
    log("🚀", f"测试代理端口 {PROXY_PORT}...")
    try:
        requests.get('https://httpbin.org/ip', proxies=PROXIES, timeout=5)
        return True
    except:
        log("⛔", "代理连接失败");
        return False


def load_and_sort_games(csv_path, start_rank, end_rank):
    log("🔄", "正在精准解析游戏列表...")
    try:
        df = pd.read_csv(csv_path, low_memory=False)
        df.columns = [c.strip() for c in df.columns]

        # 🌟 核心修复：精准定位 ID 列和名称列，防止日期列篡位
        # 优先找包含 'AppID' 或 'appid' 的列，如果找不到，再找全是数字的那一列
        id_col = next((c for c in df.columns if 'appid' in c.lower()), None)
        if not id_col:
            for col in df.columns:
                if pd.to_numeric(df[col].head(10), errors='coerce').notnull().all():
                    id_col = col;
                    break

        name_col = next((c for c in df.columns if 'name' in c.lower()), None)
        ccu_col = next((c for c in df.columns if 'peak ccu' in c.lower()), None)

        if not id_col:
            log("⛔", "无法识别 AppID 列，请检查 CSV 表头！");
            return pd.DataFrame()

        # 安全转换 ID
        df['AppID'] = pd.to_numeric(df[id_col], errors='coerce').replace([np.inf, -np.inf], np.nan).fillna(0).astype(
            int)
        # 过滤掉 ID 为 0 的无效行
        df = df[df['AppID'] > 0]

        if ccu_col:
            s = df[ccu_col].astype(str).str.replace(',', '').str.replace(' ', '')
            df['sort_val'] = pd.to_numeric(s, errors='coerce').replace([np.inf, -np.inf], np.nan).fillna(0)
        else:
            df['sort_val'] = 0

        df_sorted = df.sort_values(by='sort_val', ascending=False).reset_index(drop=True)
        final_df = df_sorted.iloc[start_rank - 1:end_rank].copy()
        final_df['Name'] = final_df[name_col] if name_col else final_df['AppID']

        return final_df
    except Exception as e:
        log("⛔", f"解析失败: {e}");
        return pd.DataFrame()


def fetch_page_data(url):
    try:
        resp = requests.get(url, headers=HEADERS, proxies=PROXIES, timeout=15)
        if resp.status_code == 200: return resp.json()
    except:
        pass
    return None


def process_language_task(app_id, app_name, language, writer, rank_prefix, jp_check_mode=False):
    cursor = '*'
    # 🌟 使用 filter=all 获取全量评论
    url = f"https://store.steampowered.com/appreviews/{app_id}?json=1&language={language}&filter=all&purchase_type=all&num_per_page=100&cursor={urllib.parse.quote(cursor)}"

    data = fetch_page_data(url)
    if not data or data.get('success') != 1: return 0
    total = data.get('query_summary', {}).get('total_reviews', 0)
    if jp_check_mode: return total

    strategy = 2 if total > 5000 else (1 if total > 3000 else 0)
    STATS.add_strategy_stat(strategy)

    final_list, scanned = [], 0
    while len(final_list) < TARGET_COUNT:
        curr_url = f"https://store.steampowered.com/appreviews/{app_id}?json=1&language={language}&filter=all&purchase_type=all&num_per_page=100&cursor={urllib.parse.quote(cursor)}"
        curr_data = fetch_page_data(curr_url)
        if not curr_data or not curr_data.get('reviews'): break

        for r in curr_data['reviews']:
            author = r.get('author', {})
            item = {
                'app_id': app_id, 'app_name': app_name, 'review_id': r.get('recommendationid'),
                'language': language, 'review_text': r.get('review', '').replace('\n', ' '),
                'voted_up': r.get('voted_up'), 'score': 1 if r.get('voted_up') else 0,
                'timestamp_created': r.get('timestamp_created'),
                'author_steamid': author.get('steamid'), 'playtime_forever_min': author.get('playtime_forever', 0)
            }
            votes = r.get('votes_up', 0)
            if (strategy == 2 and votes > 1) or (strategy == 1 and votes > 0) or strategy == 0:
                final_list.append(item)
            if len(final_list) >= TARGET_COUNT: break

        scanned += len(curr_data['reviews'])
        cursor = curr_data.get('cursor')
        if not cursor or scanned > TARGET_COUNT * 15: break

    if final_list:
        with csv_lock: writer.writerows(final_list)
    STATS.add_review_stat(language, len(final_list))
    log("✅", f"{rank_prefix} {app_name} (ID:{app_id}) | 存入: {len(final_list)}")
    return len(final_list)


def process_game_task(row, writer, current_rank, end_rank, existing_ids):
    app_id, app_name = str(row['AppID']), str(row['Name'])
    rank_prefix = f"[{current_rank}/{end_rank}]"

    if app_id in existing_ids:
        log("⏭️", f"{rank_prefix} {app_name} (ID:{app_id}) 已存在");
        return

    jp_total = process_language_task(app_id, app_name, 'japanese', None, rank_prefix, True)
    if jp_total < MIN_JP_TOTAL_THRESHOLD:
        log("⛔", f"{rank_prefix} {app_name} (ID:{app_id}) 日语不足 ({jp_total})");
        return

    for lang in ['japanese', 'schinese', 'english']:
        process_language_task(app_id, app_name, lang, writer, rank_prefix)
        time.sleep(0.5)


def main():
    global LOG_FILE_NAME
    mode = input("1.新建 2.补充: ").strip()
    if not test_proxy_connection(): return

    existing_ids, out_file, w_mode = set(), f'steam_reviews_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv', 'w'
    if mode == '2':
        root = tk.Tk();
        root.withdraw()
        old_csv = filedialog.askopenfilename(title="选择旧 reviews.csv")
        if old_csv:
            rev_df = pd.read_csv(old_csv, usecols=['app_id'], low_memory=False)
            existing_ids = set(rev_df['app_id'].astype(str).str.split('.').str[0].unique())
            out_file, w_mode = old_csv, 'a'

    root = tk.Tk();
    root.withdraw()
    games_csv = filedialog.askopenfilename(title="选择 games.csv")
    r_input = input("范围 (如 1-1000): ").strip()
    try:
        s_rank, e_rank = map(int, r_input.split('-'))
    except:
        s_rank, e_rank = 1, int(r_input)

    target_df = load_and_sort_games(games_csv, s_rank, e_rank)
    if target_df.empty: return

    LOG_FILE_NAME = f'crawl_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
    cols = ['app_id', 'app_name', 'review_id', 'language', 'review_text', 'voted_up', 'score', 'timestamp_created',
            'author_steamid', 'playtime_forever_min']

    is_new = not (mode == '2' and os.path.exists(out_file))
    with open(out_file, mode=w_mode, newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        if is_new: writer.writeheader()
        with ThreadPoolExecutor(max_workers=MAX_CONCURRENT_GAMES) as exec:
            for i, (idx, row) in enumerate(target_df.iterrows()):
                exec.submit(process_game_task, row, writer, s_rank + i, e_rank, existing_ids)


if __name__ == "__main__":
    main()