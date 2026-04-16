# anime_region_review_profile.csv digest

## 1. 基本信息
- 扫描行数: 14,046
- 列数: 130
- 全部列名: anime_uid, title_display, region, site, review_count, positive_count, neutral_count, negative_count, avg_sentiment_score, positive_ratio, neutral_ratio, negative_ratio, raw_score_mean, text_sentiment_mean, score_sentiment_mean, reaction_sentiment_mean, unique_user_count, story_mention_count, story_mention_ratio, story_avg_sentiment, story_positive_strength, story_negative_strength, character_mention_count, character_mention_ratio, character_avg_sentiment, character_positive_strength, character_negative_strength, art_mention_count, art_mention_ratio, art_avg_sentiment, art_positive_strength, art_negative_strength, voice_mention_count, voice_mention_ratio, voice_avg_sentiment, voice_positive_strength, voice_negative_strength, music_mention_count, music_mention_ratio, music_avg_sentiment, music_positive_strength, music_negative_strength, pacing_mention_count, pacing_mention_ratio, pacing_avg_sentiment, pacing_positive_strength, pacing_negative_strength, ending_mention_count, ending_mention_ratio, ending_avg_sentiment, ending_positive_strength, ending_negative_strength, emotion_mention_count, emotion_mention_ratio, emotion_avg_sentiment, emotion_positive_strength, emotion_negative_strength, comedy_mention_count, comedy_mention_ratio, comedy_avg_sentiment, comedy_positive_strength, comedy_negative_strength, action_mention_count, action_mention_ratio, action_avg_sentiment, action_positive_strength, action_negative_strength, romance_mention_count, romance_mention_ratio, romance_avg_sentiment, romance_positive_strength, romance_negative_strength, adaptation_mention_count, adaptation_mention_ratio, adaptation_avg_sentiment, adaptation_positive_strength, adaptation_negative_strength, production_mention_count, production_mention_ratio, production_avg_sentiment, production_positive_strength, production_negative_strength, watchability_mention_count, watchability_mention_ratio, watchability_avg_sentiment, watchability_positive_strength, watchability_negative_strength, worldbuilding_mention_count, worldbuilding_mention_ratio, worldbuilding_avg_sentiment, worldbuilding_positive_strength, worldbuilding_negative_strength, top_aspects_json, top_keywords_json, aspect_vector_json, mention_vector_json, avg_sentiment_score_region_delta, positive_ratio_region_delta, negative_ratio_region_delta, raw_score_mean_region_delta, story_avg_sentiment_region_delta, character_avg_sentiment_region_delta, art_avg_sentiment_region_delta, voice_avg_sentiment_region_delta, music_avg_sentiment_region_delta, pacing_avg_sentiment_region_delta, ending_avg_sentiment_region_delta, emotion_avg_sentiment_region_delta, comedy_avg_sentiment_region_delta, action_avg_sentiment_region_delta, romance_avg_sentiment_region_delta, adaptation_avg_sentiment_region_delta, production_avg_sentiment_region_delta, watchability_avg_sentiment_region_delta, worldbuilding_avg_sentiment_region_delta, story_mention_ratio_region_delta, character_mention_ratio_region_delta, art_mention_ratio_region_delta, voice_mention_ratio_region_delta, music_mention_ratio_region_delta, pacing_mention_ratio_region_delta, ending_mention_ratio_region_delta, emotion_mention_ratio_region_delta, comedy_mention_ratio_region_delta, action_mention_ratio_region_delta, romance_mention_ratio_region_delta, adaptation_mention_ratio_region_delta, production_mention_ratio_region_delta, watchability_mention_ratio_region_delta, worldbuilding_mention_ratio_region_delta
- 推荐重点列: title_display, top_aspects_json, review_count, positive_count, neutral_count, negative_count, avg_sentiment_score, positive_ratio, neutral_ratio, negative_ratio, raw_score_mean, text_sentiment_mean, score_sentiment_mean, unique_user_count, story_mention_count, story_mention_ratio, character_mention_count, character_mention_ratio, art_mention_count, art_mention_ratio, voice_mention_count, voice_mention_ratio, music_mention_count, music_mention_ratio, pacing_mention_count, pacing_mention_ratio, ending_mention_count, ending_mention_ratio, emotion_mention_count, emotion_mention_ratio

## 2. 关键 ID 覆盖
- anime_uid: 5,799 个唯一值

