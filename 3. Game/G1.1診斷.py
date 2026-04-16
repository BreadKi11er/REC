import requests

# ==========================================
# 1. 这里填你刚才看到的端口号
YOUR_PROXY_PORT = 7890  # 如果是 v2rayN 改成 10809
# ==========================================

# 设置代理
proxies = {
    'http': f'http://127.0.0.1:{YOUR_PROXY_PORT}',
    'https': f'http://127.0.0.1:{YOUR_PROXY_PORT}'
}

# 设置伪装头 (假装自己是浏览器)
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}


def diagnose():
    print(f"正在通过端口 {YOUR_PROXY_PORT} 测试连接...")

    # 测试 1: 查 IP (看看能不能访问 Google 旗下的 ipinfo，证明翻墙成功)
    try:
        print("1. 正在测试翻墙连通性...")
        resp = requests.get('https://httpbin.org/ip', proxies=proxies, timeout=5)
        print(f"✅ 翻墙成功！你的出口 IP 是: {resp.json()['origin']}")
    except Exception as e:
        print(f"❌ 翻墙失败: 无法连接代理。原因: {e}")
        print("-> 请检查端口号是否填错？Clash 是否开启？")
        return

    # 测试 2: 访问 Steam API
    try:
        print("\n2. 正在测试 Steam API 连通性...")
        # 这是一个黑神话悟空的 AppID
        url = "https://store.steampowered.com/appreviews/2358720?json=1&language=schinese&filter=recent&num_per_page=5"
        resp = requests.get(url, headers=headers, proxies=proxies, timeout=10)

        print(f"HTTP 状态码: {resp.status_code}")

        if resp.status_code == 200:
            data = resp.json()
            if data.get('success') == 1:
                review_count = len(data.get('reviews', []))
                print(f"✅ Steam API 连接成功！抓取到了 {review_count} 条评论。")
                print("示例评论:", data['reviews'][0]['review'][:20] + "...")
            else:
                print("❌ API 连接通了，但 Steam 返回了失败信号。")
                print(f"返回内容: {data}")
        else:
            print("❌ Steam 拒绝了连接。")
    except Exception as e:
        print(f"❌ Steam 连接报错: {e}")


if __name__ == "__main__":
    diagnose()