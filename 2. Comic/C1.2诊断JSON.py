import json
import os

# 配置文件名
FILE_SUBJECT = "subject.jsonlines"


def inspect_raw_data():
    if not os.path.exists(FILE_SUBJECT):
        print(f"找不到 {FILE_SUBJECT}")
        return

    print("正在搜索包含有效数据的样本...")

    with open(FILE_SUBJECT, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            try:
                row = json.loads(line)

                # 筛选条件：必须是书籍(type=1)，且必须有点热度（防止打印出空数据）
                # 我们检查是否有 'score' 或 'rating' 字段，并且不为 None
                has_score = row.get('score') or row.get('rating')

                if row.get('type') == 1 and has_score:
                    print("\n" + "=" * 20 + " 原始数据样本 " + "=" * 20)
                    print(f"ID: {row.get('id')}")
                    print(f"Name: {row.get('name')}")

                    print("\n--- 关键字段结构 ---")
                    print(f"[Score 字段]: {row.get('score')}  <-- 重点看这里")
                    print(f"[Rating 字段]: {row.get('rating')} <-- 重点看这里")
                    print(f"[Favorite 字段]: {row.get('favorite')} <-- 重点看这里")
                    print(f"[Collection 字段]: {row.get('collection')} <-- 重点看这里")

                    print("\n" + "=" * 50)
                    print("请把上面打印出的内容（特别是 Score 和 Favorite 部分）复制给我！")
                    break
            except:
                continue


if __name__ == "__main__":
    inspect_raw_data()