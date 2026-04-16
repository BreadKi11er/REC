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
# 请在此处填入你的 Bangumi Token (如果没有，留空尝试使用公共权限，但容易被限流)
BANGUMI_ACCESS_TOKEN = 'X1mTLPj1euilFN2q1TBBUWy16OLBwB4tfFIzq4I9'

# Anikore 浏览器端口
BROWSER_PORT = 9222
# 多少次请求重启一次浏览器（防止内存泄漏）
BROWSER_RESTART_INTERVAL = 30
# 搜索相似度阈值
SIMILARITY_THRESHOLD = 0.4
# ===========================================

# 定义最终输出的表头顺序 (在原有基础上追加)
BANGUMI_HEADERS = [
    "bangumi_id", "bangumi_url", "bangumi_title_cn", "bangumi_title_jp",
    "bangumi_score", "bangumi_votes", "bangumi_rank", "bangumi_type",
    "bangumi_tags", "bangumi_category", "bangumi_source", "bangumi_genre",
    "bangumi_region", "bangumi_audience", "bangumi_cast", "bangumi_episodes",
    "bangumi_start_date", "bangumi_end_date", "bangumi_duration",
    "bangumi_broadcaster",
    # --- 核心主创 ---
    "bangumi_director", "bangumi_series_composition", "bangumi_script",
    "bangumi_storyboard", "bangumi_episode_director",
    # --- 视觉与设计 ---
    "bangumi_character_original_design", "bangumi_character_design",
    "bangumi_mechanical_design", "bangumi_chief_animation_director",
    "bangumi_animation_director", "bangumi_art_director", "bangumi_color_design",
    "bangumi_photography_director",
    # --- 音乐与音效 ---
    "bangumi_music", "bangumi_sound_director", "bangumi_sound_effects",
    # --- 制作与出品 ---
    "bangumi_original_work", "bangumi_planning", "bangumi_producer",
    "bangumi_production_cooperation", "bangumi_production",
    "bangumi_animation_production"
]
ANIKORE_HEADERS = [
    "anikore_id", "anikore_url", "anikore_score_comprehensive",
    "anikore_score_star", "anikore_rank", "anikore_members_shelf",
    "anikore_review_count", "anikore_score_story", "anikore_score_art",
    "anikore_score_voice", "anikore_score_music", "anikore_score_character"
]


def kill_process_on_port(port):
    """辅助函数：杀死占用端口的进程"""
    try:
        command = f"netstat -ano | findstr :{port}"
        result = os.popen(command).read()
        for line in result.splitlines():
            if "LISTENING" in line:
                pid = line.strip().split()[-1]
                os.system(f"taskkill /F /PID {pid}")
    except:
        pass


def calculate_similarity(a, b):
    """辅助函数：计算字符串相似度"""
    if not a or not b: return 0
    return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()


