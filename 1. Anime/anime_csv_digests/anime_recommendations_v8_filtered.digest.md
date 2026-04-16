# anime_recommendations_v8_filtered.csv digest

## 1. 基本信息
- 扫描行数: 30,000
- 列数: 63
- 全部列名: source_anime_uid, source_title_display, region, rank, rec_anime_uid, rec_title_display, final_score, theme_similarity, theme_similarity_norm, creator_similarity, effective_creator_similarity, effective_creator_similarity_norm, review_nlp_similarity, effective_nlp_similarity, effective_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, cluster_alignment, avg_sentiment_alignment, ratio_alignment, raw_score_alignment, region_sentiment_alignment, quality_score, franchise_penalty, source_clusters, rec_clusters, top_aspects_json, creator_core_overlap, director_script_overlap, char_design_overlap, studio_overlap, source_overlap, creator_struct_overlap, structural_score, structure_bonus, structure_penalty, rerank_score, rerank_reasons, rank_old_v4, rank_delta, year_gap, same_type, same_source_material, same_season, studio_meta_overlap, metadata_bonus, metadata_penalty, metadata_rerank_score, metadata_rerank_reasons, rank_old_v5, genre_overlap, theme_overlap, tag_overlap, taxonomy_score, taxonomy_bonus, taxonomy_penalty, taxonomy_rerank_score, taxonomy_rerank_reasons, rank_old_v6, hard_filter_flag, hard_filter_reason, hard_filter_rescue_reason, rank_old_v7
- 推荐重点列: source_title_display, rec_title_display, quality_score, final_score, theme_similarity, creator_similarity, review_nlp_similarity, effective_nlp_similarity, cluster_alignment, franchise_penalty, top_aspects_json, rank, theme_similarity_norm, effective_creator_similarity, effective_creator_similarity_norm, effective_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, ratio_alignment, raw_score_alignment, creator_core_overlap, studio_overlap, creator_struct_overlap, structural_score, rerank_score, rerank_reasons, rank_old_v4, rank_delta, year_gap, same_season

## 2. 关键 ID 覆盖
- source_anime_uid: 682 个唯一值
- rec_anime_uid: 3,255 个唯一值

## 3. 关键分布
### region
- cn: 10,084
- en: 9,991
- jp: 9,925

