# manga_region_review_profile.csv digest

## 1. 基本信息
- 扫描行数: 10,345
- 列数: 108
- 全部列名: manga_uid, title_display, region, review_count, positive_count, neutral_count, negative_count, avg_sentiment_score, positive_ratio, neutral_ratio, negative_ratio, raw_score_mean, text_sentiment_mean, score_sentiment_mean, vote_sentiment_consistency, unique_user_count, story_mention_count, story_mention_ratio, story_avg_sentiment, story_positive_strength, story_negative_strength, character_mention_count, character_mention_ratio, character_avg_sentiment, character_positive_strength, character_negative_strength, art_mention_count, art_mention_ratio, art_avg_sentiment, art_positive_strength, art_negative_strength, emotion_mention_count, emotion_mention_ratio, emotion_avg_sentiment, emotion_positive_strength, emotion_negative_strength, pacing_mention_count, pacing_mention_ratio, pacing_avg_sentiment, pacing_positive_strength, pacing_negative_strength, worldbuilding_mention_count, worldbuilding_mention_ratio, worldbuilding_avg_sentiment, worldbuilding_positive_strength, worldbuilding_negative_strength, theme_depth_mention_count, theme_depth_mention_ratio, theme_depth_avg_sentiment, theme_depth_positive_strength, theme_depth_negative_strength, action_mention_count, action_mention_ratio, action_avg_sentiment, action_positive_strength, action_negative_strength, comedy_mention_count, comedy_mention_ratio, comedy_avg_sentiment, comedy_positive_strength, comedy_negative_strength, romance_mention_count, romance_mention_ratio, romance_avg_sentiment, romance_positive_strength, romance_negative_strength, darkness_mention_count, darkness_mention_ratio, darkness_avg_sentiment, darkness_positive_strength, darkness_negative_strength, readability_mention_count, readability_mention_ratio, readability_avg_sentiment, readability_positive_strength, readability_negative_strength, top_aspects_json, top_keywords_json, aspect_vector_json, mention_vector_json, avg_sentiment_score_region_delta, positive_ratio_region_delta, negative_ratio_region_delta, raw_score_mean_region_delta, story_avg_sentiment_region_delta, character_avg_sentiment_region_delta, art_avg_sentiment_region_delta, emotion_avg_sentiment_region_delta, pacing_avg_sentiment_region_delta, worldbuilding_avg_sentiment_region_delta, theme_depth_avg_sentiment_region_delta, action_avg_sentiment_region_delta, comedy_avg_sentiment_region_delta, romance_avg_sentiment_region_delta, darkness_avg_sentiment_region_delta, readability_avg_sentiment_region_delta, story_mention_ratio_region_delta, character_mention_ratio_region_delta, art_mention_ratio_region_delta, emotion_mention_ratio_region_delta, pacing_mention_ratio_region_delta, worldbuilding_mention_ratio_region_delta, theme_depth_mention_ratio_region_delta, action_mention_ratio_region_delta, comedy_mention_ratio_region_delta, romance_mention_ratio_region_delta, darkness_mention_ratio_region_delta, readability_mention_ratio_region_delta
- 推荐重点列: title_display, top_aspects_json, review_count, positive_count, neutral_count, negative_count, avg_sentiment_score, positive_ratio, neutral_ratio, negative_ratio, raw_score_mean, text_sentiment_mean, score_sentiment_mean, unique_user_count, story_mention_count, story_mention_ratio, character_mention_count, character_mention_ratio, art_mention_count, art_mention_ratio, emotion_mention_count, emotion_mention_ratio, pacing_mention_count, pacing_mention_ratio, worldbuilding_mention_count, worldbuilding_mention_ratio, theme_depth_mention_count, theme_depth_mention_ratio, theme_depth_avg_sentiment, theme_depth_positive_strength, theme_depth_negative_strength, action_mention_count

## 2. 关键 ID 覆盖
- manga_uid: 4,501 个唯一值

## 3. 关键分布
### region
- cn: 4,092
- en: 3,534
- jp: 2,719

