import pandas as pd
import os

file_path = 'anikore_reviews_full.jsonl'

if not os.path.exists(file_path):
    print("【错误】找不到结果文件，可能之前的运行没有生成数据。")
else:
    # 尝试读取数据
    try:
        print("正在读取数据，请稍候...")
        df = pd.read_json(file_path, lines=True)

        # 1. 基础统计
        review_count = len(df)
        anime_count = df['anime_id'].nunique()
        user_count = df['user_id'].nunique()

        print("-" * 30)
        print(f"【抓取结果统计】")
        print(f"总评论数 (行数): {review_count}")
        print(f"覆盖动画数 (anime_id): {anime_count} / 5818")
        print(f"独立用户数 (user_id): {user_count}")
        print("-" * 30)

        # 2. 检查是否有动画完全没抓到
        # 如果你有原始 CSV，可以对比一下
        # original_df = pd.read_csv('anikore_data.csv')
        # ...

        if review_count == 0:
            print("警告：文件中没有数据！可能之前的抓取全都被判定为已访问但未提取数据。")
            print("建议删除 crawls 文件夹后重试。")
        else:
            print("数据看起来很健康！可以直接用于毕设分析了。")
            print(df.head(2))  # 打印前两行看看

    except ValueError:
        print("文件格式错误或为空，无法读取。")
    except Exception as e:
        print(f"读取出错: {e}")