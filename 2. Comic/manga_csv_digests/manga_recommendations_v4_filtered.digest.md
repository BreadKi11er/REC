# manga_recommendations_v4_filtered.csv digest

## 1. 基本信息
- 扫描行数: 30,000
- 列数: 54
- 全部列名: source_manga_uid, source_title_display, region, rank, rec_manga_uid, rec_title_display, final_score, meta_similarity, meta_similarity_norm, content_similarity, content_similarity_norm, author_jaccard, tag_jaccard, genre_jaccard, theme_jaccard, demographic_jaccard, publisher_jaccard, serialization_jaccard, content_tag_jaccard, structure_similarity, structure_similarity_norm, review_nlp_similarity, review_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, avg_sentiment_alignment, ratio_alignment, raw_score_alignment, region_stat_alignment, quality_score, quality_confidence, site_coverage_count, top_aspects_json, clean_author_jaccard, clean_serialization_jaccard, clean_genre_jaccard, clean_theme_jaccard, clean_demographic_jaccard, clean_tag_jaccard, clean_year_gap, clean_same_item_type, clean_same_status_bucket, clean_structure_score, clean_taxonomy_score, clean_bonus, clean_penalty, clean_rerank_score, clean_rerank_reasons, rank_old_v2, rank_delta, hard_filter_flag, hard_filter_reason, hard_filter_rescue_reason, rank_old_v3
- 推荐重点列: source_title_display, rec_title_display, quality_score, quality_confidence, final_score, meta_similarity, content_similarity, structure_similarity, review_nlp_similarity, region_stat_alignment, top_aspects_json, rank, meta_similarity_norm, content_similarity_norm, author_jaccard, genre_jaccard, theme_jaccard, publisher_jaccard, serialization_jaccard, structure_similarity_norm, review_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, ratio_alignment, raw_score_alignment, site_coverage_count, clean_author_jaccard, clean_serialization_jaccard, clean_genre_jaccard, clean_theme_jaccard, clean_structure_score, clean_taxonomy_score

## 2. 关键 ID 覆盖
- source_manga_uid: 867 个唯一值
- rec_manga_uid: 4,046 个唯一值

## 3. 关键分布
### region
- cn: 11,740
- en: 10,257
- jp: 8,003

