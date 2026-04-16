import pandas as pd
import requests
import time
import re
import os
import csv
import urllib.parse
import json
import tkinter as tk
from tkinter import filedialog
from tqdm import tqdm
from datetime import datetime
from DrissionPage import ChromiumPage, ChromiumOptions
from difflib import SequenceMatcher

# ================= 配置区域 =================
# 建议填入 Token 以获得更详细的 API 返回，未填入也可以运行
BANGUMI_ACCESS_TOKEN = 'X1mTLPj1euilFN2q1TBBUWy16OLBwB4tfFIzq4I9'

# 浏览器端口配置
BROWSER_PORT = 9222
# ===========================================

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


def kill_process_on_port(port):
    try:
        command = f"netstat -ano | findstr :{port}"
        result = os.popen(command).read()
        for line in result.splitlines():
            if "LISTENING" in line:
                pid = line.strip().split()[-1]
                os.system(f"taskkill /F /PID {pid}")
    except:
        pass


def get_valid_str(val):
    """
    清洗字符串，确保不会返回 'nan', 'None' 或空字符串。
    如果无效则返回 None。
    """
    if pd.isna(val) or val is None:
        return None

    s = str(val).strip()

    if not s:
        return None

    s_lower = s.lower()
    if s_lower == 'nan' or s_lower == 'none' or s_lower == 'null':
        return None

    return s


def is_empty(val):
    """判断字段是否为空（用于判断是否需要抓取）"""
    return get_valid_str(val) is None


class BangumiAPIScraper:
    def __init__(self):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36'}
        if BANGUMI_ACCESS_TOKEN: self.headers['Authorization'] = f'Bearer {BANGUMI_ACCESS_TOKEN}'

        # 映射表
        self.key_map = {
            "director": ["总导演", "总监督", "导演", "监督", "系列监督"],
            "series_composition": ["系列构成", "脚本统筹", "构成"],
            "script": ["脚本", "编剧"],
            "storyboard": ["分镜", "绘コンテ"],
            "episode_director": ["演出", "技术导演"],
            "character_design": ["人物设定", "角色设计"],
            "chief_animation_director": ["总作画监督"],
            "animation_director": ["作画监督", "机械作画监督"],
            "music": ["音乐", "音乐制作"],
            "sound_director": ["音响监督", "录音"],
            "original_work": ["原作"],
            "animation_production": ["动画制作", "制作公司"],
            "broadcaster": ["播放电视台", "放送局"]
        }

    def get_raw_infobox(self, subject_id):
        """专门用于调试：获取 API 返回的原始 Infobox 列表"""
        if not subject_id: return None
        try:
            res = requests.get(f"https://api.bgm.tv/v0/subjects/{subject_id}", headers=self.headers, timeout=5)
            if res.status_code == 200:
                return res.json().get('infobox', [])
        except:
            pass
        return None

    def get_full_info(self, subject_id):
        if not subject_id: return None
        try:
            res = requests.get(f"https://api.bgm.tv/v0/subjects/{subject_id}", headers=self.headers, timeout=8)
            if res.status_code != 200: return None
            data = res.json()

            # 处理 Infobox
            raw = {}
            for item in data.get('infobox', []):
                k, v = item.get('key'), item.get('value')
                if isinstance(v, list): v = ', '.join(
                    [str(x.get('v', x)) if isinstance(x, dict) else str(x) for x in v])
                if k: raw[k] = str(v)

            staff_info = {}
            for en_k, cn_ks in self.key_map.items():
                for k in cn_ks:
                    if k in raw:
                        staff_info[f"bangumi_{en_k}"] = raw[k]
                        break

            return staff_info
        except:
            return None