## 4. 列画像
- `source_anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 5 | 6
- `source_title_display` | dtype=object | non_null_ratio=1.0000 | examples=星际牛仔 | 星际牛仔 天国之扉 | 枪神
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn | en | jp
- `rank` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3
- `rec_anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=474 | 1211 | 1
- `rec_title_display` | dtype=object | non_null_ratio=1.0000 | examples=超时空要塞Plus | 超时空要塞Plus 剧场版 | 星际牛仔
- `final_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6769393350167617 | 0.607247651514268 | 0.5402064613995414
- `theme_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.4400998651981354 | 0.2911504507064819 | 0.1999914199113845
- `theme_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.5749589573760734 | 0.3148281631331325
- `creator_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.2388054728507995 | 0.0999323204159736
- `effective_creator_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1999995835125446 | 0.0674543162807822
- `effective_creator_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.7039179727255302
- `review_nlp_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.5069254636764526 | 0.955510824918747 | 0.9742783010005952
- `effective_nlp_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.2197876131878406 | 0.4142807150797923 | 0.2462972569531676
- `effective_nlp_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 1.0000000000000002 | 0.7072510410748325
- `mention_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.7662411332130432 | 0.3909350335597992 | 0.985371708869934
- `aspect_sentiment_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.247609794139862 | 0.9256499409675598 | 0.973124384880066
- `cluster_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.4285714285714285 | 0.5 | 0.4
- `avg_sentiment_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.9443749934434892 | 0.6768749952316284 | 0.786874994635582
- `ratio_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.975 | 0.95 | 0.925
- `raw_score_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.9199999809265136 | 0.8849999904632568 | 0.9449999809265136
- `region_sentiment_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.9269687546789646 | 0.6710937440395356 | 0.9071275061368942
- `quality_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.7436325687636174 | 0.7485938615778459 | 0.9675462426179642
- `franchise_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.72
- `source_clusters` | dtype=object | non_null_ratio=0.9996 | examples=battle | music_idol | sci_fi | space | battle | sci_fi | space | battle | fantasy | romance_drama | sci_fi
- `rec_clusters` | dtype=object | non_null_ratio=0.9989 | examples=fantasy | mecha | romance_drama | sci_fi | battle | sports | battle | school_slice | sports
- `top_aspects_json` | dtype=object | non_null_ratio=1.0000 | examples=[{"aspect": "voice", "mention_count": 4, "avg_sentiment": 0.2347}, {"aspect": "art", "mention_count": 2, "avg_sentiment"... | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.5612}, {"aspect": "art", "mention_count": 1, "avg_sentiment"... | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.3575}, {"aspect": "art", "mention_count": 2, "avg_sentiment"...
- `creator_core_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1 | 0.076923
- `director_script_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.333333 | 0.222222
- `char_design_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0
- `studio_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.5
- `source_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.0
- `creator_struct_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.066667 | 0.1
- `structural_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.15 | 0.0 | 0.276923
- `structure_bonus` | dtype=float64 | non_null_ratio=1.0000 | examples=0.02 | 0.0 | 0.12
- `structure_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.12
- `rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.833884 | 0.749505 | 0.633797
- `rerank_reasons` | dtype=object | non_null_ratio=0.9291 | examples=source_overlap | core_creator_overlap|studio_overlap|source_overlap | core_creator_overlap|director_script_overlap|source_overlap
- `rank_old_v4` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 5
- `rank_delta` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | -1
- `year_gap` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 3 | 4
- `same_type` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 0
- `same_source_material` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 0
- `same_season` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1
- `studio_meta_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.5 | 0.333333
- `metadata_bonus` | dtype=float64 | non_null_ratio=1.0000 | examples=0.12 | 0.05 | 0.065
- `metadata_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05
- `metadata_rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.885884 | 0.786505 | 0.698503
- `metadata_rerank_reasons` | dtype=object | non_null_ratio=0.9919 | examples=studio_meta_overlap|same_type|same_source_material|year_gap_le_3 | same_type|year_gap_le_3|same_season_near_year | same_type|same_source_material|year_gap_le_3|only_source_overlap_metadata_weak
- `rank_old_v5` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3
- `genre_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.285714 | 0.5 | 0.25
- `theme_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.75 | 0.25
- `tag_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.125 | 0.133333 | 0.060606
- `taxonomy_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.688636 | 0.15 | 0.154978
- `taxonomy_bonus` | dtype=float64 | non_null_ratio=1.0000 | examples=0.055 | 0.138 | 0.065
- `taxonomy_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.06
- `taxonomy_rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=1.082418 | 0.939639 | 0.866574
- `taxonomy_rerank_reasons` | dtype=object | non_null_ratio=0.9810 | examples=genre_overlap_high|theme_overlap_high|tag_overlap_high|genre_theme_both | genre_overlap_high | genre_overlap_high|tag_overlap_mid
- `rank_old_v6` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 5
- `hard_filter_flag` | dtype=int64 | non_null_ratio=1.0000 | examples=0
- `hard_filter_reason` | dtype=float64 | non_null_ratio=0.0000 | examples=（无非空示例）
- `hard_filter_rescue_reason` | dtype=object | non_null_ratio=0.8742 | examples=rescue_creator_core_overlap | rescue_genre_theme_overlap | rescue_studio_overlap
- `rank_old_v7` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3

## 5. 全局随机样例行
| source_title_display | rec_title_display | quality_score | final_score | theme_similarity | creator_similarity | review_nlp_similarity | effective_nlp_similarity | cluster_alignment | franchise_penalty | top_aspects_json | rank | theme_similarity_norm | effective_creator_similarity | effective_creator_similarity_norm | effective_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment | creator_core_overlap | studio_overlap | creator_struct_overlap | structural_score | rerank_score | rerank_reasons | rank_old_v4 | rank_delta | year_gap | same_season |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SHUFFLE! | ToHeart2 | 0.482020446885833 | 0.6977094629034769 | 0.2997821867465973 | 0.0128387371078133 | 0.8200605809688568 | 0.2716944993127707 | 0.6666666666666666 | 1.0 | [{"aspect": "story", "mention_count": 7, "avg_sentiment": 0.3256}, {"aspect": "a... | 4 | 0.7714421969740842 | 0.0100570107344537 | 0.0606457061776342 | 0.7834895328521597 | 0.9562809467315674 | 0.6838402152061462 | 0.967857142857143 | 0.8642857074737549 | 0.0 | 0.0 | 0.0 | 0.15 | 0.732709 | source_overlap | 4 | 0 | 0 | 0 |
| 听到涛声 | 红猪 | 0.8235040886846895 | 0.6241237077636764 | 0.2700026333332062 | 0.3796617090702057 | 0.2227242887020111 | 0.0695431054614582 | 0.25 | 1.0 | [{"aspect": "comedy", "mention_count": 3, "avg_sentiment": -0.0904}, {"aspect": ... | 10 | 0.6485073621887985 | 0.1995128779706537 | 0.6489251238364444 | 0.4028075897210203 | 0.6225430369377136 | -0.1770944595336914 | 0.975 | 0.925 | 0.142857 | 0.5 | 0.125 | 0.15 | 0.716981 | core_creator_overlap|studio_overlap | 7 | 0 | 1 | 0 |
| 乱马1/2 决战桃幻乡！夺回新娘子！ | 乱马1/2 超无差别决战！乱马队VS传说的凤凰 | 0.5579241905556963 | 0.7819474401759425 | 0.4871640801429748 | 0.2374318838119506 | 0.6815706789493561 | 0.3217158625247103 | 1.0 | 1.0 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": 0.6706}, {"aspect": "a... | 3 | 0.93744591213624 | 0.2374318838119506 | 0.3341196245831835 | 0.8668037979254789 | 0.8938194513320923 | 0.4693219065666199 | 0.6 | 0.5 | 0.25 | 0.0 | 0.2 | 0.154167 | 0.897364 | core_creator_overlap|director_script_overlap | 3 | 0 | 2 | 1 |
| 魔界战记 | 鬼斩 | 0.3733308033708966 | 0.6765676189237027 | 0.2025915086269378 | 0.0 | 0.9383591413497924 | 0.2561245836089668 | 1.0 | 1.0 | [{"aspect": "story", "mention_count": 8, "avg_sentiment": 0.4829}, {"aspect": "c... | 6 | 0.6741684087924377 | 0.0 | 0.0 | 0.906252386324476 | 0.9474013447761536 | 0.9293169379234314 | 0.9375 | 0.8125 | 0.0 | 0.0 | 0.0 | 0.15 | 0.711568 | source_overlap | 5 | -1 | 10 | 1 |
| 机动战士高达F91 | 机动战士高达 THE ORIGIN | 0.8041932876754213 | 0.5587596279570588 | 0.3198058903217315 | 0.209046185016632 | 0.478262260556221 | 0.164849216420352 | 0.6 | 1.0 | [{"aspect": "voice", "mention_count": 4, "avg_sentiment": 0.2347}, {"aspect": "s... | 15 | 0.3518852791654495 | 0.1546941769123077 | 0.50088169310287 | 0.7574359367228447 | 0.4940524399280548 | 0.4624720811843872 | 0.775 | 0.95 | 0.25 | 1.0 | 0.333333 | 0.3375 | 0.68751 | core_creator_overlap|studio_overlap | 11 | -1 | 24 | 1 |
| 星之声 | 头山 | 0.52941876016535 | 0.3902792570045019 | 0.2240156829357147 | 0.1290564239025116 | 0.4672484844923019 | 0.1330825669928624 | 0.0 | 1.0 | [{"aspect": "action", "mention_count": 1, "avg_sentiment": 0.0613}, {"aspect": "... | 14 | 0.296320556779525 | 0.0639616792754245 | 0.0997786049103178 | 0.5189138092095311 | 0.2761723697185516 | 0.6583245992660522 | 0.7749999999999999 | 0.8550000190734863 | 0.0 | 0.0 | 0.0 | 0.0 | 0.370279 | low_cluster_no_structure | 13 | 0 | 0 | 0 |
| X战记 | 千年女优 | 0.8540228384163471 | 0.6724343147176489 | 0.1473583430051803 | 0.2854586541652679 | 0.9591703414916992 | 0.235239874051047 | 0.75 | 1.0 | [{"aspect": "art", "mention_count": 20, "avg_sentiment": 0.8724}, {"aspect": "mu... | 11 | 0.3918317241088761 | 0.2390716228634119 | 0.999688389979429 | 0.892282638155364 | 0.9697371125221252 | 0.9486035704612732 | 0.9736842105263156 | 0.8589473724365234 | 0.125 | 1.0 | 0.111111 | 0.24375 | 0.769309 | core_creator_overlap|studio_overlap | 10 | 0 | 0 | 0 |
| 岩窟王 | 火之鸟 | 0.6038952797789768 | 0.6149209949092852 | 0.1905440092086792 | 0.0 | 0.2709855064749717 | 0.0722284826593056 | 0.6 | 1.0 | [{"aspect": "comedy", "mention_count": 2, "avg_sentiment": -0.1838}, {"aspect": ... | 13 | 0.6772076436425112 | 0.0 | 0.0 | 0.6487021040497811 | 0.2010075598955154 | 0.3409634530544281 | 0.825 | 0.8499999880790711 | 0.0 | 0.0 | 0.0 | 0.0 | 0.494921 | theme_only_no_structure|high_nlp_no_structure | 11 | 0 | 0 | 0 |
| 星舰驾驶员 | 失落的宇宙 | 0.5750645072589446 | 0.6666734526893205 | 0.2241553515195846 | 0.0435442142188549 | 0.780499666929245 | 0.2223652651528134 | 0.8 | 1.0 | [{"aspect": "story", "mention_count": 18, "avg_sentiment": 0.357}, {"aspect": "c... | 3 | 0.6046715009579058 | 0.0378834663704037 | 0.2939650793868836 | 0.823890776266377 | 0.958228588104248 | 0.6027707457542419 | 0.8805555555555555 | 0.9754444360733032 | 0.058824 | 0.0 | 0.047619 | 0.19281 | 0.745824 | core_creator_overlap|director_script_overlap|source_overlap | 6 | 2 | 7 | 0 |
| 圣光之翼 | 机动战士高达 逆袭的夏亚 | 0.8386278111058468 | 0.6381330905266595 | 0.2351407259702682 | 0.1845669597387313 | 0.0792557876557111 | 0.0230807323309681 | 0.5 | 1.0 | [{"aspect": "voice", "mention_count": 1, "avg_sentiment": 0.245}, {"aspect": "en... | 6 | 0.8343079008652731 | 0.1245826978236436 | 0.5925776027500421 | 0.2195211646801403 | 0.1054092496633529 | 0.0531023256480693 | 0.6 | 0.650000023841858 | 0.285714 | 1.0 | 0.285714 | 0.55 | 0.848133 | core_creator_overlap|director_script_overlap|studio_overlap|source_overlap | 9 | 0 | 17 | 0 |

## 6. 分层样例行
| source_title_display | rec_title_display | quality_score | final_score | theme_similarity | creator_similarity | review_nlp_similarity | effective_nlp_similarity | cluster_alignment | franchise_penalty | top_aspects_json | rank | theme_similarity_norm | effective_creator_similarity | effective_creator_similarity_norm | effective_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment | creator_core_overlap | studio_overlap | creator_struct_overlap | structural_score | rerank_score | rerank_reasons | rank_old_v4 | rank_delta | year_gap | same_season |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 星际牛仔 | 狼雨 | 0.7308798670701616 | 0.4310693623365271 | 0.1575263887643814 | 0.1574900299310684 | 0.6568742394447327 | 0.1642299024797719 | 0.375 | 1.0 | [{"aspect": "music", "mention_count": 5, "avg_sentiment": 0.4233}, {"aspect": "v... | 10 | 0.1936502372219758 | 0.0935097052715718 | 0.3291164961890936 | 0.7884489484739838 | 0.8608105778694153 | 0.45293790102005 | 0.5249999999999999 | 0.6149999856948852 | 0.1 | 0.0 | 0.095238 | 0.298333 | 0.524236 | core_creator_overlap|director_script_overlap|source_overlap | 15 | 0 | 5 | 0 |
| 星际牛仔 | 玲音 | 0.7742096641810269 | 0.4679025828648351 | 0.2211776673793792 | 0.0 | 0.4555750638246536 | 0.129025716121701 | 0.1666666666666666 | 1.0 | [{"aspect": "art", "mention_count": 1, "avg_sentiment": 0.1225}, {"aspect": "voi... | 12 | 0.3752850957355066 | 0.0 | 0.0 | 0.6543994610625787 | 0.4370786547660827 | 0.4740714728832245 | 0.7749999999999999 | 0.8849999904632568 | 0.0 | 0.0 | 0.0 | 0.15 | 0.502903 | source_overlap | 13 | 1 | 0 | 0 |
| 星际牛仔 | 秋叶原电脑组 | 0.5213903917151053 | 0.5457722925097456 | 0.2975349724292755 | 0.0126670021563768 | 0.8966332674026489 | 0.2957424370624996 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 4, "avg_sentiment": 0.2419}, {"aspect": "c... | 10 | 0.5931777854189546 | 0.0071779678886135 | 0.0252635556319789 | 0.7138696692785671 | 0.9003276228904724 | 0.8929389119148254 | 0.775 | 0.5550000190734863 | 0.0 | 0.0 | 0.0 | 0.15 | 0.580772 | source_overlap | 8 | 0 | 0 | 1 |
| 星际牛仔 | 饿沙罗鬼 | 0.5636900430254858 | 0.4707698804549606 | 0.214529350399971 | 0.0202156137675046 | 0.9757390022277832 | 0.2727106450729615 | 0.4 | 1.0 | [{"aspect": "story", "mention_count": 13, "avg_sentiment": 0.6145}, {"aspect": "... | 12 | 0.3563135033310237 | 0.0123315243981778 | 0.0434019986568437 | 0.6582750177507929 | 0.9733254313468932 | 0.9781525731086732 | 0.9865384615384616 | 0.7876923084259033 | 0.0 | 0.0 | 0.0 | 0.0 | 0.47077 |  | 14 | -1 | 0 | 0 |
| 星际牛仔 | 攻壳机动队 STAND ALONE COMPLEX | 0.9451635905518938 | 0.4504056863173284 | 0.1412723362445831 | 0.3528755009174347 | 0.8524838387966156 | 0.2067095449314609 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.7012}, {"aspect": "... | 10 | 0.1472677827930176 | 0.1999627838532129 | 0.7037884527478444 | 0.5283745486481168 | 0.9864267110824584 | 0.7185409665107727 | 1.0 | 0.9755000114440918 | 0.041667 | 0.0 | 0.038462 | 0.014583 | 0.464364 | core_creator_overlap | 12 | 3 | 4 | 0 |
| 星际牛仔 | 攻壳机动队 S.A.C. 2nd GIG | 0.9461639340884512 | 0.4424358108323409 | 0.1355966925621032 | 0.3443751037120819 | 0.8711818754673004 | 0.2090358317598884 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.5936}, {"aspect": "... | 12 | 0.1310718043355238 | 0.195145892103513 | 0.6868349340667698 | 0.5343208185864691 | 0.9890227913856506 | 0.7533409595489502 | 0.975 | 0.971999979019165 | 0.037037 | 0.0 | 0.034483 | 0.012963 | 0.454843 | core_creator_overlap | 15 | 2 | 6 | 0 |
| 星际牛仔 天国之扉 | 机动战士高达0083 星尘的回忆 | 0.6661604610171926 | 0.3895130712829531 | 0.1434619426727295 | 0.1467824429273605 | 0.4881724566221237 | 0.1188556122670797 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.4081}, {"aspect": "a... | 10 | 0.1587911206322405 | 0.0831767176588376 | 0.4158844543474788 | 0.6161756078707566 | 0.3894904553890228 | 0.5868544578552246 | 0.55 | 0.65 | 0.076923 | 0.0 | 0.133333 | 0.276923 | 0.460282 | core_creator_overlap|source_overlap | 13 | 0 | 10 | 0 |
| 星际牛仔 天国之扉 | 音响生命体 | 0.541079115083207 | 0.4054452509071143 | 0.1717495173215866 | 0.080624058842659 | 0.4776689261198044 | 0.1227332441496239 | 0.4 | 1.0 | [{"aspect": "music", "mention_count": 3, "avg_sentiment": 0.1225}, {"aspect": "a... | 12 | 0.2390093164981414 | 0.0491806758940219 | 0.2459038915495402 | 0.6309214732716313 | 0.7080103754997253 | 0.2473274767398834 | 0.55 | 0.6900000095367431 | 0.0 | 0.0 | 0.0 | 0.15 | 0.440445 | source_overlap | 11 | 2 | 4 | 0 |
| 星际牛仔 天国之扉 | 天才嘉年华 | 0.6199464356669345 | 0.4671332359856011 | 0.2056915462017059 | 0.0842852517962455 | 0.9264906942844392 | 0.2544423319523557 | 0.125 | 1.0 | [{"aspect": "art", "mention_count": 13, "avg_sentiment": 0.6957}, {"aspect": "mu... | 10 | 0.3352624719768308 | 0.0407687345752663 | 0.2038440973688788 | 0.602850124176651 | 0.9464675188064576 | 0.9065138697624208 | 0.95 | 0.9911538124084472 | 0.090909 | 0.0 | 0.083333 | 0.206818 | 0.560088 | core_creator_overlap|director_script_overlap|source_overlap | 9 | 0 | 6 | 1 |
| 星际牛仔 天国之扉 | 回忆三部曲 | 0.7512856816704355 | 0.4336105817313496 | 0.154988557100296 | 0.1287166774272918 | 0.9588839113712312 | 0.2385832072622931 | 0.4 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.6197}, {"aspect": "... | 12 | 0.1914784126782769 | 0.078517173230648 | 0.3925866836903847 | 0.5634450120997619 | 0.9613794088363647 | 0.9563884139060974 | 0.95 | 0.9700000286102296 | 0.0 | 0.0 | 0.0 | 0.0 | 0.433611 |  | 13 | 0 | 6 | 0 |
| 星际牛仔 天国之扉 | 机动战士高达0083 星尘的回忆 | 0.6661604610171926 | 0.4132991624736651 | 0.1434619426727295 | 0.1467824429273605 | 0.8898240327835083 | 0.2166459389336487 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.5261}, {"aspect": "... | 10 | 0.1587911206322405 | 0.0831767176588376 | 0.4158844543474788 | 0.5537731711347399 | 0.996631920337677 | 0.7830161452293396 | 0.95 | 0.9665000200271606 | 0.076923 | 0.0 | 0.133333 | 0.276923 | 0.484068 | core_creator_overlap|source_overlap | 13 | 0 | 10 | 0 |
| 星际牛仔 天国之扉 | 机动战士高达00 先驱者的觉醒 | 0.6985583869433778 | 0.4046607637857466 | 0.1251644343137741 | 0.0897527039051055 | 0.9789024591445924 | 0.2304582343632795 | 0.75 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.3587}, {"aspect": "... | 12 | 0.1069028577600488 | 0.0751678895205259 | 0.3758402302663353 | 0.5890790655279835 | 0.9966253042221068 | 0.9611796140670776 | 0.825 | 0.9530000209808348 | 0.0 | 0.0 | 0.090909 | 0.15 | 0.439661 | source_overlap | 15 | 3 | 9 | 1 |