## 4. 列画像
- `source_manga_uid` | dtype=object | non_null_ratio=1.0000 | examples=bgm_10017 | bgm_10028 | bgm_10086
- `source_title_display` | dtype=object | non_null_ratio=1.0000 | examples=座敷女 | 末日 | 四叶妹妹！
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn | en | jp
- `rank` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3
- `rec_manga_uid` | dtype=object | non_null_ratio=1.0000 | examples=bgm_25774 | bgm_303780 | bgm_132843
- `rec_title_display` | dtype=object | non_null_ratio=1.0000 | examples=17青春遁走 | 满洲鸦片小队 | 恶魔蛙男
- `final_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6729472795292186 | 0.6534395653421521 | 0.590568948200908
- `meta_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6296793818473816 | 0.0826016888022422 | 0.1059577390551567
- `meta_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.1311805518546625 | 0.1682725242555872
- `content_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.1289266049861908 | 0.1215315088629722 | 0.1098900735378265
- `content_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.7730996792405151 | 0.708189634200254
- `author_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1428571428571428 | 0.1666666666666666
- `tag_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.1764705882352941 | 0.0588235294117647 | 0.0526315789473684
- `genre_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.5 | 0.0 | 0.6666666666666666
- `theme_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.5
- `demographic_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.0
- `publisher_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0
- `serialization_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.0
- `content_tag_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.2608695652173913 | 0.1739130434782608 | 0.1481481481481481
- `structure_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6433333333333332 | 0.2757953964194373 | 0.2826525392765802
- `structure_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.3343122813193873 | 0.3467319945701256
- `review_nlp_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.3535533845424652 | 0.5116672664880753
- `review_nlp_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.7499728636793259
- `mention_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.7071067690849304 | 0.8944271802902222
- `aspect_sentiment_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.3162277638912201 | 0.730296790599823
- `avg_sentiment_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.4917 | 0.9833 | 0.6694
- `ratio_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.5 | 1.0 | 0.975
- `raw_score_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.9 | 0.8 | 0.7
- `region_stat_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6162299999999999 | 0.6414175 | 0.81814
- `quality_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6997710816723179 | 0.6248214817181382 | 0.6231302077675535
- `quality_confidence` | dtype=float64 | non_null_ratio=1.0000 | examples=0.7986070897866867 | 0.6997413957042145 | 0.7241517295954724
- `site_coverage_count` | dtype=float64 | non_null_ratio=1.0000 | examples=3.0
- `top_aspects_json` | dtype=object | non_null_ratio=1.0000 | examples=[] | [{"aspect": "story", "mention_count": 1, "avg_sentiment": 0.4556}, {"aspect": "character", "mention_count": 1, "avg_sent... | [{"aspect": "story", "mention_count": 11, "avg_sentiment": 0.3273}, {"aspect": "character", "mention_count": 3, "avg_sen...
- `clean_author_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.166667 | 0.666667
- `clean_serialization_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0
- `clean_genre_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.5 | 0.0 | 0.666667
- `clean_theme_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.5
- `clean_demographic_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.0
- `clean_tag_jaccard` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.071429 | 0.153846
- `clean_year_gap` | dtype=int64 | non_null_ratio=1.0000 | examples=5 | 3 | 8
- `clean_same_item_type` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 0
- `clean_same_status_bucket` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 0
- `clean_structure_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.2 | 0.55 | 0.0
- `clean_taxonomy_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.225 | 0.3
- `clean_bonus` | dtype=float64 | non_null_ratio=1.0000 | examples=0.153 | 0.143 | 0.121
- `clean_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.03
- `clean_rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.870524 | 0.830543 | 0.780069
- `clean_rerank_reasons` | dtype=object | non_null_ratio=1.0000 | examples=genre_overlap_high|theme_overlap_high|demographic_match|same_item_type|same_status_bucket|genre_theme_both | author_overlap|genre_overlap_high|demographic_match|same_item_type|same_status_bucket|year_gap_le_5 | serialization_overlap|genre_overlap_high|demographic_match|same_item_type|same_status_bucket
- `rank_old_v2` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3
- `rank_delta` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 3
- `hard_filter_flag` | dtype=int64 | non_null_ratio=1.0000 | examples=0
- `hard_filter_reason` | dtype=float64 | non_null_ratio=0.0000 | examples=（无非空示例）
- `hard_filter_rescue_reason` | dtype=object | non_null_ratio=0.9709 | examples=rescue_serialization_overlap | rescue_clean_structure | rescue_genre_theme_overlap
- `rank_old_v3` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3

## 5. 全局随机样例行
| source_title_display | rec_title_display | quality_score | quality_confidence | final_score | meta_similarity | content_similarity | structure_similarity | review_nlp_similarity | region_stat_alignment | top_aspects_json | rank | meta_similarity_norm | content_similarity_norm | author_jaccard | genre_jaccard | theme_jaccard | publisher_jaccard | serialization_jaccard | structure_similarity_norm | review_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment | site_coverage_count | clean_author_jaccard | clean_serialization_jaccard | clean_genre_jaccard | clean_theme_jaccard | clean_structure_score | clean_taxonomy_score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 天空侵犯 | 隐语岛 | 0.5531028572560215 | 0.727547077886036 | 0.4844851004375022 | 0.2022053897380828 | 0.1156551465392112 | 0.3641925133689839 | 0.2243099510669708 | 0.925262 | [{"aspect": "art", "mention_count": 5, "avg_sentiment": -0.1847}, {"aspect": "st... | 11 | 0.3501083160804719 | 0.3480203457342333 | 0.0909090909090909 | 0.4 | 0.5 | 1.0 | 1.0 | 0.7394603936211497 | 0.3053062740645162 | 0.6706398129463196 | -0.2220199108123779 | 0.9717 | 0.80791 | 3.0 | 0.111111 | 0.0 | 0.4 | 0.5 | 0.05 | 0.365714 |
| 少女失格 | citrus+ ~柑橘味香气PLUS~ | 0.73619159850252 | 0.8431918706560095 | 0.541905946776744 | 0.2233047485351562 | 0.1058944687247276 | 0.3490688259109311 | 0.454044827260077 | 0.5218674999999999 | [{"aspect": "readability", "mention_count": 23, "avg_sentiment": 0.4278}, {"aspe... | 12 | 0.379337829607579 | 0.332212906469843 | 0.25 | 0.6666666666666666 | 0.0 | 1.0 | 1.0 | 0.7077149271820546 | 0.7391825926474719 | 0.8843878507614136 | 0.0237018037587404 | 0.4423499999999999 | 0.59615 | 3.0 | 0.0 | 1.0 | 0.666667 | 0.0 | 0.35 | 0.33125 |
| 泥鲸之子们在沙地上歌唱 | 迎海踏浪般的终幕 | 0.6320626445873158 | 0.7003226835724612 | 0.7912040382108526 | 0.2879087924957275 | 0.1490815728902816 | 0.2908888888888888 | 0.3228930435143411 | 0.7391509999999999 | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.0}, {"aspect": "art"... | 1 | 1.0 | 1.0 | 0.2 | 0.0 | 0.0 | 1.0 | 1.0 | 0.8031449079517733 | 0.4107892160627407 | 0.654634952545166 | -0.0088488655164837 | 0.75 | 0.73333 | 3.0 | 0.2 | 0.0 | 0.0 | 0.0 | 0.29 | 0.0 |
| 女王与裁缝师 | 恋爱的正确标记法 | 0.6544019478630543 | 0.771323393754266 | 0.4451691745569487 | 0.2324126958847046 | 0.1021493971347808 | 0.41 | 0.0 | 0.7949999999999999 | [{"aspect": "character", "mention_count": 1, "avg_sentiment": 0.25}, {"aspect": ... | 5 | 0.3517329543917307 | 0.4291159604310955 | 0.0 | 1.0 | 0.0 | 1.0 | 0.0 | 0.777681096367196 | 0.0 | 0.0 | 0.0 | 0.75 | 0.975 | 3.0 | 0.0 | 0.0 | 1.0 | 0.0 | 0.0 | 0.54375 |
| 尸体派对 Another Child | 魔法少女普莉堤☆貝兒 | 0.5573936435172259 | 0.6825780169385438 | 0.4692235476311186 | 0.2541380226612091 | 0.0780679211020469 | 0.3215873015873016 | 0.5133532583713531 | 0.7548575000000001 | [{"aspect": "art", "mention_count": 1, "avg_sentiment": 0.35}, {"aspect": "emoti... | 7 | 0.4448732495454103 | 0.1691607271363883 | 0.3333333333333333 | 0.0 | 0.0 | 1.0 | 1.0 | 0.4336926208030255 | 0.7075420499169033 | 0.547722578048706 | 0.4789839386940002 | 0.86665 | 0.72 | 3.0 | 0.142857 | 1.0 | 0.0 | 0.0 | 0.614286 | 0.015625 |
| 怪女：奇怪的女高中生 甘栗千子 | 令人欲罢不能的你 | 0.4590134539295273 | 0.6182102154134345 | 0.5680398707916442 | 0.3783131837844848 | 0.2123952507972717 | 0.6288095238095238 | 0.0 | 0.0 | [] | 8 | 0.5790651564805895 | 0.9085091593025753 | 0.1428571428571428 | 0.6666666666666666 | 1.0 | 1.0 | 1.0 | 0.8737416689441456 | 0.2009503226929994 | 0.0 | 0.0 | 0.0 | 0.0 | 3.0 | 0.0 | 1.0 | 0.666667 | 1.0 | 0.55 | 0.638462 |
| 独占我的英雄 | 消失的初恋 | 0.7296499369531019 | 0.804221596076061 | 0.3868907282245354 | 0.0690724402666091 | 0.0884804129600524 | 0.3560724637681159 | 0.471481591463089 | 0.855767 | [{"aspect": "story", "mention_count": 6, "avg_sentiment": 0.7579}, {"aspect": "r... | 11 | 0.1155855365097343 | 0.1870457606332792 | 0.0833333333333333 | 0.2 | 1.0 | 1.0 | 0.0 | 0.447986806231864 | 0.471481591463089 | 0.4642693102359772 | 0.4786938726902008 | 0.875 | 0.97571 | 3.0 | 0.0 | 0.0 | 0.2 | 1.0 | 0.0 | 0.4525 |
| 后宫婚 | 等你长大的话就结婚！ | 0.5566496059655833 | 0.7127991956180791 | 0.6497381866252827 | 0.150760531425476 | 0.1195943430066108 | 0.3977777777777778 | 0.8637852370738983 | 0.6364599999999999 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": 0.78}, {"aspect": "cha... | 15 | 0.3238340350282411 | 0.7109016298223152 | 0.3333333333333333 | 0.6666666666666666 | 0.0 | 1.0 | 0.0 | 0.6942856512238726 | 0.9060280138236754 | 0.8697962760925293 | 0.8577741980552673 | 0.78 | 0.5599999999999999 | 3.0 | 0.0 | 0.0 | 0.666667 | 0.0 | 0.2 | 0.3 |
| 变身NEWS | 我很正常 | 0.6932418050437411 | 0.7651128738799183 | 0.6831241332977932 | 0.7150247097015381 | 0.221473291516304 | 0.3984126984126984 | 0.0 | 0.934375 | [] | 1 | 1.0 | 0.8950132002253199 | 0.3333333333333333 | 0.0 | 0.0 | 1.0 | 1.0 | 0.6634673380012066 | 0.0 | 0.0 | 0.0 | 0.9 | 0.992 | 3.0 | 0.5 | 0.0 | 0.0 | 0.0 | 0.425 | 0.178571 |
| 稚子炭的崩坏 | 小美老师如是说 | 0.6504134198845304 | 0.773424713612424 | 0.4932410207224997 | 0.2330361753702163 | 0.2106423825025558 | 0.5703333333333334 | 0.0209984928369522 | 0.4481165 | [{"aspect": "comedy", "mention_count": 7, "avg_sentiment": 0.2714}, {"aspect": "... | 5 | 0.324665287757663 | 0.5317489481316086 | 0.2 | 0.3333333333333333 | 1.0 | 1.0 | 1.0 | 0.8514469872133442 | 0.2529151716510829 | 0.3812935054302215 | -0.3392965197563171 | 0.3437499999999999 | 0.96042 | 3.0 | 0.0 | 1.0 | 0.333333 | 1.0 | 0.55 | 0.507692 |

## 6. 分层样例行
| source_title_display | rec_title_display | quality_score | quality_confidence | final_score | meta_similarity | content_similarity | structure_similarity | review_nlp_similarity | region_stat_alignment | top_aspects_json | rank | meta_similarity_norm | content_similarity_norm | author_jaccard | genre_jaccard | theme_jaccard | publisher_jaccard | serialization_jaccard | structure_similarity_norm | review_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment | site_coverage_count | clean_author_jaccard | clean_serialization_jaccard | clean_genre_jaccard | clean_theme_jaccard | clean_structure_score | clean_taxonomy_score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 今天开始做爸爸 | 骑乘之王 | 0.6864143131656557 | 0.8018607479513281 | 0.5101347919877903 | 0.1905843019485473 | 0.0729814171791076 | 0.3648148148148148 | 0.4987833201885223 | 0.7434025 | [{"aspect": "story", "mention_count": 6, "avg_sentiment": 0.1792}, {"aspect": "a... | 10 | 0.3424740645857809 | 0.1705883868767399 | 0.375 | 0.1666666666666666 | 0.0 | 1.0 | 1.0 | 0.7557102657943793 | 0.677087616619879 | 0.7412629723548889 | 0.2563036680221557 | 0.70835 | 0.9375 | 3.0 | 0.166667 | 0.0 | 0.166667 | 0.0 | 0.275 | 0.092857 |
| 今天开始做爸爸 | 史莱姆也可以用吗？ | 0.6126765132781964 | 0.7323083699214638 | 0.4910908490349189 | 0.1188241988420486 | 0.0803645402193069 | 0.311386189258312 | 0.8278950452804565 | 0.4941765 | [{"aspect": "comedy", "mention_count": 1, "avg_sentiment": 0.5}] | 12 | 0.1790269879884748 | 0.2143889578003366 | 0.0 | 0.4 | 0.0 | 1.0 | 0.0 | 0.6013783204753411 | 0.9857611640866298 | 0.7071067690849304 | 0.9486833214759828 | 0.41665 | 0.91667 | 3.0 | 0.0 | 0.0 | 0.4 | 0.0 | 0.2 | 0.199231 |
| 今天开始做爸爸 | 一不小心在异世界当上了最强魔王的十个孩子的妈妈。 | 0.566936855120376 | 0.6944721075459698 | 0.4988223265061391 | 0.165519967675209 | 0.0975966900587081 | 0.3095726495726495 | 0.5773502588272095 | 0.976265 | [{"aspect": "art", "mention_count": 1, "avg_sentiment": 0.1333}, {"aspect": "emo... | 10 | 0.2853853483425094 | 0.3166191383211215 | 0.25 | 0.0 | 0.0 | 1.0 | 1.0 | 0.596139797030534 | 0.5773502588272095 | 0.5773502588272095 | 0.5773502588272095 | 1.0 | 0.9 | 3.0 | 0.166667 | 0.0 | 0.0 | 0.0 | 0.275 | 0.0 |
| 今天开始做爸爸 | 莎谷粒酱探险队 | 0.606778551573641 | 0.7449868938860583 | 0.4651861869222939 | 0.1077120825648307 | 0.0806709006428718 | 0.331283422459893 | 0.8131367564201355 | 0.527901 | [{"aspect": "character", "mention_count": 3, "avg_sentiment": 0.6667}, {"aspect"... | 12 | 0.153717061696631 | 0.2162064490418446 | 0.0 | 0.5 | 0.0 | 1.0 | 0.0 | 0.6588527300167037 | 0.8131367564201355 | 0.8922235369682312 | 0.7340499758720398 | 0.5 | 0.73333 | 3.0 | 0.0 | 0.0 | 0.5 | 0.0 | 0.2 | 0.247727 |
| 座敷女 | LIFE2 给予者接受者 | 0.5578648168678002 | 0.6733349498606743 | 0.4735298164208799 | 0.0456247813999652 | 0.115879863500595 | 0.4453751065643648 | 0.1522213071584701 | 0.704375 | [{"aspect": "story", "mention_count": 3, "avg_sentiment": 0.4833}, {"aspect": "c... | 10 | 0.0724571626692131 | 0.6585826312741283 | 0.1666666666666666 | 0.25 | 1.0 | 1.0 | 0.0 | 0.6414564399027848 | 0.3522485392466058 | 0.774596631526947 | -0.4701540172100067 | 0.75 | 0.775 | 3.0 | 0.0 | 0.0 | 0.25 | 1.0 | 0.2 | 0.4125 |
| 座敷女 | 魔术学姐 | 0.5906354847446937 | 0.7337614021475419 | 0.4733470083208579 | 0.0980376154184341 | 0.1084272041916847 | 0.2810471881060116 | 0.3762229541316628 | 0.86029 | [{"aspect": "story", "mention_count": 3, "avg_sentiment": 0.0167}, {"aspect": "r... | 12 | 0.1556944982552978 | 0.5931673285720788 | 0.1428571428571428 | 0.0 | 0.0 | 1.0 | 1.0 | 0.3438243693943674 | 0.5233986227096894 | 0.774596631526947 | -0.0221507232636213 | 0.875 | 0.9 | 3.0 | 0.0 | 1.0 | 0.0 | 0.0 | 0.55 | 0.0 |
| 座敷女 | ×××HOLiC・戻 | 0.7137446643061683 | 0.7823387495424082 | 0.5821548524083425 | 0.0838554948568344 | 0.1020968258380889 | 0.3384185848252344 | 0.913549304008484 | 0.8880379999999999 | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.6215}, {"aspect": "c... | 10 | 0.1331717335428951 | 0.537602784554366 | 0.1666666666666666 | 0.25 | 0.0 | 1.0 | 1.0 | 0.4477359125679012 | 1.0 | 0.9306469559669496 | 0.8964516520500183 | 0.8889 | 0.94444 | 3.0 | 0.0 | 1.0 | 0.25 | 0.0 | 0.55 | 0.1125 |
| 座敷女 | Origin-源型机 | 0.696867389189775 | 0.8193065519260043 | 0.6086047549675175 | 0.0882946699857711 | 0.127232477068901 | 0.2820728291316526 | 0.8349857926368713 | 0.978128 | [{"aspect": "story", "mention_count": 8, "avg_sentiment": 0.4969}, {"aspect": "a... | 12 | 0.1402216310890287 | 0.7582295656432114 | 0.1428571428571428 | 0.0 | 0.0 | 1.0 | 1.0 | 0.3456820188122128 | 0.9140018923698036 | 0.8564006686210632 | 0.8135709166526794 | 0.9861 | 0.94444 | 3.0 | 0.0 | 1.0 | 0.0 | 0.0 | 0.55 | 0.0 |
| 座敷女 | 你遭难了吗？ | 0.7077578079049406 | 0.829244091390637 | 0.4361604980107338 | 0.1258510649204254 | 0.1318747997283935 | 0.2757953964194373 | 0.0 | 0.8763605 | [{"aspect": "comedy", "mention_count": 3, "avg_sentiment": 0.4458}, {"aspect": "... | 10 | 0.1998653101062288 | 0.7989772946650127 | 0.1 | 0.0 | 0.0 | 1.0 | 1.0 | 0.3343122813193873 | 0.0 | 0.0 | 0.0 | 0.92065 | 0.93714 | 3.0 | 0.0 | 1.0 | 0.0 | 0.0 | 0.55 | 0.0 |
| 座敷女 | Origin-源型机 | 0.696867389189775 | 0.8193065519260043 | 0.4182900264935568 | 0.0882946699857711 | 0.127232477068901 | 0.2820728291316526 | 0.0 | 0.9029845 | [{"aspect": "art", "mention_count": 2, "avg_sentiment": 0.1688}] | 12 | 0.1402216310890287 | 0.7582295656432114 | 0.1428571428571428 | 0.0 | 0.0 | 1.0 | 1.0 | 0.3456820188122128 | 0.0 | 0.0 | 0.0 | 0.85715 | 0.99036 | 3.0 | 0.0 | 1.0 | 0.0 | 0.0 | 0.55 | 0.0 |
| 末日 | 杀手寓言 | 0.8425241942936383 | 0.8550495163271555 | 0.5634608511009073 | 0.1559735685586929 | 0.1483043879270553 | 0.3398148820326679 | 0.4421079009771347 | 0.8550030000000001 | [{"aspect": "comedy", "mention_count": 35, "avg_sentiment": 0.5567}, {"aspect": ... | 10 | 0.2142193315384382 | 0.7321504999187078 | 0.3 | 0.1666666666666666 | 0.0 | 1.0 | 1.0 | 0.4074477089574863 | 0.5932902082844556 | 0.5190016627311707 | 0.3652141392230987 | 0.8394 | 0.82674 | 3.0 | 0.0 | 1.0 | 0.166667 | 0.0 | 0.55 | 0.075 |
| 末日 | 蓝色时期 | 0.8698704288908103 | 0.8610697218779845 | 0.6025846124158235 | 0.0616697631776332 | 0.1859747171401977 | 0.3123001949317739 | 0.4728670567274093 | 0.924433 | [{"aspect": "story", "mention_count": 14, "avg_sentiment": 0.363}, {"aspect": "c... | 12 | 0.057788683756545 | 1.0 | 0.0833333333333333 | 0.5 | 0.0 | 1.0 | 0.0 | 0.3537314000837236 | 0.6266114466908967 | 0.6581602692604065 | 0.2875738441944122 | 0.8824000000000001 | 0.92584 | 3.0 | 0.0 | 0.0 | 0.5 | 0.0 | 0.2 | 0.225 |