class BrowserScraper:
    def __init__(self):
        self.page = None
        self.init_browser()

    def init_browser(self):
        try:
            self.page.quit()
        except:
            pass
        kill_process_on_port(BROWSER_PORT)
        try:
            co = ChromiumOptions()
            co.set_local_port(BROWSER_PORT)
            co.set_user_data_path(f"./browser_data_{BROWSER_PORT}")
            co.set_argument('--no-sandbox')
            co.set_argument('--window-position=-3000,0')
            co.set_argument('--blink-settings=imagesEnabled=false')
            self.page = ChromiumPage(co)
            self.page.set.timeouts(8)
        except:
            time.sleep(3)

    def scrape_bangumi_html(self, subject_id):
        """Bangumi 网页 HTML 解析 (兜底方案)"""
        if not subject_id: return None
        try:
            self.page.get(f"https://bgm.tv/subject/{subject_id}")
            infobox = self.page.ele('#infobox')
            if not infobox: return None

            # 简易映射
            target_map = {
                "bangumi_director": ["导演", "监督", "総監督"],
                "bangumi_script": ["脚本", "系列构成"],
                "bangumi_animation_production": ["动画制作"]
            }
            result = {}
            lis = infobox.eles('tag:li')
            for li in lis:
                text = li.text
                parts = re.split(r'[:：]', text, maxsplit=1)
                if len(parts) != 2: continue
                k, v = parts[0].strip(), parts[1].strip()

                for field, keywords in target_map.items():
                    if field not in result and k in keywords:
                        result[field] = v
            return result
        except:
            return None

    def scrape_anikore(self, url=None, query=None):
        try:
            target_url = None
            if url and 'anikore.jp' in str(url):
                target_url = url
            elif query:
                # 再次检查 query 是否有效
                if not query or str(query).lower() == 'nan': return None

                self.page.get(f"https://www.anikore.jp/anime_title/{urllib.parse.quote(str(query))}/")
                # 简单取第一个搜索结果，需人工确认准确性
                first = self.page.ele('.l-searchPage_result_list .namebox a')
                if first: target_url = first.link

            if not target_url: return None

            self.page.get(target_url)
            if not self.page.ele('text:総合得点', timeout=5): return None

            def gv(k, f=True):
                try:
                    t = self.page.ele(f'text:{k}').next().text
                    r = re.search(r'(\d+\.\d+)' if f else r'(\d+)', t)
                    return float(r.group(1)) if f else int(r.group(1))
                except:
                    return None

            aid = re.search(r'/anime/(\d+)/', self.page.url)
            res = {
                'anikore_id': aid.group(1) if aid else None,
                'anikore_url': self.page.url,
                'anikore_score_comprehensive': gv('総合得点'),
                'anikore_rank': gv('ランキング', False),
                'anikore_members_shelf': gv('棚に入れた', False),
                'anikore_review_count': gv('感想・評価', False),
            }
            return res
        except:
            return None

    def scrape_mal(self, query):
        if not query or str(query).lower() == 'nan': return None
        try:
            # 清理标题
            clean_q = re.sub(r'[^\w\s]', ' ', str(query))
            self.page.get(f"https://myanimelist.net/anime.php?q={urllib.parse.quote(clean_q)}&cat=anime")

            first_res = self.page.ele('.hoverinfo_trigger fw-b fl-l')
            if not first_res: return None

            detail_url = first_res.link
            mal_id = re.search(r'/anime/(\d+)', detail_url).group(1)

            self.page.get(detail_url)

            def get_stat(txt):
                try:
                    el = self.page.ele(f'text:{txt}')
                    if el: return el.parent().text.replace(txt, '').strip()
                except:
                    return None

            return {
                'myanimelist_id': mal_id,
                'mal_url': detail_url,
                'Score': self.page.ele('.score-label').text if self.page.ele('.score-label') else None,
                'Ranked': get_stat('Ranked:'),
                'Popularity': get_stat('Popularity:'),
                'Members': get_stat('Members:'),
                'Episodes': get_stat('Episodes:')
            }
        except:
            return None

    def close(self):
        try:
            self.page.quit()
        except:
            pass
        kill_process_on_port(BROWSER_PORT)