class BangumiScraper:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        }
        if BANGUMI_ACCESS_TOKEN:
            self.headers['Authorization'] = f'Bearer {BANGUMI_ACCESS_TOKEN}'

        # === 核心映射表 (左侧为英文Key，右侧为API返回infobox中的可能Key) ===
        # 注意：列表顺序很重要，程序会按顺序查找，找到第一个存在的key就停止
        self.key_map = {
            # 基础信息
            "episodes": ["话数", "話数", "集数"],
            "start_date": ["放送开始", "放送開始", "开始", "发售日", "上映年度"],
            "end_date": ["播放结束", "结束", "完结"],
            "duration": ["片长", "时长", "单集时长"],
            "broadcaster": ["播放电视台", "放送局"],

            # 导演/核心 (增加了 总导演, 系列监督 等)
            "director": ["总导演", "总监督", "総監督", "导演", "监督", "監督", "系列监督", "シリーズディレクター"],

            # 剧本/构成 (将 系列构成 单独分出可能更好，但此处为了兼容旧逻辑，先放 script 或分开)
            # 这里我增加了 series_composition 单独字段，并在 script 里保留普通脚本
            "series_composition": ["系列构成", "シリーズ構成", "脚本统筹"],
            "script": ["脚本", "编剧"],

            "storyboard": ["分镜", "絵コンテ", "画格"],
            "episode_director": ["演出", "技术导演"],

            # 视觉/设计
            "original_work": ["原作"],
            "character_original_design": ["人物原案", "角色原案", "キャラクター原案"],
            "character_design": ["人物设定", "角色设计", "人物设计", "キャラクターデザイン"],
            "mechanical_design": ["机械设定", "机械设计", "メカニカルデザイン", "メカデザイン"],

            "chief_animation_director": ["总作画监督", "総作画監督"],
            "animation_director": ["作画监督", "作画監督", "机械作画监督", "动作作画监督"],  # 机械作监合并在此，也可拆分

            "art_director": ["美术监督", "美術監督", "艺术总监", "美术设计"],
            "color_design": ["色彩设计", "色彩设定", "色彩設計"],
            "photography_director": ["摄影监督", "摄影", "撮影監督", "撮影"],

            # 音乐/音效
            "music": ["音乐", "音楽"],
            "sound_director": ["音响监督", "音響監督", "录音"],  # 录音有时也被归为音响指导
            "sound_effects": ["音效", "效果", "音響効果"],

            # 制作/制片
            "planning": ["企画", "企划", "总制片人", "制作统括"],  # 企画通常是最高层级的制片
            "producer": ["制片人", "制作人", "プロデューサー", "动画制片人"],
            "production": ["製作", "制作", "制作委员会", "出品"],  # 通常指的出资方
            "production_cooperation": ["制作协力", "制作協力", "动画制作协力"],
            "animation_production": ["动画制作", "制作公司"]  # 实际干活的公司
        }

        self.tag_keywords = {
            "分类": {"TV": ["TV"], "WEB": ["WEB", "ONA"], "OVA": ["OVA"], "剧场版": ["剧场版", "Movie"]},
            "来源": {"原创": ["原创"], "漫画改": ["漫画改", "漫改"], "游戏改": ["游戏改"], "小说改": ["小说改"]},
            "地区": {"日本": ["日本"], "中国": ["中国", "国产"], "欧美": ["欧美", "美国"]},
            "类型": {"科幻": ["科幻", "机战"], "喜剧": ["喜剧", "搞笑"], "恋爱": ["恋爱", "爱情"],
                     "奇幻": ["奇幻", "异世界"],
                     "战斗": ["战斗", "动作"], "日常": ["日常"], "悬疑": ["悬疑", "推理"]},
            "受众": {"女性向": ["女性向", "乙女"], "男性向": ["男性向"], "子供向": ["子供向"]}
        }

    def _extract_id_from_url(self, url):
        if not isinstance(url, str): return None
        match = re.search(r'bgm\.tv/subject/(\d+)', url)
        return match.group(1) if match else None

    def search_id_smart(self, name_list):
        seen = set()
        for query_name in name_list:
            if not query_name or pd.isna(query_name) or query_name in seen: continue
            seen.add(query_name)
            # 移除一些可能干扰搜索的后缀
            clean_name = str(query_name).strip()
            encoded_query = urllib.parse.quote(clean_name)
            url = f"https://api.bgm.tv/search/subject/{encoded_query}?type=2&responseGroup=small"
            try:
                time.sleep(1)
                response = requests.get(url, headers=self.headers, timeout=10)
                if response.status_code == 200:
                    results = response.json()
                    if results and 'list' in results and len(results['list']) > 0:
                        return results['list'][0]['id']
            except Exception as e:
                pass
        return None

    def _classify_tags(self, tags_list):
        result = {k: [] for k in ["category", "source", "genre", "region", "audience"]}
        suffix_map = {'分类': 'category', '来源': 'source', '类型': 'genre', '地区': 'region', '受众': 'audience'}
        for tag in tags_list:
            t_name = tag['name'].lower()
            for cat, kw_map in self.tag_keywords.items():
                suf = suffix_map[cat]
                if cat == "分类" and result[suf]: continue  # 分类只取一个
                for std, syns in kw_map.items():
                    for syn in syns:
                        if syn.lower() in t_name:
                            if std not in result[suf]: result[suf].append(std)
                            break
        return {k: "|".join(v) for k, v in result.items()}

    def get_cast_info(self, subject_id):
        url = f"https://api.bgm.tv/v0/subjects/{subject_id}/characters"
        try:
            res = requests.get(url, headers=self.headers, timeout=5)
            if res.status_code == 200:
                actors = []
                for char in res.json()[:15]:  # 限制前15个角色
                    for act in char.get('actors', []):
                        if act.get('name') and act['name'] not in actors: actors.append(act['name'])
                return "|".join(actors)
        except:
            pass
        return None

    def get_full_info(self, subject_id):
        if not subject_id: return None
        url = f"https://api.bgm.tv/v0/subjects/{subject_id}"
        try:
            res = requests.get(url, headers=self.headers, timeout=10)
            if res.status_code != 200: return None
            data = res.json()

            # --- Tags 处理 ---
            tags = data.get('tags', [])
            tags_str = "|".join([t['name'] for t in tags[:40]])
            classified = self._classify_tags(tags)

            # --- Cast 处理 ---
            cast_str = self.get_cast_info(data.get('id'))

            # --- Infobox 解析 ---
            # API 返回的 infobox 是一个列表: [{'key': '中文名', 'value': '...'}, ...]
            raw = {}
            if 'infobox' in data:
                for item in data['infobox']:
                    key = item.get('key')
                    val = item.get('value')

                    # 处理 value 可能是列表的情况 (例如多个导演: [{'v': 'A'}, {'v': 'B'}])
                    if isinstance(val, list):
                        clean_vals = []
                        for v in val:
                            if isinstance(v, dict):
                                clean_vals.append(str(v.get('v', '')))
                            else:
                                clean_vals.append(str(v))
                        val = ', '.join(clean_vals)

                    if key:
                        raw[key] = str(val)

            # --- 职员表映射 ---
            staff_info = {}
            for en_k, cn_ks in self.key_map.items():
                val = None
                for k in cn_ks:
                    # 在 raw 中查找是否存在该 key
                    if k in raw:
                        val = raw[k]
                        break  # 找到高优先级的就不再找了
                staff_info[f"bangumi_{en_k}"] = val

            # --- 评分安全获取 ---
            votes = 0
            if 'rating' in data and 'total' in data['rating']:
                votes = data['rating']['total']

            return {
                'bangumi_id': data.get('id'),
                'bangumi_url': f"https://bgm.tv/subject/{data.get('id')}",
                'bangumi_title_cn': data.get('name_cn') or data.get('name'),
                'bangumi_title_jp': data.get('name'),
                'bangumi_score': data.get('rating', {}).get('score'),
                'bangumi_votes': votes,
                'bangumi_rank': data.get('rating', {}).get('rank'),
                'bangumi_type': data.get('platform'),
                'bangumi_tags': tags_str,
                'bangumi_category': classified['category'],
                'bangumi_source': classified['source'],
                'bangumi_genre': classified['genre'],
                'bangumi_region': classified['region'],
                'bangumi_audience': classified['audience'],
                'bangumi_cast': cast_str,
                **staff_info  # 解包合并职员信息
            }
        except Exception as e:
            print(f"      [Bangumi Err] {e}")
            return None
