import os
import re
import json
import html
import numpy as np
import pandas as pd


# =========================
# 1. 路径
# =========================
INPUT_PATH = r"BGM&MAL&ANK_Anime_Final.csv"
OUTPUT_PATH = r"anime_creator_profile.csv"


def pick_first_existing_col(df: pd.DataFrame, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def normalize_id_value(x):
    if pd.isna(x):
        return ""
    return str(x).strip().replace(".0", "").split(".")[0]


def normalize_id_series(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(".0", "", regex=False)
        .str.split(".")
        .str[0]
    )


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


def choose_best_title(row):
    candidates = [
        row.get("Chinese_title", ""),
        row.get("中文名[CN]", ""),
        row.get("bangumi_title_cn", ""),
        row.get("title", ""),
        row.get("英文名[EN]", ""),
        row.get("日文名[JP]", ""),
        row.get("bangumi_title_jp", "")
    ]
    for c in candidates:
        c = clean_text(c)
        if c:
            return c
    return ""


def build_unified_anime_id(df: pd.DataFrame) -> pd.Series:
    mal_col = pick_first_existing_col(df, ["myanimelist_id"])
    bgm_col = pick_first_existing_col(df, ["bangumi_id"])
    ank_col = pick_first_existing_col(df, ["anikore_id"])

    unified = pd.Series([None] * len(df), index=df.index, dtype="object")

    if mal_col:
        unified = unified.fillna(normalize_id_series(df[mal_col]))
    if bgm_col:
        unified = unified.fillna(normalize_id_series(df[bgm_col]))
    if ank_col:
        unified = unified.fillna(normalize_id_series(df[ank_col]))

    unified = unified.fillna(pd.Series([f"row_{i}" for i in range(len(df))], index=df.index))
    return unified


def split_multi_value_text(x):
    """
    尽量鲁棒地拆多值字段
    """
    text = clean_text(x)
    if not text:
        return []

    # 常见分隔符统一
    text = text.replace("｜", "|")
    text = text.replace("、", "|")
    text = text.replace("，", "|")
    text = text.replace(",", "|")
    text = text.replace(";", "|")
    text = text.replace("；", "|")
    text = text.replace("/", "|")
    text = text.replace("\\", "|")
    text = text.replace(" / ", "|")
    text = text.replace(" · ", "|")
    text = text.replace("・", "|")

    parts = [p.strip() for p in text.split("|") if p.strip()]

    # 去掉无效占位
    bad_values = {
        "", "-", "--", "nan", "none", "null", "unknown", "?", "n/a", "未填写", "暂无"
    }

    cleaned = []
    for p in parts:
        p2 = clean_text(p)
        if p2.lower() in bad_values:
            continue
        cleaned.append(p2)

    # 去重保序
    cleaned = list(dict.fromkeys(cleaned))
    return cleaned


def merge_lists(*lists):
    merged = []
    for lst in lists:
        if not isinstance(lst, list):
            continue
        merged.extend(lst)
    return list(dict.fromkeys([x for x in merged if x]))


def list_to_json(lst):
    return json.dumps(lst, ensure_ascii=False)


def join_for_text(lst):
    if not lst:
        return ""
    return " | ".join(lst)


def main():
    print("========== 开始构建 anime_creator_profile.csv ==========")

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"找不到输入文件: {INPUT_PATH}")

    df = pd.read_csv(INPUT_PATH, low_memory=False)
    print(f"输入主表行数: {len(df):,}")

    out = pd.DataFrame()
    out["anime_uid"] = build_unified_anime_id(df)
    out["title_display"] = df.apply(choose_best_title, axis=1)

    # 保留原始站点 ID，便于后续回查
    for col in ["myanimelist_id", "bangumi_id", "anikore_id"]:
        if col in df.columns:
            out[col] = df[col]

    # =========================
    # 2. 主特征字段
    # =========================
    # 基础题材
    genres_col = pick_first_existing_col(df, ["Genres", "Genre", "bangumi_genre"])
    themes_col = pick_first_existing_col(df, ["Themes"])
    demographic_col = pick_first_existing_col(df, ["Demographic", "bangumi_audience"])
    source_col = pick_first_existing_col(df, ["Source", "bangumi_source"])

    # 机构
    studios_col = pick_first_existing_col(df, ["Studios", "制作公司", "bangumi_animation_production"])
    producers_col = pick_first_existing_col(df, ["Producers", "bangumi_producer", "bangumi_production"])

    # Bangumi 制作人员字段
    director_col = pick_first_existing_col(df, ["bangumi_director"])
    series_comp_col = pick_first_existing_col(df, ["bangumi_series_composition"])
    script_col = pick_first_existing_col(df, ["bangumi_script"])
    storyboard_col = pick_first_existing_col(df, ["bangumi_storyboard"])
    ep_director_col = pick_first_existing_col(df, ["bangumi_episode_director"])
    char_ori_design_col = pick_first_existing_col(df, ["bangumi_character_original_design"])
    char_design_col = pick_first_existing_col(df, ["bangumi_character_design"])
    mech_design_col = pick_first_existing_col(df, ["bangumi_mechanical_design"])
    chief_anim_dir_col = pick_first_existing_col(df, ["bangumi_chief_animation_director"])
    anim_dir_col = pick_first_existing_col(df, ["bangumi_animation_director"])
    art_director_col = pick_first_existing_col(df, ["bangumi_art_director"])
    color_design_col = pick_first_existing_col(df, ["bangumi_color_design"])
    photography_col = pick_first_existing_col(df, ["bangumi_photography_director"])
    music_col = pick_first_existing_col(df, ["bangumi_music"])
    sound_director_col = pick_first_existing_col(df, ["bangumi_sound_director"])
    sound_effects_col = pick_first_existing_col(df, ["bangumi_sound_effects"])
    original_work_col = pick_first_existing_col(df, ["bangumi_original_work"])
    planning_col = pick_first_existing_col(df, ["bangumi_planning"])
    production_coop_col = pick_first_existing_col(df, ["bangumi_production_cooperation"])
    production_col = pick_first_existing_col(df, ["bangumi_production"])
    animation_production_col = pick_first_existing_col(df, ["bangumi_animation_production"])

    # 标签
    tag_cols = [
        c for c in [
            "标签（标记量前十）",
            "官方标签",
            "bangumi_tags",
            "bangumi_category"
        ] if c in df.columns
    ]

    # =========================
    # 3. 多值结构化
    # =========================
    out["genres_list"] = df[genres_col].apply(split_multi_value_text) if genres_col else [[] for _ in range(len(df))]
    out["themes_list"] = df[themes_col].apply(split_multi_value_text) if themes_col else [[] for _ in range(len(df))]
    out["demographic_list"] = df[demographic_col].apply(split_multi_value_text) if demographic_col else [[] for _ in range(len(df))]
    out["source_list"] = df[source_col].apply(split_multi_value_text) if source_col else [[] for _ in range(len(df))]

    out["studios_list"] = df[studios_col].apply(split_multi_value_text) if studios_col else [[] for _ in range(len(df))]
    out["producers_list"] = df[producers_col].apply(split_multi_value_text) if producers_col else [[] for _ in range(len(df))]

    out["director_list"] = df[director_col].apply(split_multi_value_text) if director_col else [[] for _ in range(len(df))]
    out["series_composition_list"] = df[series_comp_col].apply(split_multi_value_text) if series_comp_col else [[] for _ in range(len(df))]
    out["script_list"] = df[script_col].apply(split_multi_value_text) if script_col else [[] for _ in range(len(df))]
    out["storyboard_list"] = df[storyboard_col].apply(split_multi_value_text) if storyboard_col else [[] for _ in range(len(df))]
    out["episode_director_list"] = df[ep_director_col].apply(split_multi_value_text) if ep_director_col else [[] for _ in range(len(df))]
    out["character_original_design_list"] = df[char_ori_design_col].apply(split_multi_value_text) if char_ori_design_col else [[] for _ in range(len(df))]
    out["character_design_list"] = df[char_design_col].apply(split_multi_value_text) if char_design_col else [[] for _ in range(len(df))]
    out["mechanical_design_list"] = df[mech_design_col].apply(split_multi_value_text) if mech_design_col else [[] for _ in range(len(df))]
    out["chief_animation_director_list"] = df[chief_anim_dir_col].apply(split_multi_value_text) if chief_anim_dir_col else [[] for _ in range(len(df))]
    out["animation_director_list"] = df[anim_dir_col].apply(split_multi_value_text) if anim_dir_col else [[] for _ in range(len(df))]
    out["art_director_list"] = df[art_director_col].apply(split_multi_value_text) if art_director_col else [[] for _ in range(len(df))]
    out["color_design_list"] = df[color_design_col].apply(split_multi_value_text) if color_design_col else [[] for _ in range(len(df))]
    out["photography_director_list"] = df[photography_col].apply(split_multi_value_text) if photography_col else [[] for _ in range(len(df))]
    out["music_staff_list"] = df[music_col].apply(split_multi_value_text) if music_col else [[] for _ in range(len(df))]
    out["sound_director_list"] = df[sound_director_col].apply(split_multi_value_text) if sound_director_col else [[] for _ in range(len(df))]
    out["sound_effects_list"] = df[sound_effects_col].apply(split_multi_value_text) if sound_effects_col else [[] for _ in range(len(df))]
    out["original_work_list"] = df[original_work_col].apply(split_multi_value_text) if original_work_col else [[] for _ in range(len(df))]
    out["planning_list"] = df[planning_col].apply(split_multi_value_text) if planning_col else [[] for _ in range(len(df))]
    out["production_cooperation_list"] = df[production_coop_col].apply(split_multi_value_text) if production_coop_col else [[] for _ in range(len(df))]
    out["production_list"] = df[production_col].apply(split_multi_value_text) if production_col else [[] for _ in range(len(df))]
    out["animation_production_list"] = df[animation_production_col].apply(split_multi_value_text) if animation_production_col else [[] for _ in range(len(df))]

    # 标签聚合
    tag_lists = []
    for i in range(len(df)):
        merged = []
        for col in tag_cols:
            merged.extend(split_multi_value_text(df.iloc[i][col]))
        tag_lists.append(list(dict.fromkeys(merged)))
    out["tags_list"] = tag_lists

    # =========================
    # 4. 构造更高层的聚合特征
    # =========================
    out["creator_core_list"] = out.apply(
        lambda r: merge_lists(
            r["director_list"],
            r["series_composition_list"],
            r["script_list"],
            r["character_design_list"],
            r["music_staff_list"],
            r["studios_list"],
            r["animation_production_list"]
        ),
        axis=1
    )

    out["creator_extended_list"] = out.apply(
        lambda r: merge_lists(
            r["creator_core_list"],
            r["storyboard_list"],
            r["episode_director_list"],
            r["character_original_design_list"],
            r["mechanical_design_list"],
            r["chief_animation_director_list"],
            r["animation_director_list"],
            r["art_director_list"],
            r["color_design_list"],
            r["photography_director_list"],
            r["sound_director_list"],
            r["sound_effects_list"],
            r["planning_list"],
            r["production_cooperation_list"],
            r["production_list"],
            r["producers_list"],
            r["original_work_list"]
        ),
        axis=1
    )

    out["theme_meta_list"] = out.apply(
        lambda r: merge_lists(
            r["genres_list"],
            r["themes_list"],
            r["demographic_list"],
            r["source_list"],
            r["tags_list"]
        ),
        axis=1
    )

    # =========================
    # 5. 文本特征（后面 A5.4 可直接 TF-IDF）
    # =========================
    out["creator_text"] = out["creator_extended_list"].apply(join_for_text).apply(normalize_text_for_join)
    out["theme_text"] = out["theme_meta_list"].apply(join_for_text).apply(normalize_text_for_join)
    out["studio_text"] = out["studios_list"].apply(join_for_text).apply(normalize_text_for_join)

    out["creator_theme_text"] = (
        out["creator_text"].fillna("") + " " +
        out["theme_text"].fillna("") + " " +
        out["studio_text"].fillna("")
    ).str.strip()

    # =========================
    # 6. 一些统计特征
    # =========================
    out["creator_core_count"] = out["creator_core_list"].apply(len)
    out["creator_extended_count"] = out["creator_extended_list"].apply(len)
    out["studio_count"] = out["studios_list"].apply(len)
    out["genre_count"] = out["genres_list"].apply(len)
    out["theme_count"] = out["themes_list"].apply(len)
    out["tag_count"] = out["tags_list"].apply(len)

    # =========================
    # 7. JSON 化，便于后续直接读取
    # =========================
    json_cols = [
        "genres_list",
        "themes_list",
        "demographic_list",
        "source_list",
        "studios_list",
        "producers_list",
        "director_list",
        "series_composition_list",
        "script_list",
        "storyboard_list",
        "episode_director_list",
        "character_original_design_list",
        "character_design_list",
        "mechanical_design_list",
        "chief_animation_director_list",
        "animation_director_list",
        "art_director_list",
        "color_design_list",
        "photography_director_list",
        "music_staff_list",
        "sound_director_list",
        "sound_effects_list",
        "original_work_list",
        "planning_list",
        "production_cooperation_list",
        "production_list",
        "animation_production_list",
        "tags_list",
        "creator_core_list",
        "creator_extended_list",
        "theme_meta_list"
    ]

    for c in json_cols:
        out[f"{c}_json"] = out[c].apply(list_to_json)

    # =========================
    # 8. 保留列并输出
    # =========================
    keep_cols = [
        "anime_uid",
        "title_display",
        "myanimelist_id",
        "bangumi_id",
        "anikore_id",
        "creator_text",
        "theme_text",
        "studio_text",
        "creator_theme_text",
        "creator_core_count",
        "creator_extended_count",
        "studio_count",
        "genre_count",
        "theme_count",
        "tag_count",
    ] + [f"{c}_json" for c in json_cols if f"{c}_json" in out.columns]

    keep_cols = [c for c in keep_cols if c in out.columns]
    out = out[keep_cols]

    # 去重
    out = out.drop_duplicates(subset=["anime_uid"], keep="first").reset_index(drop=True)
    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("\n========== 构建完成 ==========")
    print(f"输出文件: {OUTPUT_PATH}")
    print(f"总行数: {len(out):,}")

    preview_cols = [
        "anime_uid",
        "title_display",
        "creator_core_count",
        "studio_count",
        "genre_count",
        "theme_count",
        "tag_count",
        "creator_text",
        "theme_text"
    ]
    preview_cols = [c for c in preview_cols if c in out.columns]

    print("\n前5行预览：")
    print(out[preview_cols].head(5).to_string(index=False))

if __name__ == "__main__":
    main()