## 4. 列画像
- `manga_uid` | dtype=object | non_null_ratio=1.0000 | examples=bgm_1854 | bgm_322300 | bgm_303186
- `title_display` | dtype=object | non_null_ratio=1.0000 | examples=只有神知道的世界 | 关于地球的运动 | 【我推的孩子】
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn
- `review_count` | dtype=int64 | non_null_ratio=1.0000 | examples=14 | 15 | 9
- `positive_count` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 5 | 4
- `neutral_count` | dtype=int64 | non_null_ratio=1.0000 | examples=4 | 6 | 3
- `negative_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `avg_sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.1833 | 0.22 | 0.1
- `positive_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6667 | 0.4286 | 0.0
- `neutral_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6667 | 0.5 | 0.3333
- `negative_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.2 | 0.1
- `raw_score_mean` | dtype=float64 | non_null_ratio=1.0000 | examples=4.5 | 5.25 | 7.4
- `text_sentiment_mean` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1667 | 0.2
- `score_sentiment_mean` | dtype=float64 | non_null_ratio=1.0000 | examples=0.2222 | 0.2 | 0.463
- `vote_sentiment_consistency` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.8333 | 0.8
- `unique_user_count` | dtype=int64 | non_null_ratio=1.0000 | examples=14 | 15 | 9
- `story_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 5
- `story_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.2
- `story_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.425
- `story_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.1
- `story_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1 | 0.0333
- `character_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 3
- `character_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1 | 0.125
- `character_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.05
- `character_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.15
- `character_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.05
- `art_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `art_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.2 | 0.0833
- `art_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.55
- `art_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.35 | 0.15
- `art_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.075
- `emotion_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `emotion_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0588 | 0.025
- `emotion_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7 | 0.8
- `emotion_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7 | 0.8
- `emotion_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0038 | 0.0077
- `pacing_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `pacing_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0192 | 0.0769
- `pacing_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7 | -0.3
- `pacing_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7 | 0.8
- `pacing_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.3 | 0.2
- `worldbuilding_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 3
- `worldbuilding_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.125 | 0.008
- `worldbuilding_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.7
- `worldbuilding_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.7
- `worldbuilding_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `theme_depth_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `theme_depth_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0127 | 0.025
- `theme_depth_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.15
- `theme_depth_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.15
- `theme_depth_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.2 | 0.05
- `action_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `action_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.125 | 0.0055
- `action_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7 | 0.25
- `action_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7 | 0.25
- `action_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.3
- `comedy_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `comedy_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0588 | 0.0667
- `comedy_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.2
- `comedy_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.2
- `comedy_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1 | 0.075
- `romance_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `romance_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.2
- `romance_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.15
- `romance_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.15
- `romance_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.0667
- `darkness_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `darkness_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0667 | 0.2353
- `darkness_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.25
- `darkness_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.35
- `darkness_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.2 | 0.0333
- `readability_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `readability_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.002 | 0.0063
- `readability_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.45
- `readability_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.45
- `readability_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.25
- `top_aspects_json` | dtype=object | non_null_ratio=1.0000 | examples=[] | [{"aspect": "story", "mention_count": 43, "avg_sentiment": 0.3734}, {"aspect": "romance", "mention_count": 21, "avg_sent... | [{"aspect": "story", "mention_count": 127, "avg_sentiment": 0.4871}, {"aspect": "emotion", "mention_count": 108, "avg_se...
- `top_keywords_json` | dtype=object | non_null_ratio=1.0000 | examples=[] | [{"aspect": "story", "keyword": "故事", "count": 1}, {"aspect": "character", "keyword": "主角", "count": 1}, {"aspect": "art... | [{"aspect": "romance", "keyword": "恋爱", "count": 3}, {"aspect": "story", "keyword": "剧情", "count": 2}, {"aspect": "chara...
- `aspect_vector_json` | dtype=object | non_null_ratio=1.0000 | examples={} | {"story": 0.3734, "character": 0.49, "art": 0.9, "emotion": 0.85, "pacing": 0.3, "worldbuilding": 0.435, "theme_depth": ... | {"story": 0.4871, "character": 0.5051, "art": 0.4829, "emotion": 0.734, "pacing": 0.5264, "worldbuilding": 0.2167, "them...
- `mention_vector_json` | dtype=object | non_null_ratio=1.0000 | examples={} | {"story": 0.3644, "character": 0.0847, "art": 0.0085, "emotion": 0.0339, "pacing": 0.0169, "worldbuilding": 0.0424, "the... | {"story": 0.2525, "character": 0.163, "art": 0.163, "emotion": 0.2147, "pacing": 0.0258, "worldbuilding": 0.008, "theme_...
- `avg_sentiment_score_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.0401 | -0.0971
- `positive_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3333 | -0.4
- `negative_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1 | 0.0833
- `raw_score_mean_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.8334 | 0.5
- `story_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1667 | -0.3
- `character_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.2048 | -0.3125
- `art_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.4 | -0.2828
- `emotion_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.2333 | -0.4
- `pacing_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.2056 | -0.0167
- `worldbuilding_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3333 | -0.2
- `theme_depth_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.2 | -0.3
- `action_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.1295 | 0.2
- `comedy_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1 | 0.35
- `romance_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1667 | -0.138
- `darkness_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1667 | -0.2
- `readability_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.2333 | -0.3
- `story_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.25 | -0.5
- `character_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=-0.5 | 0.0 | -0.3333
- `art_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.5 | -0.3333
- `emotion_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3333 | -0.5
- `pacing_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.1667 | -0.0952
- `worldbuilding_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.1667 | -0.25
- `theme_depth_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.1111 | -0.1667
- `action_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.1667 | -0.5
- `comedy_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.0833 | -0.0667
- `romance_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.5 | -0.2222
- `darkness_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.5 | -0.0741
- `readability_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=-0.3333 | -0.5 | 0.0

## 5. 全局随机样例行
| title_display | top_aspects_json | review_count | positive_count | neutral_count | negative_count | avg_sentiment_score | positive_ratio | neutral_ratio | negative_ratio | raw_score_mean | text_sentiment_mean | score_sentiment_mean | unique_user_count | story_mention_count | story_mention_ratio | character_mention_count | character_mention_ratio | art_mention_count | art_mention_ratio | emotion_mention_count | emotion_mention_ratio | pacing_mention_count | pacing_mention_ratio | worldbuilding_mention_count | worldbuilding_mention_ratio | theme_depth_mention_count | theme_depth_mention_ratio | theme_depth_avg_sentiment | theme_depth_positive_strength | theme_depth_negative_strength | action_mention_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 在秋葉原墜入愛河 | [{"aspect": "comedy", "mention_count": 2, "avg_sentiment": 0.475}, {"aspect": "w... | 3 | 2 | 1 | 0 | 0.3333 | 0.6667 | 0.3333 | 0.0 | 7.0 | 0.3333 | 0.3333 | 3 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 1 | 0.3333 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 以制作装备系外挂技能在异世界自由度日 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": -0.1667}, {"aspect": "... | 1 | 0 | 1 | 0 | -0.1667 | 0.0 | 1.0 | 0.0 | 2.0 | 0.3333 | -0.7778 | 1 | 1 | 1.0 | 1 | 1.0 | 1 | 1.0 | 0 | 0.0 | 0 | 0.0 | 1 | 1.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 魔女盛开于满月之下 | [] | 1 | 0 | 1 | 0 | 0.0 | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 路德维希革命 | [] | 3 | 1 | 2 | 0 | 0.1667 | 0.3333 | 0.6667 | 0.0 | 5.3333 | 0.0 | 0.3704 | 3 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 温柔之光 | [{"aspect": "story", "mention_count": 9, "avg_sentiment": 0.4704}, {"aspect": "a... | 28 | 16 | 11 | 1 | 0.2762 | 0.5714 | 0.3929 | 0.0357 | 6.8214 | 0.1905 | 0.381 | 28 | 9 | 0.3214 | 4 | 0.1429 | 8 | 0.2857 | 0 | 0.0 | 1 | 0.0357 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 全都因为爱 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": 0.135}, {"aspect": "ch... | 5 | 3 | 2 | 0 | 0.398 | 0.6 | 0.4 | 0.0 | 4.28 | 0.2 | 0.64 | 5 | 1 | 0.2 | 1 | 0.2 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 小鹿的观察日记 | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.35}, {"aspect": "cha... | 4 | 4 | 0 | 0 | 0.4625 | 1.0 | 0.0 | 0.0 | 8.75 | 0.25 | 0.7223 | 4 | 2 | 0.5 | 1 | 0.25 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 恋爱战队 | [] | 2 | 1 | 1 | 0 | 0.27 | 0.5 | 0.5 | 0.0 | 4.2 | 0.0 | 0.6 | 2 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 勇者死了！因为勇者掉进了我这个村民挖的陷阱里。 | [{"aspect": "story", "mention_count": 4, "avg_sentiment": 0.6548}, {"aspect": "a... | 4 | 4 | 0 | 0 | 0.6548 | 1.0 | 0.0 | 0.0 | 8.75 | 0.5996 | 0.7223 | 4 | 4 | 1.0 | 3 | 0.75 | 4 | 1.0 | 2 | 0.5 | 1 | 0.25 | 1 | 0.25 | 1 | 0.25 | 0.7 | 0.7 | 0.0 | 2 |
| 恋爱就是笨笨的事 | [] | 1 | 1 | 0 | 0 | 0.35 | 1.0 | 0.0 | 0.0 | 9.0 | 0.0 | 0.7778 | 1 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |

## 6. 分层样例行
| title_display | top_aspects_json | review_count | positive_count | neutral_count | negative_count | avg_sentiment_score | positive_ratio | neutral_ratio | negative_ratio | raw_score_mean | text_sentiment_mean | score_sentiment_mean | unique_user_count | story_mention_count | story_mention_ratio | character_mention_count | character_mention_ratio | art_mention_count | art_mention_ratio | emotion_mention_count | emotion_mention_ratio | pacing_mention_count | pacing_mention_ratio | worldbuilding_mention_count | worldbuilding_mention_ratio | theme_depth_mention_count | theme_depth_mention_ratio | theme_depth_avg_sentiment | theme_depth_positive_strength | theme_depth_negative_strength | action_mention_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 只有神知道的世界 | [{"aspect": "story", "mention_count": 43, "avg_sentiment": 0.3734}, {"aspect": "... | 118 | 66 | 37 | 15 | 0.2855 | 0.5593 | 0.3136 | 0.1271 | 7.2288 | 0.137 | 0.4671 | 118 | 43 | 0.3644 | 10 | 0.0847 | 1 | 0.0085 | 4 | 0.0339 | 2 | 0.0169 | 5 | 0.0424 | 2 | 0.0169 | -0.025 | 0.125 | 0.15 | 1 |
| 关于地球的运动 | [{"aspect": "story", "mention_count": 127, "avg_sentiment": 0.4871}, {"aspect": ... | 503 | 402 | 79 | 22 | 0.4399 | 0.7992 | 0.1571 | 0.0437 | 7.4732 | 0.3576 | 0.5406 | 503 | 127 | 0.2525 | 82 | 0.163 | 82 | 0.163 | 108 | 0.2147 | 13 | 0.0258 | 4 | 0.008 | 34 | 0.0676 | 0.6054 | 0.6201 | 0.0147 | 13 |
| 【我推的孩子】 | [{"aspect": "story", "mention_count": 200, "avg_sentiment": -0.0549}, {"aspect":... | 722 | 137 | 332 | 253 | -0.0727 | 0.1898 | 0.4598 | 0.3504 | 4.4114 | -0.0325 | -0.1217 | 722 | 200 | 0.277 | 92 | 0.1274 | 19 | 0.0263 | 12 | 0.0166 | 14 | 0.0194 | 41 | 0.0568 | 10 | 0.0139 | -0.0983 | 0.055 | 0.1533 | 4 |
| 回忆爱玛侬 | [{"aspect": "story", "mention_count": 31, "avg_sentiment": 0.2048}, {"aspect": "... | 154 | 90 | 55 | 9 | 0.2575 | 0.5844 | 0.3571 | 0.0584 | 6.9675 | 0.1234 | 0.4214 | 154 | 31 | 0.2013 | 7 | 0.0455 | 22 | 0.1429 | 1 | 0.0065 | 0 | 0.0 | 12 | 0.0779 | 1 | 0.0065 | 0.15 | 0.15 | 0.0 | 0 |
| 金牌得主 | [{"aspect": "art", "mention_count": 68, "avg_sentiment": 0.6795}, {"aspect": "ac... | 212 | 185 | 25 | 2 | 0.5269 | 0.8726 | 0.1179 | 0.0094 | 7.6604 | 0.4379 | 0.6358 | 212 | 35 | 0.1651 | 38 | 0.1792 | 68 | 0.3208 | 21 | 0.0991 | 10 | 0.0472 | 3 | 0.0142 | 4 | 0.0189 | 0.5125 | 0.5875 | 0.075 | 54 |
| 相聚一刻 | [{"aspect": "romance", "mention_count": 16, "avg_sentiment": 0.3894}, {"aspect":... | 64 | 43 | 18 | 3 | 0.3492 | 0.6719 | 0.2812 | 0.0469 | 7.25 | 0.1917 | 0.5417 | 64 | 9 | 0.1406 | 13 | 0.2031 | 1 | 0.0156 | 5 | 0.0781 | 2 | 0.0312 | 0 | 0.0 | 1 | 0.0156 | 0.05 | 0.05 | 0.0 | 3 |
| 福星小子 | [{"aspect": "comedy", "mention_count": 6, "avg_sentiment": 0.525}, {"aspect": "s... | 17 | 11 | 6 | 0 | 0.3912 | 0.6471 | 0.3529 | 0.0 | 6.8235 | 0.3529 | 0.4379 | 17 | 4 | 0.2353 | 4 | 0.2353 | 2 | 0.1176 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 |
| 浪客剑心 | [{"aspect": "action", "mention_count": 8, "avg_sentiment": 0.4581}, {"aspect": "... | 30 | 20 | 10 | 0 | 0.3605 | 0.6667 | 0.3333 | 0.0 | 7.4 | 0.2767 | 0.463 | 30 | 5 | 0.1667 | 3 | 0.1 | 2 | 0.0667 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 1 | 0.0333 | 0.15 | 0.15 | 0.0 | 8 |
| 我的女神 | [{"aspect": "art", "mention_count": 3, "avg_sentiment": 0.3333}, {"aspect": "sto... | 15 | 8 | 7 | 0 | 0.2622 | 0.5333 | 0.4667 | 0.0 | 6.5333 | 0.1556 | 0.3926 | 15 | 2 | 0.1333 | 1 | 0.0667 | 3 | 0.2 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 1 |
| 神枪少女 | [{"aspect": "story", "mention_count": 33, "avg_sentiment": 0.5}, {"aspect": "act... | 83 | 66 | 14 | 3 | 0.4078 | 0.7952 | 0.1687 | 0.0361 | 7.5904 | 0.253 | 0.5971 | 83 | 33 | 0.3976 | 12 | 0.1446 | 9 | 0.1084 | 8 | 0.0964 | 3 | 0.0361 | 11 | 0.1325 | 2 | 0.0241 | 0.45 | 0.45 | 0.0 | 19 |
| 外天楼 | [{"aspect": "story", "mention_count": 147, "avg_sentiment": 0.4566}, {"aspect": ... | 318 | 258 | 50 | 10 | 0.4169 | 0.8113 | 0.1572 | 0.0314 | 7.8585 | 0.2788 | 0.5856 | 318 | 147 | 0.4623 | 31 | 0.0975 | 8 | 0.0252 | 3 | 0.0094 | 7 | 0.022 | 8 | 0.0252 | 8 | 0.0252 | 0.425 | 0.425 | 0.0 | 2 |
| 迷宫饭 | [{"aspect": "worldbuilding", "mention_count": 100, "avg_sentiment": 0.5311}, {"a... | 384 | 314 | 54 | 16 | 0.4271 | 0.8177 | 0.1406 | 0.0417 | 8.0339 | 0.2482 | 0.6459 | 384 | 99 | 0.2578 | 63 | 0.1641 | 32 | 0.0833 | 11 | 0.0286 | 18 | 0.0469 | 100 | 0.2604 | 20 | 0.0521 | 0.4542 | 0.4892 | 0.035 | 7 |
