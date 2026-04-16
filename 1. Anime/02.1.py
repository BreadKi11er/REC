import pandas as pd
import requests
import time
import re
import os
import csv
import urllib.parse
import tkinter as tk
from tkinter import filedialog
from tqdm import tqdm
from datetime import datetime
from DrissionPage import ChromiumPage, ChromiumOptions
from difflib import SequenceMatcher

# ================= 配置区域 =================
# Bangumi Token (可选)
BANGUMI_ACCESS_TOKEN = ''

# 浏览器配置
BROWSER_PORT = 9222
BROWSER_RESTART_INTERVAL = 30
# ===========================================

# 最终表头 (保持不变)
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


class BangumiAPIScraper:
    def __init__(self):
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36'}
        if BANGUMI_ACCESS_TOKEN: self.headers['Authorization'] = f'Bearer {BANGUMI_ACCESS_TOKEN}'

        # API 键名映射 (更新了你提供的关键词)
        self.key_map = {
            "episodes": ["话数", "話数", "集数"],
            "start_date": ["放送开始", "开始", "发售日"],
            "end_date": ["播放结束", "结束"],
            "duration": ["片长", "时长"],
            "broadcaster": ["播放电视台", "放送局", "电视台"],
            "director": ["总导演", "总监督", "导演", "监督", "系列监督"],
            "series_composition": ["系列构成", "脚本统筹", "构成"],
            "script": ["脚本", "编剧"],
            "storyboard": ["分镜", "绘コンテ"],
            "episode_director": ["演出", "技术导演"],
            "character_original_design": ["人物原案", "角色原案"],
            "character_design": ["人物设定", "角色设计"],
            "mechanical_design": ["机械设定"],
            "chief_animation_director": ["总作画监督"],
            "animation_director": ["作画监督", "机械作画监督", "动作作画监督"],
            "art_director": ["美术监督"],
            "color_design": ["色彩设计", "色彩设定"],
            "photography_director": ["摄影监督"],
            "music": ["音乐", "音乐制作"],  # 音乐制作也可以放在这里
            "sound_director": ["音响监督", "录音"],
            "sound_effects": ["音效"],
            "original_work": ["原作"],
            "planning": ["企画", "总制片人"],
            "producer": ["制片人", "动画制片人", "制作人"],
            "production_cooperation": ["制作协力"],
            "production": ["製作", "制作委员会"],
            "animation_production": ["动画制作", "制作公司"]
        }

    def get_full_info(self, subject_id):
        if not subject_id: return None
        try:
            res = requests.get(f"https://api.bgm.tv/v0/subjects/{subject_id}", headers=self.headers, timeout=8)
            if res.status_code != 200: return None
            data = res.json()
            tags = "|".join([t['name'] for t in data.get('tags', [])[:30]])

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

            return {
                'bangumi_id': data.get('id'), 'bangumi_title_cn': data.get('name_cn'),
                'bangumi_title_jp': data.get('name'), 'bangumi_score': data.get('rating', {}).get('score'),
                'bangumi_votes': data.get('rating', {}).get('total'),
                'bangumi_rank': data.get('rating', {}).get('rank'),
                'bangumi_type': data.get('platform'), 'bangumi_tags': tags,
                **staff_info
            }
        except:
            return None


