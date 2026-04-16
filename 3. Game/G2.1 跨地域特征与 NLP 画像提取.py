import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
import jieba
import re
import tkinter as tk
from tkinter import filedialog
import sys
import os


def select_file():
    root = tk.Tk()
    root.withdraw()
    print("📂 请选择合并后的 Steam 原始评论 CSV 文件 (包含 review_text 的那个)...")
    file_path = filedialog.askopenfilename(title="选择数据源", filetypes=[("CSV", "*.csv")])
    if not file_path: sys.exit()
    return file_path


def clean_text(text):
    """清洗文本，去除特殊符号和过短的无意义字符"""
    if not isinstance(text, str): return ""
    # 去除标点符号和数字，只保留汉字和英文字母
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z\s]', ' ', text)
    return text


def extract_keywords(texts, language, top_n=5):
    """使用 TF-IDF 提取游戏的核心评价标签"""
    if len(texts) == 0: return ""

    # 将该游戏的所有评论拼成一个长文本
    combined_text = " ".join(texts)
    combined_text = clean_text(combined_text)

    if language == 'schinese':
        # 中文需要先用 jieba 分词
        words = jieba.lcut(combined_text)
        # 过滤掉单字和无意义的词
        words = [w for w in words if len(w) > 1 and w.strip()]
        corpus = [" ".join(words)]
    else:
        # 英文直接空格分词
        corpus = [combined_text]

    if not corpus[0].strip(): return ""

    try:
        # 停用词库 (可以自己在这个列表里加无意义的常见词)
        stop_words = ['the', 'is', 'and', 'to', 'game', 'it', 'of', 'for', 'in', 'play', 'this', '游戏', '好玩', '一个',
                      '可以', '这个']

        vectorizer = TfidfVectorizer(max_features=top_n, stop_words=stop_words)
        tfidf_matrix = vectorizer.fit_transform(corpus)
        keywords = vectorizer.get_feature_names_out()
        return ", ".join(keywords)
    except Exception:
        return ""


def main():
    file_path = select_file()
    print(f"\n🚀 正在加载 600 万条原始数据集: {os.path.basename(file_path)} ...")
    # 只读取需要的列，节省内存
    usecols = ['app_id', 'app_name', 'language', 'voted_up', 'playtime_forever_min', 'review_text']
    df = pd.read_csv(file_path, usecols=usecols, low_memory=False)

    # 统一 boolean 格式
    df['voted_up'] = df['voted_up'].astype(str).str.lower() == 'true'

    print("\n🌍 正在计算【跨地域偏好特征】(各区好评率与中位时长)...")

    # 构建基础特征字典
    game_features = {}

    # 按游戏进行 GroupBy
    grouped = df.groupby('app_id')

    count = 0
    total_games = len(grouped)

    for app_id, group in grouped:
        count += 1
        app_name = group['app_name'].iloc[0]
        if count % 500 == 0:
            print(f"   -> 正在处理特征画像: {count} / {total_games}")

        feature_row = {
            'app_id': app_id,
            'app_name': app_name,
            'total_reviews': len(group)
        }

        # 分离出三种语言的数据
        cn_df = group[group['language'] == 'schinese']
        jp_df = group[group['language'] == 'japanese']
        en_df = group[group['language'] == 'english']

        # 提取区域偏好特征
        feature_row['cn_approval_rate'] = cn_df['voted_up'].mean() if not cn_df.empty else None
        feature_row['jp_approval_rate'] = jp_df['voted_up'].mean() if not jp_df.empty else None
        feature_row['en_approval_rate'] = en_df['voted_up'].mean() if not en_df.empty else None

        feature_row['cn_median_playtime'] = cn_df['playtime_forever_min'].median() if not cn_df.empty else None
        feature_row['jp_median_playtime'] = jp_df['playtime_forever_min'].median() if not jp_df.empty else None
        feature_row['en_median_playtime'] = en_df['playtime_forever_min'].median() if not en_df.empty else None

        # 提取 NLP 关键词特征 (取好评数>0的评论进行词频分析，这里只取前1000条加速计算)
        feature_row['cn_keywords'] = extract_keywords(cn_df['review_text'].dropna().head(1000).tolist(), 'schinese')
        feature_row['en_keywords'] = extract_keywords(en_df['review_text'].dropna().head(1000).tolist(), 'english')

        game_features[app_id] = feature_row

    print("\n💾 正在生成并保存物品知识节点矩阵...")
    features_df = pd.DataFrame.from_dict(game_features, orient='index')

    # 填充空值
    features_df = features_df.fillna({
        'cn_approval_rate': 0.5, 'jp_approval_rate': 0.5, 'en_approval_rate': 0.5,
        'cn_median_playtime': 0, 'jp_median_playtime': 0, 'en_median_playtime': 0
    })

    output_filename = "game_features_profile.csv"
    features_df.to_csv(output_filename, index=False, encoding='utf-8-sig')
    print(f"✅ 完成！物品特征画像已保存至: {output_filename}")

    # 展示几个生成的结果
    print("\n🔍 预览生成的特征画像 (Head 3):")
    print(features_df[['app_name', 'cn_approval_rate', 'jp_approval_rate', 'cn_keywords']].head(3).to_string())


if __name__ == "__main__":
    main()