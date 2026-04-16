# anime_recommendations_v4.csv digest

## 1. 基本信息
- 扫描行数: 30,000
- 列数: 27
- 全部列名: source_anime_uid, source_title_display, region, rank, rec_anime_uid, rec_title_display, final_score, theme_similarity, theme_similarity_norm, creator_similarity, effective_creator_similarity, effective_creator_similarity_norm, review_nlp_similarity, effective_nlp_similarity, effective_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, cluster_alignment, avg_sentiment_alignment, ratio_alignment, raw_score_alignment, region_sentiment_alignment, quality_score, franchise_penalty, source_clusters, rec_clusters, top_aspects_json
- 推荐重点列: source_title_display, rec_title_display, quality_score, final_score, theme_similarity, creator_similarity, review_nlp_similarity, effective_nlp_similarity, cluster_alignment, franchise_penalty, top_aspects_json, rank, theme_similarity_norm, effective_creator_similarity, effective_creator_similarity_norm, effective_nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, ratio_alignment, raw_score_alignment

## 2. 关键 ID 覆盖
- source_anime_uid: 799 个唯一值
- rec_anime_uid: 4,119 个唯一值

## 3. 关键分布
### region
- cn: 11,932
- en: 11,880
- jp: 6,188

## 4. 列画像
- `source_anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=9253 | 4181 | 5114
- `source_title_display` | dtype=object | non_null_ratio=1.0000 | examples=命运石之门 | CLANNAD 〜AFTER STORY〜 | 钢之炼金术师 FULLMETAL ALCHEMIST
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn | en | jp
- `rank` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3
- `rec_anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=30485 | 31240 | 4975
- `rec_title_display` | dtype=object | non_null_ratio=1.0000 | examples=混沌子 | Re：从零开始的异世界生活 | 混沌头
- `final_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6320085868447858 | 0.4451495186053375 | 0.4067185549757832
- `theme_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.2255823016166687 | 0.1477546393871307 | 0.2605795562267303
- `theme_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.2771402443583995 | 0.1247275453088038
- `creator_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0633408650755882 | 0.1976041793823242
- `effective_creator_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.0358931568761666 | 0.1462270927429199
- `effective_creator_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | 0.0755971457811528
- `review_nlp_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.5216923952102661 | 0.3020191118121147
- `effective_nlp_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.2669364660172716 | 0.1004936077788582
- `effective_nlp_similarity_norm` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.4692337091876452 | 0.7405348124588897
- `mention_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.4264014661312103 | 0.0 | 0.3909350335597992
- `aspect_sentiment_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.619120717048645 | 0.0710363835096359
- `cluster_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.5 | 1.0 | 0.6
- `avg_sentiment_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.6043750122189522 | 0.9318749904632568 | 0.0
- `ratio_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.975 | 0.95 | 0.825
- `raw_score_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.8650000095367432 | 0.9 | 0.8300000190734863
- `region_sentiment_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.9035937476158142 | 0.0 | 0.7664062456041574
- `quality_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.4146650907823238 | 0.8294663074590851 | 0.4842966304957236
- `franchise_penalty` | dtype=float64 | non_null_ratio=1.0000 | examples=1.0 | 0.72 | 0.86
- `source_clusters` | dtype=object | non_null_ratio=0.9995 | examples=mystery_psychological | romance_drama | sci_fi | iyashikei_daily | romance_drama | school_slice | battle | fantasy | romance_drama
- `rec_clusters` | dtype=object | non_null_ratio=0.9990 | examples=battle | fantasy | battle | fantasy | mystery_psychological | romance_drama | iyashikei_daily | romance_drama | school_slice
- `top_aspects_json` | dtype=object | non_null_ratio=1.0000 | examples=[] | [{"aspect": "story", "mention_count": 2, "avg_sentiment": 0.6225}, {"aspect": "pacing", "mention_count": 2, "avg_sentime... | [{"aspect": "story", "mention_count": 4, "avg_sentiment": -0.1887}, {"aspect": "production", "mention_count": 4, "avg_se...

## 5. 全局随机样例行
| source_title_display | rec_title_display | quality_score | final_score | theme_similarity | creator_similarity | review_nlp_similarity | effective_nlp_similarity | cluster_alignment | franchise_penalty | top_aspects_json | rank | theme_similarity_norm | effective_creator_similarity | effective_creator_similarity_norm | effective_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 银魂剧场版 完结篇 万事屋永不落 | 石纪元 科学与未来 第2部分 | 0.7494667723425611 | 0.3221531652022842 | 0.1062254533171653 | 0.0216981209814548 | 0.5577434599399567 | 0.1269965177788598 | 0.6666666666666666 | 1.0 | [{"aspect": "action", "mention_count": 4, "avg_sentiment": 0.4287}, {"aspect": "... | 14 | 0.0683670360655622 | 0.0169968614354729 | 0.0524914013719737 | 0.3911262363599928 | 0.6529285907745361 | 0.4625583291053772 | 0.95 | 0.9949999809265136 |
| 食戟之灵 贰之皿 | 发条精灵战记 天镜的极北之星 | 0.6752646754490012 | 0.3230135737618844 | 0.1840293556451797 | 0.1599255502223968 | 0.3531416207551956 | 0.0929316459793029 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": -0.0613}, {"aspect": "... | 10 | 0.1951216311830391 | 0.0906244784593582 | 0.1058986448357478 | 0.2766363511456718 | 0.4166666865348816 | 0.2896165549755096 | 0.85 | 0.7900000095367432 |
| 请问您今天要来点兔子吗？ | NEW GAME! | 0.7539827053412274 | 0.4135458451507676 | 0.1731216013431549 | 0.1282523721456527 | 0.9777384400367736 | 0.2518906361640946 | 1.0 | 1.0 | [{"aspect": "character", "mention_count": 20, "avg_sentiment": 0.7305}, {"aspect... | 13 | 0.1523663934908867 | 0.1282523721456527 | 0.2258751395371345 | 0.4730204925384801 | 0.9878337979316713 | 0.9676430821418762 | 1.0 | 0.9199999809265136 |
| 王立宇宙军 欧尼亚米斯之翼 | 夏日大作战 | 0.8245720817964355 | 0.4824164669271818 | 0.1993399113416671 | 0.0431750752031803 | 0.2187247574329376 | 0.0593182038624297 | 0.5 | 1.0 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": -0.5713}, {"aspect": "... | 15 | 0.3810558648288628 | 0.0291431757621467 | 0.1327176226438274 | 0.4805287651652408 | 0.6931033134460449 | -0.2556537985801697 | 0.8999999999999999 | 0.9400000095367432 |
| 灵能百分百 第二季 | 我的英雄学院 第四季 | 0.5798529681060877 | 0.4306497640197699 | 0.1860444992780685 | 0.061614703387022 | 0.9694414138793944 | 0.2561235855000505 | 0.6 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.6034}, {"aspect": "... | 10 | 0.3103656207255617 | 0.0455948805063962 | 0.050531784654731 | 0.5042428759677107 | 0.9571175575256348 | 0.9817652702331544 | 0.925 | 0.8150000095367431 |
| 迷宫饭 | 异世界失格 | 0.5240593887780742 | 0.6698059272364306 | 0.2243646383285522 | 0.0522186495363712 | 0.956987589597702 | 0.272760696623354 | 0.5 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.5051}, {"aspect": "... | 7 | 0.7010387127374842 | 0.0352475884370505 | 0.1025950056807238 | 0.8874922400648835 | 0.9667856693267822 | 0.9471895098686218 | 0.8999999999999999 | 0.8300000190734863 |
| 狼与香辛料 第二季 | 魔力充电娘 | 0.5035729370489763 | 0.4558549901420007 | 0.3061939775943756 | 0.0 | 0.8233675956726074 | 0.2762772529716548 | 0.5 | 1.0 | [{"aspect": "music", "mention_count": 9, "avg_sentiment": 0.4053}, {"aspect": "w... | 4 | 0.4283607762329743 | 0.0 | 0.0 | 0.4856953809639596 | 0.93292236328125 | 0.7138128280639648 | 0.8833333333333333 | 0.8722222328186036 |
| 第一神拳 | 光速蒙面侠21 | 0.6641751069767635 | 0.5400559440301473 | 0.2215474545955658 | 0.0 | 0.9613862335681916 | 0.2724797701905234 | 1.0 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.761}, {"aspect": "w... | 6 | 0.455333538563451 | 0.0 | 0.0 | 0.5848558146079457 | 0.94709712266922 | 0.9756753444671632 | 1.0 | 0.9199999809265136 |
| 古立特宇宙 | SSSS.古立特 | 0.6864690254789291 | 0.7271260912728573 | 0.6091139316558838 | 0.4387264549732208 | 0.0654740929603576 | 0.0379952732448196 | 0.8333333333333334 | 1.0 | [{"aspect": "action", "mention_count": 3, "avg_sentiment": 0.1429}, {"aspect": "... | 2 | 1.0 | 0.3911977556844552 | 0.6185265989843155 | 0.1784269667401604 | 0.6785714626312256 | -0.5476232767105103 | 0.75 | 0.9 |
| 四叠半时光机布鲁斯 | 平家物语 | 0.762565849631122 | 0.4301535895101072 | 0.1238378286361694 | 0.3077101111412048 | 0.9663298428058624 | 0.226955531099452 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.6463}, {"aspect": "... | 9 | 0.1853764415892472 | 0.174369062980016 | 0.5597318029545211 | 0.5083332954580709 | 0.9457579255104064 | 0.9869017601013184 | 0.925 | 0.9799999237060548 |

## 6. 分层样例行
| source_title_display | rec_title_display | quality_score | final_score | theme_similarity | creator_similarity | review_nlp_similarity | effective_nlp_similarity | cluster_alignment | franchise_penalty | top_aspects_json | rank | theme_similarity_norm | effective_creator_similarity | effective_creator_similarity_norm | effective_nlp_similarity_norm | mention_similarity | aspect_sentiment_similarity | ratio_alignment | raw_score_alignment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 命运石之门 | 幻灵镇魂曲 | 0.7500067702371547 | 0.3348894929395943 | 0.1462902873754501 | 0.053296111524105 | 0.4373909682035446 | 0.1070568569290079 | 0.4 | 1.0 | [{"aspect": "action", "mention_count": 2, "avg_sentiment": 0.2725}, {"aspect": "... | 10 | 0.1218598523052455 | 0.032510628029704 | 0.0684729597643809 | 0.4901631227051205 | 0.235702246427536 | 0.6390796899795532 | 0.75 | 0.8050000190734863 |
| 命运石之门 | 未来日记 | 0.7216316050745296 | 0.3310963807396216 | 0.1162234619259834 | 0.0513174049556255 | 0.5354925990104675 | 0.1240725187598396 | 0.6 | 1.0 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": 0.8163}, {"aspect": "c... | 12 | 0.0629789109107721 | 0.0379748796671629 | 0.0799816110944111 | 0.5444240252830574 | 0.5 | 0.5709851980209351 | 0.725 | 0.7700000286102295 |
| 命运石之门 | 机神咆吼Demonbane | 0.4874585235902745 | 0.347456078364132 | 0.1733984649181366 | 0.0300195403397083 | 0.861658126115799 | 0.2221045140129872 | 0.3333333333333333 | 1.0 | [{"aspect": "story", "mention_count": 18, "avg_sentiment": 0.3016}, {"aspect": "... | 10 | 0.1749467675129903 | 0.017011072859168 | 0.0358282376572523 | 0.4866742381956073 | 0.9884833097457886 | 0.7348329424858093 | 0.8527777777777779 | 0.9236111164093016 |
| 命运石之门 | 机神咆吼Demonbane OVA | 0.4476112150810454 | 0.3403521218133944 | 0.1543395966291427 | 0.0798647478222847 | 0.8738272488117218 | 0.2171523455038186 | 0.5 | 1.0 | [{"aspect": "story", "mention_count": 1, "avg_sentiment": 0.2}, {"aspect": "char... | 12 | 0.1376231029759635 | 0.0539087047800421 | 0.1135409801982628 | 0.4758230727101775 | 0.9980059266090392 | 0.7496485710144043 | 0.925 | 0.9675000190734864 |
| 命运石之门 | 架向星空之桥 | 0.5685486920171972 | 0.3453586962128955 | 0.1897153705358505 | 0.0 | 0.979937732219696 | 0.260767740543899 | 0.2 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.6642}, {"aspect": "... | 10 | 0.2069007483225209 | 0.0 | 0.0 | 0.4714189078302977 | 0.9737305641174316 | 0.9861449003219604 | 0.975 | 0.7449999809265136 |
| 命运石之门 | 分形世界 | 0.5399077833091906 | 0.3331929411110806 | 0.1760407984256744 | 0.002451708773151 | 0.9682186841964722 | 0.2508552508211287 | 0.5 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.5317}, {"aspect": "... | 12 | 0.1801213438800057 | 0.0016549034218769 | 0.0034855105018759 | 0.4534989953854499 | 0.9826385378837584 | 0.9537988305091858 | 0.9 | 0.6999999523162842 |
| CLANNAD 〜AFTER STORY〜 | 悠久之翼2 | 0.835958356476289 | 0.3755288010948074 | 0.1686144322156906 | 0.0414097346365451 | 0.7724865674972534 | 0.1972854172342988 | 0.4 | 1.0 | [{"aspect": "emotion", "mention_count": 6, "avg_sentiment": 0.3596}, {"aspect": ... | 10 | 0.131482477941369 | 0.0252599381282925 | 0.0305035942946473 | 0.5430241633409204 | 0.9156917333602904 | 0.6292814016342163 | 0.975 | 0.925 |
| CLANNAD 〜AFTER STORY〜 | 吹响吧！上低音号 第二季 | 0.9086718989878214 | 0.3712906561242081 | 0.1824100315570831 | 0.3638843297958374 | 0.2196707781404256 | 0.0576251613871461 | 0.75 | 1.0 | [{"aspect": "music", "mention_count": 4, "avg_sentiment": 0.1378}, {"aspect": "v... | 12 | 0.1559329405839103 | 0.3047531262040138 | 0.3680161714782897 | 0.2312057442999649 | 0.0275240950286388 | 0.4118174612522125 | 0.925 | 0.9799999713897704 |
| CLANNAD 〜AFTER STORY〜 | 剧场版 CLANNAD | 0.5276769306186992 | 0.3709959238053273 | 0.3466232120990753 | 0.156086653470993 | 0.4534215964376926 | 0.1647093595722724 | 0.6666666666666666 | 0.86 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.1013}, {"aspect": "... | 10 | 0.4469741731462345 | 0.1222678785522778 | 0.1476492041937555 | 0.3110481057092114 | 0.9921953082084656 | -0.0853521153330802 | 0.7 | 0.8519999980926514 |
| CLANNAD 〜AFTER STORY〜 | 轻音少女 第二季 | 0.8993180809356546 | 0.3667024450530916 | 0.1182427406311035 | 0.5201395153999329 | 0.8577875196933746 | 0.199459253808242 | 0.75 | 1.0 | [{"aspect": "story", "mention_count": 20, "avg_sentiment": 0.7629}, {"aspect": "... | 12 | 0.0422068232305792 | 0.4356168441474438 | 0.5260456068538456 | 0.3766721164136605 | 0.9931626915931702 | 0.7224123477935791 | 0.975 | 0.9730000019073486 |
| CLANNAD 〜AFTER STORY〜 | 日常 | 0.8921397839232642 | 0.359909327988404 | 0.1638949513435363 | 0.4603483378887176 | 0.968095988035202 | 0.2450066125374563 | 0.75 | 1.0 | [{"aspect": "art", "mention_count": 20, "avg_sentiment": 0.7733}, {"aspect": "mu... | 10 | 0.1231179634392286 | 0.385541732981801 | 0.4655755111830538 | 0.1965250730119658 | 0.9382981061935424 | 0.9978938698768616 | 0.95 | 0.9449999809265136 |
| CLANNAD 〜AFTER STORY〜 | 电影 中二病也要谈恋爱！ -Take On Me- | 0.7845229996630041 | 0.343004830592047 | 0.1456588059663772 | 0.3421171009540558 | 0.9798520505428314 | 0.2395472377813575 | 1.0 | 1.0 | [{"aspect": "music", "mention_count": 20, "avg_sentiment": 0.7442}, {"aspect": "... | 12 | 0.0907973530580363 | 0.3421171009540558 | 0.4131364532945843 | 0.1842732369119427 | 0.9632741212844848 | 0.996429979801178 | 0.95 | 0.9699999809265136 |
