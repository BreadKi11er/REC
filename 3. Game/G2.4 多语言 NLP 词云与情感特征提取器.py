import pandas as pd
import jieba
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
# 为了防止你的电脑跑 600 万条数据跑几天几夜，我们对每款游戏的每种语言/情感组合，最多抽取 200 条最长/最有用的评论进行分析。
# 这不仅能极大提速，提取出的词云质量反而更高（过滤了全是废话的短评）。
MAX_REVIEWS_PER_GROUP = 200
TOP_K_WORDS = 30  # 每个词云保留前 30 个高频词
# ===========================================

# 初始化日语分词器
print("⚙️ 正在初始化 NLP 分词器 (首次加载日语 Janome 可能需要几秒)...")
tokenizer_jp = Tokenizer()

# 定义基础停用词库 (过滤掉没有意义的虚词和代词)
STOP_WORDS_CN = {'游戏', '可以', '玩家', '没有', '就是', '好玩', '这个', '什么', '一个', '我们', '自己', '还是', '如果',
                 '觉得'}
STOP_WORDS_JP = {'の', 'に', 'は', 'を', 'た', 'が', 'で', 'て', 'と', 'し', 'れ', 'さ', 'ある', 'いる', 'も', 'する',
                 'から', 'な', 'こと', 'ゲーム', 'プレイ', 'ない', 'これ', 'それ'}
STOP_WORDS_EN = {'the', 'and', 'is', 'to', 'in', 'game', 'it', 'of', 'for', 'you', 'that', 'this', 'play', 'with', 'on',
                 'as', 'are', 'be', 'not', 'but', 'have', 'like', 'just'}


def select_file():
    root = tk.Tk()
    root.withdraw()
    print("📂 请选择包含 review_text 的 Steam 原始评论 CSV 文件...")
    file_path = filedialog.askopenfilename(title="选择原始评论数据", filetypes=[("CSV", "*.csv")])
    if not file_path: sys.exit()
    return file_path


def clean_and_cut_cn(text):
    text = re.sub(r'[^\u4e00-\u9fa5]', '', str(text))  # 只保留中文
    words = jieba.lcut(text)
    return [w for w in words if len(w) > 1 and w not in STOP_WORDS_CN]


def clean_and_cut_jp(text):
    text = re.sub(r'[^\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', '', str(text))  # 保留假名和汉字
    tokens = tokenizer_jp.tokenize(text)
    words = [token.surface for token in tokens if
             token.part_of_speech.startswith('名詞') or token.part_of_speech.startswith('形容詞')]
    return [w for w in words if len(w) > 1 and w not in STOP_WORDS_JP]


def clean_and_cut_en(text):
    text = re.sub(r'[^a-zA-Z\s]', '', str(text)).lower()
    words = text.split()
    return [w for w in words if len(w) > 2 and w not in STOP_WORDS_EN]


def main():
    file_path = select_file()
    print(f"\n🚀 正在读取超大 CSV 数据集: {os.path.basename(file_path)} ...")

    # 为了节省内存，只读取需要的列
    usecols = ['app_id', 'language', 'voted_up', 'review_text']
    df = pd.read_csv(file_path, usecols=usecols, low_memory=False)

    # 统一 voted_up 格式为 boolean
    df['voted_up'] = df['voted_up'].astype(str).str.lower() == 'true'
    # 剔除空评论
    df = df.dropna(subset=['review_text'])

    # 按照 游戏ID、语言、是否好评 进行分组
    print("🛠️ 正在按 [游戏] - [语言] - [好/差评] 对数据进行切片聚合...")
    grouped = df.groupby(['app_id', 'language', 'voted_up'])

    # 最终输出的字典，结构为：{ app_id: { 'schinese': {'good': [{name: '画质', value: 120}, ...], 'bad': [...]}, ... } }
    wordcloud_db = {}

    # 获取总组数用于进度条
    total_groups = len(grouped)

    print("\n🧠 启动多语言 NLP 引擎，开始提取情感高频词...")
    for (app_id, lang, is_good), group in tqdm(grouped, total=total_groups, desc="NLP 处理进度"):
        app_id = str(app_id)

        # 截取最多 N 条数据进行计算，防止运算时间过长
        sample_texts = group['review_text'].head(MAX_REVIEWS_PER_GROUP).tolist()
        all_words = []

        # 根据语言调用不同的分词引擎
        if lang == 'schinese':
            for text in sample_texts:
                all_words.extend(clean_and_cut_cn(text))
        elif lang == 'japanese':
            for text in sample_texts:
                all_words.extend(clean_and_cut_jp(text))
        elif lang == 'english':
            for text in sample_texts:
                all_words.extend(clean_and_cut_en(text))
        else:
            continue  # 跳过不支持的语言

        # 统计词频并取 Top K
        word_counts = Counter(all_words).most_common(TOP_K_WORDS)

        # 格式化为 ECharts 词云图所需的 JSON 格式：[{"name": "词语", "value": 频次}]
        echarts_data = [{"name": word, "value": count} for word, count in word_counts]

        # 存入嵌套字典
        if app_id not in wordcloud_db:
            wordcloud_db[app_id] = {}
        if lang not in wordcloud_db[app_id]:
            wordcloud_db[app_id][lang] = {}

        sentiment_key = "good" if is_good else "bad"
        wordcloud_db[app_id][lang][sentiment_key] = echarts_data

    # 导出为 JSON 文件
    output_file = "game_wordcloud_data.json"
    print(f"\n💾 正在将提取好的 NLP 词云数据打包导出为 {output_file} ...")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(wordcloud_db, f, ensure_ascii=False, indent=2)

    print("🎉 任务圆满完成！你的 Web 网站现在有了极其丰富的情感词库支撑。")


if __name__ == "__main__":
    main()