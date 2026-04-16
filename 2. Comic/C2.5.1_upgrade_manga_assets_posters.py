import os
import re
import time
import random
import html
import pandas as pd
import requests

from bs4 import BeautifulSoup
from tqdm import tqdm


# =========================
# 1. 路径
# =========================
INPUT_PATH = r"manga_assets.csv"
OUTPUT_PATH = r"manga_assets_v2.csv"

# 小样本调试
DEBUG_MODE = False
DEBUG_LIMIT = 100

# 断点续跑
SAVE_EVERY = 100

# 请求设置
TIMEOUT = 15
SLEEP_MIN = 0.8
SLEEP_MAX = 1.6

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,ja;q=0.7"
}


# =========================
# 2. 工具函数
# =========================
def clean_text(x):
    if pd.isna(x):
        return ""
    x = str(x)
    x = html.unescape(x)
    x = re.sub(r"\s+", " ", x).strip()
    return x


def normalize_id(x):
    if pd.isna(x):
        return ""
    return str(x).strip().replace(".0", "")


def sleep_brief():
    time.sleep(random.uniform(SLEEP_MIN, SLEEP_MAX))


def safe_get(session, url):
    try:
        r = session.get(url, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        return r
    except Exception as e:
        return e


def looks_like_image_url(url: str) -> bool:
    if not url:
        return False
    u = url.lower()
    return (
        ("http://" in u or "https://" in u)
        and any(ext in u for ext in [".jpg", ".jpeg", ".png", ".webp"])
    )


def normalize_bgm_image_url(url: str) -> str:
    """
    Bangumi 小图常见形式:
    https://lain.bgm.tv/r/100x100/pic/cover/l/xx/xx/123.jpg
    升级为:
    https://lain.bgm.tv/pic/cover/l/xx/xx/123.jpg
    """
    if not url:
        return ""
    url = url.strip()
    url = re.sub(r"/r/\d+x\d+/", "/", url)
    url = url.replace("//lain.bgm.tv", "https://lain.bgm.tv")
    if url.startswith("/"):
        url = "https://lain.bgm.tv" + url
    return url


def extract_meta_image(soup):
    # og:image 优先
    node = soup.find("meta", property="og:image")
    if node and node.get("content"):
        return node.get("content").strip()

    node = soup.find("meta", attrs={"name": "twitter:image"})
    if node and node.get("content"):
        return node.get("content").strip()

    return ""


# =========================
# 3. 各站抓图
# =========================
def fetch_bgm_poster(session, bgm_url):
    if not bgm_url:
        return "", "bgm_no_url"

    r = safe_get(session, bgm_url)
    if isinstance(r, Exception):
        return "", f"bgm_error:{type(r).__name__}"

    soup = BeautifulSoup(r.text, "html.parser")

    # 1) og:image
    img = extract_meta_image(soup)
    if looks_like_image_url(img):
        return normalize_bgm_image_url(img), "bgm_og_image"

    # 2) 常见封面区域
    selectors = [
        "#bangumiInfo .cover img",
        "#subject_info .cover img",
        "#columnSubjectHomeA .cover img",
        ".infobox-container .cover img",
        "#headerSubject .subjectCover img",
        "img.cover",
    ]
    for css in selectors:
        node = soup.select_one(css)
        if node:
            src = node.get("src") or node.get("data-src") or ""
            if src:
                return normalize_bgm_image_url(src), "bgm_selector"

    # 3) 全局兜底：找包含 pic/cover 的图
    for img_node in soup.find_all("img"):
        src = img_node.get("src") or img_node.get("data-src") or ""
        if "pic/cover" in src:
            return normalize_bgm_image_url(src), "bgm_fallback"

    return "", "bgm_not_found"


def fetch_mal_poster(session, mal_url):
    if not mal_url:
        return "", "mal_no_url"

    r = safe_get(session, mal_url)
    if isinstance(r, Exception):
        return "", f"mal_error:{type(r).__name__}"

    soup = BeautifulSoup(r.text, "html.parser")

    # 1) og:image
    img = extract_meta_image(soup)
    if looks_like_image_url(img):
        return img, "mal_og_image"

    # 2) 页面常见图节点
    selectors = [
        "img.ac",
        "img[data-src]",
        ".leftside img",
        "img.js-picture-gallery",
        "img.lazyload",
    ]
    for css in selectors:
        node = soup.select_one(css)
        if node:
            src = node.get("data-src") or node.get("src") or ""
            if looks_like_image_url(src):
                return src, "mal_selector"

    return "", "mal_not_found"


def fetch_cs_poster(session, cs_url):
    if not cs_url:
        return "", "cs_no_url"

    base_url = re.sub(r"/review.*$", "", cs_url.strip())

    r = safe_get(session, base_url)
    if isinstance(r, Exception):
        return "", f"cs_error:{type(r).__name__}"

    soup = BeautifulSoup(r.text, "html.parser")

    # 1) og:image
    img = extract_meta_image(soup)
    if looks_like_image_url(img):
        return img, "cs_og_image"

    # 2) 常见封面图
    selectors = [
        "img",
        ".book-detail img",
        ".title-detail img",
        ".book-cover img",
    ]
    for css in selectors:
        nodes = soup.select(css)
        for node in nodes:
            src = node.get("src") or node.get("data-src") or ""
            alt = clean_text(node.get("alt", ""))
            if looks_like_image_url(src):
                if any(k in src.lower() for k in ["cover", "image", "title", "book"]):
                    return src, "cs_selector"
                if alt:
                    return src, "cs_alt_guess"

    return "", "cs_not_found"


# =========================
# 4. 单条升级
# =========================
def upgrade_one(session, row):
    poster_url = clean_text(row.get("poster_url", ""))
    poster_source = clean_text(row.get("poster_source", ""))
    fetch_success = int(float(row.get("fetch_success", 0))) if str(row.get("fetch_success", "")).strip() != "" else 0
    notes = clean_text(row.get("notes", ""))

    bgm_url = clean_text(row.get("bgm_url", ""))
    mal_url = clean_text(row.get("mal_url", ""))
    cs_url = clean_text(row.get("cs_url", ""))

    # 如果已有图，不重复抓
    if looks_like_image_url(poster_url):
        return poster_url, poster_source or "existing", 1, notes or "already_has_poster", False

    # 1) Bangumi
    if bgm_url:
        img, note = fetch_bgm_poster(session, bgm_url)
        if looks_like_image_url(img):
            return img, "bangumi", 1, note, True
        sleep_brief()

    # 2) MAL
    if mal_url:
        img, note = fetch_mal_poster(session, mal_url)
        if looks_like_image_url(img):
            return img, "mal", 1, note, True
        sleep_brief()

    # 3) ComicSpace
    if cs_url and str(cs_url).lower() != "nan":
        img, note = fetch_cs_poster(session, cs_url)
        if looks_like_image_url(img):
            return img, "comicspace", 1, note, True
        sleep_brief()

    return "", poster_source, fetch_success, "poster_not_found", False


# =========================
# 5. 主流程
# =========================
def main():
    print("========== 开始升级 manga_assets.csv 图片资源 ==========")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_PATH}")

    df = pd.read_csv(INPUT_PATH, low_memory=False)
    print(f"输入行数: {len(df):,}")

    for col in ["manga_uid", "title_display", "poster_url", "poster_source", "fetch_success", "notes", "bgm_url", "mal_url", "cs_url"]:
        if col not in df.columns:
            df[col] = ""

    df["manga_uid"] = df["manga_uid"].astype(str).apply(normalize_id)

    if DEBUG_MODE:
        df = df.head(DEBUG_LIMIT).copy()
        print(f"当前为调试模式，仅处理前 {len(df):,} 条")

    need_count = (~df["poster_url"].astype(str).fillna("").str.startswith("http")).sum()
    print(f"需补抓条目数: {need_count:,}")

    session = requests.Session()

    upgraded_count = 0
    processed = 0

    for idx in tqdm(df.index, total=len(df), desc="补抓漫画封面"):
        row = df.loc[idx].to_dict()

        new_url, new_source, new_success, new_note, changed = upgrade_one(session, row)

        if new_url:
            df.at[idx, "poster_url"] = new_url
            df.at[idx, "poster_source"] = new_source
            df.at[idx, "fetch_success"] = new_success
            df.at[idx, "notes"] = new_note
            if changed:
                upgraded_count += 1
        else:
            if clean_text(df.at[idx, "notes"]) == "":
                df.at[idx, "notes"] = new_note

        processed += 1
        if processed % SAVE_EVERY == 0:
            df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
            print(f"已中间保存到: {OUTPUT_PATH}")

    df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    success_count = df["poster_url"].astype(str).fillna("").str.startswith("http").sum()

    print("\n========== 升级完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(df):,}")
    print(f"成功抓到图片数: {success_count:,}")
    print(f"成功率: {success_count / len(df):.2%}")
    print(f"本次新增图片数: {upgraded_count:,}")

    preview_cols = [
        "manga_uid", "title_display", "bgm_url", "mal_url", "cs_url",
        "poster_url", "poster_source", "fetch_success", "notes"
    ]
    preview_cols = [c for c in preview_cols if c in df.columns]

    print("\n前5行预览：")
    print(df[preview_cols].head(5).to_string(index=False))


if __name__ == "__main__":
    main()