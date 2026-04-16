import csv
import os
import time
import re
import logging
import urllib.parse
import threading
import shutil
import math
import tkinter as tk
import difflib
import unicodedata
from tkinter import filedialog
from datetime import datetime
from bs4 import BeautifulSoup
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor

# NLP 库
from janome.tokenizer import Tokenizer

from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ================= 配置区域 =================
MAX_WORKERS = 3
RESTART_DRIVER_EVERY_N = 30

# ================= 全局变量与锁 =================
book_data_lock = threading.Lock()
file_write_lock = threading.Lock()
pbar_lock = threading.Lock()
GLOBAL_DRIVER_PATH = None

TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')
LOG_FILE = f"scrape_log_{TIMESTAMP}.log"

nlp_tokenizer = Tokenizer()

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s [%(threadName)s] %(message)s',
    encoding='utf-8'
)


def console_print(msg):
    t = datetime.now().strftime('%H:%M:%S')
    print(f"[{t}] {msg}")
    logging.info(msg)


# ================= 核心工具函数 =================

def select_file(title):
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    console_print(f"等待选择: {title} ...")
    file_path = filedialog.askopenfilename(
        title=title,
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
    )
    root.destroy()
    return file_path


def init_driver(thread_index):
    chrome_options = Options()
    prefs = {
        "profile.managed_default_content_settings.images": 2,
        "profile.default_content_setting_values.notifications": 2,
    }
    chrome_options.add_experimental_option("prefs", prefs)
    chrome_options.set_capability("pageLoadStrategy", "eager")  # 极速加载

    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1024,768")
    chrome_options.add_argument("--log-level=3")

    service = ChromeService(GLOBAL_DRIVER_PATH)
    driver = webdriver.Chrome(service=service, options=chrome_options)
    try:
        driver.minimize_window()
    except:
        pass
    return driver


