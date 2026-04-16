import csv
import os

# 配置输入和输出
INPUT_FILE = 'BGM&MAL.csv'  # 你的漫画数据表
OUTPUT_DIR = 'data'
OUTPUT_FILE = os.path.join(OUTPUT_DIR, 'anime_remap.csv')  # 输出必须叫这个名字，虽然它存的是漫画


def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    print(f"正在读取: {INPUT_FILE}...")

    try:
        with open(INPUT_FILE, 'r', encoding='utf-8-sig') as f_in, \
                open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f_out:

            # 使用 DictReader 读取，以支持你的列名 (id, name, name_cn...)
            # delimiter='\t' 如果你的CSV是用制表符分隔的（看你粘贴的格式像TSV），请加上这个参数
            # 这里默认假设是逗号分隔。如果是Excel复制出来的，可能是制表符分隔。
            reader = csv.DictReader(f_in)

            # 检查列名
            if 'bgm_id' not in reader.fieldnames:
                # 尝试检测是否是制表符分隔
                f_in.seek(0)
                reader = csv.DictReader(f_in, delimiter='\t')
                if 'bgm_id' not in reader.fieldnames:
                    print("Error: 找不到 'bgm_id' 列，请检查CSV格式！")
                    return

            writer = csv.writer(f_out)
            # 写入 Go 程序要求的标准表头
            writer.writerow(['project_id', 'original_id'])

            count = 0
            for row in reader:
                original_id = row['bgm_id'].strip()
                if original_id.isdigit():
                    # project_id 从 0 开始递增
                    writer.writerow([count, original_id])
                    count += 1

            print(f"成功转换 {count} 条漫画数据！")
            print(f"文件已保存至: {OUTPUT_FILE}")
            print("请运行 Go 爬虫，它将根据此列表抓取漫画评价。")

    except FileNotFoundError:
        print(f"找不到文件 {INPUT_FILE}，请确保文件名正确。")


if __name__ == '__main__':
    main()