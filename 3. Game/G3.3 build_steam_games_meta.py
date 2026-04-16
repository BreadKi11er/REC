import os
import time
import json
import random
import requests
import pandas as pd

# =========================
# 1. 改这里的路径
# =========================
REVIEWS_PATH = r"Steam_Reviews.csv"
OUTPUT_PATH = r"steam_games_meta.csv"

# 断点续跑时会读取这个文件
RESUME_IF_EXISTS = True

# 请求参数
REQUEST_TIMEOUT = 15
SLEEP_BASE = 0.25
SAVE_EVERY = 50

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def normalize_app_id(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


def clean_text(x):
    if x is None:
        return ""
    x = str(x)
    return " ".join(x.replace("\r", " ").replace("\n", " ").replace("\t", " ").split())


def join_name_list(items, key="description"):
    if not items:
        return ""
    vals = []
    for item in items:
        if isinstance(item, dict):
            val = item.get(key, "")
            if val:
                vals.append(str(val))
        elif item:
            vals.append(str(item))
    return " | ".join(vals)


def safe_get(d, *keys, default=""):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def fetch_app_details(session: requests.Session, app_id: str, retries: int = 3):
    """
    调 Steam 商店 appdetails 接口获取单个 app 的元数据。
    """
    url = "https://store.steampowered.com/api/appdetails"
    params = {
        "appids": app_id,
        "l": "english",
        "cc": "us"
    }

    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, params=params, timeout=REQUEST_TIMEOUT, headers=HEADERS)
            resp.raise_for_status()
            data = resp.json()

            if app_id not in data:
                return {
                    "app_id": app_id,
                    "fetch_success": 0,
                    "type": "",
                    "name": "",
                    "steam_app_name": "",
                    "short_description": "",
                    "about_the_game": "",
                    "detailed_description": "",
                    "genres": "",
                    "categories": "",
                    "supported_languages": "",
                    "developers": "",
                    "publishers": "",
                    "release_date": "",
                    "is_free": "",
                    "required_age": "",
                    "price_initial": "",
                    "price_final": "",
                    "recommendations_total": "",
                    "metacritic_score": "",
                    "website": "",
                    "header_image": "",
                    "notes": "app_id_not_in_response"
                }

            root = data[app_id]
            success = root.get("success", False)
            payload = root.get("data", {}) if success else {}

            if not success or not payload:
                return {
                    "app_id": app_id,
                    "fetch_success": 0,
                    "type": "",
                    "name": "",
                    "steam_app_name": "",
                    "short_description": "",
                    "about_the_game": "",
                    "detailed_description": "",
                    "genres": "",
                    "categories": "",
                    "supported_languages": "",
                    "developers": "",
                    "publishers": "",
                    "release_date": "",
                    "is_free": "",
                    "required_age": "",
                    "price_initial": "",
                    "price_final": "",
                    "recommendations_total": "",
                    "metacritic_score": "",
                    "website": "",
                    "header_image": "",
                    "notes": "success_false_or_empty_data"
                }

            price_overview = payload.get("price_overview", {}) or {}
            recs = payload.get("recommendations", {}) or {}
            metacritic = payload.get("metacritic", {}) or {}

            row = {
                "app_id": str(payload.get("steam_appid", app_id)),
                "fetch_success": 1,
                "type": clean_text(payload.get("type", "")),
                "name": clean_text(payload.get("name", "")),
                "steam_app_name": clean_text(payload.get("name", "")),
                "short_description": clean_text(payload.get("short_description", "")),
                "about_the_game": clean_text(payload.get("about_the_game", "")),
                "detailed_description": clean_text(payload.get("detailed_description", "")),
                "genres": join_name_list(payload.get("genres", []), key="description"),
                "categories": join_name_list(payload.get("categories", []), key="description"),
                "supported_languages": clean_text(payload.get("supported_languages", "")),
                "developers": " | ".join(payload.get("developers", []) or []),
                "publishers": " | ".join(payload.get("publishers", []) or []),
                "release_date": clean_text(safe_get(payload, "release_date", "date", default="")),
                "is_free": int(bool(payload.get("is_free", False))),
                "required_age": clean_text(payload.get("required_age", "")),
                "price_initial": price_overview.get("initial", ""),
                "price_final": price_overview.get("final", ""),
                "recommendations_total": recs.get("total", ""),
                "metacritic_score": metacritic.get("score", ""),
                "website": clean_text(payload.get("website", "")),
                "header_image": clean_text(payload.get("header_image", "")),
                "notes": ""
            }
            return row

        except Exception as e:
            if attempt == retries:
                return {
                    "app_id": app_id,
                    "fetch_success": 0,
                    "type": "",
                    "name": "",
                    "steam_app_name": "",
                    "short_description": "",
                    "about_the_game": "",
                    "detailed_description": "",
                    "genres": "",
                    "categories": "",
                    "supported_languages": "",
                    "developers": "",
                    "publishers": "",
                    "release_date": "",
                    "is_free": "",
                    "required_age": "",
                    "price_initial": "",
                    "price_final": "",
                    "recommendations_total": "",
                    "metacritic_score": "",
                    "website": "",
                    "header_image": "",
                    "notes": f"request_error: {str(e)}"
                }
            time.sleep(1.2 * attempt + random.random() * 0.5)

    return None