## 3. 关键分布
### site
- bangumi: 5,768
- mal: 5,501
- anikore: 2,777

### region
- cn: 5,768
- en: 5,501
- jp: 2,777

## 4. 列画像
- `anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=31404 | 496 | 1991
- `title_display` | dtype=object | non_null_ratio=1.0000 | examples=线上游戏的老婆不可能是女生？ | 卡姆伊之剑 | 兽装机攻断空我NOVA
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn | en | jp
- `site` | dtype=object | non_null_ratio=1.0000 | examples=bangumi | mal | anikore
- `review_count` | dtype=int64 | non_null_ratio=1.0000 | examples=20 | 10 | 7
- `positive_count` | dtype=int64 | non_null_ratio=1.0000 | examples=3 | 2 | 0
- `neutral_count` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 10
- `negative_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `avg_sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.1068749999999999 | -0.1706249999999999 | -0.0175
- `positive_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.15 | 1.0 | 0.0
- `neutral_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.5 | 0.05 | 0.1
- `negative_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `raw_score_mean` | dtype=float64 | non_null_ratio=1.0000 | examples=5.5 | 2.85 | 5.9
- `text_sentiment_mean` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `score_sentiment_mean` | dtype=float64 | non_null_ratio=1.0000 | examples=0.18 | -0.43 | -0.1099999999999999
- `reaction_sentiment_mean` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.6960544567916436 | 0.6608998316498317
- `unique_user_count` | dtype=int64 | non_null_ratio=1.0000 | examples=20 | 18 | 19
- `story_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 20
- `story_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.0 | 0.05
- `story_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `story_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `story_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.6325 | -0.3062499999999999
- `character_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 20 | 1
- `character_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.05
- `character_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.7549999999999999
- `character_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0612499999999999 | 0.1224999999999999
- `character_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.2 | -0.3062499999999999
- `art_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 20 | 1
- `art_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.05
- `art_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.7549999999999999 | 0.4225
- `art_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.4225 | 0.1087499999999999
- `art_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.2 | -0.3062499999999999
- `voice_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 20
- `voice_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.0 | 0.05
- `voice_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | -0.3062499999999999
- `voice_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `voice_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | -0.2
- `music_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=20 | 0 | 1
- `music_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.0 | 0.05
- `music_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | 0.0612499999999999
- `music_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0612499999999999 | 0.8162499999999999
- `music_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | -0.2
- `pacing_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 6
- `pacing_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.3
- `pacing_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7549999999999999 | 0.9755
- `pacing_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7549999999999999 | 0.9755
- `pacing_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.6325 | -0.5564118333333332
- `ending_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 3
- `ending_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.15
- `ending_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1837499999999999 | 0.8775
- `ending_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1837499999999999 | 0.8775
- `ending_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.4343494999999999 | -0.0612499999999999
- `emotion_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `emotion_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `emotion_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | 0.0612499999999999
- `emotion_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `emotion_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | -0.51
- `comedy_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `comedy_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `comedy_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | 0.1224999999999999
- `comedy_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `comedy_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | -0.0612499999999999
- `action_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `action_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `action_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `action_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `action_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | -0.1604184025974026
- `romance_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `romance_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `romance_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | 0.1224999999999999
- `romance_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `romance_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | -0.0612499999999999
- `adaptation_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `adaptation_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `adaptation_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1837499999999999 | -0.0612499999999999
- `adaptation_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1837499999999999 | 0.79175
- `adaptation_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.0612499999999999 | -0.3062499999999999
- `production_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `production_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `production_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | -0.3062499999999999
- `production_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1224999999999999 | 0.0612499999999999
- `production_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | -0.23875
- `watchability_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 20
- `watchability_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 1.0
- `watchability_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | 0.9509999999999998
- `watchability_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.6799999999999999 | 0.9509999999999998
- `watchability_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3062499999999999 | -0.2221354999999999
- `worldbuilding_mention_count` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `worldbuilding_mention_ratio` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.1
- `worldbuilding_avg_sentiment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0612499999999999 | 0.1592499999999999
- `worldbuilding_positive_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0612499999999999 | 0.7549999999999999
- `worldbuilding_negative_strength` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.0612499999999999 | -0.075
- `top_aspects_json` | dtype=object | non_null_ratio=1.0000 | examples=[{"aspect": "action", "mention_count": 2, "avg_sentiment": 0.2112}, {"aspect": "voice", "mention_count": 1, "avg_sentime... | [{"aspect": "comedy", "mention_count": 2, "avg_sentiment": 0.1531}, {"aspect": "action", "mention_count": 2, "avg_sentim... | [{"aspect": "emotion", "mention_count": 5, "avg_sentiment": 0.151}, {"aspect": "action", "mention_count": 2, "avg_sentim...
- `top_keywords_json` | dtype=object | non_null_ratio=1.0000 | examples=[{"aspect": "music", "keyword": "ed", "count": 20}, {"aspect": "watchability", "keyword": "recommend", "count": 19}, {"a... | [{"aspect": "music", "keyword": "ed", "count": 20}, {"aspect": "watchability", "keyword": "recommend", "count": 20}, {"a... | [{"aspect": "music", "keyword": "ed", "count": 20}, {"aspect": "character", "keyword": "character", "count": 18}, {"aspe...
- `aspect_vector_json` | dtype=object | non_null_ratio=1.0000 | examples={"story": 0.1225, "character": -0.1225, "voice": -0.3062, "music": 0.755, "pacing": 0.755, "emotion": 0.151, "action": 0... | {"story": 0.692, "character": 0.6453, "art": 0.7215, "voice": 0.7339, "music": 0.6819, "pacing": 0.8254, "ending": 0.805... | {"story": 0.5833, "character": 0.5922, "art": 0.6051, "voice": 0.6396, "music": 0.6009, "pacing": 0.7682, "ending": 0.79...
- `mention_vector_json` | dtype=object | non_null_ratio=1.0000 | examples={"story": 0.05, "character": 0.05, "voice": 0.05, "music": 0.05, "pacing": 0.05, "emotion": 0.25, "action": 0.1} | {"story": 0.8, "character": 0.85, "art": 0.8, "voice": 0.65, "music": 1.0, "pacing": 0.05, "ending": 0.2, "emotion": 0.1... | {"story": 0.9, "character": 0.6, "art": 0.95, "voice": 0.55, "music": 1.0, "pacing": 0.15, "ending": 0.15, "emotion": 0....
- `avg_sentiment_score_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.4728955769230768 | 0.3215925942388858
- `positive_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=-0.4249999999999999 | -0.375 | 0.25
- `negative_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.15 | 0.0 | -0.1333333333333333
- `raw_score_mean_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=1.825 | 0.0 | 1.1749999999999998
- `story_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3194540576923076 | 0.295421611972914
- `character_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.37503725 | 0.1991325040790824
- `art_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.4182040576923076 | 0.3114766657923583
- `voice_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.5713290576923076 | 0.3524334091803386
- `music_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0115043461538462 | 0.3279481493005534
- `pacing_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.1576351666666666 | 0.1212308333333333
- `ending_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3807040576923076 | 0.5372327777777777
- `emotion_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3427040576923076 | 0.7106446388888888
- `comedy_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.06125 | 0.0306249999999999
- `action_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.24566225 | 0.4636826666666666
- `romance_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.3001416666666667 | -0.4182040576923076
- `adaptation_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.3864437777777777 | 0.2978284375
- `production_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.1531249999999999 | 0.0962308333333333
- `watchability_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.1902586186688311 | -0.179986936111111
- `worldbuilding_avg_sentiment_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.4166626666666667 | 0.3132389687499999
- `story_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=-0.6666666666666666 | 0.3333333333333333 | 0.4
- `character_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=-0.5 | 0.4 | -0.6666666666666666
- `art_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.3333333333333333 | -0.6666666666666666 | -0.5
- `voice_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.25 | -0.225 | -0.5
- `music_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.3333333333333333 | -0.5 | -0.6666666666666666
- `pacing_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.0833333333333333 | 0.2
- `ending_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | -0.125
- `emotion_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.0666666666666666 | 0.075
- `comedy_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.0166666666666666 | 0.0333333333333333
- `action_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.125 | 0.075
- `romance_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | -0.25 | -0.1666666666666666
- `adaptation_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.025 | -0.0666666666666666
- `production_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1 | 0.025
- `watchability_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=-0.3333333333333333 | -0.5 | -0.3
- `worldbuilding_mention_ratio_region_delta` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.075 | 0.1

## 5. 全局随机样例行
| title_display | top_aspects_json | review_count | positive_count | neutral_count | negative_count | avg_sentiment_score | positive_ratio | neutral_ratio | negative_ratio | raw_score_mean | text_sentiment_mean | score_sentiment_mean | unique_user_count | story_mention_count | story_mention_ratio | character_mention_count | character_mention_ratio | art_mention_count | art_mention_ratio | voice_mention_count | voice_mention_ratio | music_mention_count | music_mention_ratio | pacing_mention_count | pacing_mention_ratio | ending_mention_count | ending_mention_ratio | emotion_mention_count | emotion_mention_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 街角魔族 2丁目 | [{"aspect": "story", "mention_count": 7, "avg_sentiment": 0.781}, {"aspect": "ch... | 7 | 7 | 0 | 0 | 0.83506 | 1.0 | 0.0 | 0.0 | 7.857142857142857 | 0.9668 | 0.5714285714285714 | 7 | 7 | 1.0 | 7 | 1.0 | 5 | 0.7142857142857143 | 4 | 0.5714285714285714 | 7 | 1.0 | 3 | 0.4285714285714285 | 0 | 0.0 | 0 | 0.0 |
| 好想告诉你 第二季 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.6252}, {"aspect": "... | 20 | 18 | 1 | 1 | 0.6373941021825397 | 0.9 | 0.05 | 0.05 | 6.95 | 0.78687 | 0.39 | 20 | 17 | 0.85 | 16 | 0.8 | 17 | 0.85 | 7 | 0.35 | 20 | 1.0 | 12 | 0.6 | 9 | 0.45 | 7 | 0.35 |
| A3！满开剧团 秋&冬 | [{"aspect": "art", "mention_count": 5, "avg_sentiment": 0.5135}, {"aspect": "mus... | 5 | 5 | 0 | 0 | 0.662097 | 1.0 | 0.0 | 0.0 | 6.6 | 0.84466 | 0.32 | 5 | 3 | 0.6 | 4 | 0.8 | 5 | 1.0 | 2 | 0.4 | 5 | 1.0 | 1 | 0.2 | 0 | 0.0 | 1 | 0.2 |
| 血界战线 | [{"aspect": "music", "mention_count": 2, "avg_sentiment": 0.6869}, {"aspect": "a... | 20 | 8 | 4 | 8 | 0.0081249999999999 | 0.4 | 0.2 | 0.4 | 4.45 | 0.1 | -0.11 | 20 | 1 | 0.05 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 2 | 0.1 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 |
| 干物妹！小埋R | [{"aspect": "comedy", "mention_count": 4, "avg_sentiment": 0.0153}, {"aspect": "... | 20 | 2 | 15 | 3 | 0.0174999999999999 | 0.1 | 0.75 | 0.15 | 5.2 | 0.0 | 0.04 | 20 | 1 | 0.05 | 1 | 0.05 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 1 | 0.05 |
| 炼金三级魔法少女 | [{"aspect": "music", "mention_count": 11, "avg_sentiment": 0.8246}, {"aspect": "... | 11 | 11 | 0 | 0 | 0.8584850261533632 | 1.0 | 0.0 | 0.0 | 8.181818181818182 | 0.9855727272727272 | 0.6363636363636365 | 11 | 9 | 0.8181818181818182 | 8 | 0.7272727272727273 | 9 | 0.8181818181818182 | 8 | 0.7272727272727273 | 11 | 1.0 | 4 | 0.3636363636363636 | 3 | 0.2727272727272727 | 3 | 0.2727272727272727 |
| 宇宙战舰提拉米斯 2 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": 0.6657}, {"aspect": "c... | 1 | 1 | 0 | 0 | 0.7367650000000001 | 1.0 | 0.0 | 0.0 | 7.0 | 0.8817 | 0.4 | 1 | 1 | 1.0 | 1 | 1.0 | 1 | 1.0 | 1 | 1.0 | 1 | 1.0 | 1 | 1.0 | 0 | 0.0 | 0 | 0.0 |
| 无法逃离的背叛 | [{"aspect": "voice", "mention_count": 4, "avg_sentiment": -0.0509}, {"aspect": "... | 20 | 1 | 11 | 8 | -0.126875 | 0.05 | 0.55 | 0.4 | 3.55 | 0.0 | -0.29 | 20 | 0 | 0.0 | 0 | 0.0 | 1 | 0.05 | 4 | 0.2 | 0 | 0.0 | 1 | 0.05 | 0 | 0.0 | 0 | 0.0 |
| 剧场版 魔法科高校的劣等生 呼唤星辰的少女 | [{"aspect": "romance", "mention_count": 1, "avg_sentiment": 0.4225}, {"aspect": ... | 20 | 2 | 12 | 6 | -0.05 | 0.1 | 0.6 | 0.3 | 4.75 | -0.05 | -0.05 | 20 | 1 | 0.05 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 |
| 起源 | [{"aspect": "art", "mention_count": 4, "avg_sentiment": 0.0119}, {"aspect": "voi... | 20 | 2 | 13 | 5 | -0.035 | 0.1 | 0.65 | 0.25 | 4.6 | 0.0 | -0.0799999999999999 | 20 | 2 | 0.1 | 1 | 0.05 | 4 | 0.2 | 4 | 0.2 | 1 | 0.05 | 1 | 0.05 | 1 | 0.05 | 0 | 0.0 |

## 6. 分层样例行
| title_display | top_aspects_json | review_count | positive_count | neutral_count | negative_count | avg_sentiment_score | positive_ratio | neutral_ratio | negative_ratio | raw_score_mean | text_sentiment_mean | score_sentiment_mean | unique_user_count | story_mention_count | story_mention_ratio | character_mention_count | character_mention_ratio | art_mention_count | art_mention_ratio | voice_mention_count | voice_mention_ratio | music_mention_count | music_mention_ratio | pacing_mention_count | pacing_mention_ratio | ending_mention_count | ending_mention_ratio | emotion_mention_count | emotion_mention_ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 草莓棉花糖 OVA 第1期 | [{"aspect": "voice", "mention_count": 2, "avg_sentiment": 0.1837}, {"aspect": "e... | 20 | 8 | 4 | 8 | -0.013125 | 0.4 | 0.2 | 0.4 | 4.85 | 0.0 | -0.03 | 20 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 2 | 0.1 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 2 | 0.1 |
| 新安琪莉可Abyss | [{"aspect": "voice", "mention_count": 4, "avg_sentiment": -0.1362}, {"aspect": "... | 20 | 1 | 8 | 11 | -0.2074999999999999 | 0.05 | 0.4 | 0.55 | 2.95 | -0.05 | -0.41 | 20 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 4 | 0.2 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 | 0 | 0.0 |
| 竖笛与双肩书包 3☆ | [{"aspect": "story", "mention_count": 3, "avg_sentiment": 0.4881}, {"aspect": "c... | 3 | 2 | 1 | 0 | 0.4472422222222222 | 0.6666666666666666 | 0.3333333333333333 | 0.0 | 6.333333333333333 | 0.3489333333333334 | 0.2666666666666666 | 3 | 3 | 1.0 | 3 | 1.0 | 3 | 1.0 | 2 | 0.6666666666666666 | 3 | 1.0 | 0 | 0.0 | 2 | 0.6666666666666666 | 1 | 0.3333333333333333 |
| Angolmois 元寇合战记 | [{"aspect": "music", "mention_count": 19, "avg_sentiment": 0.5452}, {"aspect": "... | 19 | 16 | 3 | 0 | 0.6018285469039325 | 0.8421052631578947 | 0.1578947368421052 | 0.0 | 7.526315789473684 | 0.5877947368421053 | 0.5052631578947367 | 19 | 16 | 0.8421052631578947 | 17 | 0.8947368421052632 | 18 | 0.9473684210526316 | 12 | 0.631578947368421 | 19 | 1.0 | 8 | 0.4210526315789473 | 9 | 0.4736842105263157 | 6 | 0.3157894736842105 |
| 秘密 ～The Revelation～ | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.508}, {"aspect": "a... | 20 | 9 | 6 | 5 | 0.1510624999999999 | 0.45 | 0.3 | 0.25 | 3.39 | -0.0083333333333333 | 0.356 | 20 | 20 | 1.0 | 20 | 1.0 | 20 | 1.0 | 20 | 1.0 | 20 | 1.0 | 1 | 0.05 | 1 | 0.05 | 0 | 0.0 |
| 蜡笔小新：梦境世界大突击 | [{"aspect": "story", "mention_count": 9, "avg_sentiment": 0.7682}, {"aspect": "c... | 9 | 8 | 1 | 0 | 0.6511111111111111 | 0.8888888888888888 | 0.1111111111111111 | 0.0 | 4.0777777777777775 | 0.6666666666666666 | 0.6311111111111111 | 9 | 9 | 1.0 | 9 | 1.0 | 9 | 1.0 | 9 | 1.0 | 9 | 1.0 | 0 | 0.0 | 1 | 0.1111111111111111 | 3 | 0.3333333333333333 |
