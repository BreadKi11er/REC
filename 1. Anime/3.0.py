import csv
import re
import os

# 1. 配置输入和输出文件名
INPUT_FILE = 'my_data.csv'  # 你的原始数据文件
OUTPUT_DIR = 'data'  # 输出目录
OUTPUT_FILE = os.path.join(OUTPUT_DIR, 'anime_remap.csv')  # 目标文件

# 2. 正则表达式：用于从 URL 中提取数字 ID
# 匹配 /subject/ 后面跟着的数字
id_pattern = re.compile(r'/subject/(\d+)')


def main():
    # 确保 data 目录存在
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Created directory: {OUTPUT_DIR}")

    print(f"Reading from: {INPUT_FILE}...")

    valid_count = 0

    try:
        with open(INPUT_FILE, 'r', encoding='utf-8-sig') as f_in, \
                open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f_out:

            # 使用 DictReader 读取，自动处理列名
            reader = csv.DictReader(f_in)

            # 检查列名是否正确
            if 'bangumi_url' not in reader.fieldnames:
                print("Error: 输入文件中找不到 'bangumi_url' 列！请检查表头。")
                return

            # 初始化写入器
            writer = csv.writer(f_out)
            # 写入 Go 程序要求的标准表头
            writer.writerow(['project_id', 'original_id'])

            # 开始转换
            # project_id 从 0 开始递增（符合矩阵计算习惯）
            project_id = 0

            for row in reader:
                url = row['bangumi_url'].strip()
                if not url:
                    continue

                # 提取 ID
                match = id_pattern.search(url)
                if match:
                    subject_id = match.group(1)

                    # 写入一行：内部ID, BangumiID
                    writer.writerow([project_id, subject_id])

                    project_id += 1
                    valid_count += 1
                else:
                    print(f"Warning: 无法解析 URL: {url}")

        print("-" * 30)
        print(f"转换成功！")
        print(f"共提取有效条目: {valid_count} 条")
        print(f"文件已保存至: {OUTPUT_FILE}")
        print("-" * 30)

    except FileNotFoundError:
        print(f"Error: 找不到文件 {INPUT_FILE}，请确认文件名正确。")


if __name__ == '__main__':
    main()