# anime_recommendations_v6_metadata.csv digest

## 1. 基本信息
- 扫描行数: 30,000
- 列数: 50
- 全部列名: source_anime_uid, source_title_display, region, rank, rec_anime_uid, rec_title_display, final_score, theme_similarity, theme_similarity_norm, creator_similarity, effective_creator_similarity, effective_creator_similarity_norm, review_nlp_similarity, effective_nlp_similarity, effective_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, cluster_alignment, avg_sentiment_alignment, ratio_alignment, raw_score_alignment, region_sentiment_alignment, quality_score, franchise_penalty, source_clusters, rec_clusters, top_aspects_json, creator_core_overlap, director_script_overlap, char_design_overlap, studio_overlap, source_overlap, creator_struct_overlap, structural_score, structure_bonus, structure_penalty, rerank_score, rerank_reasons, rank_old_v4, rank_delta, year_gap, same_type, same_source_material, same_season, studio_meta_overlap, metadata_bonus, metadata_penalty, metadata_rerank_score, metadata_rerank_reasons, rank_old_v5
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
- `rec_anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=31765 | 252 | 56
- `rec_title_display` | dtype=object | non_null_ratio=1.0000 | examples=刀剑神域 序列之争 | MADLAX | 复仇天使
- `final_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6861427721005589 | 0.7181095375886932 | 0.8340240445587541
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
- `ratio_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.95 | 0.925 | 0.975
- `raw_score_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.9349999904632568 | 0.9099999904632567 | 0.9699999809265136
- `region_sentiment_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.99125 | 0.6547450897097588 | 0.0
- `quality_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.7399622353703253 | 0.5825250966039779 | 0.4272686364303725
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
- `rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.874348 | 0.87609 | 0.869024
- `rerank_reasons` | dtype=object | non_null_ratio=0.8923 | examples=source_overlap | core_creator_overlap|director_script_overlap|studio_overlap|source_overlap | core_creator_overlap|director_script_overlap|studio_overlap
- `rank_old_v4` | dtype=int64 | non_null_ratio=1.0000 | examples=5 | 4 | 1
- `rank_delta` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | -1 | 1
- `year_gap` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1 | 2
- `same_type` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 0
- `same_source_material` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1
- `same_season` | dtype=int64 | non_null_ratio=1.0000 | examples=0 | 1
- `studio_meta_overlap` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.25 | 0.166667
- `metadata_bonus` | dtype=float64 | non_null_ratio=1.0000 | examples=0.058 | 0.05 | 0.052
- `metadata_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.05 | 0.04
- `metadata_rerank_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.964348 | 0.953698 | 0.909024
- `metadata_rerank_reasons` | dtype=object | non_null_ratio=0.9939 | examples=same_type|year_gap_le_3 | studio_meta_overlap|year_gap_le_8 | same_type|same_source_material|only_source_overlap_metadata_weak
- `rank_old_v5` | dtype=int64 | non_null_ratio=1.0000 | examples=2 | 1 | 3

## 5. 全局随机样例行
| source_title_display | rec_title_display | quality_score | final_score | theme_similarity | creator_similarity | review_nlp_similarity | effective_nlp_similarity | cluster_alignment | franchise_penalty | top_aspects_json | rank | theme_similarity_norm | effective_creator_similarity | effective_creator_similarity_norm | effective_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment | creator_core_overlap | studio_overlap | creator_struct_overlap | structural_score | rerank_score | rerank_reasons | rank_old_v4 | rank_delta | year_gap | same_season |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Angolmois 元寇合战记 | 一脸嫌弃表情的妹子给你看胖次 | 0.4118002075609016 | 0.619265100575921 | 0.1896617412567138 | 0.0 | 0.9500727355480194 | 0.252793843269675 | 0.5 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.558}, {"aspect": "w... | 13 | 0.5666389593666028 | 0.0 | 0.0 | 0.9000118055457568 | 0.936500608921051 | 0.9636448621749878 | 0.9960526315789472 | 0.9973684310913086 | 0.0 | 0.0 | 0.0 | 0.0 | 0.499265 | theme_only_no_structure|high_nlp_no_structure | 9 | 0 | 0 | 1 |
| 为什么老师会在这里！？ | 一弦定音！ | 0.6670489109721219 | 0.4265672584762251 | 0.1616076678037643 | 0.1012009158730506 | 0.9630306363105774 | 0.2426583115174577 | 0.3333333333333333 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.77}, {"aspect": "ar... | 12 | 0.3360674355975662 | 0.0573471856613953 | 0.2011673959248521 | 0.4009148241942013 | 0.9558717608451844 | 0.9701895117759703 | 0.975 | 0.8599999904632568 | 0.0 | 0.0 | 0.0 | 0.15 | 0.461567 | source_overlap | 14 | 2 | 0 | 1 |
| 书家 | NEXT A-Class | 0.4851478995369253 | 0.6611279288269799 | 0.2389929145574569 | 0.3595687747001648 | 0.332419142127037 | 0.0975547081442314 | 0.0 | 1.0 | [{"aspect": "voice", "mention_count": 3, "avg_sentiment": 0.0817}, {"aspect": "m... | 6 | 0.7416826716247931 | 0.1817064242871975 | 0.6060967965499369 | 0.6144546379737106 | 0.2821382880210876 | 0.3826999962329864 | 0.875 | 0.8850000143051148 | 0.285714 | 1.0 | 0.25 | 0.3 | 0.786128 | core_creator_overlap|studio_overlap | 5 | 0 | 2 | 0 |
| 交响诗篇AO | 交响诗篇AO 少女之花 | 0.4904017850164392 | 0.6448399319609202 | 0.3896961808204651 | 0.6558381915092468 | 0.7426597476005554 | 0.2930656416664856 | 1.0 | 0.72 | [{"aspect": "character", "mention_count": 2, "avg_sentiment": 0.5701}, {"aspect"... | 2 | 1.0 | 0.6558381915092468 | 0.8574155376881305 | 0.7843075712025713 | 0.8553974032402039 | 0.629922091960907 | 0.9 | 0.9300000190734864 | 0.666667 | 1.0 | 0.666667 | 0.75 | 0.87484 | core_creator_overlap|director_script_overlap|studio_overlap|source_overlap | 4 | 0 | 0 | 0 |
| B-PROJECT～绝顶＊Emotion～ | 钢琴之森 第二季 | 0.5760266415129716 | 0.6853771067883565 | 0.2642119526863098 | 0.0 | 0.861143946647644 | 0.2657896980400289 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 7, "avg_sentiment": 0.6597}, {"aspect": "a... | 9 | 0.7240174658781564 | 0.0 | 0.0 | 0.8796473831184384 | 0.9335505962371826 | 0.7887372970581055 | 1.0 | 0.8892857074737549 | 0.0 | 0.0 | 0.0 | 0.0 | 0.545377 | theme_only_no_structure|high_nlp_no_structure|low_cluster_no_structure | 5 | 0 | 0 | 1 |
| IS OVA 渴望热恋的六重奏 | 出包王女 OVA | 0.66246655607393 | 0.3467066398922924 | 0.2355076074600219 | 0.0 | 0.9470664858818054 | 0.2760053162085911 | 0.5714285714285714 | 0.86 | [{"aspect": "story", "mention_count": 7, "avg_sentiment": 0.6702}, {"aspect": "c... | 14 | 0.3044078978818012 | 0.0 | 0.0 | 0.3522484513036253 | 0.9775680899620056 | 0.9165648818016052 | 1.0 | 0.991428565979004 | 0.0 | 0.0 | 0.0 | 0.0 | 0.346707 |  | 14 | 0 | 2 | 0 |
| DOG DAYS' | 总之就是非常可爱 | 0.6130226802566966 | 0.3859545304831283 | 0.1213376224040985 | 0.0859680622816085 | 0.3256894610822201 | 0.0761504173767921 | 0.6 | 1.0 | [{"aspect": "romance", "mention_count": 8, "avg_sentiment": -0.0689}, {"aspect":... | 11 | 0.1009822940642621 | 0.0636163660883903 | 0.0884577006751915 | 0.6967441505450453 | 0.5926377177238464 | 0.0587412044405937 | 0.8500000000000001 | 0.9200000047683716 | 0.0 | 0.0 | 0.0 | 0.0 | 0.385955 |  | 12 | -2 | 8 | 0 |
| HOME! | 烟草 | 0.6574536955093062 | 0.5400545753608751 | 0.1495976448059082 | 0.0 | 0.7042462229728699 | 0.1734480471729863 | 0.4 | 1.0 | [{"aspect": "story", "mention_count": 7, "avg_sentiment": 0.6969}, {"aspect": "c... | 13 | 0.5430166737493495 | 0.0 | 0.0 | 0.867549547993895 | 0.7507759928703308 | 0.6577164530754089 | 0.5 | 0.8285714149475097 | 0.0 | 0.0 | 0.0 | 0.15 | 0.575055 | source_overlap | 14 | 0 | 2 | 0 |
| One Off | 玉响～more aggressive～ | 0.7268147732493729 | 0.6351925344424467 | 0.3339370787143707 | 0.1697767972946167 | 0.1783124855719506 | 0.0631901197630719 | 1.0 | 1.0 | [{"aspect": "emotion", "mention_count": 6, "avg_sentiment": 0.2573}, {"aspect": ... | 2 | 0.7399262518923948 | 0.1697767972946167 | 0.2867015305875949 | 0.3751831651350003 | 0.3467380106449127 | 0.0098869604989886 | 0.7749999999999999 | 0.8600000143051147 | 0.153846 | 0.5 | 0.153846 | 0.332418 | 0.79816 | core_creator_overlap|director_script_overlap|studio_overlap|source_overlap | 3 | 1 | 1 | 1 |
| 下一站巨星 | 伯爵与妖精 | 0.5875670365922565 | 0.7602096897178352 | 0.246764525771141 | 0.0405737906694412 | 0.967519760131836 | 0.288383787030088 | 0.3333333333333333 | 1.0 | [{"aspect": "character", "mention_count": 20, "avg_sentiment": 0.7199}, {"aspect... | 5 | 0.817570116590735 | 0.0229918147126833 | 0.0957529823676127 | 1.0 | 0.95844703912735 | 0.976592481136322 | 0.975 | 0.9000000476837158 | 0.0 | 0.0 | 0.0 | 0.0 | 0.74021 | low_cluster_no_structure | 4 | 2 | 0 | 1 |

## 6. 分层样例行
| source_title_display | rec_title_display | quality_score | final_score | theme_similarity | creator_similarity | review_nlp_similarity | effective_nlp_similarity | cluster_alignment | franchise_penalty | top_aspects_json | rank | theme_similarity_norm | effective_creator_similarity | effective_creator_similarity_norm | effective_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment | creator_core_overlap | studio_overlap | creator_struct_overlap | structural_score | rerank_score | rerank_reasons | rank_old_v4 | rank_delta | year_gap | same_season |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| #COMPASS2.0 战斗天赋解析系统 | 天方魔谭MAGI 辛巴达的冒险 | 0.6324362659878849 | 0.5650077739408573 | 0.2171904295682907 | 0.1144047081470489 | 0.4440618753433227 | 0.1247702901217425 | 1.0 | 1.0 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": 0.8775}, {"aspect": "v... | 10 | 0.4738525071967927 | 0.1144047081470489 | 0.3838349462486491 | 0.6202949451887438 | 0.5078334212303162 | 0.3802903294563293 | 0.775 | 0.6749999761581421 | 0.052632 | 0.333333 | 0.045455 | 0.085088 | 0.62362 | core_creator_overlap|studio_overlap | 7 | -2 | 9 | 1 |
| #COMPASS2.0 战斗天赋解析系统 | 骚动时节的少女们啊 | 0.6889502039682147 | 0.5157360890318762 | 0.262317955493927 | 0.1208913400769233 | 0.0543726878240704 | 0.0167185726867968 | 0.2 | 1.0 | [{"aspect": "comedy", "mention_count": 4, "avg_sentiment": 0.0766}, {"aspect": "... | 12 | 0.6477357465465801 | 0.0629247489847579 | 0.211116465707249 | 0.1834395441040044 | 0.0834622308611869 | 0.0252831447869539 | 0.95 | 0.925 | 0.05 | 0.333333 | 0.045455 | 0.084167 | 0.573466 | core_creator_overlap|studio_overlap | 10 | 0 | 6 | 0 |
| #NAME? | 上课小动作 OAD | 0.6193005718029536 | 0.5904505371902921 | 0.1889590173959732 | 0.0 | 0.4806799590587616 | 0.1277221957692792 | 1.0 | 1.0 | [{"aspect": "comedy", "mention_count": 3, "avg_sentiment": -0.0204}, {"aspect": ... | 10 | 0.5866933262828564 | 0.0 | 0.0 | 0.616128108530864 | 0.5685352683067322 | 0.392824649810791 | 0.8 | 0.8849999904632568 | 0.0 | 0.0 | 0.0 | 0.15 | 0.625451 | source_overlap | 10 | 1 | 2 | 0 |
| #NAME? | 侦探歌剧 少女福尔摩斯 第二幕 | 0.6354415533958325 | 0.6069074382660458 | 0.1929423660039901 | 0.1216445341706276 | 0.5460492670536041 | 0.1462321380332304 | 0.25 | 1.0 | [{"aspect": "comedy", "mention_count": 7, "avg_sentiment": 0.105}, {"aspect": "s... | 12 | 0.6093462038435269 | 0.0623428237624466 | 0.192732261573786 | 0.7078282883360814 | 0.6694387197494507 | 0.4226598143577575 | 0.875 | 0.9099999904632567 | 0.0 | 0.0 | 0.0 | 0.0 | 0.586907 | low_cluster_no_structure | 7 | 1 | 0 | 0 |
| #NAME? | 金色的卡修 | 0.7099606090120842 | 0.7301963122056524 | 0.2261640578508377 | 0.0 | 0.9011482000350952 | 0.257768888602998 | 0.0 | 1.0 | [{"aspect": "music", "mention_count": 13, "avg_sentiment": 0.7245}, {"aspect": "... | 10 | 0.7982744127003496 | 0.0 | 0.0 | 0.9906368922187304 | 0.9091904163360596 | 0.8931059837341309 | 0.975 | 0.9088461875915528 | 0.0 | 0.0 | 0.0 | 0.15 | 0.765196 | source_overlap | 4 | -2 | 9 | 1 |
| #NAME? | 上课小动作 OAD | 0.6193005718029536 | 0.6652151687276542 | 0.1889590173959732 | 0.0 | 0.8779150545597076 | 0.2332721311844103 | 1.0 | 1.0 | [{"aspect": "music", "mention_count": 3, "avg_sentiment": 0.656}, {"aspect": "wa... | 12 | 0.5866933262828564 | 0.0 | 0.0 | 0.8964929023442921 | 0.9323578476905824 | 0.823472261428833 | 0.975 | 0.9883333683013916 | 0.0 | 0.0 | 0.0 | 0.15 | 0.700215 | source_overlap | 12 | 0 | 2 | 0 |
| .hack//G.U.三部曲 | 世界计划 无法歌唱的初音未来 | 0.5948627201594359 | 0.3170789463406683 | 0.122718334197998 | 0.0 | 0.6387180089950562 | 0.1497102262710959 | 0.2857142857142857 | 1.0 | [{"aspect": "story", "mention_count": 5, "avg_sentiment": 0.3865}, {"aspect": "m... | 10 | 0.0624048477654226 | 0.0 | 0.0 | 0.5419361768371328 | 0.5930802226066589 | 0.6843557953834534 | 0.8999999999999999 | 0.9599999904632568 | 0.0 | 0.0 | 0.0 | 0.15 | 0.352079 | source_overlap | 14 | -5 | 18 | 1 |
| .hack//G.U.三部曲 | 刀剑神域 序列之争 | 0.7399622353703253 | 0.3193628191586698 | 0.1735410988330841 | 0.023955887183547 | 0.2729208599776029 | 0.0703686503019277 | 0.75 | 1.0 | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.0544}, {"aspect": "e... | 12 | 0.150718058267214 | 0.0200630555162206 | 0.0472347980557809 | 0.2893797109459546 | 0.4866642355918884 | 0.0591774843633174 | 0.725 | 0.7950000286102294 | 0.0 | 0.0 | 0.0 | 0.0 | 0.319363 |  | 12 | 0 | 10 | 1 |
| .hack//G.U.三部曲 | 哥斯拉 怪兽行星 | 0.5389077428753135 | 0.3050770515906588 | 0.1204008087515831 | 0.0 | 0.8528763949871063 | 0.1990802227166152 | 1.0 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.1828}, {"aspect": "... | 10 | 0.0583777525441758 | 0.0 | 0.0 | 0.3629387688005003 | 0.9753322005271912 | 0.7304205894470215 | 0.825 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.305077 |  | 11 | 2 | 10 | 0 |
| .hack//G.U.三部曲 | 刀剑神域 爱丽丝篇 | 0.6494049645422272 | 0.3000723925722084 | 0.1214853748679161 | 0.0214812792837619 | 0.8915862739086151 | 0.2085195089468378 | 0.75 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.3852}, {"aspect": "... | 12 | 0.0602623709119988 | 0.0179905714001506 | 0.0423555129131348 | 0.3812760455207074 | 0.9642453193664552 | 0.8189272284507751 | 0.95 | 0.7849999904632569 | 0.0 | 0.0 | 0.0 | 0.0 | 0.300072 |  | 12 | 1 | 11 | 0 |
| .hack//G.U.三部曲 | 弃宝之岛：遥与魔法镜 | 0.6170333202800953 | 0.3264044410597743 | 0.1512617021799087 | 0.0 | 0.8325563371181488 | 0.2056942140674656 | 0.25 | 1.0 | [{"aspect": "story", "mention_count": 19, "avg_sentiment": 0.5329}, {"aspect": "... | 10 | 0.1120038115981839 | 0.0 | 0.0 | 0.4972354480853655 | 0.9920647740364076 | 0.6730479001998901 | 0.9315789473684212 | 0.9849473714828492 | 0.0 | 0.0 | 0.0 | 0.0 | 0.306404 | low_cluster_no_structure | 13 | 5 | 2 | 0 |
| .hack//G.U.三部曲 | 剧场版 精灵宝可梦 超梦的逆袭 | 0.7401808135543316 | 0.3263439652360035 | 0.1170770153403282 | 0.0 | 0.8515501320362091 | 0.1976002862736237 | 0.6666666666666666 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.5722}, {"aspect": "... | 12 | 0.0526020953303222 | 0.0 | 0.0 | 0.4776695704957237 | 0.991948127746582 | 0.7111521363258362 | 0.875 | 0.9669999837875366 | 0.0 | 0.0 | 0.0 | 0.15 | 0.361344 | source_overlap | 14 | -1 | 9 | 0 |
