import csv
import os
import re
import unicodedata
from tqdm import tqdm
from collections import defaultdict

# ================= 配置区域 =================
INPUT_CSV = "bangumi_manga_dataset_v5.csv"
OUTPUT_CSV = "bangumi_manga_final_v8.csv"

# 1. 剔除关键词
EXCLUDE_TAGS = ["轻小说", "小说", "画集", "绘本", "公式书", "写真", "设定集", "同人", "导读"]

# 2. 初筛阈值 (保留原有的宽泛过滤，减少计算量)
# 这里指 总互动数 (收藏+想读等)，作为第一道粗筛
MIN_INTERACTIONS_THRESHOLD = 20

# 3. 【新增】核心评分人数阈值
# 这是你要求的: vote_count 必须 >= 15
MIN_VOTE_COUNT = 15

# 4. 后缀清洗正则 (用于指纹归一化)
PATTERNS = [
    r'\(\d+\)$',  # (1)
    r'vol\.?\d+$',  # vol.1
    r'\d+$',  # 纯数字
    r'\(?第\d+[巻卷期]\)?$',  # 第1卷
    r'-\d+$',  # -1
    r'#\d+$',  # #1
    r'[ivx]+$',  # iv
]
COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in PATTERNS]


# ===========================================

def get_int_safe(row, key):
    try:
        val = row.get(key, '0')
        if not val: return 0
        return int(float(val))
    except:
        return 0


def is_nsfw(row):
    val = row.get('nsfw', '').lower().strip()
    return val == 'true'


def generate_fingerprint(name):
    """生成归一化指纹，用于识别同一系列"""
    if not name: return ""
    clean = unicodedata.normalize('NFKC', name)  # 全角转半角
    clean = clean.lower()
    clean = clean.replace(' ', '').replace('　', '')  # 去空格

    for pattern in COMPILED_PATTERNS:
        new_clean = pattern.sub('', clean)
        if new_clean != clean:
            clean = new_clean
            break
    return clean


def filter_group_and_prune():
    if not os.path.exists(INPUT_CSV):
        print(f"错误：找不到 {INPUT_CSV}")
        return

    print("Step 1: 读取数据并进行指纹分组...")

    grouped_data = defaultdict(list)
    stats = {
        "total": 0,
        "removed_low_vote": 0,  # 统计因 <15 而被删的数量
        "kept_final": 0
    }

    with open(INPUT_CSV, 'r', encoding='utf-8-sig') as f_in:
        reader = csv.DictReader(f_in)
        fieldnames = reader.fieldnames

        for row in tqdm(reader, desc="Grouping"):
            stats["total"] += 1

            # --- 基础过滤 ---
            if is_nsfw(row): continue

            tags = row.get('tags', '')
            if any(k in tags for k in EXCLUDE_TAGS): continue

            # 准备数据
            vote_count = get_int_safe(row, 'vote_count')

            # 计算总互动 (用于辅助排序)
            total_activity = (
                    get_int_safe(row, 'favorites_wish') +
                    get_int_safe(row, 'favorites_done') +
                    get_int_safe(row, 'favorites_doing') +
                    get_int_safe(row, 'favorites_on_hold') +
                    get_int_safe(row, 'favorites_dropped')
            )

            # 粗筛: 如果总互动太低，可能连分组都没必要进 (提高效率)
            if total_activity < MIN_INTERACTIONS_THRESHOLD: continue

            # 存入临时字段
            row['_vote_count'] = vote_count
            row['_total_activity'] = total_activity

            # 生成指纹 (Key)
            name_jp = row.get('name', '').strip()
            name_cn = row.get('name_cn', '').strip()
            key = generate_fingerprint(name_jp) if name_jp else generate_fingerprint(name_cn)

            if key:
                grouped_data[key].append(row)

    print(f"分组完成。正在择优并执行 Vote Count >= {MIN_VOTE_COUNT} 筛选...")

    final_rows = []

    for key, group in tqdm(grouped_data.items(), desc="Filtering"):
        if not group: continue

        # --- 择优逻辑 ---
        # 组内排序：vote_count 最高的排第一 (通常是系列总条目)
        group.sort(key=lambda x: (x['_vote_count'], x['_total_activity'], -int(x['id'])), reverse=True)

        winner = group[0]

        # --- 【新增】 最终门槛筛选 ---
        # 即使它是这个系列里最强的，如果它的 vote_count 依然少于 15，则剔除整个系列
        if winner['_vote_count'] < MIN_VOTE_COUNT:
            stats["removed_low_vote"] += 1
            continue

        # 清理辅助字段并保留
        del winner['_vote_count']
        del winner['_total_activity']
        final_rows.append(winner)

    # 最终输出排序 (按 vote_count 降序)
    final_rows.sort(key=lambda x: get_int_safe(x, 'vote_count'), reverse=True)

    print("Step 3: 写入文件...")
    with open(OUTPUT_CSV, 'w', encoding='utf-8-sig', newline='') as f_out:
        writer = csv.DictWriter(f_out, fieldnames=fieldnames)
        writer.writeheader()
        for row in final_rows:
            writer.writerow(row)
            stats["kept_final"] += 1

    print("\n" + "=" * 40)
    print("【处理完成 (v8 Final)】")
    print(f"原始处理总数: {stats['total']}")
    print(f"因 Vote Count < {MIN_VOTE_COUNT} 剔除的系列数: {stats['removed_low_vote']}")
    print("-" * 20)
    print(f"最终保留有效系列: {stats['kept_final']}")
    print(f"文件保存至: {OUTPUT_CSV}")
    print("=" * 40)


if __name__ == "__main__":
    filter_group_and_prune()