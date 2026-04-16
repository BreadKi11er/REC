import pandas as pd

INPUT_PATH = r"manga_recommendations_v2.csv"
OUTPUT_PATH = r"manga_recommendation_samples.csv"

TARGET_TITLES = [
    "链锯人",
    "炎拳",
    "20世纪少年",
    "约定的梦幻岛",
    "蓦然回首",
    "再见绘梨",
    "进击的巨人",
    "间谍过家家"
]

TOPN = 15

KEEP_COLS = [
    "source_title_display",
    "region",
    "rank",
    "rec_manga_uid",
    "rec_title_display",
    "final_score",
    "content_similarity",
    "structure_similarity",
    "review_nlp_similarity",
    "region_stat_alignment",
    "quality_score",
    "site_coverage_count"
]

def main():
    print("========== 开始导出漫画推荐抽样 ==========")

    df = pd.read_csv(INPUT_PATH, low_memory=False)

    rows = []
    for title in TARGET_TITLES:
        sub = df[df["source_title_display"].astype(str).str.strip() == title].copy()
        if len(sub) == 0:
            continue

        for region in ["cn", "jp", "en"]:
            region_sub = (
                sub[sub["region"].astype(str).str.lower() == region]
                .sort_values("rank")
                .head(TOPN)
            )
            if len(region_sub) > 0:
                rows.append(region_sub)

    if not rows:
        raise ValueError("没有匹配到任何目标标题，请检查 TARGET_TITLES。")

    out = pd.concat(rows, ignore_index=True)
    out = out[[c for c in KEEP_COLS if c in out.columns]]
    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("========== 导出完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out):,}")

    print("\n前20行预览：")
    print(out.head(20).to_string(index=False))


if __name__ == "__main__":
    main()