def save_snapshot(file_path, fieldnames, data):
    with file_write_lock:
        temp_file = file_path + ".tmp"
        with open(temp_file, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        if os.path.exists(file_path): os.remove(file_path)
        os.rename(temp_file, file_path)


def append_reviews(file_path, review_headers, reviews):
    with file_write_lock:
        file_exists = os.path.exists(file_path)
        write_header = not file_exists or os.path.getsize(file_path) == 0
        with open(file_path, 'a', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=review_headers)
            if write_header: writer.writeheader()
            writer.writerows(reviews)


# ================= NLP 分词与暴力清洗 =================

def normalize_text_for_comparison(text):
    if not text: return ""
    t = unicodedata.normalize('NFKC', text).lower()
    t = re.sub(r'[^\w\u4e00-\u9fff\u3040-\u30ff]', '', t)
    return t


def generate_search_candidates_nlp(title):
    if not title: return []
    candidates = []

    clean = re.sub(r'\s*[\(（【\[].*?[\)）】\]]', '', title)
    clean = re.sub(r'\s*Vol\.?\s*\d+', '', clean, flags=re.IGNORECASE)
    clean = re.sub(r'\s+(Episode|Ep\.?)\s*\d+.*$', '', clean, flags=re.IGNORECASE)
    clean = re.sub(r'\s+第?\d+巻?', '', clean)
    clean = clean.strip()

    if not clean: return []

    split_chars = [':', '：', '～', '~', '-']
    for char in split_chars:
        if char in clean:
            part1 = clean.split(char)[0].strip()
            if len(part1) >= 2:
                candidates.append(part1)
            break

    if re.search(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', clean):
        try:
            tokens = list(nlp_tokenizer.tokenize(clean))
            noun_phrase = ""
            for token in tokens:
                if token.part_of_speech.startswith('名詞'):
                    noun_phrase += token.surface
                else:
                    if len(noun_phrase) >= 2: break
                    if token.part_of_speech.startswith('助詞'):
                        noun_phrase += token.surface
                    else:
                        break
            if len(noun_phrase) >= 2 and noun_phrase != clean:
                candidates.append(noun_phrase)
        except Exception:
            pass

    return candidates


def calculate_similarity(s1, s2):
    return difflib.SequenceMatcher(None, s1, s2).ratio()


# ================= 核心：极速搜索逻辑 =================

def perform_smart_search(driver, queries_to_try, search_query):
    try:
        # 强制每次搜索前都重新加载空白的搜索页
        driver.get("https://comicspace.jp/search")

        search_input = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "word")))

        # 放弃 JS 赋值，改用原生键盘输入防止被前端框架忽略
        search_input.clear()
        time.sleep(0.2)
        search_input.send_keys(search_query)
        time.sleep(0.2)
        search_input.send_keys(Keys.RETURN)

        # 强制缓冲，解决“幽灵 DOM”导致日文搜索一闪而过的核心
        time.sleep(1.5)

        # 使用更广泛的条件等待结果出现
        WebDriverWait(driver, 25).until(
            lambda d: d.find_elements(By.CSS_SELECTOR, ".oFeedItemSeries") or
                      d.find_elements(By.XPATH, "//*[contains(text(), '一致する作品は見つかりませんでした')]") or
                      d.find_elements(By.XPATH, "//*[contains(text(), '0件')]") or
                      (re.search(r'/title/\d+', d.current_url) and "search" not in d.current_url)
        )

        # 检查是否因为精确命中而直接跳转到了详情页
        if re.search(r'/title/(\d+)', driver.current_url) and "search" not in driver.current_url:
            match = re.search(r'/title/(\d+)', driver.current_url)
            if match:
                return match.group(1), "id_found"

        # 检查是否无结果
        if "一致する作品は見つかりませんでした" in driver.page_source or "0件" in driver.page_source:
            return None, "not_found"

        # 抓取页面上所有的搜索结果大块
        blocks = driver.find_elements(By.CSS_SELECTOR, ".oFeedItemSeries")
        if not blocks:
            return None, "not_found"

        best_match_id = None
        best_score = 0.0
        best_element_to_click = None

        norm_queries = [normalize_text_for_comparison(q) for q in queries_to_try if q]

        for idx, block in enumerate(blocks):
            try:
                title_link = block.find_element(By.CSS_SELECTOR, "._title a")
                result_title = title_link.get_attribute("textContent").strip()
            except:
                continue

            if not result_title: continue

            norm_result = normalize_text_for_comparison(result_title)
            score = 0.0

            # 1. 基础模糊匹配得分
            if norm_queries and norm_result:
                score = max([calculate_similarity(nq, norm_result) for nq in norm_queries])

            # 2. 动态子串匹配得分
            for nq in norm_queries:
                if nq and len(nq) >= 2 and norm_result:
                    if nq in norm_result or norm_result in nq:
                        length_ratio = min(len(nq), len(norm_result)) / max(len(nq), len(norm_result))
                        substring_score = 0.5 + (0.5 * length_ratio)
                        score = max(score, substring_score)

            # 3. 第一项的微小奖励分
            if idx == 0:
                score += 0.05

            if score > best_score:
                best_score = score
                best_element_to_click = title_link

                # 双重保险：直接从整个大块的 HTML 代码里“偷”真实的数字 ID
                html_content = block.get_attribute("innerHTML")
                id_match = re.search(r'/title/(\d+)', html_content)
                if id_match:
                    best_match_id = id_match.group(1)
                else:
                    best_match_id = None

        # 阈值判定
        if best_score >= 0.60:
            if best_match_id:
                # 方案 A：成功偷到 ID
                return best_match_id, "id_found"
            elif best_element_to_click:
                # 方案 B：没偷到（比如 0 评论），强行点进去拿
                driver.execute_script("arguments[0].click();", best_element_to_click)
                try:
                    WebDriverWait(driver, 10).until(lambda d: re.search(r'/title/(\d+)', d.current_url))
                    final_match = re.search(r'/title/(\d+)', driver.current_url)
                    if final_match:
                        return final_match.group(1), "id_found"
                except:
                    pass

    except Exception as e:
        # 取消注释可以在控制台看到究竟哪里报错了
        # console_print(f"DEBUG: 搜索 [{search_query}] 发生异常: {str(e)[:50]}")
        pass

    return None, "not_found"


# ================= 页面解析 =================

def extract_numbers_from_style(style_str):
    if not style_str: return 0.0
    match = re.search(r'([\d\.]+)', style_str)
    if match: return float(match.group(1))
    return 0.0


