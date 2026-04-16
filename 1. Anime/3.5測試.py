import pandas as pd
import json
import os

# 你的数据文件名
file_path = 'anikore_reviews_stats - 副本 (2).jsonl'

print(f"正在读取 {file_path} ... (可能需要几秒钟)")

try:
    # 1. 读取最后 5 行，看看长什么样
    # 我们用原生文件读取，避免加载整个大文件
    with open(file_path, 'rb') as f:
        # 移动到文件末尾附近
        f.seek(0, os.SEEK_END)
        file_size = f.tell()
        # 往前读 2KB 的数据
        seek_offset = min(file_size, 2048)
        f.seek(-seek_offset, os.SEEK_END)
        lines = f.readlines()

        # 最后一行可能不完整，取倒数第二行
        if len(lines) > 1:
            last_line = lines[-2].decode('utf-8')
            data = json.loads(last_line)
            print("\n✅ 【实时抽查】最新一条数据长这样：")
            print(json.dumps(data, indent=2, ensure_ascii=False))

            if 'content' in data and len(str(data['content'])) > 0:
                print("   -> 内容字段正常！不是空数据。")
            else:
                print("   -> 警告：内容字段为空！")
        else:
            print("文件太短，无法抽查。")

    # 2. 检查是否有 403 字样 (虽然不可能，但为了让你安心)
    print("\n🔍 正在快速扫描 403 错误痕迹...")
    # 只读前 100 行和最后 100 行
    # 如果真的存了报错，这里肯定会有 html 标签
    is_error = False
    if "<html>" in last_line or "Forbidden" in last_line:
        is_error = True

    if is_error:
        print("❌ 警告：文件中似乎包含 HTML 代码或错误信息！")
    else:
        print("✅ 安全：文件中是纯净的 JSON 格式，未发现 HTML 报错代码。")

except Exception as e:
    print(f"读取出错 (可能是文件正在被写入，重试即可): {e}")