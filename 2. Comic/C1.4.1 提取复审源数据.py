import csv
import os
from tqdm import tqdm

# ================= 配置区域 =================
FILE_REVIEW_NEEDED = "merged_manga_v15_Review_Needed.csv"  # 刚才生成的复审名单
FILE_ORIGINAL_BGM = "bangumi_manga_final_v8.csv"  # 原始的 BGM V8 数据
OUTPUT_FILE = "bangumi_manga_v8_for_review.csv"  # 提取出来的二次匹配专用源文件


# ===========================================

def extract_review_source():
    if not os.path.exists(FILE_REVIEW_NEEDED):
        print(f"❌ 找不到复审文件: {FILE_REVIEW_NEEDED}")
        return
    if not os.path.exists(FILE_ORIGINAL_BGM):
        print(f"❌ 找不到原始 BGM 文件: {FILE_ORIGINAL_BGM}")
        return

    print("Step 1: 正在读取需要复审的 BGM ID 列表...")
    review_ids = set()
    with open(FILE_REVIEW_NEEDED, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            bgm_id = row.get('bgm_id')
            if bgm_id:
                review_ids.add(bgm_id.strip())

    print(f"🔍 成功提取到 {len(review_ids)} 个需要复审的 ID。")

    print(f"\nStep 2: 正在从 {FILE_ORIGINAL_BGM} 中打捞原始数据...")

    with open(FILE_ORIGINAL_BGM, 'r', encoding='utf-8-sig') as f_in, \
            open(OUTPUT_FILE, 'w', encoding='utf-8-sig', newline='') as f_out:

        reader = csv.DictReader(f_in)
        writer = csv.DictWriter(f_out, fieldnames=reader.fieldnames)
        writer.writeheader()

        stats = {"total_scanned": 0, "extracted": 0}

        for row in tqdm(reader, desc="Extracting"):
            stats["total_scanned"] += 1
            # 注意：v8 表里的列名叫 'id'，而复审表里叫 'bgm_id'
            current_id = str(row.get('id', '')).strip()

            if current_id in review_ids:
                writer.writerow(row)
                stats["extracted"] += 1

    print("\n" + "=" * 40)
    print("【打捞提取完成】")
    print(f"扫描原始数据: {stats['total_scanned']} 条")
    print(f"✅ 成功提取并写入: {stats['extracted']} 条")
    print(f"输出文件: {OUTPUT_FILE}")
    print("=" * 40)
    print("你可以直接使用这个新文件去和未清洗的 MAL 数据库进行第二次碰撞了！")


if __name__ == "__main__":
    extract_review_source()