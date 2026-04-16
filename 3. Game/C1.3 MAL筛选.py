import csv
import os
from tqdm import tqdm

# ================= 配置区域 =================
# 输入文件名 (请修改为你下载的实际文件名)
INPUT_FILE = "manga_entries.csv"
# 输出文件名
OUTPUT_FILE = "mal_manga_cleaned.csv"

# 保留的漫画类型
# 注意：严格按照 prompt 要求，只保留 Manga 和 Manhwa
# 如果你也需要 Manhua (国漫)，请手动把 "Manhua" 加进去
ALLOWED_TYPES = ["Manga", "Manhwa"]


# ===========================================

def clean_mal_data():
    if not os.path.exists(INPUT_FILE):
        print(f"错误：找不到输入文件 {INPUT_FILE}。请确认文件路径。")
        return

    print(f"正在读取并清洗 {INPUT_FILE} ...")

    stats = {
        "total": 0,
        "removed_type": 0,  # 因类型不符删除
        "removed_zero_data": 0,  # 因数据为0删除
        "kept": 0
    }

    # 读取文件 (utf-8)
    # 写入文件 (utf-8-sig, 带BOM防止乱码)
    with open(INPUT_FILE, 'r', encoding='utf-8', errors='replace') as f_in, \
            open(OUTPUT_FILE, 'w', encoding='utf-8-sig', newline='') as f_out:

        reader = csv.DictReader(f_in)

        # 检查表头是否存在
        if not reader.fieldnames:
            print("错误：CSV 文件似乎为空或表头损坏。")
            return

        # 准备输出 writer
        writer = csv.DictWriter(f_out, fieldnames=reader.fieldnames)
        writer.writeheader()

        for row in tqdm(reader, desc="Cleaning MAL Data"):
            stats["total"] += 1

            # --- 规则 1: 类型筛选 (Item Type) ---
            # 获取 item_type 并去除首尾空格
            item_type = row.get('item_type', '').strip()

            # 如果 item_type 不在允许列表中，删除
            if item_type not in ALLOWED_TYPES:
                stats["removed_type"] += 1
                continue

            # --- 规则 2: 数据为0筛选 (Favorited & Scored_by) ---
            try:
                # 安全转换为整数，处理可能为空的情况
                favorited = int(float(row.get('favorited', 0) or 0))
                scored_by = int(float(row.get('scored_by', 0) or 0))
            except ValueError:
                # 如果转换失败（比如数据坏了），视为无效行删除
                stats["removed_zero_data"] += 1
                continue

            # 只要有一个为 0，就删除
            if favorited == 0 or scored_by == 0:
                stats["removed_zero_data"] += 1
                continue

            # --- 通过筛选，写入文件 ---
            writer.writerow(row)
            stats["kept"] += 1

    print("\n" + "=" * 40)
    print("【MAL 数据清洗报告】")
    print(f"原始数据总数: {stats['total']}")
    print("-" * 20)
    print(f"[-] 剔除类型 (非 Manga/Manhwa): {stats['removed_type']}")
    print(f"[-] 剔除无效数据 (Fav/Score=0): {stats['removed_zero_data']}")
    print("-" * 20)
    print(f"[+] 最终保留: {stats['kept']}")
    print(f"文件保存至: {OUTPUT_FILE}")
    print("=" * 40)


if __name__ == "__main__":
    clean_mal_data()