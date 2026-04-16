import os
import time
import random
import requests
import pandas as pd

META_PATH = r"steam_games_meta.csv"
OUTPUT_PATH = r"steam_games_meta.csv"

# 只补抓失败项；你也可以改成只抓某个 app_id
set()  # 先只补 No Case；如果想全部失败项一起补，就改成 set()

REQUEST_TIMEOUT = 20
MAX_RETRIES = 6
BASE_SLEEP = 2.5

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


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
    return " ".join(str(x).replace("\r", " ").replace("\n", " ").replace("\t", " ").split())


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


def fetch_app_details(session: requests.Session, app_id: str):
    url = "https://store.steampowered.com/api/appdetails"
    params = {
        "appids": app_id,
        "l": "english",
        "cc": "us"
    }

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = session.get(url, params=params, timeout=REQUEST_TIMEOUT, headers=HEADERS)

            if resp.status_code == 429:
                wait_s = BASE_SLEEP * attempt + random.uniform(1.0, 3.0)
                print(f"[429] app_id={app_id}, attempt={attempt}, sleep={wait_s:.1f}s")
                time.sleep(wait_s)
                continue

            resp.raise_for_status()
            data = resp.json()

            if app_id not in data:
                return {
                    "app_id": app_id,
                    "fetch_success": 0,
                    "name": "",
                    "short_description": "",
                    "about_the_game": "",
                    "genres": "",
                    "categories": "",
                    "supported_languages": "",
                    "developers": "",
                    "publishers": "",
                    "notes": "app_id_not_in_response"
                }

            root = data[app_id]
            success = root.get("success", False)
            payload = root.get("data", {}) if success else {}

            if not success or not payload:
                return {
                    "app_id": app_id,
                    "fetch_success": 0,
                    "name": "",
                    "short_description": "",
                    "about_the_game": "",
                    "genres": "",
                    "categories": "",
                    "supported_languages": "",
                    "developers": "",
                    "publishers": "",
                    "notes": "success_false_or_empty_data"
                }

            return {
                "app_id": str(payload.get("steam_appid", app_id)),
                "fetch_success": 1,
                "name": clean_text(payload.get("name", "")),
                "short_description": clean_text(payload.get("short_description", "")),
                "about_the_game": clean_text(payload.get("about_the_game", "")),
                "genres": join_name_list(payload.get("genres", []), key="description"),
                "categories": join_name_list(payload.get("categories", []), key="description"),
                "supported_languages": clean_text(payload.get("supported_languages", "")),
                "developers": " | ".join(payload.get("developers", []) or []),
                "publishers": " | ".join(payload.get("publishers", []) or []),
                "notes": ""
            }

        except Exception as e:
            if attempt == MAX_RETRIES:
                return {
                    "app_id": app_id,
                    "fetch_success": 0,
                    "name": "",
                    "short_description": "",
                    "about_the_game": "",
                    "genres": "",
                    "categories": "",
                    "supported_languages": "",
                    "developers": "",
                    "publishers": "",
                    "notes": f"request_error: {str(e)}"
                }

            wait_s = BASE_SLEEP * attempt + random.uniform(0.5, 2.0)
            print(f"[ERR] app_id={app_id}, attempt={attempt}, sleep={wait_s:.1f}s, err={e}")
            time.sleep(wait_s)

    return None


def main():
    if not os.path.exists(META_PATH):
        raise FileNotFoundError(f"找不到文件: {META_PATH}")

    df = pd.read_csv(META_PATH, low_memory=False)
    df["app_id"] = normalize_app_id(df["app_id"])

    if "fetch_success" not in df.columns:
        raise ValueError("steam_games_meta.csv 缺少 fetch_success 列")

    failed_df = df[pd.to_numeric(df["fetch_success"], errors="coerce").fillna(0) != 1].copy()

    #if ONLY_APP_IDS:
       # failed_df = failed_df[failed_df["app_id"].isin(ONLY_APP_IDS)].copy()

    print("待补抓数量:", len(failed_df))
    if len(failed_df) == 0:
        print("没有需要补抓的项。")
        return

    session = requests.Session()
    updated_rows = []

    for idx, row in failed_df.iterrows():
        app_id = row["app_id"]
        print(f"补抓 app_id={app_id}")
        new_row = fetch_app_details(session, app_id)
        updated_rows.append(new_row)
        time.sleep(random.uniform(2.0, 4.0))

    updated_df = pd.DataFrame(updated_rows)
    updated_df["app_id"] = normalize_app_id(updated_df["app_id"])

    # 用新结果覆盖旧结果
    base_df = df[~df["app_id"].isin(updated_df["app_id"])].copy()
    out_df = pd.concat([base_df, updated_df], ignore_index=True)
    out_df = out_df.drop_duplicates(subset=["app_id"], keep="last").reset_index(drop=True)

    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n补抓完成。")
    print(out_df[out_df["app_id"].isin(updated_df["app_id"])][
        ["app_id", "fetch_success", "name", "genres", "categories", "notes"]
    ].to_string(index=False))


if __name__ == "__main__":
    main()