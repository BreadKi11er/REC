import pandas as pd
import tkinter as tk
from tkinter import filedialog
import os


def select_file(title):
    root = tk.Tk()
    root.withdraw()
    file_path = filedialog.askopenfilename(title=title, filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")])
    return file_path


def normalize_text(text):
    """
    标准化字符串：转为字符串 -> 去除首尾空格 -> 转小写。
    用于忽略大小写和空格差异的匹配。
    """
    if pd.isna(text) or text == "":
        return None
    return str(text).strip().lower()


def main():
    print("=== 步骤 1: 选择文件 ===")

    # 1. 读取基础文件 (刚才合并好的文件)
    base_path = select_file("请选择文件 1: 基础数据文件 (含有 Chinese_tile, title)")
    if not base_path:
        print("未选择文件，退出。")
        return
    # 注意：如果文件中含有中文，通常需要 utf-8-sig 或 gbk，这里默认尝试 utf-8-sig
    try:
        df_base = pd.read_csv(base_path, encoding='utf-8-sig')
    except UnicodeDecodeError:
        df_base = pd.read_csv(base_path, encoding='gbk')
    print(f"已加载基础文件，共 {len(df_base)} 行。")

    # 2. 读取排行文件
    rank_path = select_file("请选择文件 2: 排行数据文件 (含有 BGM加权评分, 中文名[CN] 等)")
    if not rank_path:
        print("未选择文件，退出。")
        return
    try:
        df_rank = pd.read_csv(rank_path, encoding='utf-8-sig')
    except UnicodeDecodeError:
        df_rank = pd.read_csv(rank_path, encoding='gbk')
    print(f"已加载排行文件，共 {len(df_rank)} 行。")

    print("\n=== 步骤 2: 建立匹配索引 (这可能需要几秒钟) ===")

    # 建立查找字典： Key = 标准化后的名称, Value = 排行文件中的行索引(index)
    # 我们使用字典来实现 O(1) 的快速查找，而不是双重循环 O(N*M)
    name_to_index_map = {}

    # 我们需要匹配的排行文件列名
    col_cn = '中文名[CN]'
    col_en = '英文名[EN]'
    col_jp = '罗马音[JPTR]'

    # 检查列名是否存在，防止报错
    rank_columns = df_rank.columns.tolist()
    if col_cn not in rank_columns:
        print(f"警告：排行文件中未找到列 '{col_cn}'")
    if col_en not in rank_columns:
        print(f"警告：排行文件中未找到列 '{col_en}'")

    # 遍历排行文件，填充字典
    for idx, row in df_rank.iterrows():
        # 添加中文名到索引
        if col_cn in row:
            clean_cn = normalize_text(row[col_cn])
            if clean_cn:
                name_to_index_map[clean_cn] = idx

        # 添加英文名到索引
        if col_en in row:
            clean_en = normalize_text(row[col_en])
            if clean_en:
                name_to_index_map[clean_en] = idx

        # 添加罗马音到索引
        if col_jp in row:
            clean_jp = normalize_text(row[col_jp])
            if clean_jp:
                name_to_index_map[clean_jp] = idx

    print("=== 步骤 3: 开始比对合并 ===")

    # 创建一个列表来存储匹配到的索引
    # 如果没匹配到，存为 NaN
    match_indices = []

    # 基础文件中的关键列名 (根据你的描述)
    # 注意处理可能的拼写错误，你提到了 Chinese_tile 或 Chinede_title
    # 这里我们优先尝试读取真实的列名
    base_col_cn = 'Chinese_tile'
    base_col_title = 'title'

    # 容错：检查所有的列名，看是否有拼写错误的 'Chinese_tile' 变体
    # 如果你的csv里确实是 "Chinede_title"，代码会自动适应
    for col in df_base.columns:
        if 'hines' in col or 'hined' in col:  # 模糊匹配 Chinese / Chinede
            if 'title' in col or 'tile' in col:
                base_col_cn = col
                break

    print(f"正在使用基础文件列名: 中文='{base_col_cn}', 英文/罗马='{base_col_title}'")

    match_count = 0

    for idx, row in df_base.iterrows():
        found_index = None

        # 1. 尝试匹配中文名
        target_cn = normalize_text(row.get(base_col_cn))
        if target_cn and target_cn in name_to_index_map:
            found_index = name_to_index_map[target_cn]

        # 2. 如果没匹配到，尝试匹配英文名/罗马音 (对应 title 列)
        if found_index is None:
            target_title = normalize_text(row.get(base_col_title))
            if target_title and target_title in name_to_index_map:
                found_index = name_to_index_map[target_title]

        match_indices.append(found_index)
        if found_index is not None:
            match_count += 1

    print(f"匹配完成！共成功匹配 {match_count} 条数据。")

    # === 步骤 4: 拼接数据 ===
    # 我们有了每一行对应的 rank_index，现在可以将数据 merge 进去

    # 提取出匹配到的排行数据
    # df_rank.iloc[match_indices] 会根据索引列表提取数据
    # reset_index(drop=True) 确保索引重置，以便与 df_base 横向拼接

    # 过滤掉 None，只取有效行，但要保持和 df_base 的长度一致有点麻烦
    # 更简单的方法：创建一个临时列 'temp_join_id'

    df_base['__temp_match_index'] = match_indices

    # merge: 左连接
    # left_on 是基础文件里刚生成的索引号，right_index 是排行文件的原始索引
    merged_df = df_base.merge(
        df_rank,
        how='left',
        left_on='__temp_match_index',
        right_index=True,
        suffixes=('', '_ranking')  # 如果有重名列，排行文件的列会加上后缀
    )

    # 删除临时辅助列
    merged_df.drop(columns=['__temp_match_index'], inplace=True)

    # === 步骤 5: 保存 ===
    save_path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv")],
        title="保存最终合并文件"
    )

    if save_path:
        merged_df.to_csv(save_path, index=False, encoding='utf-8-sig')
        print(f"文件已保存至: {save_path}")


if __name__ == "__main__":
    main()