class AnikoreAdvancedScraper:
    def __init__(self):
        self.page = None
        self.request_count = 0
        self.init_browser()

    def init_browser(self):
        try:
            if self.page:
                self.page.quit()
        except:
            pass
        kill_process_on_port(BROWSER_PORT)
        try:
            co = ChromiumOptions()
            co.set_local_port(BROWSER_PORT)
            co.set_user_data_path(f"./browser_data_{BROWSER_PORT}")
            co.set_argument('--no-sandbox')
            co.set_argument('--disable-gpu')
            co.set_argument('--blink-settings=imagesEnabled=false')  # 不加载图片
            # 关键：将浏览器移动到屏幕外，不影响用户，但仍是有头模式
            co.set_argument('--window-position=-3000,0')

            self.page = ChromiumPage(co)
            self.page.set.timeouts(10)
            self.request_count = 0
        except Exception as e:
            print(f"Browser Init Error: {e}")
            time.sleep(3)

    def search_fuzzy(self, jp_title, en_title):
        # 简单的搜索候选词生成
        candidates = []
        if jp_title and not pd.isna(jp_title): candidates.append(str(jp_title))
        if en_title and not pd.isna(en_title): candidates.append(str(en_title))

        cands = list(dict.fromkeys(candidates))

        for query in cands:
            if not query: continue
            if self.request_count > BROWSER_RESTART_INTERVAL: self.init_browser()
            try:
                self.request_count += 1
                if not self.page: self.init_browser()

                # 访问搜索页
                self.page.get(f"https://www.anikore.jp/anime_title/{urllib.parse.quote(query)}/")

                # 获取所有链接
                try:
                    all_links = self.page.eles('tag:a')
                except:
                    continue

                best_match = None
                highest_score = 0

                for link in all_links:
                    url = link.link
                    txt = link.text
                    if not url or not txt: continue

                    # 匹配番剧详情页链接
                    if re.search(r'/anime/(\d+)/?$', url) and "/review/" not in url:
                        score = calculate_similarity(query, txt)
                        if len(query) > 1 and query in txt: score += 0.2

                        if score > highest_score:
                            highest_score = score
                            best_match = link

                if best_match and highest_score > SIMILARITY_THRESHOLD:
                    return self._extract(best_match)
            except Exception:
                self.init_browser()
        return None

    def scrape_by_url(self, url):
        """直接通过URL抓取"""
        if self.request_count > BROWSER_RESTART_INTERVAL: self.init_browser()
        try:
            self.request_count += 1
            if not self.page: self.init_browser()
            self.page.get(url)
            return self._extract(None, direct_page=True)
        except Exception as e:
            # print(f"Anikore URL scrape err: {e}")
            return None

    def _extract(self, ele, direct_page=False):
        try:
            if not direct_page and ele:
                ele.click()

            # 等待加载
            et = time.time() + 8
            while time.time() < et:
                if self.page.ele('text:総合得点'): break
                time.sleep(0.5)

            def gv(k, f=True):
                try:
                    # 查找包含文本k的元素的下一个兄弟元素
                    t = self.page.ele(f'text:{k}').next().text
                    r = re.search(r'(\d+\.\d+)' if f else r'(\d+)', t)
                    return float(r.group(1)) if f else int(r.group(1))
                except:
                    return None

            aid_match = re.search(r'/anime/(\d+)/', self.page.url)
            res = {
                'anikore_id': aid_match.group(1) if aid_match else None,
                'anikore_url': self.page.url,
                'anikore_score_comprehensive': gv('総合得点'),
                'anikore_rank': gv('ランキング', False),
                'anikore_members_shelf': gv('棚に入れた', False),
                'anikore_review_count': gv('感想・評価', False)
            }
            try:
                star_text = self.page.ele('.l-animeDetailHeader_pointAndButtonBlock_starBlock').ele('tag:strong').text
                res['anikore_score_star'] = float(star_text)
            except:
                res['anikore_score_star'] = None

            radar = {
                "物語": "anikore_score_story",
                "作画": "anikore_score_art",
                "声優": "anikore_score_voice",
                "音楽": "anikore_score_music",
                "キャラ": "anikore_score_character"
            }
            for k, v in radar.items(): res[v] = gv(k)
            return res
        except Exception as e:
            # print(f"Extract Err: {e}")
            return None

    def close(self):
        try:
            self.page.quit()
        except:
            pass
        kill_process_on_port(BROWSER_PORT)


