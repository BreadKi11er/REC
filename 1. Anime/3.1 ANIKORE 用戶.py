import scrapy
import re
import pandas as pd
import os
import time
from datetime import timedelta
from scrapy.crawler import CrawlerProcess


class AnikoreSpider(scrapy.Spider):
    name = 'anikore_smart_spider'

    # --- 统计计数器 ---
    item_count = 0
    start_time = None

    def start_requests(self):
        # 记录开始时间
        self.start_time = time.time()

        # --- 配置文件路径 ---
        csv_filename = 'anikore_data.csv'
        output_filename = 'anikore_reviews_stats.jsonl'

        # 1. 读取原始目标 CSV
        if not os.path.exists(csv_filename):
            print(f"【错误】找不到文件: {csv_filename}")
            return

        try:
            df_csv = pd.read_csv(csv_filename)
            url_col = 'anikore_url' if 'anikore_url' in df_csv.columns else 'url'
            # 提取所有目标 URL 和 ID
            all_entries = []
            for url in df_csv[url_col].dropna().unique().tolist():
                match = re.search(r'/anime/(\d+)', url)
                if match:
                    all_entries.append({'id': match.group(1), 'url': url})

            print("=" * 60)
            print(f"📊 目标总数: {len(all_entries)} 条")

            # 2. 【核心断点续传】读取已抓取的数据
            scraped_ids = set()
            if os.path.exists(output_filename):
                print(f"📂 检测到现有数据文件，正在分析已完成进度...")
                try:
                    # 分块读取，防止内存溢出
                    for chunk in pd.read_json(output_filename, lines=True, chunksize=10000):
                        if 'anime_id' in chunk.columns:
                            scraped_ids.update(chunk['anime_id'].astype(str).tolist())
                except ValueError:
                    print("⚠️ 数据文件可能为空或格式错误，将从头开始扫描。")
                except Exception as e:
                    print(f"⚠️ 读取现有进度出错: {e}，将尝试全量扫描。")

            print(f"✅ 已完成: {len(scraped_ids)} 条")

            # 3. 过滤出还需要抓取的条目
            to_scrape = [entry for entry in all_entries if str(entry['id']) not in scraped_ids]

            print(f"🚀 本次需抓取: {len(to_scrape)} 条")
            print("=" * 60)

            if not to_scrape:
                print("🎉 所有任务已完成！无需抓取。")
                return

            # 4. 开始抓取
            for entry in to_scrape:
                review_url = f"https://www.anikore.jp/anime_review/{entry['id']}/"
                yield scrapy.Request(
                    url=review_url,
                    callback=self.parse_reviews,
                    # page_num=1 表示从第一页开始
                    meta={'anime_id': entry['id'], 'origin_url': entry['url'], 'page_num': 1},
                    dont_filter=True
                )

        except Exception as e:
            self.logger.error(f"初始化失败: {e}")

    def parse_reviews(self, response):
        current_page = response.meta['page_num']
        anime_id = response.meta['anime_id']

        if '/anime_review/' not in response.url:
            return

        # 提取总数 (仅第一页)
        total_count = 0
        if current_page == 1:
            try:
                count_text = response.css('.l-animeDetailHeader_pointAndButtonBlock_starBlock_count a::text').get() or \
                             response.css('.l-animeDetailHeader_pointAndButtonBlock_starBlock_count::text').get() or \
                             response.xpath(
                                 '//div[@class="l-main_header"]//span[contains(text(), "全") and contains(text(), "件")]/text()').get()
                if count_text:
                    nums = re.findall(r'(\d[\d,]*)', count_text)
                    if nums:
                        total_count = int(nums[0].replace(',', ''))
            except:
                pass

        reviews = response.css('article.m-reviewUnit')

        # 停止条件
        if not reviews:
            if current_page == 1:
                self.logger.info(f"ID {anime_id} 无评论，抓取结束。")
            return

        # 遍历数据
        for unit in reviews:
            self.item_count += 1
            if self.item_count % 50 == 0:
                self.log_speed()

            try:
                user_href = unit.css('.m-reviewUnit_userImage a::attr(href)').get()
                user_id = re.search(r'/users/profile/(\d+)', user_href).group(1) if user_href else None
                review_href = unit.css('.m-reviewUnit_userText_title a::attr(href)').get()
                review_id = re.search(r'/review/(\d+)', review_href).group(1) if review_href else None
                total_score = unit.css('.m-reviewUnit_userText_pointLane strong::text').get()

                sub_scores = {'story': None, 'art': None, 'voice': None, 'music': None, 'character': None}
                point_spans = unit.css('.m-reviewUnit_userText_pointLane span::text').getall()
                for span in point_spans:
                    if ':' in span:
                        key, val = span.split(':', 1)
                        key = key.strip()
                        try:
                            val = float(val.strip())
                        except:
                            val = None
                        if '物語' in key:
                            sub_scores['story'] = val
                        elif '作画' in key:
                            sub_scores['art'] = val
                        elif '声優' in key:
                            sub_scores['voice'] = val
                        elif '音楽' in key:
                            sub_scores['music'] = val
                        elif 'キャラ' in key:
                            sub_scores['character'] = val

                status_text = unit.css('.m-reviewUnit_userText_pointLane em::text').get()
                status = status_text.replace('状態：', '').strip() if status_text else None
                content_chunks = unit.css('.ateval_description ::text').getall()
                full_content = "".join(content_chunks).replace('もっと見る', '').strip()
                date_text = unit.css('.m-reviewUnit_userText_footerLane_updated::text').get()
                post_date = date_text.replace('投稿 :', '').strip() if date_text else None

                yield {
                    'anime_id': anime_id,
                    'page': current_page,
                    'expected_total_count': total_count,
                    'review_id': review_id,
                    'user_id': user_id,
                    'user_name': unit.css('.m-reviewUnit_userText_nickname strong::text').get(),
                    'total_score': float(total_score) if total_score else None,
                    'sub_scores': sub_scores,
                    'status': status,
                    'date': post_date,
                    'content': full_content,
                    'source_url': response.url
                }
            except Exception as e:
                self.logger.error(f"解析出错: {e}")

        # 翻页
        next_page = current_page + 1
        next_url = f"https://www.anikore.jp/anime_review/{anime_id}/page:{next_page}"

        # 仅打印关键日志
        if next_page % 10 == 0:
            self.logger.info(f"ID {anime_id} 正在抓取第 {next_page} 页...")

        yield scrapy.Request(
            url=next_url,
            callback=self.parse_reviews,
            meta={'anime_id': anime_id, 'origin_url': response.meta['origin_url'], 'page_num': next_page},
            dont_filter=True
        )

    def log_speed(self):
        now = time.time()
        elapsed = now - self.start_time
        if elapsed > 0:
            speed = self.item_count / (elapsed / 60)
            elapsed_str = str(timedelta(seconds=int(elapsed)))
            print(f"\n⚡ [统计] 本次新增: {self.item_count} 条 | 耗时: {elapsed_str} | 速度: {speed:.1f} 条/分")


