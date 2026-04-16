import os
import re
import json
import html
import numpy as np
import pandas as pd


# =========================
# 1. 路径
# =========================
INPUT_PATH = r"BGM&MAL&CS_books_FINAL.csv"
OUTPUT_PATH = r"manga_base_profile.csv"


# =========================
# 2. 基础工具
# =========================
def clean_colname(col):
    if col is None:
        return ""
    col = str(col)
    # 去 BOM / 零宽字符 / 多余空格
    col = col.replace("\ufeff", "").replace("\u200b", "").replace("\xa0", " ")
    col = re.sub(r"\s+", " ", col).strip()
    return col


def clean_text(x):
    if pd.isna(x):
        return ""
    x = str(x)
    x = html.unescape(x)
    x = re.sub(r"<[^>]+>", " ", x)
    x = re.sub(r"[\r\n\t]+", " ", x)
    x = re.sub(r"\s+", " ", x).strip()
    return x


def normalize_text_for_join(x):
    x = clean_text(x).lower()
    return x


def normalize_id_value(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = x.replace(".0", "")
    return x


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def safe_float(x, default=0.0):
    try:
        if pd.isna(x) or x == "":
            return default
        return float(x)
    except Exception:
        return default


def safe_int(x, default=0):
    try:
        if pd.isna(x) or x == "":
            return default
        return int(float(x))
    except Exception:
        return default


def parse_list_like(x):
    """
    处理类似：
    ["A", "B"]
    A, B
    A|B
    """
    text = clean_text(x)
    if not text:
        return []

    # JSON list
    if text.startswith("[") and text.endswith("]"):
        try:
            arr = json.loads(text)
            if isinstance(arr, list):
                vals = [clean_text(i) for i in arr if clean_text(i)]
                return list(dict.fromkeys(vals))
        except Exception:
            pass

    # 常见分隔符
    text = (
        text.replace("｜", "|")
            .replace("、", "|")
            .replace("，", "|")
            .replace(",", "|")
            .replace(";", "|")
            .replace("；", "|")
            .replace("/", "|")
            .replace("\\", "|")
    )

    parts = [clean_text(p) for p in text.split("|") if clean_text(p)]
    return list(dict.fromkeys(parts))


def merge_lists(*lists):
    merged = []
    for lst in lists:
        if isinstance(lst, list):
            merged.extend(lst)
    return list(dict.fromkeys([x for x in merged if x]))


def list_to_json(lst):
    return json.dumps(lst, ensure_ascii=False)


def join_for_text(lst):
    if not lst:
        return ""
    return " | ".join(lst)


def choose_best_title(row):
    candidates = [
        row.get("bgm_title_cn", ""),
        row.get("bgm_title_jp", ""),
        row.get("mal_title_jp", ""),
        row.get("mal_title_en", ""),
        row.get("cs_title", "")
    ]
    for c in candidates:
        c = clean_text(c)
        if c:
            return c
    return ""


def build_manga_uid(row):
    """
    优先顺序：
    bgm_id > mal_id > cs_id
    """
    bgm_id = normalize_id_value(row.get("bgm_id", ""))
    mal_id = normalize_id_value(row.get("mal_id", ""))
    cs_id = normalize_id_value(row.get("cs_id", ""))

    if bgm_id:
        return f"bgm_{bgm_id}"
    if mal_id:
        return f"mal_{mal_id}"
    if cs_id:
        return f"cs_{cs_id}"
    return ""


def standardize_status(text):
    t = normalize_text_for_join(text)
    if not t:
        return ""
    mapping = {
        "publishing": "publishing",
        "finished": "finished",
        "currently publishing": "publishing",
        "on hiatus": "hiatus",
        "discontinued": "discontinued",
        "未完结": "publishing",
        "连载中": "publishing",
        "已完结": "finished",
        "休刊": "hiatus",
    }
    for k, v in mapping.items():
        if k in t:
            return v
    return clean_text(text)


def detect_origin_region(row):
    """
    粗略识别主来源文化圈，后面可扩展。
    """
    jp_title = clean_text(row.get("bgm_title_jp", "") or row.get("mal_title_jp", ""))
    cn_title = clean_text(row.get("bgm_title_cn", ""))
    if jp_title:
        return "jp"
    if cn_title:
        return "cn"
    return ""


def clean_match_method(x):
    return clean_text(x).replace(" ", "_")


# =========================
# 3. 主流程
# =========================
def main():
    print("========== 开始构建 manga_base_profile.csv ==========")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_PATH}")

    df = pd.read_csv(INPUT_PATH, low_memory=False)
    df.columns = [clean_colname(c) for c in df.columns]

    # 兼容 mal_﻿id 这种脏列名
    rename_map = {}
    for c in df.columns:
        c_norm = c.replace("﻿", "").replace("\ufeff", "").replace(" ", "")
        if c_norm == "mal_id":
            rename_map[c] = "mal_id"
        if c_norm == "bgm_id":
            rename_map[c] = "bgm_id"
        if c_norm == "cs_id":
            rename_map[c] = "cs_id"
    if rename_map:
        df = df.rename(columns=rename_map)

    print(f"输入总表行数: {len(df):,}")
    print(f"输入总表列数: {len(df.columns):,}")

    out = pd.DataFrame()

    # =========================
    # 4. 基础主键 / 标题
    # =========================
    out["manga_uid"] = df.apply(build_manga_uid, axis=1)
    out["title_display"] = df.apply(choose_best_title, axis=1)

    out["bgm_id"] = df["bgm_id"].astype(str).apply(normalize_id_value) if "bgm_id" in df.columns else ""
    out["mal_id"] = df["mal_id"].astype(str).apply(normalize_id_value) if "mal_id" in df.columns else ""
    out["cs_id"] = df["cs_id"].astype(str).apply(normalize_id_value) if "cs_id" in df.columns else ""

    out["bgm_title_cn"] = df["bgm_title_cn"].apply(clean_text) if "bgm_title_cn" in df.columns else ""
    out["bgm_title_jp"] = df["bgm_title_jp"].apply(clean_text) if "bgm_title_jp" in df.columns else ""
    out["mal_title_en"] = df["mal_title_en"].apply(clean_text) if "mal_title_en" in df.columns else ""
    out["mal_title_jp"] = df["mal_title_jp"].apply(clean_text) if "mal_title_jp" in df.columns else ""
    out["cs_title"] = df["cs_title"].apply(clean_text) if "cs_title" in df.columns else ""

    # =========================
    # 5. 链接 / 匹配质量 / 抓取状态
    # =========================
    out["match_method"] = df["match_method"].apply(clean_match_method) if "match_method" in df.columns else ""
    out["match_confidence"] = df["match_confidence"].apply(clean_text) if "match_confidence" in df.columns else ""
    out["mal_link"] = df["mal_link"].apply(clean_text) if "mal_link" in df.columns else ""
    out["cs_url"] = df["cs_url"].apply(clean_text) if "cs_url" in df.columns else ""
    out["scrape_status"] = df["scrape_status"].apply(clean_text) if "scrape_status" in df.columns else ""
    out["cs_attempted"] = df["cs_attempted"].astype(str).apply(clean_text) if "cs_attempted" in df.columns else ""

    # =========================
    # 6. 结构化元数据
    # =========================
    bgm_authors_col = pick_first_existing_col(df, ["bgm_authors"])
    mal_authors_col = pick_first_existing_col(df, ["mal_authors"])
    bgm_tags_col = pick_first_existing_col(df, ["bgm_tags"])
    mal_genres_col = pick_first_existing_col(df, ["mal_genres"])
    mal_themes_col = pick_first_existing_col(df, ["mal_themes"])
    mal_demo_col = pick_first_existing_col(df, ["mal_demographic"])
    bgm_pub_col = pick_first_existing_col(df, ["bgm_publisher"])
    mal_serial_col = pick_first_existing_col(df, ["mal_serialization"])

    out["authors_list"] = df[bgm_authors_col].apply(parse_list_like) if bgm_authors_col else [[] for _ in range(len(df))]
    if mal_authors_col:
        out["authors_list"] = [
            merge_lists(a, b) for a, b in zip(out["authors_list"], df[mal_authors_col].apply(parse_list_like))
        ]

    out["tags_list"] = df[bgm_tags_col].apply(parse_list_like) if bgm_tags_col else [[] for _ in range(len(df))]
    out["genres_list"] = df[mal_genres_col].apply(parse_list_like) if mal_genres_col else [[] for _ in range(len(df))]
    out["themes_list"] = df[mal_themes_col].apply(parse_list_like) if mal_themes_col else [[] for _ in range(len(df))]
    out["demographic_list"] = df[mal_demo_col].apply(parse_list_like) if mal_demo_col else [[] for _ in range(len(df))]
    out["publishers_list"] = df[bgm_pub_col].apply(parse_list_like) if bgm_pub_col else [[] for _ in range(len(df))]
    out["serialization_list"] = df[mal_serial_col].apply(parse_list_like) if mal_serial_col else [[] for _ in range(len(df))]

    out["content_tags_list"] = out.apply(
        lambda r: merge_lists(
            r["tags_list"],
            r["genres_list"],
            r["themes_list"],
            r["demographic_list"]
        ),
        axis=1
    )

    # =========================
    # 7. 简介文本
    # =========================
    bgm_summary_col = pick_first_existing_col(df, ["bgm_summary"])
    mal_desc_col = pick_first_existing_col(df, ["mal_description"])
    mal_bg_col = pick_first_existing_col(df, ["mal_background"])

    out["bgm_summary"] = df[bgm_summary_col].apply(clean_text) if bgm_summary_col else ""
    out["mal_description"] = df[mal_desc_col].apply(clean_text) if mal_desc_col else ""
    out["mal_background"] = df[mal_bg_col].apply(clean_text) if mal_bg_col else ""

    out["description_text"] = (
        out["bgm_summary"].fillna("") + " " +
        out["mal_description"].fillna("") + " " +
        out["mal_background"].fillna("")
    ).str.strip()

    out["meta_text"] = (
        out["title_display"].fillna("") + " " +
        out["authors_list"].apply(join_for_text).fillna("") + " " +
        out["publishers_list"].apply(join_for_text).fillna("") + " " +
        out["serialization_list"].apply(join_for_text).fillna("") + " " +
        out["content_tags_list"].apply(join_for_text).fillna("")
    ).str.strip().apply(normalize_text_for_join)

    out["content_text"] = (
        out["meta_text"].fillna("") + " " +
        out["description_text"].fillna("").apply(normalize_text_for_join)
    ).str.strip()

    # =========================
    # 8. 分数 / 热度 / 状态
    # =========================
    score_cols = [
        "bgm_score", "bgm_vote_count", "bgm_rank",
        "mal_score", "mal_vote_count", "mal_ranked", "mal_popularity", "mal_members", "mal_favorited",
        "cs_rating", "cs_points", "cs_vote_count",
        "cs_star_5", "cs_star_4", "cs_star_3", "cs_star_2", "cs_star_1"
    ]

    for c in score_cols:
        if c in df.columns:
            out[c] = df[c].apply(safe_float)
        else:
            out[c] = 0.0

    # 收藏行为（Bangumi）
    fav_cols = [
        "bgm_favorites_wish",
        "bgm_favorites_done",
        "bgm_favorites_doing",
        "bgm_favorites_on_hold",
        "bgm_favorites_dropped"
    ]
    for c in fav_cols:
        if c in df.columns:
            out[c] = df[c].apply(safe_int)
        else:
            out[c] = 0

    # 其他基础字段
    out["bgm_type"] = df["bgm_type"].apply(clean_text) if "bgm_type" in df.columns else ""
    out["bgm_date"] = df["bgm_date"].apply(clean_text) if "bgm_date" in df.columns else ""
    out["mal_item_type"] = df["mal_item_type"].apply(clean_text) if "mal_item_type" in df.columns else ""
    out["mal_status"] = df["mal_status"].apply(standardize_status) if "mal_status" in df.columns else ""
    out["mal_publishing_date"] = df["mal_publishing_date"].apply(clean_text) if "mal_publishing_date" in df.columns else ""
    out["bgm_isbn"] = df["bgm_isbn"].apply(clean_text) if "bgm_isbn" in df.columns else ""
    out["bgm_nsfw"] = df["bgm_nsfw"].astype(str).apply(clean_text) if "bgm_nsfw" in df.columns else ""

    # 派生统计
    out["author_count"] = out["authors_list"].apply(len)
    out["publisher_count"] = out["publishers_list"].apply(len)
    out["tag_count"] = out["tags_list"].apply(len)
    out["genre_count"] = out["genres_list"].apply(len)
    out["theme_count"] = out["themes_list"].apply(len)
    out["demographic_count"] = out["demographic_list"].apply(len)

    # 站点覆盖
    out["site_coverage_count"] = (
        (out["bgm_id"] != "").astype(int) +
        (out["mal_id"] != "").astype(int) +
        (out["cs_id"] != "").astype(int)
    )
    out["site_coverage_ratio"] = out["site_coverage_count"] / 3.0

    # 收藏行为总量
    out["bgm_behavior_total"] = (
        out["bgm_favorites_wish"] +
        out["bgm_favorites_done"] +
        out["bgm_favorites_doing"] +
        out["bgm_favorites_on_hold"] +
        out["bgm_favorites_dropped"]
    )

    # 粗略地区/文化来源
    out["origin_region_hint"] = df.apply(detect_origin_region, axis=1)

    # =========================
    # 9. JSON 化
    # =========================
    json_cols = [
        "authors_list",
        "tags_list",
        "genres_list",
        "themes_list",
        "demographic_list",
        "publishers_list",
        "serialization_list",
        "content_tags_list"
    ]
    for c in json_cols:
        out[f"{c}_json"] = out[c].apply(list_to_json)

    # =========================
    # 10. 清洗 / 去重
    # =========================
    out = out[out["manga_uid"].astype(str).str.strip() != ""].copy()

    # 去掉明显无标题条目
    out = out[out["title_display"].astype(str).str.strip() != ""].copy()

    # 去重：以 manga_uid 为准
    out = out.drop_duplicates(subset=["manga_uid"], keep="first").reset_index(drop=True)

    # =========================
    # 11. 输出
    # =========================
    preview_cols = [
        "manga_uid",
        "title_display",
        "bgm_id",
        "mal_id",
        "cs_id",
        "site_coverage_count",
        "match_method",
        "bgm_score",
        "mal_score",
        "cs_rating",
        "author_count",
        "tag_count",
        "genre_count",
        "theme_count",
        "bgm_behavior_total"
    ]

    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out):,}")
    print(f"站点覆盖>=2 的条目数: {(out['site_coverage_count'] >= 2).sum():,}")
    print(f"含 Bangumi 行为数据的条目数: {(out['bgm_behavior_total'] > 0).sum():,}")

    print("\n前5行预览：")
    print(out[[c for c in preview_cols if c in out.columns]].head(5).to_string(index=False))


if __name__ == "__main__":
    main()