def parse_header_metadata(soup, cs_id, current_url):
    h1 = soup.select_one('h1')
    title = h1.text.strip() if h1 else ""
    if "漫画一覧" in title: return None
    data = {
        'cs_id': cs_id, 'cs_title': title, 'cs_url': current_url,
        'cs_rating': '0', 'cs_points': '0', 'cs_vote_count': '0',
        'cs_star_5': 0, 'cs_star_4': 0, 'cs_star_3': 0, 'cs_star_2': 0, 'cs_star_1': 0
    }
    rating_tag = soup.select_one('.mRatingWrap .aNumberText')
    data['cs_rating'] = rating_tag.text.strip() if rating_tag else "0"
    points_tag = soup.select_one('.mRatingWrap ._point span')
    data['cs_points'] = points_tag.text.strip() if points_tag else "0"
    count_tag = soup.select_one('.mBigScoreWrap .aText')
    total_count = 0
    if count_tag:
        match_count = re.search(r'(\d+)', count_tag.text)
        if match_count:
            total_count = int(match_count.group(1))
            data['cs_vote_count'] = total_count
    meters = soup.select('.mColumnContentWrapper .mWrap .mMeterWrap')
    if total_count > 0 and meters:
        for meter in meters:
            star_label = meter.select_one('.aNumberText').text.strip()
            star_key = f"cs_star_{star_label[0]}"
            bar_div = meter.select_one('.aColorBarSecondary')
            if bar_div and 'style' in bar_div.attrs:
                width_percent = extract_numbers_from_style(bar_div['style'])
                data[star_key] = int(round((width_percent / 100) * total_count))
    return data


def parse_reviews_from_soup(soup, cs_id):
    reviews = []
    review_items = soup.select('.oFeedItemReview')
    for item in review_items:
        try:
            r_data = {
                'book_id': cs_id, 'user_id': '', 'user_name': '',
                'date': '', 'rating': '', 'progress': '', 'comment': ''
            }
            meta_upper = item.select_one('.mUserMetaUpper')
            if meta_upper:
                profile_link = meta_upper.select_one('a._profileAnchor')
                if profile_link:
                    nick_tag = profile_link.select_one('._nickname')
                    if nick_tag: r_data['user_name'] = nick_tag.text.strip()
                    id_tag = profile_link.select_one('.aSubText')
                    if id_tag: r_data['user_id'] = id_tag.text.strip()
                sub_texts = meta_upper.select('.aSubText')
                if sub_texts: r_data['date'] = sub_texts[-1].text.strip()
            comment_upper = item.select_one('.mUserCommentUpper')
            if comment_upper:
                rating_tag = comment_upper.select_one('.aNumberText')
                if rating_tag: r_data['rating'] = rating_tag.text.strip()
                prog_tag = comment_upper.select_one('.aSubText')
                if prog_tag: r_data['progress'] = prog_tag.text.strip()
            content_area = item.select_one('._contentArea')
            if content_area:
                r_data['comment'] = content_area.get_text("\n", strip=True)
                if content_area.select('img.aStamp'): r_data['comment'] += " [Sticker]"
            reviews.append(r_data)
        except:
            continue
    return reviews


# ================= 线程工作函数 =================

