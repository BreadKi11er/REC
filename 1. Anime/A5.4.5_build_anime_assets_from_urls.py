import os
import re
import time
import html
import requests
import pandas as pd

from bs4 import BeautifulSoup
from tqdm import tqdm


# =========================
# 1. 路径
# =========================
LINK_TABLE_PATH = r"网页链接.csv"   # 你这里改成你的三网链接表文件名
CREATOR_PATH = r"anime_creator_profile.csv"  # 用于把 title / anime_uid 对上
OUTPUT_PATH = r"anime_assets.csv"

# =========================
# 2. 请求参数
# =========================
TIMEOUT = 15
SLEEP_SECONDS = 0.4
SAVE_EVERY = 50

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
    x = re.sub(r"<[^>]+>", " ", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x


def normalize_title(x):
    x = clean_text(x).lower()
    x = x.replace("：", ":")
    x = x.replace("（", "(").replace("）", ")")
    x = x.replace("·", " ")
    x = x.replace("・", " ")
    x = re.sub(r"[^\w\u4e00-\u9fff\u3040-\u30ff\s]", " ", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def safe_get(url):
    if not url or not isinstance(url, str):
        return None
    url = url.strip()
    if not url.startswith("http"):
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


def extract_og_image(soup, base_url):
    og = soup.find("meta", property="og:image")
    if og and og.get("content"):
        return absolute_url(base_url, og.get("content").strip())
    tw = soup.find("meta", attrs={"name": "twitter:image"})
    if tw and tw.get("content"):
        return absolute_url(base_url, tw.get("content").strip())
    return ""


def extract_bangumi_image(url):
    resp = safe_get(url)
    if resp is None:
        return "", "bangumi_request_failed"

    soup = BeautifulSoup(resp.text, "html.parser")

    img = extract_og_image(soup, url)
    if img:
        return img, "bangumi_og"

    selectors = [
        "img.cover",
        "#bangumiInfo .cover img",
        ".infobox img",
        "#subject_inner_info img"
    ]
    for sel in selectors:
        node = soup.select_one(sel)
        if node and node.get("src"):
            return absolute_url(url, node.get("src").strip()), "bangumi_selector"

    return "", "bangumi_no_image"


def extract_mal_image(url):
    resp = safe_get(url)
    if resp is None:
        return "", "mal_request_failed"

    soup = BeautifulSoup(resp.text, "html.parser")

    img = extract_og_image(soup, url)
    if img:
        return img, "mal_og"

    selectors = [
        "img.ac",
        "img[data-src]",
        ".leftside img",
        ".borderClass img"
    ]
    for sel in selectors:
        node = soup.select_one(sel)
        if node:
            src = node.get("data-src") or node.get("src")
            if src:
                return absolute_url(url, src.strip()), "mal_selector"

    return "", "mal_no_image"


def extract_anikore_image(url):
    resp = safe_get(url)
    if resp is None:
        return "", "anikore_request_failed"

    soup = BeautifulSoup(resp.text, "html.parser")

    img = extract_og_image(soup, url)
    if img:
        return img, "anikore_og"

    selectors = [
        "img[itemprop='image']",
        ".l-searchPageRanking_unit_img img",
        ".worksMainImage img",
        ".worksPageTop_img img"
    ]
    for sel in selectors:
        node = soup.select_one(sel)
        if node and node.get("src"):
            return absolute_url(url, node.get("src").strip()), "anikore_selector"

    return "", "anikore_no_image"


def fetch_best_image(bangumi_url, anikore_url, mal_url):
    """
    优先顺序：
    Bangumi -> MAL -> Anikore
    """
    for source_name, url, func in [
        ("bangumi", bangumi_url, extract_bangumi_image),
        ("mal", mal_url, extract_mal_image),
        ("anikore", anikore_url, extract_anikore_image),
    ]:
        if url:
            img, note = func(url)
            if img:
                return img, source_name, note

    return "", "", "all_failed"


def main():
    print("========== 开始构建 anime_assets.csv ==========")

    if not os.path.exists(LINK_TABLE_PATH):
        raise FileNotFoundError(f"找不到链接表: {LINK_TABLE_PATH}")
    if not os.path.exists(CREATOR_PATH):
        raise FileNotFoundError(f"找不到 creator 表: {CREATOR_PATH}")

    link_df = pd.read_csv(LINK_TABLE_PATH, low_memory=False)
    creator_df = pd.read_csv(CREATOR_PATH, low_memory=False)

    print(f"链接表行数: {len(link_df):,}")
    print(f"creator 表行数: {len(creator_df):,}")

    title_col = pick_first_existing_col(link_df, [
        "Chinese_title", "Chinese_tile", "title", "中文名", "中文标题"
    ])
    bgm_col = pick_first_existing_col(link_df, ["bangumi_url"])
    ank_col = pick_first_existing_col(link_df, ["anikore_url"])
    mal_col = pick_first_existing_col(link_df, ["mal_url"])

    if title_col is None:
        raise ValueError("链接表里找不到中文标题列，例如 Chinese_title")

    link_df["title_norm"] = link_df[title_col].astype(str).apply(normalize_title)

    # creator 表
    creator_df["title_norm"] = creator_df["title_display"].astype(str).apply(normalize_title)
    creator_df["anime_uid"] = creator_df["anime_uid"].astype(str).str.strip().str.replace(".0", "", regex=False)

    merged = creator_df[["anime_uid", "title_display", "title_norm"]].merge(
        link_df[[title_col, "title_norm"] + [c for c in [bgm_col, ank_col, mal_col] if c is not None]],
        on="title_norm",
        how="left"
    )

    merged.rename(columns={title_col: "link_title"}, inplace=True)

    if bgm_col is None:
        merged["bangumi_url"] = ""
    else:
        merged["bangumi_url"] = merged[bgm_col].fillna("").astype(str)

    if ank_col is None:
        merged["anikore_url"] = ""
    else:
        merged["anikore_url"] = merged[ank_col].fillna("").astype(str)

    if mal_col is None:
        merged["mal_url"] = ""
    else:
        merged["mal_url"] = merged[mal_col].fillna("").astype(str)

    # 去重，只保留 anime_uid 一条
    merged = merged.drop_duplicates(subset=["anime_uid"], keep="first").reset_index(drop=True)

    print(f"匹配到链接的动画数: {(merged[['bangumi_url','anikore_url','mal_url']].fillna('') != '').any(axis=1).sum():,}")

    poster_urls = []
    poster_sources = []
    fetch_success = []
    notes = []

    for i, row in enumerate(tqdm(merged.itertuples(index=False), total=len(merged), desc="抓取动画资源")):
        bangumi_url = getattr(row, "bangumi_url", "")
        anikore_url = getattr(row, "anikore_url", "")
        mal_url = getattr(row, "mal_url", "")

        img, source_name, note = fetch_best_image(bangumi_url, anikore_url, mal_url)

        poster_urls.append(img)
        poster_sources.append(source_name)
        fetch_success.append(1 if img else 0)
        notes.append(note)

        if (i + 1) % SAVE_EVERY == 0:
            temp = merged.copy()
            temp["poster_url"] = poster_urls + [""] * (len(temp) - len(poster_urls))
            temp["poster_source"] = poster_sources + [""] * (len(temp) - len(poster_sources))
            temp["fetch_success"] = fetch_success + [0] * (len(temp) - len(fetch_success))
            temp["notes"] = notes + [""] * (len(temp) - len(notes))
            temp[[
                "anime_uid", "title_display",
                "bangumi_url", "anikore_url", "mal_url",
                "poster_url", "poster_source", "fetch_success", "notes"
            ]].to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

        time.sleep(SLEEP_SECONDS)

    merged["poster_url"] = poster_urls
    merged["poster_source"] = poster_sources
    merged["fetch_success"] = fetch_success
    merged["notes"] = notes

    out = merged[[
        "anime_uid", "title_display",
        "bangumi_url", "anikore_url", "mal_url",
        "poster_url", "poster_source", "fetch_success", "notes"
    ]].copy()

    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out):,}")
    print(f"成功抓到图片数: {int(out['fetch_success'].sum()):,}")
    print(f"成功率: {out['fetch_success'].mean():.2%}")

    print("\n前5行预览：")
    print(out.head(5).to_string(index=False))


if __name__ == "__main__":
    main()