import pandas as pd
import tkinter as tk
from tkinter import filedialog
import os
from datetime import datetime


def select_file(title):
    root = tk.Tk()
    root.withdraw()
    file_path = filedialog.askopenfilename(title=title, filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")])
    return file_path


def count_valid_data(row):
    """
    计算一行中有多少个有效数据。
    有效数据的定义：非 None, 非 NaN, 非空字符串, 非 "nan" 字符串
    """
    count = 0
    for val in row:
        if pd.isna(val):
            continue
        s_val = str(val).strip()
        if s_val == "" or s_val.lower() == "nan":
            continue
        count += 1
    return count


def main():
    print("=== 去重工具：保留信息量最多的一行 ===")

    # 1. 选择文件
    file_path = select_file("请选择需要去重的 CSV 文件")
    if not file_path:
        print("未选择文件，程序退出。")
        return

    # 2. 读取文件 (尝试不同编码)
    try:
        df = pd.read_csv(file_path, encoding='utf-8-sig', keep_default_na=False)
    except UnicodeDecodeError:
        print("UTF-8 解码失败，尝试 GBK...")
        try:
            df = pd.read_csv(file_path, encoding='gbk', keep_default_na=False)
        except Exception as e:
            print(f"读取文件失败: {e}")
            return

    total_rows_before = len(df)
    print(f"原始数据行数: {total_rows_before}")

    # 3. 检查关键列
    target_col = 'Chinese_title'
    # 兼容可能的拼写错误
    if target_col not in df.columns:
        if 'Chinese_tile' in df.columns:
            target_col = 'Chinese_tile'
            print(f"提示: 未找到 '{target_col}'，将使用 'Chinese_tile' 作为去重依据。")
        else:
            print(f"错误: 文件中未找到 '{target_col}' 列，无法进行去重。")
            print(f"现有列名: {list(df.columns)}")
            return

    print(f"正在计算每行的数据完整度...")

    # 4. 计算每行的信息量得分
    # axis=1 表示对每一行进行操作
    df['_info_score'] = df.apply(count_valid_data, axis=1)

    # 5. 排序：优先按信息分降序排列，如果分数一样，保留原来的顺序
    print("正在排序并去重...")
    df_sorted = df.sort_values(by='_info_score', ascending=False)

    # 6. 去重
    # subset: 依据哪一列判断重复
    # keep='first': 保留第一次出现的行（因为我们已经按信息量降序排列了，所以第一行就是信息最多的）
    df_cleaned = df_sorted.drop_duplicates(subset=[target_col], keep='first')

    # 移除辅助计算的得分列
    df_cleaned = df_cleaned.drop(columns=['_info_score'])

    # 7. 统计结果
    total_rows_after = len(df_cleaned)
    duplicates_removed = total_rows_before - total_rows_after

    print(f"去重后行数: {total_rows_after}")
    print(f"共删除了 {duplicates_removed} 行重复数据。")

    # 8. 保存文件
    timestamp = datetime.now().strftime("%H%M")
    save_path = os.path.splitext(file_path)[0] + f"_DEDUPED_{timestamp}.csv"

    try:
        df_cleaned.to_csv(save_path, index=False, encoding='utf-8-sig')
        print(f"成功！去重后的文件已保存至: {save_path}")
    except Exception as e:
        print(f"保存文件失败: {e}")


if __name__ == "__main__":
    main()