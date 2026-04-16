import csv
import os
import re
import unicodedata
import ast
import difflib
import pykakasi
from tqdm import tqdm

# ================= 配置区域 =================
FILE_BGM = "bangumi_manga_final_v8.csv"
FILE_MAL = "mal_manga_cleaned.csv"

# [新增] 双路输出文件配置
OUTPUT_FILE_HIGH = "merged_manga_v15_High_Confidence.csv"  # 仅保留 L1/L2 且有 Link 的完美匹配
OUTPUT_FILE_REVIEW = "merged_manga_v15_Review_Needed.csv"  # L3-L7、未匹配、缺 Link 的全部去这里

# 阈值配置 (核心修正)
MIN_KEY_LENGTH = 2
MIN_SUBSTRING_LENGTH_CJK = 2  # 中日文的包含匹配最低门槛
MIN_SUBSTRING_LENGTH_ENG = 8  # 纯英文的包含匹配最低门槛
FUZZY_THRESHOLD = 0.85

# 噪音正则 (深度清洗)
NOISE_PATTERNS = [
    r'完全版', r'文庫版', r'新装版', r'愛蔵版', r'廉価版',
    r'Part\d+', r'Part\s+\d+',
    r'The Best', r'全巻',
    r'〈.*?〉',  # <--- 专杀 MAL 的注音文字 (如：〈モブ〉)
    r'《.*?》',  # <--- 去除双尖括号内的副标题/注音
    r'\(.*?\)',  # <--- 去除所有英文半角括号内内容
    r'（.*?）',  # <--- 去除所有中文/日文全角括号内内容
    r'〜.*?〜',  # <--- 去除波浪号副标题
    r'~.*?~',  # <--- 同上
    r'『.*?』', r'「.*?」',
    r'【.*?】'
]

# 单行本剔除正则 (支持中文数字)
SINGLE_VOL_PATTERNS = [
    r'\(\d+\)$',
    r'\([一二三四五六七八九十百千万零]+\)$',
    r'vol\.?\s*\d+$',
    r'\(?第\s*\d+\s*[巻卷期]\)?$',
    r'-\d+$',
    r'#\d+$'
]
COMPILED_SINGLE_VOL = [re.compile(p, re.IGNORECASE) for p in SINGLE_VOL_PATTERNS]

# ===========================================

# 初始化
kks = pykakasi.kakasi()
convert = kks.convert


def to_romaji(text):
    if not text: return ""
    try:
        result = convert(text)
        return "".join([item['hepburn'] for item in result])
    except:
        return ""


def is_cjk(text):
    """判断字符串是否包含中日韩汉字或假名"""
    if not text: return False
    return any('\u4e00' <= c <= '\u9fff' or '\u3040' <= c <= '\u30ff' for c in text)


def is_single_volume(row):
    """根据 Tags 和 标题 判断是否为单行本/分卷"""
    tags = row.get('tags', '')
    if any(k in tags for k in ['单行本', '單卷', '漫画分卷']):
        return True

    name_jp = row.get('name', '').strip()
    name_cn = row.get('name_cn', '').strip()

    for pattern in COMPILED_SINGLE_VOL:
        if name_jp and pattern.search(name_jp): return True
        if name_cn and pattern.search(name_cn): return True

    return False


def has_valid_link(row_dict):
    """[新增] 探测字典中是否包含有效的 MAL URL"""
    for k, v in row_dict.items():
        if v and isinstance(v, str) and ('myanimelist.net' in v or 'http' in v):
            return True
    return False


def normalize_key(text):
    if not text: return None
    clean = unicodedata.normalize('NFKC', str(text)).lower()
    clean = clean.replace('×', 'x').replace('✖', 'x').replace('＊', 'x')
    clean = clean.replace('＆', 'and').replace('&', 'and')
    clean = clean.replace(' ', '').replace('　', '')
    clean = re.sub(r'[^\w]', '', clean)
    if len(clean) < MIN_KEY_LENGTH: return None
    return clean


def remove_noise(text):
    if not text: return text
    clean = text
    for pattern in NOISE_PATTERNS:
        clean = re.sub(pattern, '', clean, flags=re.IGNORECASE)
    return clean


