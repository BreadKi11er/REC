import pandas as pd

# 读取数据
df = pd.read_json('anikore_reviews_full.jsonl', lines=True)

# 1. 计算每个动画实际抓取到的评论数
actual_counts = df.groupby('anime_id').size().reset_index(name='actual_review_count')

# 2. 看看谁的评论最多（验证热门番）
print("评论数最多的动画 Top 5：")
print(actual_counts.sort_values('actual_review_count', ascending=False).head(5))

# 3. 看看整体分布
print("\n数据分布概览：")
print(actual_counts.describe())

# 4. 如果你想把这个统计结果保存下来
# actual_counts.to_csv('anime_review_counts.csv', index=False)