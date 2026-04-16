import os
import re
import json
import html
import pandas as pd


# =========================
# 1. 路径
# =========================
BASE_PROFILE_PATH = r"manga_base_profile.csv"
OUTPUT_PATH = r"manga_assets.csv"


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


def parse_json_list(x):
    if pd.isna(x):
        return []
    if isinstance(x, list):
        return x
    x = str(x).strip()
    if not x:
        return []
    try:
        obj = json.loads(x)
        return obj if isinstance(obj, list) else []
    except Exception:
        return []


def short_join(lst, topn=6):
    if not isinstance(lst, list):
        return ""
    vals = [clean_text(i) for i in lst if clean_text(i)]
    return " | ".join(vals[:topn])


def build_bgm_url(bgm_id):
    bgm_id = normalize_id(bgm_id)
    if not bgm_id:
        return ""
    return f"https://bgm.tv/subject/{bgm_id}"


# =========================
# 3. 主流程
# =========================
def main():
    print("========== 开始构建 manga_assets.csv ==========")

    if not os.path.exists(BASE_PROFILE_PATH):
        raise FileNotFoundError(f"找不到文件: {BASE_PROFILE_PATH}")

    df = pd.read_csv(BASE_PROFILE_PATH, low_memory=False)
    print(f"输入底表行数: {len(df):,}")

    for col in [
        "authors_list_json",
        "tags_list_json",
        "genres_list_json",
        "themes_list_json",
        "publishers_list_json"
    ]:
        if col not in df.columns:
            df[col] = "[]"

    out = pd.DataFrame()
    out["manga_uid"] = df["manga_uid"].astype(str).apply(normalize_id)
    out["title_display"] = df["title_display"].astype(str).apply(clean_text)

    out["bgm_id"] = df["bgm_id"].astype(str).apply(normalize_id) if "bgm_id" in df.columns else ""
    out["mal_id"] = df["mal_id"].astype(str).apply(normalize_id) if "mal_id" in df.columns else ""
    out["cs_id"] = df["cs_id"].astype(str).apply(normalize_id) if "cs_id" in df.columns else ""

    out["bgm_url"] = out["bgm_id"].apply(build_bgm_url)
    out["mal_url"] = df["mal_link"].astype(str).apply(clean_text) if "mal_link" in df.columns else ""
    out["cs_url"] = df["cs_url"].astype(str).apply(clean_text) if "cs_url" in df.columns else ""

    out["authors_text"] = df["authors_list_json"].apply(parse_json_list).apply(lambda x: short_join(x, 6))
    out["tags_text"] = df["tags_list_json"].apply(parse_json_list).apply(lambda x: short_join(x, 8))
    out["genres_text"] = df["genres_list_json"].apply(parse_json_list).apply(lambda x: short_join(x, 6))
    out["themes_text"] = df["themes_list_json"].apply(parse_json_list).apply(lambda x: short_join(x, 6))
    out["publishers_text"] = df["publishers_list_json"].apply(parse_json_list).apply(lambda x: short_join(x, 4))

    out["description_text"] = df["description_text"].astype(str).apply(clean_text) if "description_text" in df.columns else ""

    # 先占位，后续如果你要抓漫画封面，再补这一列
    out["poster_url"] = ""
    out["poster_source"] = ""
    out["fetch_success"] = 0
    out["notes"] = "placeholder"

    out = out.drop_duplicates(subset=["manga_uid"], keep="first").reset_index(drop=True)
    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out):,}")

    preview_cols = [
        "manga_uid",
        "title_display",
        "bgm_url",
        "mal_url",
        "cs_url",
        "authors_text",
        "genres_text",
        "themes_text"
    ]
    print("\n前5行预览：")
    print(out[preview_cols].head(5).to_string(index=False))


if __name__ == "__main__":
    main()