class UniversalBrowserScraper:
    def __init__(self):
        self.page = None
        self.req_count = 0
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
            self.req_count = 0
        except:
            time.sleep(3)

    def check_reset(self):
        if self.req_count > BROWSER_RESTART_INTERVAL: self.init_browser()
        self.req_count += 1

    # --- Bangumi HTML 解析 (强化版) ---
    def scrape_bangumi_html_infobox(self, subject_id):
        if not subject_id: return None
        self.check_reset()
        try:
            url = f"https://bgm.tv/subject/{subject_id}"
            self.page.get(url)

            # 增强的 HTML 映射 (匹配你提供的 infobox 格式)
            html_key_map = {
                "bangumi_director": ["导演", "监督", "総監督", "总导演", "系列监督"],
                "bangumi_script": ["脚本", "编剧", "系列构成"],
                "bangumi_storyboard": ["分镜", "絵コンテ"],
                "bangumi_episode_director": ["演出"],
                "bangumi_animation_director": ["作画监督", "総作画監督", "作画監督"],
                "bangumi_music": ["音乐", "音乐制作"],
                "bangumi_sound_director": ["音响监督", "音響監督"],
                "bangumi_sound_effects": ["音效", "効果"],
                "bangumi_character_design": ["人物设定", "キャラクターデザイン"],
                "bangumi_animation_production": ["动画制作"],
                "bangumi_broadcaster": ["播放电视台", "放送局"],
                "bangumi_producer": ["制片人", "プロデューサー"],
                "bangumi_original_work": ["原作"]
            }

            infobox = self.page.ele('#infobox')
            if not infobox: return None

            lis = infobox.eles('tag:li')
            result = {}

            for li in lis:
                text = li.text
                # 支持冒号和空格分割
                if ':' in text:
                    parts = text.split(':', 1)
                elif '：' in text:
                    parts = text.split('：', 1)
                else:
                    continue

                key_raw = parts[0].strip()
                val_raw = parts[1].strip()

                # 遍历查找匹配的 Key
                for field, keywords in html_key_map.items():
                    if field in result and result[field]: continue  # 如果已经找到了，不覆盖（优先保留前面的，或者你可以改为覆盖）
                    if key_raw in keywords:
                        result[field] = val_raw
                        break
            return result
        except:
            return None

    # --- Anikore 抓取 ---
    def scrape_anikore(self, url=None, jp_title=None, en_title=None):
        self.check_reset()
        try:
            target_url = None
            if url and 'anikore.jp' in str(url):
                target_url = url
            else:
                q = jp_title if pd.notna(jp_title) else en_title
                if not q: return None
                self.page.get(f"https://www.anikore.jp/anime_title/{urllib.parse.quote(str(q))}/")
                links = self.page.eles('tag:a')
                for link in links:
                    if re.search(r'/anime/(\d+)/?$', link.link or ""):
                        if SequenceMatcher(None, str(q), link.text).ratio() > 0.4:
                            target_url = link.link
                            break

            if not target_url: return None
            self.page.get(target_url)
            if not self.page.ele('text:総合得点', timeout=3): return None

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
            try:
                res['anikore_score_star'] = float(
                    self.page.ele('.l-animeDetailHeader_pointAndButtonBlock_starBlock').ele('tag:strong').text)
            except:
                pass

            radar = {"物語": "anikore_score_story", "作画": "anikore_score_art", "声優": "anikore_score_voice",
                     "音楽": "anikore_score_music", "キャラ": "anikore_score_character"}
            for k, v in radar.items(): res[v] = gv(k)
            return res
        except:
            return None

    # --- MAL 抓取 ---
    def scrape_mal(self, title):
        if not title or pd.isna(title): return None
        self.check_reset()
        try:
            # 去除中文标题中的特殊符号，防止搜索失败
            clean_title = re.sub(r'[^\w\s]', ' ', str(title))
            self.page.get(f"https://myanimelist.net/anime.php?q={urllib.parse.quote(clean_title)}&cat=anime")

            first_res = self.page.ele('.hoverinfo_trigger fw-b fl-l')
            if not first_res: return None

            detail_url = first_res.link
            mal_id = re.search(r'/anime/(\d+)', detail_url).group(1)

            self.page.get(detail_url)

            def get_stat(txt):
                try:
                    # 查找包含文本的元素
                    el = self.page.ele(f'text:{txt}')
                    if el:
                        full_text = el.parent().text
                        return full_text.replace(txt, '').strip()
                except:
                    return None

            score_txt = None
            try:
                score_txt = self.page.ele('.score-label').text
            except:
                pass

            return {
                'myanimelist_id': mal_id,
                'mal_url': detail_url,
                'Score': score_txt,
                'Ranked': get_stat('Ranked:'),
                'Popularity': get_stat('Popularity:'),
                'Members': get_stat('Members:'),
                'Favorites': get_stat('Favorites:'),
                'Episodes': get_stat('Episodes:'),
                'Status': get_stat('Status:'),
                'Premiered': get_stat('Premiered:'),
                'Studios': get_stat('Studios:'),
                'Genres': get_stat('Genres:'),
                'Duration': get_stat('Duration:'),
                'Rating': get_stat('Rating:')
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

    # 1. 文件选择
    src_path = filedialog.askopenfilename(title="1. 选择【原始】完整文件 (Source)", filetypes=[("CSV", "*.csv")])
    if not src_path: return
    partial_path = filedialog.askopenfilename(title="2. 选择【抓取到一半】的文件 (Target)", filetypes=[("CSV", "*.csv")])
    if not partial_path: return

    # 2. 读取文件
    def read_csv_safe(path):
        try:
            return pd.read_csv(path, encoding='utf-8-sig')
        except:
            return pd.read_csv(path, encoding='gbk')

    df_src = read_csv_safe(src_path)
    df_tgt = read_csv_safe(partial_path)

    # 3. 数据合并逻辑
    # 我们以 Partial (df_tgt) 为基础，因为它包含了已经抓取好的数据
    # 然后我们将 Source (df_src) 中有但 Partial 中没有的行追加到后面

    print("正在合并数据...")
    # 使用 Chinese_title 作为唯一键
    existing_titles = set(df_tgt['Chinese_title'].astype(str).str.strip())

    # 找出 df_src 中新的行
    new_rows = df_src[~df_src['Chinese_title'].astype(str).str.strip().isin(existing_titles)]

    # 合并
    df_combined = pd.concat([df_tgt, new_rows], ignore_index=True)
    print(f"合并完成。基础: {len(df_tgt)} + 新增: {len(new_rows)} = 总计: {len(df_combined)}")

    # 初始化工具
    api_scraper = BangumiAPIScraper()
    browser_scraper = UniversalBrowserScraper()

    # 4. 准备写入
    # 我们不再覆写原文件，而是生成一个 RESUMED 版本，这样更安全
    save_path = os.path.splitext(partial_path)[0] + f"_RESUMED_{datetime.now().strftime('%H%M')}.csv"
    print(f"开始抓取... 结果将保存至: {save_path}")

    # 使用字典列表进行迭代处理
    records = df_combined.to_dict('records')

    with open(save_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=FINAL_HEADERS)
        writer.writeheader()

        pbar = tqdm(total=len(records), desc="Scraping")

        for row_data in records:
            # 确保 row_data 只有 FINAL_HEADERS 里的键 (防止旧文件的杂数据)
            # 但首先我们要进行抓取和更新

            status = []

            # --- Bangumi ID 提取 ---
            bgm_id = None
            if pd.notna(row_data.get('bangumi_id')):
                bgm_id = str(int(float(row_data['bangumi_id'])))  # 处理可能的 123.0 格式
            elif pd.notna(row_data.get('bangumi_url')):
                m = re.search(r'subject/(\d+)', str(row_data['bangumi_url']))
                if m: bgm_id = m.group(1)

            # --- 逻辑 1: 检查是否需要 API 抓取 (如果完全没抓过) ---
            if bgm_id and (pd.isna(row_data.get('bangumi_title_cn')) or pd.isna(row_data.get('bangumi_director'))):
                api_data = api_scraper.get_full_info(bgm_id)
                if api_data:
                    row_data.update(api_data)
                    status.append("API")

            # --- 逻辑 2: 检查导演是否为空 -> 浏览器抓取 HTML ---
            # 即使 API 抓过了，如果导演还是空，就去扒 HTML
            director_val = str(row_data.get('bangumi_director', ''))
            if bgm_id and (
                    pd.isna(row_data.get('bangumi_director')) or director_val.strip() == '' or director_val == 'nan'):
                html_data = browser_scraper.scrape_bangumi_html_infobox(bgm_id)
                if html_data:
                    row_data.update(html_data)
                    status.append("HTML")

            # --- 逻辑 3: Anikore 抓取 ---
            if pd.isna(row_data.get('anikore_score_comprehensive')):
                ank_data = browser_scraper.scrape_anikore(
                    url=row_data.get('anikore_url'),
                    jp_title=row_data.get('bangumi_title_jp'),
                    en_title=row_data.get('title')
                )
                if ank_data:
                    row_data.update(ank_data)
                    status.append("ANK")

            # --- 逻辑 4: MAL 抓取 (如果 ID 为空) ---
            mal_id_val = str(row_data.get('myanimelist_id', ''))
            if pd.isna(row_data.get('myanimelist_id')) or mal_id_val.strip() == '' or mal_id_val == 'nan':
                # 尝试抓取 MAL
                mal_data = browser_scraper.scrape_mal(row_data.get('title') or row_data.get('Chinese_title'))
                if mal_data:
                    row_data.update(mal_data)
                    status.append("MAL")

            # 整理数据并写入
            clean_row = {k: row_data.get(k, '') for k in FINAL_HEADERS}
            writer.writerow(clean_row)

            pbar.set_postfix_str("|".join(status) if status else "-")
            pbar.update(1)

    browser_scraper.close()
    print("任务全部完成！")


if __name__ == "__main__":
    main()