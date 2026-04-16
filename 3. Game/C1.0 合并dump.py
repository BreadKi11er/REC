import json
import csv
import os
import re
from tqdm import tqdm

# ================= 配置区域 =================
DATA_DIR = "E:\【资料】\毕设\Main\備用data\Comic\BGM漫画条目\dump-2026-01-13.210312Z"
FILE_SUBJECT = os.path.join(DATA_DIR, "subject.jsonlines")
FILE_SUBJECT_PERSONS = os.path.join(DATA_DIR, "subject-persons.jsonlines")
FILE_PERSON = os.path.join(DATA_DIR, "person.jsonlines")
OUTPUT_CSV = "bangumi_manga_dataset_v5.csv"

# 目标类型: 1=书籍/漫画
TARGET_TYPE = 1


# ===========================================

def load_person_map():
    """加载人物 ID -> 名字"""
    person_map = {}
    if not os.path.exists(FILE_PERSON):
        return person_map

    print("Step 1: 加载人物库 (Person)...")
    with open(FILE_PERSON, 'r', encoding='utf-8') as f:
        for line in tqdm(f):
            try:
                item = json.loads(line)
                p_id = item.get('id')
                name = item.get('name_cn') or item.get('name')
                if p_id and name:
                    person_map[p_id] = name
            except:
                continue
    return person_map


def load_subject_author_relation(person_map):
    """加载 漫画 ID -> 作者名字"""
    subject_authors = {}
    if not os.path.exists(FILE_SUBJECT_PERSONS):
        return subject_authors

    print("Step 2: 建立条目-作者关联...")
    with open(FILE_SUBJECT_PERSONS, 'r', encoding='utf-8') as f:
        for line in tqdm(f):
            try:
                rel = json.loads(line)
                sub_id = rel.get('subject_id')
                per_id = rel.get('person_id')
                if per_id in person_map:
                    if sub_id not in subject_authors:
                        subject_authors[sub_id] = []
                    name = person_map[per_id]
                    if name not in subject_authors[sub_id]:
                        subject_authors[sub_id].append(name)
            except:
                continue
    return {k: ", ".join(v[:6]) for k, v in subject_authors.items()}


def parse_infobox(infobox_str):
    """解析 Infobox 提取 ISBN 和 出版社"""
    isbn = ""
    publisher = ""
    if not infobox_str: return isbn, publisher

    # 匹配 ISBN
    isbn_match = re.search(r'\|\s*ISBN\s*=\s*(.*?)(?=\||$|\n)', infobox_str, re.IGNORECASE)
    if isbn_match: isbn = isbn_match.group(1).strip()

    # 匹配 出版社
    pub_match = re.search(r'\|\s*(出版社|publisher)\s*=\s*(.*?)(?=\||$|\n)', infobox_str, re.IGNORECASE)
    if pub_match: publisher = pub_match.group(1).strip()

    return isbn, publisher


def process_subjects(subject_authors):
    print("Step 3: 提取数据并修正字段 Key...")

    headers = [
        'id', 'name', 'name_cn', 'type', 'date',
        'rank', 'score_val', 'vote_count',  # 评分相关
        'favorites_wish', 'favorites_done', 'favorites_doing', 'favorites_on_hold', 'favorites_dropped',  # 收藏相关
        'isbn', 'publisher', 'authors', 'tags', 'nsfw', 'summary'
    ]

    with open(FILE_SUBJECT, 'r', encoding='utf-8') as f_in, \
            open(OUTPUT_CSV, 'w', encoding='utf-8-sig', newline='') as f_out:

        writer = csv.DictWriter(f_out, fieldnames=headers)
        writer.writeheader()

        count = 0
        for line in tqdm(f_in):
            try:
                row = json.loads(line)
                if row.get('type') != TARGET_TYPE: continue

                # === 核心修正区 ===

                # 1. 修正评分人数 (Vote Count)
                # score 只是个数字，我们需要从 score_details 字典里求和
                score_val = row.get('score', 0)
                score_details = row.get('score_details', {})

                # 确保 score_details 是字典后再求和
                total_votes = 0
                if isinstance(score_details, dict):
                    # details 里的值可能是字符串或数字，安全起见转 int
                    total_votes = sum(int(v) for v in score_details.values() if v)

                # 2. 修正收藏数 (Favorites)
                # 你的数据里 key 是 'done'，不是 'collect'
                fav_data = row.get('favorite', {})
                if not fav_data: fav_data = {}

                # === 结束修正区 ===

                # 解析其他
                raw_infobox = row.get('infobox', '')
                isbn, publisher = parse_infobox(raw_infobox)

                tags_list = row.get('tags', [])
                tags_str = ""
                if tags_list and isinstance(tags_list, list):
                    if len(tags_list) > 0 and isinstance(tags_list[0], dict):
                        tags_str = ",".join([t.get('name', '') for t in tags_list[:10]])
                    elif isinstance(tags_list[0], str):
                        tags_str = ",".join(tags_list[:10])

                csv_row = {
                    'id': row.get('id'),
                    'name': row.get('name', ''),
                    'name_cn': row.get('name_cn', ''),
                    'type': row.get('type'),
                    'date': row.get('date', ''),
                    'rank': row.get('rank', 0),
                    'score_val': score_val,
                    'vote_count': total_votes,  # 修正后的总人数
                    'favorites_wish': fav_data.get('wish', 0),
                    'favorites_done': fav_data.get('done', 0),  # 修正 Key: done
                    'favorites_doing': fav_data.get('doing', 0),
                    'favorites_on_hold': fav_data.get('on_hold', 0),
                    'favorites_dropped': fav_data.get('dropped', 0),
                    'isbn': isbn,
                    'publisher': publisher,
                    'authors': subject_authors.get(row.get('id'), ''),
                    'tags': tags_str,
                    'nsfw': row.get('nsfw', False),
                    'summary': row.get('summary', '').replace('\n', ' ')[:1000]
                }

                writer.writerow(csv_row)
                count += 1

            except Exception as e:
                continue

    print(f"\n修复完成！有效数据已保存至 {OUTPUT_CSV}")



if __name__ == "__main__":
    p_map = load_person_map()
    s_authors = load_subject_author_relation(p_map)
    process_subjects(s_authors)