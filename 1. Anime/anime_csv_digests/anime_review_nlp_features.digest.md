# anime_review_nlp_features.csv digest

## 1. 基本信息
- 扫描行数: 30,000
- 列数: 19
- 全部列名: anime_uid, title_display, site, region, site_item_id, user_id, raw_score, status_raw, comment, tag_text, sentiment_score, sentiment_label, text_sentiment_score, score_sentiment_score, reaction_sentiment_score, matched_aspects, aspect_sentiment_json, keyword_hits, token_preview
- 推荐重点列: title_display, matched_aspects, sentiment_label, sentiment_score, raw_score, tag_text, text_sentiment_score, score_sentiment_score, reaction_sentiment_score, aspect_sentiment_json

## 2. 关键 ID 覆盖
- anime_uid: 5,740 个唯一值

## 3. 关键分布
### site
- bangumi: 15,514
- mal: 9,080
- anikore: 5,406

### region
- cn: 15,514
- en: 9,080
- jp: 5,406

### sentiment_label
- positive: 14,574
- neutral: 9,049
- negative: 6,377

## 4. 列画像
- `anime_uid` | dtype=int64 | non_null_ratio=1.0000 | examples=31404 | 496 | 1991
- `title_display` | dtype=object | non_null_ratio=1.0000 | examples=线上游戏的老婆不可能是女生？ | 卡姆伊之剑 | 兽装机攻断空我NOVA
- `site` | dtype=object | non_null_ratio=1.0000 | examples=bangumi | mal | anikore
- `region` | dtype=object | non_null_ratio=1.0000 | examples=cn | en | jp
- `site_item_id` | dtype=int64 | non_null_ratio=1.0000 | examples=494302 | 5042 | 49357
- `user_id` | dtype=object | non_null_ratio=0.9844 | examples=279968 | 23389.0 | 280942
- `raw_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 8.0 | 5.0
- `status_raw` | dtype=object | non_null_ratio=1.0000 | examples=collect | False | 観終わった
- `comment` | dtype=object | non_null_ratio=0.6444 | examples=Probably the most honest, straightforward and amazing ecchi out there. I wouldn't say is borderline hentai, but it will ... | First off, let me state that I'm a huge fan of star wars. When it comes to reviewing the product, I try to be as neutral... | This anime was quite addictive. Dandadan contains the exact same kind of magic that was embedded in One Punch Man and Mo...
- `tag_text` | dtype=object | non_null_ratio=0.7394 | examples=Recommended | Mixed Feelings | Not Recommended
- `sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=-0.4374999999999999 | 0.0874999999999999 | 0.2624999999999999
- `sentiment_label` | dtype=object | non_null_ratio=1.0000 | examples=positive | neutral | negative
- `text_sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | -1.0
- `score_sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=-1.0 | 0.6 | 0.2
- `reaction_sentiment_score` | dtype=float64 | non_null_ratio=1.0000 | examples=0.0 | 1.0 | -1.0
- `matched_aspects` | dtype=object | non_null_ratio=0.6674 | examples=story | art | voice | music | character | comedy | action
- `aspect_sentiment_json` | dtype=object | non_null_ratio=1.0000 | examples={} | {"comedy": -0.30624999999999997} | {"story": 0.2, "art": 0.2, "voice": 0.2, "music": 0.2, "character": 0.2}
- `keyword_hits` | dtype=object | non_null_ratio=1.0000 | examples=[] | [{"aspect": "story", "keywords": ["story"]}, {"aspect": "character", "keywords": ["character"]}, {"aspect": "art", "keyw... | [{"aspect": "story", "keywords": ["story", "plot"]}, {"aspect": "character", "keywords": ["character"]}, {"aspect": "art...
- `token_preview` | dtype=object | non_null_ratio=1.0000 | examples=[] | ["2024"] | ["名探"]

## 5. 全局随机样例行
| title_display | matched_aspects | sentiment_label | sentiment_score | raw_score | tag_text | text_sentiment_score | score_sentiment_score | reaction_sentiment_score | aspect_sentiment_json |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 苍之流星SPT雷兹纳 |  | positive | 0.2624999999999999 | 8.0 |  | 0.0 | 0.6 | 0.0 | {} |
| 游戏王 七星 | art | neutral | 0.0874999999999999 | 6.0 |  | 0.0 | 0.2 | 0.0 | {"art": 0.061249999999999985} |
| 浪客剑心 －明治剑客浪漫谭－ 京都动乱 |  | negative | -0.4374999999999999 | 0.0 | TV | 0.0 | -1.0 | 0.0 | {} |
| Fairy gone | story | character | art | voice | music | pacing | action | romance | watchabili... | negative | -0.5281100000000001 | 3.0 | Not Recommended | -0.9958 | -0.4 | 0.3 | {"story": -0.469677, "character": -0.469677, "art": -0.544677, "voice": -0.46967... |
| 转生成自动贩卖机的我今天也在迷宫徘徊 第二季 |  | neutral | -0.1749999999999999 | 3.0 |  | 0.0 | -0.4 | 0.0 | {} |
| 侦探歌剧 少女福尔摩斯 Alternative ONE |  | neutral | 0.0874999999999999 | 6.0 |  | 0.0 | 0.2 | 0.0 | {} |
| 黑礁 | comedy | positive | 0.2624999999999999 | 8.0 | 動画工房 中村悠一 萌 纯爱 搞笑 2014年7月 漫画改 | 0.0 | 0.6 | 0.0 | {"comedy": 0.18374999999999997} |
| 世界之暗图鉴 | story | character | voice | music | emotion | romance | production | watchabilit... | positive | 0.36978125 | 3.0 | Not Recommended | 0.9685 | -0.4 | 0.0 | {"story": 0.40884687499999994, "character": 0.40884687499999994, "voice": 0.4088... |
| 天堂餐馆 |  | negative | -0.4374999999999999 | 0.0 | 大叔 | 0.0 | -1.0 | 0.0 | {} |
| 迷糊女战士 | voice | story | art | music | character | positive | 0.825 | 4.0 |  | 1.0 | 0.6 | 0.0 | {"voice": 0.951, "story": 0.4, "art": 0.6, "music": 0.4, "character": 0.6} |

## 6. 分层样例行
| title_display | matched_aspects | sentiment_label | sentiment_score | raw_score | tag_text | text_sentiment_score | score_sentiment_score | reaction_sentiment_score | aspect_sentiment_json |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Sacred Seven |  | neutral | 0.0874999999999999 | 6.0 |  | 0.0 | 0.2 | 0.0 | {} |
| 强风吹拂 |  | positive | 0.2624999999999999 | 8.0 |  | 0.0 | 0.6 | 0.0 | {} |
| 百花缭乱 SAMURAI GIRLS | story | character | art | voice | music | emotion | comedy | action | romance | ... | positive | 0.7872827777777778 | 7.0 | Recommended | 0.9989 | 0.4 | 0.9888888888888888 | {"story": 0.7010979444444444, "character": 0.7010979444444444, "art": 0.70109794... |
| 至高指令 | story | character | art | voice | music | ending | comedy | action | romance | w... | positive | 0.7192799999999999 | 8.0 | Recommended | 0.9984 | 0.6 | 0.3 | {"story": 0.7034959999999999, "character": 0.6284959999999999, "art": 0.70349599... |
| 更多 出包王女 | romance | story | art | voice | music | character | positive | 0.8599999999999999 | 4.2 |  | 1.0 | 0.68 | 0.0 | {"romance": 0.9019999999999999, "story": 0.8, "art": 0.6, "voice": 0.8, "music":... |
| 姐姐的妄想日记OAD | story | adaptation | art | voice | music | character | neutral | 0.0874999999999999 | 3.0 |  | 0.0 | 0.2 | 0.0 | {"story": 0.1445, "adaptation": 0.061249999999999985, "art": 0.2, "voice": 0.2, ... |