if __name__ == "__main__":
    # --- 关键修改：不再使用 JOBDIR ---
    # 我们注释掉这一行，让 Scrapy 不去读那个损坏的文件夹
    # job_directory = 'crawls/anikore_job_v7_smart_resume'

    process = CrawlerProcess(settings={
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

        'DOWNLOAD_DELAY': 0.8,
        'RANDOMIZE_DOWNLOAD_DELAY': True,
        'CONCURRENT_REQUESTS': 16,
        'COOKIES_ENABLED': False,

        'RETRY_ENABLED': True,
        'RETRY_TIMES': 10,
        'RETRY_HTTP_CODES': [500, 502, 503, 504, 522, 524, 408, 429, 403],

        # 禁用 JOBDIR，依靠代码逻辑里的 jsonl 读取来实现断点续传
        # 'JOBDIR': job_directory,

        'FEEDS': {
            'anikore_reviews_stats.jsonl': {
                'format': 'jsonlines',
                'encoding': 'utf8',
                'overwrite': False  # 追加模式
            }
        },
        'LOG_LEVEL': 'INFO',
        'ROBOTSTXT_OBEY': False
    })

    print("启动无 JOBDIR 模式抓取...")
    print("程序将自动读取 jsonl 文件，跳过已抓取的 ID。")
    process.crawl(AnikoreSpider)
    process.start()