import pandas as pd
import jieba
import jieba.analyse
from janome.tokenizer import Tokenizer
import re
from collections import Counter
import json
import tkinter as tk
from tkinter import filedialog
from tqdm import tqdm
import os
import sys

# ================= 配置区域 =================
MAX_REVIEWS_PER_GROUP = 500  # 增加采样量以提高分析准确度
TOP_K_WORDS_CN = 65  # 中文词云显示 65 个词 (数量大幅增加)
TOP_K_WORDS_OTHER = 50  # 日英显示 50 个词

print("⚙️ 正在初始化 NLP 深度分析引擎...")
tokenizer_jp = Tokenizer()


# ================= 核心 NLP 提取函数 =================

def extract_keywords_cn(text_list, top_k):
    """使用 TF-IDF 算法提取中文核心词，并严格限制词性"""
    combined_text = " ".join(str(t) for t in text_list if pd.notna(t))

    # 允许的词性：n(名词), a(形容词), vn(名动词), l(习语/专业词), i(成语)
    # 彻底过滤掉毫无意义的副词、代词、语气词
    allowed_pos = ('n', 'a', 'vn', 'l', 'i', 'nz')

    # 使用 TextRank 和 TF-IDF 提取权重关键词
    tags = jieba.analyse.extract_tags(
        combined_text,
        topK=top_k,
        withWeight=True,
        allowPOS=allowed_pos
    )

    # 手动再加一层垂直领域的垃圾词过滤
    game_stop_words = {'游戏', '玩家', '时候', '感觉', '东西', '部分', '问题', '小时'}

    echarts_data = []
    for word, weight in tags:
        if len(word) > 1 and word not in game_stop_words:
            # 将浮点数权重放大，适应 ECharts 的 value 格式
            echarts_data.append({"name": word, "value": int(weight * 10000)})

    return echarts_data


def extract_keywords_jp(text_list, top_k):
    """日语提取：仅保留名词和核心形容词"""
    all_words = []
    jp_stop_words = {'こと', 'もの', 'それ', 'これ', 'ゲーム', 'プレイ', 'ん', 'の', 'よう'}

    for text in text_list:
        if pd.isna(text): continue
        text = re.sub(r'[^\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', '', str(text))
        tokens = tokenizer_jp.tokenize(text)
        for token in tokens:
            pos = token.part_of_speech.split(',')[0]
            word = token.surface
            if pos in ['名詞', '形容詞'] and len(word) > 1 and word not in jp_stop_words:
                all_words.append(word)

    word_counts = Counter(all_words).most_common(top_k)
    return [{"name": w, "value": c * 10} for w, c in word_counts]


def extract_keywords_en(text_list, top_k):
    """英语提取：简单词频 + 严格停用词"""
    all_words = []
    en_stop_words = {'the', 'and', 'that', 'this', 'for', 'with', 'you', 'game', 'play', 'but', 'not', 'have', 'are',
                     'was', 'all', 'like', 'just', 'can', 'about', 'out', 'one'}

    for text in text_list:
        if pd.isna(text): continue
        text = re.sub(r'[^a-zA-Z\s]', '', str(text)).lower()
        words = text.split()
        all_words.extend([w for w in words if len(w) > 2 and w not in en_stop_words])

    word_counts = Counter(all_words).most_common(top_k)
    return [{"name": w, "value": c * 10} for w, c in word_counts]


# ================= 主流程 =================

def main():
    root = tk.Tk()
    root.withdraw()
    print("📂 请选择之前爬取的【包含原始评论的 CSV 文件】(不是 features 那个表)...")
    file_path = filedialog.askopenfilename(title="选择原始评论数据", filetypes=[("CSV", "*.csv")])
    if not file_path: sys.exit()

    print(f"\n🚀 正在读取超大 CSV 数据集: {os.path.basename(file_path)} ...")
    usecols = ['app_id', 'language', 'voted_up', 'review_text']
    df = pd.read_csv(file_path, usecols=usecols, low_memory=False)
    df['voted_up'] = df['voted_up'].astype(str).str.lower() == 'true'
    df = df.dropna(subset=['review_text'])

    print("🛠️ 正在按 [游戏] - [语言] - [情感] 对数据进行切片聚合...")
    grouped = df.groupby(['app_id', 'language', 'voted_up'])
    wordcloud_db = {}

    print("\n🧠 启动 TF-IDF 深度语义分析引擎...")
    for (app_id, lang, is_good), group in tqdm(grouped, total=len(grouped), desc="NLP 深度分析进度"):
        app_id = str(app_id).split('.')[0]
        sample_texts = group['review_text'].head(MAX_REVIEWS_PER_GROUP).tolist()

        if lang == 'schinese':
            echarts_data = extract_keywords_cn(sample_texts, TOP_K_WORDS_CN)
        elif lang == 'japanese':
            echarts_data = extract_keywords_jp(sample_texts, TOP_K_WORDS_OTHER)
        elif lang == 'english':
            echarts_data = extract_keywords_en(sample_texts, TOP_K_WORDS_OTHER)
        else:
            continue

        if app_id not in wordcloud_db: wordcloud_db[app_id] = {}
        if lang not in wordcloud_db[app_id]: wordcloud_db[app_id][lang] = {}

        sentiment_key = "good" if is_good else "bad"
        wordcloud_db[app_id][lang][sentiment_key] = echarts_data

    output_file = "game_wordcloud_data.json"
    print(f"\n💾 正在将高质量 TF-IDF 词云数据打包导出为 {output_file} ...")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(wordcloud_db, f, ensure_ascii=False, indent=2)

    print("🎉 升级完毕！将其覆盖到 Web 文件夹，重启前端即可见证奇迹。")


if __name__ == "__main__":
    main()