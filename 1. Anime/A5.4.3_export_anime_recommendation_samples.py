import pandas as pd

INPUT_PATH = r"anime_recommendations_v4.csv"
OUTPUT_PATH = r"anime_recommendation_samples.csv"

TARGET_TITLES = [
    "星际牛仔",
    "CLANNAD",
    "枪神",
    "命运石之门",
    "AIR",
    "钢之炼金术师"
]

TOPN = 15

KEEP_COLS = [
    "source_title_display",
    "region",
    "rank",
    "rec_anime_uid",
    "rec_title_display"
]

def main():
    df = pd.read_csv(INPUT_PATH, low_memory=False)

    rows = []
    for title in TARGET_TITLES:
        sub = df[df["source_title_display"].astype(str).str.lower() == title.lower()].copy()
        if len(sub) == 0:
            continue

        for region in ["cn", "jp", "en"]:
            region_sub = (
                sub[sub["region"].astype(str).str.lower() == region]
                .sort_values("rank")
                .head(TOPN)
            )
            rows.append(region_sub)

    if not rows:
        raise ValueError("没有匹配到任何目标标题，请检查 TARGET_TITLES 或输入文件。")

    out = pd.concat(rows, ignore_index=True)
    out = out[[c for c in KEEP_COLS if c in out.columns]]
    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("导出完成：", OUTPUT_PATH)
    print("总行数：", len(out))
    print(out.head(20).to_string(index=False))

if __name__ == "__main__":
    main()