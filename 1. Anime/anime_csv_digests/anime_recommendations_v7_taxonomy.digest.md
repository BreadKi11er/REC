# anime_recommendations_v7_taxonomy.csv digest

## 1. 基本信息
- 扫描行数: 30,000
- 列数: 59
- 全部列名: source_anime_uid, source_title_display, region, rank, rec_anime_uid, rec_title_display, final_score, theme_similarity, theme_similarity_norm, creator_similarity, effective_creator_similarity, effective_creator_similarity_norm, review_nlp_similarity, effective_nlp_similarity, effective_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, cluster_alignment, avg_sentiment_alignment, ratio_alignment, raw_score_alignment, region_sentiment_alignment, quality_score, franchise_penalty, source_clusters, rec_clusters, top_aspects_json, creator_core_overlap, director_script_overlap, char_design_overlap, studio_overlap, source_overlap, creator_struct_overlap, structural_score, structure_bonus, structure_penalty, rerank_score, rerank_reasons, rank_old_v4, rank_delta, year_gap, same_type, same_source_material, same_season, studio_meta_overlap, metadata_bonus, metadata_penalty, metadata_rerank_score, metadata_rerank_reasons, rank_old_v5, genre_overlap, theme_overlap, tag_overlap, taxonomy_score, taxonomy_bonus, taxonomy_penalty, taxonomy_rerank_score, taxonomy_rerank_reasons, rank_old_v6
- 推荐重点列: source_title_display, rec_title_display, quality_score, final_score, theme_similarity, creator_similarity, review_nlp_similarity, effective_nlp_similarity, cluster_alignment, franchise_penalty, top_aspects_json, rank, theme_similarity_norm, effective_creator_similarity, effective_creator_similarity_norm, effective_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, ratio_alignment, raw_score_alignment, creator_core_overlap, studio_overlap, creator_struct_overlap, structural_score, rerank_score, rerank_reasons, rank_old_v4, rank_delta, year_gap, same_season

## 2. 关键 ID 覆盖
- source_anime_uid: 845 个唯一值
- rec_anime_uid: 4,924 个唯一值

## 3. 关键分布
### region
- cn: 12,468
- en: 11,978
- jp: 5,554