def process_chunk(chunk_indices, thread_id, pbar, all_data, working_file, headers, review_headers, output_review_file):
    if not chunk_indices: return

    driver = init_driver(thread_index=thread_id)
    processed_count = 0

    for idx in chunk_indices:
        processed_count += 1
        if processed_count % RESTART_DRIVER_EVERY_N == 0:
            try:
                driver.quit()
            except:
                pass
            driver = init_driver(thread_index=thread_id)

        row = all_data[idx]

        if row.get('scrape_status') == 'success':
            with pbar_lock: pbar.update(1)
            continue

        queries_to_try = []

        # 1. 严格日文阵列
        for k in ['mal_title_jp', 'bgm_title_jp']:
            val = row.get(k)
            if val and val.strip() and val.strip() not in queries_to_try:
                queries_to_try.append(val.strip())

        # 2. 罗马音/英文阵列
        en_title = row.get('mal_title_en')
        if en_title and en_title.strip() and en_title.strip() not in queries_to_try:
            queries_to_try.append(en_title.strip())

        # 3. NLP 智能阵列
        nlp_candidates = []
        for q in queries_to_try.copy():
            nlp_candidates.extend(generate_search_candidates_nlp(q))

        added_nlp = 0
        for cand in nlp_candidates:
            if cand not in queries_to_try:
                queries_to_try.append(cand)
                added_nlp += 1
                if added_nlp >= 2: break

        if not queries_to_try:
            with book_data_lock:
                row['scrape_status'] = "skipped_empty"
                row['cs_attempted'] = 'True'
            with pbar_lock: pbar.update(1)
            continue

        status = "unknown"
        book_meta = None
        reviews_data = []
        cs_id = None
        used_query = ""

        max_retries = 1
        for attempt in range(max_retries):
            try:
                for search_query in queries_to_try:
                    cs_id, search_status = perform_smart_search(driver, queries_to_try, search_query)
                    if cs_id:
                        used_query = search_query
                        break

                if not cs_id:
                    status = search_status
                else:
                    status = "id_found"
                    review_url = f"https://comicspace.jp/title/{cs_id}/review?page=1"
                    driver.get(review_url)
                    try:
                        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, "h1")))
                    except:
                        status = "review_page_timeout"

                    if status != "review_page_timeout":
                        soup = BeautifulSoup(driver.page_source, 'html.parser')
                        book_meta = parse_header_metadata(soup, cs_id, review_url)

                        if book_meta and book_meta['cs_title']:
                            with book_data_lock:
                                row.update(book_meta)
                            status = "success"

                            reviews_data.extend(parse_reviews_from_soup(soup, cs_id))

                            current_page = 1
                            while True:
                                next_link = soup.select_one(f'a[href*="page={current_page + 1}"]')
                                if not next_link: break
                                current_page += 1
                                driver.get(f"https://comicspace.jp/title/{cs_id}/review?page={current_page}")
                                try:
                                    WebDriverWait(driver, 6).until(
                                        EC.presence_of_element_located((By.CLASS_NAME, "oFeedItemReview")))
                                    soup = BeautifulSoup(driver.page_source, 'html.parser')
                                    reviews_data.extend(parse_reviews_from_soup(soup, cs_id))
                                except:
                                    break
                        else:
                            status = "wrong_page_type"

                break

            except Exception as e:
                try:
                    driver.quit()
                except:
                    pass
                driver = init_driver(thread_index=thread_id)
                status = "driver_error_recovered"

        with book_data_lock:
            row['scrape_status'] = status
            row['cs_attempted'] = 'True'

        save_snapshot(working_file, headers, all_data)

        if status == "success" and reviews_data:
            append_reviews(output_review_file, review_headers, reviews_data)

        title_log = row.get('cs_title', '') or used_query or queries_to_try[0]
        if len(title_log) > 15: title_log = title_log[:15] + "..."

        if status == "success":
            console_print(f"[T{thread_id}] OK | ID:{row.get('bgm_id')} | {title_log} | Rev:{len(reviews_data)}")
        else:
            console_print(f"[T{thread_id}] FAIL | ID:{row.get('bgm_id')} | {status}")

        with pbar_lock:
            pbar.update(1)

    try:
        driver.quit()
    except:
        pass


# ================= 主程序 =================

