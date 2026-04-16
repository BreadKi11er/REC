import pandas as pd

# 1. 读取原始 CSV (所有目标)
# 请确保文件名和列名正确
df_source = pd.read_csv('anikore_data.csv')
if 'anikore_url' in df_source.columns:
    col_name = 'anikore_url'
else:
    col_name = 'url' # 根据你的实际列名调整

# 提取原始数据中的 ID (假设 URL 格式是 .../anime/123/ )
df_source['anime_id'] = df_source[col_name].str.extract(r'/anime/(\d+)').astype(float)
all_ids = set(df_source['anime_id'].dropna().astype(int))

# 2. 读取抓取结果 (已抓到的)
df_scraped = pd.read_json('anikore_reviews_output.jsonl', lines=True)
scraped_ids = set(df_scraped['anime_id'].unique())

# 3. 计算差集 (漏掉的)
missing_ids = all_ids - scraped_ids
print(f"原始目标: {len(all_ids)}")
print(f"成功抓取: {len(scraped_ids)}")
print(f"未抓取到: {len(missing_ids)}")

print("-" * 30)
print("【随机抽查 5 个未抓取的 URL，请手动点击检查】")
print("如果打开页面发现确实没有评论，说明爬虫正常；")
print("如果打开页面发现有大量评论，说明爬虫漏抓了。")
print("-" * 30)

# 从原始数据中找到这些丢失 ID 对应的 URL
missing_rows = df_source[df_source['anime_id'].isin(missing_ids)]
for url in missing_rows[col_name].sample(5).values:
    print(url)