## 4. 列画像
- `source_anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=3269 | 299 | 48
- `source_title_display` | dtype=object | non_null_ratio=1.0000 | examples=.hack//G.U.三部曲 | .hack//境界线 | .hack//时空
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn | en | jp
- `rank` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3
- `rec_anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=31765 | 252 | 2030
- `rec_title_display` | dtype=object | non_null_ratio=1.0000 | examples=刀剑神域 序列之争 | MADLAX | 魔女猎人
- `final_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6861427721005589 | 0.6666485345792477 | 0.8340240445587541
- `theme_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.5983231067657471 | 0.6622885465621948 | 0.1610112786293029
- `theme_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.1289453613832235 | 0.1828713296514174
- `creator_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.4409873187541961 | 0.2541575729846954
- `effective_creator_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.3693268794566393 | 0.1983668227910192
- `effective_creator_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.1622088382755783
- `review_nlp_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.2472613528370857 | 0.8349625170230865 | 0.0
- `effective_nlp_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.156066971958544 | 0.5270135030626295 | 0.0
- `effective_nlp_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.0 | 0.061687881705599
- `mention_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.3535533845424652 | 0.9706541895866394 | 0.0
- `aspect_sentiment_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.1409693211317062 | 0.6992708444595337
- `cluster_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6666666666666666 | 1.0 | 0.3333333333333333
- `avg_sentiment_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.9337500035762788 | 1.0 | 0.9256250001490116
- `ratio_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.95 | 0.875 | 0.975
- `raw_score_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.9349999904632568 | 0.9099999904632567 | 0.9699999809265136
- `region_sentiment_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.99125 | 0.6547450897097588 | 0.0
- `quality_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.7399622353703253 | 0.5825250966039779 | 0.6208621552321888
- `franchise_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.86
- `source_clusters` | dtype=object | non_null_ratio=0.9947 | examples=battle | fantasy | sci_fi | fantasy | mystery_psychological | sci_fi | fantasy | music_idol | mystery_psychological | sci_fi
- `rec_clusters` | dtype=object | non_null_ratio=0.9966 | examples=battle | fantasy | sci_fi | battle | fantasy | romance_drama | battle | fantasy
- `top_aspects_json` | dtype=object | non_null_ratio=1.0000 | examples=[{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.6699}, {"aspect": "art", "mention_count": 19, "avg_sentimen... | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.0544}, {"aspect": "emotion", "mention_count": 2, "avg_sentim... | [{"aspect": "story", "mention_count": 3, "avg_sentiment": 0.5789}, {"aspect": "character", "mention_count": 3, "avg_sent...
- `creator_core_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.333333 | 0.25
- `director_script_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.5 | 0.125
- `char_design_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.333333
- `studio_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.5 | 1.0
- `source_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0
- `creator_struct_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.222222 | 0.25
- `structural_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.15 | 0.288889
- `structure_bonus` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.02 | 0.135
- `structure_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.02 | 0.05
- `rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.874348 | 0.822892 | 0.869024
- `rerank_reasons` | dtype=object | non_null_ratio=0.8923 | examples=source_overlap | core_creator_overlap|director_script_overlap|studio_overlap|source_overlap | core_creator_overlap|director_script_overlap|studio_overlap
- `rank_old_v4` | dtype=int64 | non_null_ratio=1.0000 | examples=5 | 1 | 3
- `rank_delta` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | -1
- `year_gap` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `same_type` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 0
- `same_source_material` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1
- `same_season` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1
- `studio_meta_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.166667
- `metadata_bonus` | dtype=float64 | non_null_ratio=1.0000 | examples=0.058 | 0.05 | 0.052
- `metadata_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.04
- `metadata_rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.964348 | 0.9075 | 0.909024
- `metadata_rerank_reasons` | dtype=object | non_null_ratio=0.9939 | examples=same_type|year_gap_le_3 | studio_meta_overlap|year_gap_le_8 | same_type|same_source_material|only_source_overlap_metadata_weak
- `rank_old_v5` | dtype=int64 | non_null_ratio=1.0000 | examples=2 | 4 | 3
- `genre_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.5 | 0.0 | 0.75
- `theme_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.666667 | 0.333333
- `tag_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.111111 | 0.066667 | 0.113636
- `taxonomy_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.60641 | 0.008889 | 0.663492
- `taxonomy_bonus` | dtype=float64 | non_null_ratio=1.0000 | examples=0.128 | 0.138 | 0.065
- `taxonomy_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0
- `taxonomy_rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=1.145774 | 1.088425 | 1.077762
- `taxonomy_rerank_reasons` | dtype=object | non_null_ratio=0.9786 | examples=genre_overlap_high|theme_overlap_high|tag_overlap_mid|genre_theme_both | genre_overlap_high|theme_overlap_high|tag_overlap_high|genre_theme_both | genre_overlap_high|tag_overlap_mid
- `rank_old_v6` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 4 | 3

## 5. 全局随机样例行
| source_title_display | rec_title_display | quality_score | final_score | theme_similarity | creator_similarity | review_nlp_similarity | effective_nlp_similarity | cluster_alignment | franchise_penalty | top_aspects_json | rank | theme_similarity_norm | effective_creator_similarity | effective_creator_similarity_norm | effective_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment | creator_core_overlap | studio_overlap | creator_struct_overlap | structural_score | rerank_score | rerank_reasons | rank_old_v4 | rank_delta | year_gap | same_season |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Angolmois 元寇合战记 | 幕末机关说 | 0.5816177418442496 | 0.7017384035151945 | 0.2086528837680816 | 0.0 | 0.9715871810913086 | 0.2683986945029138 | 0.6666666666666666 | 1.0 | [{"aspect": "story", "mention_count": 9, "avg_sentiment": 0.6371}, {"aspect": "m... | 13 | 0.6822462061884838 | 0.0 | 0.0 | 0.955569133018791 | 0.978034734725952 | 0.965139627456665 | 0.9678362573099416 | 0.9918128967285156 | 0.0 | 0.0 | 0.0 | 0.0 | 0.581738 | theme_only_no_structure|high_nlp_no_structure | 3 | 2 | 12 | 0 |
| 为什么老师会在这里！？ | 亲吻姐姐 | 0.5708303231758858 | 0.4482681804152472 | 0.1591948717832565 | 0.0350901447236537 | 0.964988738298416 | 0.2420327095690251 | 1.0 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.5688}, {"aspect": "... | 12 | 0.3222563282498984 | 0.0350901447236537 | 0.1230922312101455 | 0.3954633997376142 | 0.9908188581466676 | 0.9391586184501648 | 0.95 | 0.975 | 0.0 | 0.0 | 0.0 | 0.15 | 0.483268 | source_overlap | 12 | 1 | 9 | 1 |
| 书家 | 战国BASARA 剧场版 -The Last Party- | 0.6488715371465764 | 0.6170162873838341 | 0.1770216226577758 | 0.0281134694814682 | 0.7494304180145264 | 0.1945401258959905 | 1.0 | 1.0 | [{"aspect": "production", "mention_count": 2, "avg_sentiment": -0.2213}, {"aspec... | 6 | 0.4407080665604104 | 0.0281134694814682 | 0.0937748010807278 | 1.0 | 0.8638684749603271 | 0.6349923610687256 | 0.825 | 0.8200000286102295 | 0.142857 | 1.0 | 0.111111 | 0.25 | 0.719873 | core_creator_overlap|studio_overlap | 9 | 2 | 1 | 1 |
| 交响诗篇AO | 交响诗篇AO 少女之花 | 0.4904017850164392 | 0.6448399319609202 | 0.3896961808204651 | 0.6558381915092468 | 0.7426597476005554 | 0.2930656416664856 | 1.0 | 0.72 | [{"aspect": "character", "mention_count": 2, "avg_sentiment": 0.5701}, {"aspect"... | 2 | 1.0 | 0.6558381915092468 | 0.8574155376881305 | 0.7843075712025713 | 0.8553974032402039 | 0.629922091960907 | 0.9 | 0.9300000190734864 | 0.666667 | 1.0 | 0.666667 | 0.75 | 0.87484 | core_creator_overlap|director_script_overlap|studio_overlap|source_overlap | 4 | 0 | 0 | 0 |
| B-PROJECT～绝顶＊Emotion～ | 钢琴之森 第二季 | 0.5760266415129716 | 0.6853771067883565 | 0.2642119526863098 | 0.0 | 0.861143946647644 | 0.2657896980400289 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 7, "avg_sentiment": 0.6597}, {"aspect": "a... | 9 | 0.7240174658781564 | 0.0 | 0.0 | 0.8796473831184384 | 0.9335505962371826 | 0.7887372970581055 | 1.0 | 0.8892857074737549 | 0.0 | 0.0 | 0.0 | 0.0 | 0.545377 | theme_only_no_structure|high_nlp_no_structure|low_cluster_no_structure | 5 | 0 | 0 | 1 |
| IS OVA 渴望热恋的六重奏 | 出包王女 OVA | 0.66246655607393 | 0.3467066398922924 | 0.2355076074600219 | 0.0 | 0.9470664858818054 | 0.2760053162085911 | 0.5714285714285714 | 0.86 | [{"aspect": "story", "mention_count": 7, "avg_sentiment": 0.6702}, {"aspect": "c... | 14 | 0.3044078978818012 | 0.0 | 0.0 | 0.3522484513036253 | 0.9775680899620056 | 0.9165648818016052 | 1.0 | 0.991428565979004 | 0.0 | 0.0 | 0.0 | 0.0 | 0.346707 |  | 14 | 0 | 2 | 0 |
| DOG DAYS' | 魔法少女奈叶 The MOVIE 1st | 0.7940442840055606 | 0.3936248700495203 | 0.1493865549564361 | 0.2216190695762634 | 0.2384938411414623 | 0.0587150344667629 | 0.4 | 1.0 | [{"aspect": "action", "mention_count": 4, "avg_sentiment": 0.0272}, {"aspect": "... | 11 | 0.1697627197867759 | 0.1351876324415206 | 0.1879765830837388 | 0.6091125677058891 | 0.5129891633987427 | -0.036001481115818 | 0.725 | 0.7700000047683716 | 0.0 | 0.0 | 0.1 | 0.0 | 0.393625 |  | 11 | -4 | 2 | 0 |
| HOME! | Artiswitch | 0.5783340778621152 | 0.5553684946620842 | 0.1465185433626175 | 0.2812725901603699 | 0.729362428188324 | 0.1785969286414222 | 0.25 | 1.0 | [{"aspect": "art", "mention_count": 8, "avg_sentiment": 0.848}, {"aspect": "musi... | 13 | 0.5183504352268765 | 0.1441522024571895 | 0.390842274833628 | 0.8933031374024899 | 0.7714155316352844 | 0.6873093247413635 | 0.5 | 0.7375 | 0.0 | 0.0 | 0.0 | 0.15 | 0.590368 | source_overlap | 11 | -6 | 0 | 1 |
| One Off | 玉响～more aggressive～ | 0.7268147732493729 | 0.6351925344424467 | 0.3339370787143707 | 0.1697767972946167 | 0.1783124855719506 | 0.0631901197630719 | 1.0 | 1.0 | [{"aspect": "emotion", "mention_count": 6, "avg_sentiment": 0.2573}, {"aspect": ... | 2 | 0.7399262518923948 | 0.1697767972946167 | 0.2867015305875949 | 0.3751831651350003 | 0.3467380106449127 | 0.0098869604989886 | 0.7749999999999999 | 0.8600000143051147 | 0.153846 | 0.5 | 0.153846 | 0.332418 | 0.79816 | core_creator_overlap|director_script_overlap|studio_overlap|source_overlap | 3 | 0 | 1 | 1 |
| 下一站巨星 | 恶作剧之吻 | 0.6484734751810279 | 0.7084209863854732 | 0.2346760034561157 | 0.0103472536429762 | 0.9520833194255828 | 0.2770067095483465 | 0.3333333333333333 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.5398}, {"aspect": "... | 5 | 0.7577368155496795 | 0.0058634437310198 | 0.0244192218494227 | 0.9234252821829908 | 0.9670591354370116 | 0.937107503414154 | 0.95 | 0.8700000286102295 | 0.0 | 0.0 | 0.0 | 0.15 | 0.743421 | source_overlap | 6 | 2 | 0 | 0 |

## 6. 分层样例行
| source_title_display | rec_title_display | quality_score | final_score | theme_similarity | creator_similarity | review_nlp_similarity | effective_nlp_similarity | cluster_alignment | franchise_penalty | top_aspects_json | rank | theme_similarity_norm | effective_creator_similarity | effective_creator_similarity_norm | effective_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment | creator_core_overlap | studio_overlap | creator_struct_overlap | structural_score | rerank_score | rerank_reasons | rank_old_v4 | rank_delta | year_gap | same_season |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| #COMPASS2.0 战斗天赋解析系统 | 教室☆危机 | 0.6049474448041978 | 0.5646539923652221 | 0.2515829801559448 | 0.1998564451932907 | 0.3939428627490997 | 0.1185576127331391 | 0.0 | 1.0 | [{"aspect": "romance", "mention_count": 3, "avg_sentiment": 0.1796}, {"aspect": ... | 10 | 0.6063722494830726 | 0.1026320678729676 | 0.3443370023266336 | 0.5951769578319722 | 0.4135850965976715 | 0.3743006289005279 | 0.8 | 0.7200000047683716 | 0.058824 | 1.0 | 0.052632 | 0.220588 | 0.63936 | core_creator_overlap|studio_overlap | 8 | -3 | 10 | 0 |
| #COMPASS2.0 战斗天赋解析系统 | 身为女主角 讨厌的女主角与秘密的工作 | 0.5453600709654379 | 0.4985057347905504 | 0.2491355240345001 | 0.1517523378133773 | 0.1272869929671287 | 0.0381201330697594 | 0.0 | 1.0 | [{"aspect": "romance", "mention_count": 6, "avg_sentiment": 0.1552}, {"aspect": ... | 12 | 0.5969418278095123 | 0.0776878020676696 | 0.260647431506855 | 0.2699665097727117 | 0.3244428336620331 | -0.0698688477277755 | 0.925 | 0.9349999904632568 | 0.0625 | 1.0 | 0.055556 | 0.221875 | 0.574443 | core_creator_overlap|studio_overlap | 12 | -1 | 3 | 1 |
| #NAME? | 上课小动作 OAD | 0.6193005718029536 | 0.5904505371902921 | 0.1889590173959732 | 0.0 | 0.4806799590587616 | 0.1277221957692792 | 1.0 | 1.0 | [{"aspect": "comedy", "mention_count": 3, "avg_sentiment": -0.0204}, {"aspect": ... | 10 | 0.5866933262828564 | 0.0 | 0.0 | 0.616128108530864 | 0.5685352683067322 | 0.392824649810791 | 0.8 | 0.8849999904632568 | 0.0 | 0.0 | 0.0 | 0.15 | 0.625451 | source_overlap | 10 | 0 | 2 | 0 |
| #NAME? | 上课小动作 | 0.6514938115799549 | 0.5709961947437512 | 0.20181605219841 | 0.0 | 0.3077057301998138 | 0.0838593442704541 | 0.6666666666666666 | 1.0 | [{"aspect": "comedy", "mention_count": 6, "avg_sentiment": 0.1031}, {"aspect": "... | 12 | 0.659809908292954 | 0.0 | 0.0 | 0.3988269785837844 | 0.4649905860424042 | 0.1504208743572235 | 0.925 | 0.9599999904632568 | 0.0 | 0.0 | 0.0 | 0.15 | 0.605996 | source_overlap | 13 | 1 | 2 | 0 |
| #NAME? | One Off | 0.5316421996827126 | 0.657406569277847 | 0.1653459966182708 | 0.3829407691955566 | 0.8707758784294128 | 0.220991942027037 | 0.6666666666666666 | 1.0 | [{"aspect": "story", "mention_count": 5, "avg_sentiment": 0.5329}, {"aspect": "c... | 10 | 0.4524086022598812 | 0.299970269203186 | 0.9273553057000404 | 0.8492986560229113 | 0.8698419332504272 | 0.8717098236083984 | 0.975 | 0.8049999713897705 | 0.090909 | 0.333333 | 0.076923 | 0.098485 | 0.728841 | core_creator_overlap|studio_overlap | 13 | -3 | 0 | 0 |
| #NAME? | 金色的卡修 | 0.7099606090120842 | 0.7301963122056524 | 0.2261640578508377 | 0.0 | 0.9011482000350952 | 0.257768888602998 | 0.0 | 1.0 | [{"aspect": "music", "mention_count": 13, "avg_sentiment": 0.7245}, {"aspect": "... | 12 | 0.7982744127003496 | 0.0 | 0.0 | 0.9906368922187304 | 0.9091904163360596 | 0.8931059837341309 | 0.975 | 0.9088461875915528 | 0.0 | 0.0 | 0.0 | 0.15 | 0.765196 | source_overlap | 4 | -2 | 9 | 1 |
| .hack//G.U.三部曲 | BLOODY ESCAPE -地狱的逃跑剧- | 0.475370060893976 | 0.3485997663605249 | 0.1744688600301742 | 0.0 | 0.4884299635887146 | 0.1261613492695865 | 0.6 | 1.0 | [{"aspect": "story", "mention_count": 3, "avg_sentiment": 0.3083}, {"aspect": "v... | 10 | 0.1523302013783239 | 0.0 | 0.0 | 0.4669764715557755 | 0.7627127170562744 | 0.2141472101211547 | 0.925 | 0.9899999856948852 | 0.0 | 0.0 | 0.0 | 0.0 | 0.3486 |  | 4 | 3 | 17 | 1 |
| .hack//G.U.三部曲 | RD 潜脑调查室 | 0.5914509983320927 | 0.3361686191808017 | 0.1384474486112594 | 0.0 | 0.5792111456394196 | 0.1397123342929556 | 0.6666666666666666 | 1.0 | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.4694}, {"aspect": "c... | 12 | 0.0897368632934827 | 0.0 | 0.0 | 0.510111345611924 | 0.5677750110626221 | 0.590647280216217 | 0.925 | 0.9 | 0.0 | 0.0 | 0.0 | 0.0 | 0.336169 |  | 7 | -4 | 1 | 0 |
| .hack//G.U.三部曲 | 哥斯拉 怪兽行星 | 0.5389077428753135 | 0.3050770515906588 | 0.1204008087515831 | 0.0 | 0.8528763949871063 | 0.1990802227166152 | 1.0 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.1828}, {"aspect": "... | 10 | 0.0583777525441758 | 0.0 | 0.0 | 0.3629387688005003 | 0.9753322005271912 | 0.7304205894470215 | 0.825 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.305077 |  | 11 | 0 | 10 | 0 |
| .hack//G.U.三部曲 | 刀剑神域 爱丽丝篇 | 0.6494049645422272 | 0.3000723925722084 | 0.1214853748679161 | 0.0214812792837619 | 0.8915862739086151 | 0.2085195089468378 | 0.75 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.3852}, {"aspect": "... | 12 | 0.0602623709119988 | 0.0179905714001506 | 0.0423555129131348 | 0.3812760455207074 | 0.9642453193664552 | 0.8189272284507751 | 0.95 | 0.7849999904632569 | 0.0 | 0.0 | 0.0 | 0.0 | 0.300072 |  | 12 | 0 | 11 | 0 |
| .hack//G.U.三部曲 | 弃宝之岛：遥与魔法镜 | 0.6170333202800953 | 0.3264044410597743 | 0.1512617021799087 | 0.0 | 0.8325563371181488 | 0.2056942140674656 | 0.25 | 1.0 | [{"aspect": "story", "mention_count": 19, "avg_sentiment": 0.5329}, {"aspect": "... | 10 | 0.1120038115981839 | 0.0 | 0.0 | 0.4972354480853655 | 0.9920647740364076 | 0.6730479001998901 | 0.9315789473684212 | 0.9849473714828492 | 0.0 | 0.0 | 0.0 | 0.0 | 0.306404 | low_cluster_no_structure | 13 | 0 | 2 | 0 |
| .hack//G.U.三部曲 | 怪物弹珠 | 0.4843563708519833 | 0.3396202145548172 | 0.1542969197034835 | 0.0 | 0.7751704156398773 | 0.1926198192792188 | 0.6666666666666666 | 1.0 | [{"aspect": "story", "mention_count": 5, "avg_sentiment": 0.3883}, {"aspect": "c... | 12 | 0.1172780190523202 | 0.0 | 0.0 | 0.4656300255388343 | 0.911971926689148 | 0.6383689045906067 | 1.0 | 0.9860000133514404 | 0.0 | 0.0 | 0.0 | 0.15 | 0.37462 | source_overlap | 8 | -1 | 8 | 0 |
