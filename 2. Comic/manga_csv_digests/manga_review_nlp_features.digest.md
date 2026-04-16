# manga_review_nlp_features.csv digest

## 1. 基本信息
- 扫描行数: 30,000
- 列数: 22
- 全部列名: manga_uid, title_display, source, region, user_id, review_id, raw_rating, status, progress, date_text, tags_text, source_text_only, review_text, text_sentiment_score, rating_sentiment_score, sentiment_score, sentiment_label, matched_aspects, aspect_sentiment_json, keyword_hits, token_preview, vote_sentiment_consistency
- 推荐重点列: title_display, matched_aspects, sentiment_label, sentiment_score, date_text, tags_text, source_text_only, review_text, text_sentiment_score, rating_sentiment_score, aspect_sentiment_json

## 2. 关键 ID 覆盖
- manga_uid: 3,817 个唯一值

## 3. 关键分布
### region
- cn: 30,000

### source
- bgm: 30,000

### sentiment_label
- positive: 15,191
- neutral: 12,070
- negative: 2,739

## 4. 列画像
- `manga_uid` | dtype=object | non_null_ratio=1.0000 | examples=bgm_361988 | bgm_303186 | bgm_307237
- `title_display` | dtype=object | non_null_ratio=1.0000 | examples=章鱼哔的原罪 | 【我推的孩子】 | 金牌得主
- `source` | dtype=object | non_null_ratio=1.0000 | examples=bgm
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn
- `user_id` | dtype=int64 | non_null_ratio=1.0000 | examples=1007348 | 1010247 | 1009310
- `review_id` | dtype=float64 | non_null_ratio=0.0000 | examples=（无非空示例）
- `raw_rating` | dtype=float64 | non_null_ratio=1.0000 | examples=7.0 | 8.0 | 10.0
- `status` | dtype=object | non_null_ratio=1.0000 | examples=collect | doing | dropped
- `progress` | dtype=float64 | non_null_ratio=0.0000 | examples=（无非空示例）
- `date_text` | dtype=object | non_null_ratio=1.0000 | examples=2025-12-24T09:28:06+08:00 | 2025-11-20T08:57:52+08:00 | 2025-06-20T19:26:17+08:00
- `tags_text` | dtype=object | non_null_ratio=0.5198 | examples=百合 | 九井諒子 | 藤田和日郎
- `source_text_only` | dtype=object | non_null_ratio=1.0000 | examples=老实讲结局很遗憾 但是前面写的真好吧 就是天理10年复10年真是太惨了 | 伟大，无需多言 | 想起来了过来踹一脚
- `review_text` | dtype=object | non_null_ratio=1.0000 | examples=老实讲结局很遗憾 但是前面写的真好吧 就是天理10年复10年真是太惨了 百合|轻小说|入间人间|小说 | 伟大，无需多言 日本|漫画|历史 | 想起来了过来踹一脚 恋爱|漫画|原创|偶像
- `text_sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | -1.0
- `rating_sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.3333 | 0.5556 | 1.0
- `sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.15 | 0.25 | 0.45
- `sentiment_label` | dtype=object | non_null_ratio=1.0000 | examples=positive | neutral | negative
- `matched_aspects` | dtype=object | non_null_ratio=0.4660 | examples=story | romance | art
- `aspect_sentiment_json` | dtype=object | non_null_ratio=1.0000 | examples={} | {"story": 0.25} | {"comedy": 0.15}
- `keyword_hits` | dtype=object | non_null_ratio=1.0000 | examples=[] | [{"aspect": "story", "keywords": ["结局"]}] | [{"aspect": "comedy", "keywords": ["搞笑"]}]
- `token_preview` | dtype=object | non_null_ratio=1.0000 | examples=["老实讲结局很遗憾", "但是前面写的真好吧", "就是天理10年复10年真是太惨了", "百合|轻小说|入间人间|小说"] | ["伟大，无需多言", "日本|漫画|历史"] | ["想起来了过来踹一脚", "恋爱|漫画|原创|偶像"]
- `vote_sentiment_consistency` | dtype=int64 | non_null_ratio=1.0000 | examples=1 | 0

## 5. 全局随机样例行
| title_display | matched_aspects | sentiment_label | sentiment_score | date_text | tags_text | source_text_only | review_text | text_sentiment_score | rating_sentiment_score | aspect_sentiment_json |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 恋爱代理 | romance | neutral | -0.05 | 2025-11-04T14:45:07+08:00 | 日本|恋爱|校园|現代|BG | 男女主線非常慢，幾乎停滯 | 男女主線非常慢，幾乎停滯 日本|恋爱|校园|現代|BG | 0.0 | -0.1111 | {"romance": -0.05} |
| 疯狂怪医芙兰 | comedy | darkness | negative | -0.4 | 2018-01-30T21:15:16+08:00 |  | 黑色幽默很有意思 猎奇度其实也一般 | 黑色幽默很有意思 猎奇度其实也一般 | -1.0 | 0.3333 | {"comedy": -0.4, "darkness": -0.4} |
| 那家伙的女朋友 | story | neutral | 0.0 | 2023-05-30T13:28:19+08:00 |  | 白猫借基友钓汤姆的故事？ | 白猫借基友钓汤姆的故事？ | 0.0 | 0.0 | {"story": 0.0} |
| 同级生 |  | positive | 0.35 | 2023-08-20T17:28:53+08:00 | 漫画|全一巻|讲谈社|漫画|校园 | 围巾 | 围巾 漫画|全一巻|讲谈社|漫画|校园 | 0.0 | 0.7778 | {} |
| 咒术回战 0 东京都立咒术高等专门学校 |  | neutral | 0.15 | 2025-12-28T16:20:22+08:00 |  | 嗯iivv，你不说骨纯爱战士吗？ | 嗯iivv，你不说骨纯爱战士吗？ | 0.0 | 0.3333 | {} |
| ぷくゆり | story | positive | 0.35 | 2016-08-03T05:03:36+08:00 | まんがタイムKRコミックスフォワードシリーズ | 幽灵的故事有趣还有点小意外……其她两对都不容易…… | 幽灵的故事有趣还有点小意外……其她两对都不容易…… まんがタイムKRコミックスフォワードシリーズ | 0.0 | 0.7778 | {"story": 0.35} |
| 欺诈游戏 |  | positive | 0.25 | 2013-09-26T21:19:14+08:00 |  | 后期规则过于复杂的游戏确实是败笔，但是神崎直的刻画终于渐渐起笔了？ | 后期规则过于复杂的游戏确实是败笔，但是神崎直的刻画终于渐渐起笔了？ | 0.0 | 0.5556 | {} |
| 这傢伙，难道喜欢我?! | action | positive | 0.9 | 2018-08-30T23:51:09+08:00 | 热血|推荐 | 为了喜欢，我其实还挺希望会长胜 | 为了喜欢，我其实还挺希望会长胜 热血|推荐 | 1.0 | 0.7778 | {"action": 0.9} |
| 轻羽飞扬 |  | neutral | 0.15 | 2021-01-09T14:21:47+08:00 | 漫画|濱田浩輔|講談社|运动|轻羽飞扬 | 挺传统的运动漫画吧，比起动画漫画确实好很多。 | 挺传统的运动漫画吧，比起动画漫画确实好很多。 漫画|濱田浩輔|講談社|运动|轻羽飞扬 | 0.0 | 0.3333 | {} |
| 鬼灯的冷彻 | comedy | negative | -0.25 | 2022-02-05T09:43:50+08:00 |  | 就是搞笑漫吧 看不进去 | 就是搞笑漫吧 看不进去 | 0.0 | -0.5556 | {"comedy": -0.25} |

## 6. 分层样例行
| title_display | matched_aspects | sentiment_label | sentiment_score | date_text | tags_text | source_text_only | review_text | text_sentiment_score | rating_sentiment_score | aspect_sentiment_json |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 恋爱代理 | romance | neutral | -0.05 | 2025-11-04T14:45:07+08:00 | 日本|恋爱|校园|現代|BG | 男女主線非常慢，幾乎停滯 | 男女主線非常慢，幾乎停滯 日本|恋爱|校园|現代|BG | 0.0 | -0.1111 | {"romance": -0.05} |
| 疯狂怪医芙兰 | comedy | darkness | negative | -0.4 | 2018-01-30T21:15:16+08:00 |  | 黑色幽默很有意思 猎奇度其实也一般 | 黑色幽默很有意思 猎奇度其实也一般 | -1.0 | 0.3333 | {"comedy": -0.4, "darkness": -0.4} |