def main():
    root = tk.Tk()
    root.withdraw()

    # 1. 选择那份缺失数据的 CSV
    file_path = filedialog.askopenfilename(title="请选择【缺失数据】的 CSV 文件", filetypes=[("CSV", "*.csv")])
    if not file_path: return

    # 2. 读取 - 关键修改：keep_default_na=False 避免将空值读为 NaN 浮点数
    try:
        df = pd.read_csv(file_path, encoding='utf-8-sig', keep_default_na=False)
    except:
        df = pd.read_csv(file_path, encoding='gbk', keep_default_na=False)

    api_scraper = BangumiAPIScraper()
    browser_scraper = BrowserScraper()

    # 3. 输出文件
    save_path = os.path.splitext(file_path)[0] + f"_FILLED_{datetime.now().strftime('%H%M')}.csv"
    print(f"正在补全数据，结果将保存至: {save_path}")

    # 使用 DictWriter 实时写入
    with open(save_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=FINAL_HEADERS)
        writer.writeheader()

        records = df.to_dict('records')
        pbar = tqdm(total=len(records), desc="Processing Missing Data")

        for row in records:
            # 确保 row 包含所有 FINAL_HEADERS 的 key
            for h in FINAL_HEADERS:
                if h not in row: row[h] = ""

            status = []

            # --- 任务 1: 如果 anikore_rank 为空 -> 抓 Anikore ---
            if is_empty(row.get('anikore_rank')):
                # 优先用现有URL，没有则搜日文名，再搜英文名
                url = get_valid_str(row.get('anikore_url'))

                # 严格获取查询词
                query = get_valid_str(row.get('bangumi_title_jp'))
                if not query:
                    query = get_valid_str(row.get('title'))

                # 只有 URL 有效 或 Query 有效才执行
                if url or query:
                    ank_data = browser_scraper.scrape_anikore(url, query)
                    if ank_data:
                        row.update(ank_data)
                        status.append("ANK")

            # --- 任务 2: 如果 myanimelist_id 为空 -> 抓 MAL ---
            if is_empty(row.get('myanimelist_id')):
                # MAL 搜索优先用英文名/原名
                query = get_valid_str(row.get('title'))
                if not query:
                    query = get_valid_str(row.get('Chinese_title'))

                if query:
                    mal_data = browser_scraper.scrape_mal(query)
                    if mal_data:
                        row.update(mal_data)
                        status.append("MAL")

            # --- 任务 3: 如果 bangumi_director 为空 -> 抓 Bangumi ---
            bgm_id = None
            if not is_empty(row.get('bangumi_id')):
                # 尝试解析 ID
                raw_id = str(row['bangumi_id'])
                try:
                    bgm_id = str(int(float(raw_id)))
                except:
                    bgm_id = get_valid_str(raw_id)
            elif not is_empty(row.get('bangumi_url')):
                m = re.search(r'subject/(\d+)', str(row['bangumi_url']))
                if m: bgm_id = m.group(1)

            if bgm_id and is_empty(row.get('bangumi_director')):
                # A. 尝试 API
                api_data = api_scraper.get_full_info(bgm_id)
                if api_data:
                    row.update(api_data)
                    status.append("BGM_API")

                # B. 如果 API 抓完后 director 还是空 -> 尝试 HTML
                if is_empty(row.get('bangumi_director')):
                    html_data = browser_scraper.scrape_bangumi_html(bgm_id)
                    if html_data:
                        row.update(html_data)
                        status.append("BGM_HTML")

                # --- 任务 4: 调试输出 (如果还是空) ---
                if is_empty(row.get('bangumi_director')):
                    raw_infobox = api_scraper.get_raw_infobox(bgm_id)
                    title_log = row.get('Chinese_title') or row.get('bangumi_title_cn')
                    print(f"\n\033[91m[缺失导演] ID: {bgm_id} | Title: {title_log}")
                    if raw_infobox:
                        print(f"API Infobox 返回内容: {json.dumps(raw_infobox, ensure_ascii=False)}\033[0m")
                    else:
                        print(f"API Infobox 返回内容: (None)\033[0m")
                    status.append("DIR_MISSING")

            # 写入
            writer.writerow({k: row.get(k, '') for k in FINAL_HEADERS})
            pbar.set_postfix_str("|".join(status) if status else "-")
            pbar.update(1)

    browser_scraper.close()
    print("补全结束！请检查控制台红字输出的 Infobox 信息。")


if __name__ == "__main__":
    main()