def main():
    global GLOBAL_DRIVER_PATH

    print("=" * 40)
    print("正在初始化并检查 Chrome Driver，请稍候...")
    try:
        GLOBAL_DRIVER_PATH = ChromeDriverManager().install()
        print(f"Driver 就绪: {GLOBAL_DRIVER_PATH}")
    except Exception as e:
        print(f"Driver 初始化失败: {e}")
        return

    print("=" * 40)
    print("请选择抓取模式：")
    print("1: 【全新抓取】输入缺少 CS 数据的合并表，自动新建空评论表")
    print("2: 【断点续传】输入跑过一半的主表和对应的评论表，继续抓取")
    print("=" * 40)

    while True:
        mode = input("请输入 1 或 2: ").strip()
        if mode in ['1', '2']:
            break
        print("输入错误，请只输入数字 1 或 2。")

    review_headers = ['book_id', 'user_id', 'user_name', 'date', 'rating', 'progress', 'comment']

    if mode == '1':
        book_path = select_file("【模式1】请选择最新合并的漫画主表 CSV (无CS数据)")
        if not book_path: return

        dir_name = os.path.dirname(book_path)

        cleaned_book_path = os.path.join(dir_name, f"BGM&MAL&CS_books_{TIMESTAMP}.csv")
        cleaned_review_path = os.path.join(dir_name, f"BGM&MAL&CS_CSreviews_{TIMESTAMP}.csv")

        shutil.copy(book_path, cleaned_book_path)

        with open(cleaned_review_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=review_headers)
            writer.writeheader()

    else:
        book_path = select_file("【模式2】请选择中断的漫画主表 CSV (包含部分CS数据)")
        if not book_path: return
        review_path = select_file("【模式2】请选择对应的评论表 CSV")
        if not review_path: return

        dir_name = os.path.dirname(book_path)
        book_base = os.path.splitext(os.path.basename(book_path))[0]
        review_base = os.path.splitext(os.path.basename(review_path))[0]

        cleaned_book_path = os.path.join(dir_name, f"{book_base}_V2.csv")
        review_dir_name = os.path.dirname(review_path)
        cleaned_review_path = os.path.join(review_dir_name, f"{review_base}_V2.csv")

        shutil.copy(book_path, cleaned_book_path)
        shutil.copy(review_path, cleaned_review_path)

        with open(cleaned_review_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames:
                review_headers = list(reader.fieldnames)

    base_headers = []
    all_books_data = []
    with open(cleaned_book_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        base_headers = list(reader.fieldnames) if reader.fieldnames else []
        all_books_data = list(reader)

    cs_columns = [
        'cs_id', 'cs_title', 'cs_url', 'cs_rating', 'cs_points', 'cs_vote_count',
        'cs_star_5', 'cs_star_4', 'cs_star_3', 'cs_star_2', 'cs_star_1', 'scrape_status', 'cs_attempted'
    ]
    for col in cs_columns:
        if col not in base_headers:
            base_headers.append(col)

    pending_indices = [i for i, row in enumerate(all_books_data)
                       if row.get('scrape_status') != 'success']

    pending_indices.sort(key=lambda i: all_books_data[i].get('cs_attempted') == 'True')

    total_pending = len(pending_indices)

    unattempted_count = sum(1 for i in pending_indices if all_books_data[i].get('cs_attempted') != 'True')
    failed_retry_count = total_pending - unattempted_count

    console_print(f"统计完毕：共有 {total_pending} 条空缺数据需要抓取。")
    if mode == '2':
        console_print(
            f"【智能排序生效】其中未尝试过的新条目: {unattempted_count} 条，之前失败需重试的条目: {failed_retry_count} 条。")

    if total_pending == 0: return

    while True:
        try:
            print("-" * 30)
            user_input = input(f"请输入抓取范围 (直接回车则抓取全部 {total_pending} 条): ").strip()
            target_indices = []
            if not user_input:
                target_indices = pending_indices
            elif '-' in user_input:
                s, e = map(int, user_input.split('-'))
                target_indices = pending_indices[s - 1:e]
            else:
                count = int(user_input)
                target_indices = pending_indices[:count]
            break
        except:
            print("输入错误，请重新输入")

    count_to_run = len(target_indices)
    chunk_size = math.ceil(count_to_run / MAX_WORKERS)
    chunks = [target_indices[i:i + chunk_size] for i in range(0, count_to_run, chunk_size)]

    pbar = tqdm(total=count_to_run, unit="item", desc="Scraping ComicSpace")

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = []
        for i, chunk in enumerate(chunks):
            futures.append(executor.submit(
                process_chunk,
                chunk, i + 1, pbar, all_books_data, cleaned_book_path,
                base_headers, review_headers, cleaned_review_path
            ))
        for f in futures:
            f.result()

    pbar.close()
    console_print("=" * 30)
    console_print(f"抓取任务完成！")
    console_print(f"工作主表已保存为: {os.path.basename(cleaned_book_path)}")
    console_print(f"评论表已保存为: {os.path.basename(cleaned_review_path)}")


if __name__ == "__main__":
    main()