def main():
    # 1. 选择文件
    root = tk.Tk()
    root.withdraw()
    file_path = filedialog.askopenfilename(title="请选择已合并的 CSV 文件", filetypes=[("CSV Files", "*.csv")])
    if not file_path:
        return

    # 2. 读取 CSV
    try:
        df = pd.read_csv(file_path)
    except:
        df = pd.read_csv(file_path, encoding='gbk')

    # 3. 准备输出文件
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    save_path = os.path.splitext(file_path)[0] + f"_SCRAPED_{timestamp}.csv"

    # 获取所有字段名（原有 + 新增）
    original_headers = df.columns.tolist()
    # 避免重复添加列名
    final_headers = original_headers.copy()
    for h in BANGUMI_HEADERS + ANIKORE_HEADERS:
        if h not in final_headers:
            final_headers.append(h)

    # 4. 初始化 Scrapers
    bgm_scraper = BangumiScraper()
    anikore_scraper = AnikoreAdvancedScraper()

    print(f"开始处理，结果将实时保存至: {save_path}")
    print("浏览器已在屏幕外启动，请勿手动关闭生成的 Chrome 进程...")

    # 打开 CSV 写入器
    with open(save_path, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=final_headers)
        writer.writeheader()

        # 5. 遍历每一行
        pbar = tqdm(total=len(df), desc="Scraping", unit="row")

        for idx, row in df.iterrows():
            row_data = row.to_dict()

            # --- Bangumi 处理 ---
            bgm_data = None
            # 优先用 CSV 里现有的 URL 或 ID
            current_bgm_url = row.get('bangumi_url')
            bgm_id = bgm_scraper._extract_id_from_url(current_bgm_url)

            if not bgm_id:
                # 如果没有URL，尝试用标题搜索
                search_keywords = [row.get('Chinese_tile'), row.get('title')]
                bgm_id = bgm_scraper.search_id_smart(search_keywords)

            if bgm_id:
                bgm_data = bgm_scraper.get_full_info(bgm_id)

            # 填入数据（如果有）
            if bgm_data:
                row_data.update(bgm_data)

            # --- Anikore 处理 ---
            ank_data = None
            current_ank_url = row.get('anikore_url')

            if current_ank_url and isinstance(current_ank_url, str) and 'anikore.jp' in current_ank_url:
                # 优先直接抓取链接
                ank_data = anikore_scraper.scrape_by_url(current_ank_url)
            else:
                # 否则尝试搜索（使用 bangumi 抓下来的日文名，或者原有的 title）
                search_jp = row_data.get('bangumi_title_jp')
                search_en = row.get('title')
                ank_data = anikore_scraper.search_fuzzy(search_jp, search_en)

            if ank_data:
                row_data.update(ank_data)

            # 写入文件
            writer.writerow(row_data)

            # 更新进度条信息
            status_msg = ""
            if bgm_data:
                status_msg += f" [BGM: OK]"
            else:
                status_msg += f" [BGM: -]"

            if ank_data:
                status_msg += f" [ANK: OK]"
            else:
                status_msg += f" [ANK: -]"

            pbar.set_postfix_str(status_msg)
            pbar.update(1)

    # 结束
    pbar.close()
    anikore_scraper.close()
    print("抓取完成！")


if __name__ == "__main__":
    main()