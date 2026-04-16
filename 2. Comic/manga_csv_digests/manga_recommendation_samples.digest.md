# manga_recommendation_samples.csv digest

## 1. 基本信息
- 扫描行数: 345
- 列数: 12
- 全部列名: source_title_display, region, rank, rec_manga_uid, rec_title_display, final_score, content_similarity, structure_similarity, review_nlp_similarity, region_stat_alignment, quality_score, site_coverage_count
- 推荐重点列: source_title_display, rec_title_display, quality_score, final_score, content_similarity, structure_similarity, review_nlp_similarity, region_stat_alignment, rank, site_coverage_count

## 2. 关键 ID 覆盖
- rec_manga_uid: 103 个唯一值

## 3. 关键分布
### region
- cn: 120
- en: 120
- jp: 105

## 4. 列画像
- `source_title_display` | dtype=object | non_null_ratio=1.0000 | examples=炎拳 | 20世纪少年 | 约定的梦幻岛
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn | en | jp
- `rank` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 2 | 3
- `rec_manga_uid` | dtype=object | non_null_ratio=1.0000 | examples=bgm_279379 | bgm_377599 | bgm_168891
- `rec_title_display` | dtype=object | non_null_ratio=1.0000 | examples=间谍过家家 | 再见绘梨 | 鬼灭之刃
- `final_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.8695685197250899 | 0.8300399622634193 | 0.746434953091221
- `content_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.2385562509298324 | 0.2011214047670364 | 0.2154531031847
- `structure_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.3406363636363636 | 0.37436203466894 | 0.5165555555555555
- `review_nlp_similarity` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.9055224061012268 | 0.8381896615028381
- `region_stat_alignment` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 0.938822 | 0.904967
- `quality_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.8842740835946934 | 0.9262633396987576 | 0.86410547657921
- `site_coverage_count` | dtype=float64 | non_null_ratio=1.0000 | examples=3.0

## 5. 全局随机样例行
| source_title_display | rec_title_display | quality_score | final_score | content_similarity | structure_similarity | review_nlp_similarity | region_stat_alignment | rank | site_coverage_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 蓦然回首 | 相反的你和我 | 0.7543276936303239 | 0.5157989244912654 | 0.1369973123073578 | 0.2986473429951691 | 0.5694504082202911 | 0.96553 | 15 | 3.0 |
| 约定的梦幻岛 | 黑色五叶草 | 0.7339913972913081 | 0.6949142859108487 | 0.1413131803274154 | 0.341969696969697 | 0.9601244330406188 | 0.952534 | 8 | 3.0 |
| 再见绘梨 | 蓦然回首 | 0.9131434968006348 | 0.8891225399126812 | 0.1704523861408233 | 0.6183333333333333 | 0.6746957153081894 | 0.9691065 | 1 | 3.0 |
| 蓦然回首 | 致不灭的你 | 0.7810258698608099 | 0.5548212242832569 | 0.1549701243638992 | 0.2635964912280702 | 0.9795781970024108 | 0.889915 | 14 | 3.0 |
| 间谍过家家 | 炎拳 | 0.9062175170589016 | 0.7047646067133309 | 0.1703144460916519 | 0.3796167557932264 | 0.7326470017433167 | 0.98859 | 5 | 3.0 |
| 间谍过家家 | 炎拳 | 0.9062175170589016 | 0.7338791219142778 | 0.1703144460916519 | 0.3796167557932264 | 0.9703547060489656 | 0.9351455 | 6 | 3.0 |
| 间谍过家家 | 暗杀教室 | 0.8460919233841089 | 0.6947754760304286 | 0.1427375227212906 | 0.4479500891265597 | 0.7829630970954895 | 0.944126 | 6 | 3.0 |
| 进击的巨人 | 致曾为神之众兽 | 0.6043763233812941 | 0.580599671865407 | 0.0748376846313476 | 0.4677393483709273 | 0.7322823405265808 | 0.8656250000000001 | 7 | 3.0 |
| 20世纪少年 | 梦印-MUJIRUSHI- | 0.6485690441155418 | 0.6751850603700315 | 0.1132907941937446 | 0.3916470588235294 | 0.9170871675014496 | 0.9552685 | 10 | 3.0 |
| 再见绘梨 | 胆大党 | 0.8431528014000844 | 0.4816314042755282 | 0.0686311200261116 | 0.3199806763285024 | 0.7524774670600891 | 0.8828555 | 11 | 3.0 |

## 6. 分层样例行
| source_title_display | rec_title_display | quality_score | final_score | content_similarity | structure_similarity | review_nlp_similarity | region_stat_alignment | rank | site_coverage_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20世纪少年 | 恶童 | 0.7207427064511905 | 0.5966384764371437 | 0.1449673920869827 | 0.413283422459893 | 0.5648316740989685 | 0.885968 | 15 | 3.0 |
| 约定的梦幻岛 | 链锯人 | 0.8870792399656942 | 0.7132680005179588 | 0.2896164953708648 | 0.3069130520895227 | 0.7956699430942535 | 0.9332145 | 3 | 3.0 |
| 20世纪少年 | 少年犯之七人 | 0.757874685205376 | 0.6428175830272921 | 0.1237703636288642 | 0.4554700854700855 | 0.9557409882545472 | 0.9383485 | 15 | 3.0 |
| 约定的梦幻岛 | 我们真的学不来 | 0.7395324730559795 | 0.7435503311202307 | 0.3451206088066101 | 0.3096309739866908 | 0.9523661136627196 | 0.8752245000000001 | 3 | 3.0 |
| 约定的梦幻岛 | 石纪元 | 0.8303740819224376 | 0.655462781260892 | 0.4109674990177154 | 0.4944470588235294 | 0.0 | 0.0 | 1 | 3.0 |
| 再见绘梨 | 夏日重现 | 0.8605455234919521 | 0.516977078803664 | 0.0671937614679336 | 0.3388064791133844 | 0.8529954850673676 | 0.9584035 | 6 | 3.0 |
