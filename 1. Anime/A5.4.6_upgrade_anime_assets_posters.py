import os
import re
import time
import html
import requests
import pandas as pd

from bs4 import BeautifulSoup
from tqdm import tqdm


# =========================
# 1. 输入输出
# =========================
INPUT_ASSETS_PATH = r"anime_assets.csv"
OUTPUT_ASSETS_PATH = r"anime_assets_v2.csv"

# 是否对缺失/失败项目做少量补抓
REFETCH_MISSING = True
SLEEP_SECONDS = 0.25
TIMEOUT = 12

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,ja;q=0.7"
}


def clean_text(x):
    if pd.isna(x):
        return ""
    x = str(x)
    x = html.unescape(x)
    x = re.sub(r"\s+", " ", x).strip()
    return x


def canonical_bangumi_subject_url(url: str) -> str:
    """
    把：
    https://bgm.tv/subject/253/stats
    规范成：
    https://bgm.tv/subject/253
    """
    url = clean_text(url)
    if not url:
        return ""
    m = re.search(r"(https?://(?:bgm\.tv|bangumi\.tv|chii\.in)/subject/\d+)", url)
    if m:
        return m.group(1)
    return url


def upgrade_bangumi_poster_url(url: str) -> str:
    """
    把 Bangumi 缩略图：
    https://lain.bgm.tv/r/100x100/pic/cover/l/xx/xx/xxx.jpg
    升级成：
    https://lain.bgm.tv/pic/cover/l/xx/xx/xxx.jpg
    """
    url = clean_text(url)
    if not url:
        return ""

    # 常见缩略图格式
    url = re.sub(r"https?://lain\.bgm\.tv/r/\d+x\d+/pic/cover/", "https://lain.bgm.tv/pic/cover/", url)
    url = re.sub(r"https?://lain\.bgm\.tv/r/\d+/pic/cover/", "https://lain.bgm.tv/pic/cover/", url)

    return url


def safe_get(url):
    if not url:
        return None
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp
    except Exception:
        return None


def absolute_url(base_url, maybe_relative):
    if not maybe_relative:
        return ""
    if maybe_relative.startswith("http://") or maybe_relative.startswith("https://"):
        return maybe_relative
    if maybe_relative.startswith("//"):
        return "https:" + maybe_relative
    if maybe_relative.startswith("/"):
        m = re.match(r"^(https?://[^/]+)", base_url)
        if m:
            return m.group(1) + maybe_relative
    return maybe_relative


def extract_bangumi_image_from_subject(url):
    """
    只对少量失败项补抓 Bangumi 主页面，不再抓 /stats。
    """
    url = canonical_bangumi_subject_url(url)
    resp = safe_get(url)
    if resp is None:
        return "", "bangumi_refetch_failed"

    soup = BeautifulSoup(resp.text, "html.parser")

    og = soup.find("meta", property="og:image")
    if og and og.get("content"):
        img = absolute_url(url, og.get("content").strip())
        return upgrade_bangumi_poster_url(img), "bangumi_refetch_og"

    selectors = [
        "#bangumiInfo .cover img",
        ".subjectCover img",
        ".infobox img",
        "#subject_inner_info img",
        "img.cover"
    ]

    for sel in selectors:
        node = soup.select_one(sel)
        if node and node.get("src"):
            img = absolute_url(url, node.get("src").strip())
            return upgrade_bangumi_poster_url(img), "bangumi_refetch_selector"

    return "", "bangumi_refetch_no_image"


def main():
    print("========== 开始升级 anime_assets.csv 图片资源 ==========")

    if not os.path.exists(INPUT_ASSETS_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_ASSETS_PATH}")

    df = pd.read_csv(INPUT_ASSETS_PATH, low_memory=False)
    print(f"输入行数: {len(df):,}")

    for col in ["anime_uid", "title_display", "bangumi_url", "anikore_url", "mal_url", "poster_url", "poster_source", "fetch_success", "notes"]:
        if col not in df.columns:
            df[col] = ""

    # 1) 规范化 bangumi_url
    df["bangumi_url"] = df["bangumi_url"].astype(str).apply(canonical_bangumi_subject_url)

    # 2) 直接把 Bangumi 缩略图升级成大图
    upgraded_count = 0
    bangumi_rows = df["poster_source"].astype(str).str.lower().eq("bangumi")

    old_urls = df.loc[bangumi_rows, "poster_url"].astype(str).tolist()
    new_urls = [upgrade_bangumi_poster_url(x) for x in old_urls]

    for old, new in zip(old_urls, new_urls):
        if old != new:
            upgraded_count += 1

    df.loc[bangumi_rows, "poster_url"] = new_urls

    # 3) 对缺失项 / 失败项少量补抓
    refetch_count = 0
    if REFETCH_MISSING:
        need_refetch_mask = (
            df["poster_url"].astype(str).str.strip().eq("") |
            pd.to_numeric(df["fetch_success"], errors="coerce").fillna(0).eq(0)
        )

        need_refetch_idx = df[need_refetch_mask].index.tolist()
        print(f"需补抓条目数: {len(need_refetch_idx):,}")

        for idx in tqdm(need_refetch_idx, desc="补抓缺失图片"):
            bangumi_url = clean_text(df.at[idx, "bangumi_url"])
            if not bangumi_url:
                continue

            img, note = extract_bangumi_image_from_subject(bangumi_url)
            if img:
                df.at[idx, "poster_url"] = img
                df.at[idx, "poster_source"] = "bangumi"
                df.at[idx, "fetch_success"] = 1
                df.at[idx, "notes"] = note
                refetch_count += 1

            time.sleep(SLEEP_SECONDS)

    # 输出
    df.to_csv(OUTPUT_ASSETS_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 升级完成 ==========")
    print(f"输出文件: {OUTPUT_ASSETS_PATH}")
    print(f"总行数: {len(df):,}")
    print(f"Bangumi 小图升级为大图的数量: {upgraded_count:,}")
    print(f"补抓成功数量: {refetch_count:,}")

    success_rate = pd.to_numeric(df["fetch_success"], errors="coerce").fillna(0).mean()
    print(f"最终成功率: {success_rate:.2%}")

    print("\n前5行预览：")
    print(df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()