def build_mal_index():
    print(f"正在构建 MAL 全量索引...")
    mal_lookup = {}
    all_mal_keys = []
    mal_headers = []

    with open(FILE_MAL, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        mal_headers = reader.fieldnames
        for row in tqdm(reader, desc="Indexing MAL"):
            try:
                score = float(row.get('scored_by', 0) or 0)
            except:
                score = 0

            names = []
            if row.get('japanese_name'): names.append(row['japanese_name'])
            if row.get('title_name'): names.append(row['title_name'])

            syn_str = row.get('synonymns', '')
            if syn_str and syn_str != '[]':
                try:
                    for syn in ast.literal_eval(syn_str): names.append(syn)
                except:
                    pass

            for name in names:
                key = normalize_key(name)
                if not key: continue

                if key not in mal_lookup:
                    mal_lookup[key] = row
                    all_mal_keys.append(key)
                else:
                    if score > float(mal_lookup[key].get('scored_by', 0) or 0):
                        mal_lookup[key] = row

    all_mal_keys = list(set([k for k in all_mal_keys if k]))
    return mal_lookup, all_mal_keys, mal_headers


def merge_datasets():
    if not os.path.exists(FILE_BGM): return

    mal_lookup, all_mal_keys, raw_mal_headers = build_mal_index()

    print(f"正在全量合并 (双路分流隔离模式)...")

    # 同时打开两个输出文件
    with open(FILE_BGM, 'r', encoding='utf-8-sig') as f_bgm, \
            open(OUTPUT_FILE_HIGH, 'w', encoding='utf-8-sig', newline='') as f_out_high, \
            open(OUTPUT_FILE_REVIEW, 'w', encoding='utf-8-sig', newline='') as f_out_review:

        bgm_reader = csv.DictReader(f_bgm)
        raw_bgm_headers = bgm_reader.fieldnames

        # --- Header 构建 ---
        bgm_header_map = {h: f"bgm_{h}" for h in raw_bgm_headers}
        bgm_header_map.update(
            {'id': 'bgm_id', 'name': 'bgm_title_jp', 'name_cn': 'bgm_title_cn', 'score_val': 'bgm_score',
             'vote_count': 'bgm_vote_count'})

        mal_header_map = {h: f"mal_{h}" for h in raw_mal_headers}
        mal_header_map.update(
            {'mal_id': 'mal_id', 'title_name': 'mal_title_en', 'japanese_name': 'mal_title_jp', 'score': 'mal_score',
             'scored_by': 'mal_vote_count'})

        final_headers = ['match_method', 'match_confidence', 'bgm_id', 'mal_id', 'bgm_title_jp', 'bgm_title_cn',
                         'mal_title_en', 'mal_title_jp', 'bgm_score', 'bgm_vote_count', 'mal_score', 'mal_vote_count']

        ordered = set(final_headers)
        for h in raw_bgm_headers:
            if bgm_header_map[h] not in ordered: final_headers.append(bgm_header_map[h])
        for h in raw_mal_headers:
            if mal_header_map[h] not in ordered: final_headers.append(mal_header_map[h])

        # 初始化双路 Writer
        writer_high = csv.DictWriter(f_out_high, fieldnames=final_headers)
        writer_high.writeheader()

        writer_review = csv.DictWriter(f_out_review, fieldnames=final_headers)
        writer_review.writeheader()

        stats = {
            "total_processed": 0, "skipped_single_vol": 0,
            "high_conf": 0, "review_needed": 0, "unmatched": 0
        }

        for bgm_row in tqdm(bgm_reader, desc="Merging"):
            stats["total_processed"] += 1

            if is_single_volume(bgm_row):
                stats["skipped_single_vol"] += 1
                continue

            new_row = {bgm_header_map.get(k, k): v for k, v in bgm_row.items() if bgm_header_map.get(k)}

            name_jp = bgm_row.get('name', '')
            name_cn = bgm_row.get('name_cn', '')
            match_row = None
            method = ""
            conf = ""

            key_jp = normalize_key(name_jp)
            key_cn = normalize_key(name_cn)

            # ================= 匹配流水线 (Waterfall) =================
            if not match_row:
                if key_jp and key_jp in mal_lookup:
                    match_row = mal_lookup[key_jp];
                    method = "L1_Direct_JP"
                elif key_cn and key_cn in mal_lookup:
                    match_row = mal_lookup[key_cn];
                    method = "L1_Direct_CN"

            if not match_row and name_jp:
                gen_romaji = to_romaji(name_jp)
                key_romaji = normalize_key(gen_romaji)
                if key_romaji and key_romaji in mal_lookup:
                    match_row = mal_lookup[key_romaji];
                    method = "L2_Romaji"

            if not match_row and name_jp:
                clean_name = remove_noise(name_jp)
                if clean_name != name_jp:
                    key_clean = normalize_key(clean_name)
                    if key_clean and key_clean in mal_lookup:
                        match_row = mal_lookup[key_clean];
                        method = "L3_Noise_Direct"

            if not match_row and key_jp:
                bgm_min_len = MIN_SUBSTRING_LENGTH_CJK if is_cjk(key_jp) else MIN_SUBSTRING_LENGTH_ENG
                if len(key_jp) >= bgm_min_len:
                    candidates = [mal_k for mal_k in all_mal_keys if key_jp in mal_k]
                    if candidates:
                        candidates.sort(key=lambda x: (not x.startswith(key_jp), len(x)))
                        match_row = mal_lookup[candidates[0]];
                        method = "L4_Fwd_Contain";
                        conf = "subset"

            if not match_row and key_jp:
                candidates_rev = []
                for mal_k in all_mal_keys:
                    mal_min_len = MIN_SUBSTRING_LENGTH_CJK if is_cjk(mal_k) else MIN_SUBSTRING_LENGTH_ENG
                    if len(mal_k) >= mal_min_len and mal_k in key_jp:
                        candidates_rev.append(mal_k)
                if candidates_rev:
                    candidates_rev.sort(key=lambda x: len(x), reverse=True)
                    match_row = mal_lookup[candidates_rev[0]];
                    method = "L5_Rev_Contain";
                    conf = "superset"

            if not match_row and name_jp:
                clean_name = remove_noise(name_jp)
                if clean_name != name_jp:
                    key_clean = normalize_key(clean_name)
                    if key_clean:
                        bgm_min_len = MIN_SUBSTRING_LENGTH_CJK if is_cjk(key_clean) else MIN_SUBSTRING_LENGTH_ENG
                        if len(key_clean) >= bgm_min_len:
                            candidates = [k for k in all_mal_keys if key_clean in k]
                            if candidates:
                                candidates.sort(key=lambda x: (not x.startswith(key_clean), len(x)))
                                match_row = mal_lookup[candidates[0]];
                                method = "L6_Clean_Fwd_Contain";
                                conf = "subset"

            if not match_row and key_jp:
                actual_threshold = FUZZY_THRESHOLD
                if len(key_jp) <= 4: actual_threshold = 0.98  # 超短标题免疫机制
                matches = difflib.get_close_matches(key_jp, all_mal_keys, n=1, cutoff=actual_threshold)
                if matches:
                    match_row = mal_lookup[matches[0]];
                    method = "L7_Fuzzy";
                    conf = f"{difflib.SequenceMatcher(None, key_jp, matches[0]).ratio():.2f}"

            # ================= 写入分流逻辑 =================
            if match_row:
                new_row['match_method'] = method
                new_row['match_confidence'] = conf
                for k, v in match_row.items():
                    if mal_header_map.get(k): new_row[mal_header_map[k]] = v

                # 判断是否高频高优匹配且存在合法链接
                is_high_tier = method in ["L1_Direct_JP", "L1_Direct_CN", "L2_Romaji"]
                has_link = has_valid_link(match_row)

                if is_high_tier and has_link:
                    writer_high.writerow(new_row)
                    stats["high_conf"] += 1
                else:
                    writer_review.writerow(new_row)
                    stats["review_needed"] += 1
            else:
                # 彻底未匹配的条目
                new_row['match_method'] = "Unmatched"
                new_row['match_confidence'] = ""
                writer_review.writerow(new_row)
                stats["unmatched"] += 1
                stats["review_needed"] += 1

    print("\n" + "=" * 50)
    print("【双路分流隔离完成】")
    print(f"BGM 原始总数: {stats['total_processed']}")
    print(f"[-] 剔除单行本: {stats['skipped_single_vol']}")
    valid_total = stats['total_processed'] - stats['skipped_single_vol']
    print("-" * 30)
    print(f"✅ 高优完美匹配 (L1/L2 + Link): {stats['high_conf']}")
    print(f"   -> 已存入: {OUTPUT_FILE_HIGH}")
    print(f"⚠️ 隔离复审数据 (L3~L7/未匹配/无Link): {stats['review_needed']}")
    print(f"   (其中完全未匹配: {stats['unmatched']})")
    print(f"   -> 已存入: {OUTPUT_FILE_REVIEW}")
    print("=" * 50)


if __name__ == "__main__":
    merge_datasets()