def main():
    print("========== 开始构建 steam_games_meta.csv ==========")

    if not os.path.exists(REVIEWS_PATH):
        raise FileNotFoundError(f"找不到评论文件: {REVIEWS_PATH}")

    reviews_df = pd.read_csv(REVIEWS_PATH, low_memory=False)

    review_appid_col = pick_first_existing_col(reviews_df, ["app_id", "appid", "AppID"])
    if review_appid_col is None:
        raise ValueError("Steam_Reviews.csv 找不到 app_id/appid/AppID 列")

    reviews_df["app_id"] = normalize_app_id(reviews_df[review_appid_col])

    app_ids = (
        reviews_df["app_id"]
        .dropna()
        .astype(str)
        .str.strip()
    )
    app_ids = app_ids[app_ids.str.fullmatch(r"\d+")]
    app_ids = sorted(app_ids.unique(), key=lambda x: int(x))

    print(f"评论集中唯一合法数字 app_id 数: {len(app_ids):,}")

    done_ids = set()
    all_rows = []

    if RESUME_IF_EXISTS and os.path.exists(OUTPUT_PATH):
        old_df = pd.read_csv(OUTPUT_PATH, low_memory=False)
        if "app_id" in old_df.columns:
            old_df["app_id"] = normalize_app_id(old_df["app_id"])
            old_df["app_id"] = old_df["app_id"].astype(str)
            done_ids = set(old_df["app_id"].dropna().unique())
            all_rows = old_df.to_dict(orient="records")
            print(f"检测到已有输出文件，将断点续跑。已完成: {len(done_ids):,}")

    pending_ids = [x for x in app_ids if x not in done_ids]
    print(f"待抓取 app_id 数: {len(pending_ids):,}")

    session = requests.Session()

    for idx, app_id in enumerate(pending_ids, start=1):
        row = fetch_app_details(session, app_id)
        all_rows.append(row)

        if idx % 20 == 0:
            print(f"已抓取 {idx:,} / {len(pending_ids):,}")

        if idx % SAVE_EVERY == 0:
            tmp_df = pd.DataFrame(all_rows)
            tmp_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
            print(f"已中间保存到: {OUTPUT_PATH}")

        time.sleep(SLEEP_BASE + random.random() * 0.15)

    out_df = pd.DataFrame(all_rows)

    # 去重，保留最后一次结果
    out_df["app_id"] = normalize_app_id(out_df["app_id"])
    out_df = out_df.drop_duplicates(subset=["app_id"], keep="last").reset_index(drop=True)

    # 排序
    out_df["app_id_int"] = pd.to_numeric(out_df["app_id"], errors="coerce")
    out_df = out_df.sort_values("app_id_int", ascending=True).drop(columns=["app_id_int"])

    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    success_cnt = int((pd.to_numeric(out_df["fetch_success"], errors="coerce").fillna(0) == 1).sum())

    print("========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总 app 数: {len(out_df):,}")
    print(f"成功抓取数: {success_cnt:,}")
    print(f"成功率: {success_cnt / len(out_df):.2%}" if len(out_df) > 0 else "成功率: 0.00%")

    preview_cols = [
        "app_id", "name", "genres", "categories",
        "short_description", "supported_languages", "fetch_success", "notes"
    ]
    preview_cols = [c for c in preview_cols if c in out_df.columns]
    print("\n前5行预览:")
    print(out_df[preview_cols].head(5).to_string(index=False))


if __name__ == "__main__":
    main()