# 必要数据文件清单（运行完整版系统）

说明：以下文件默认不进普通 Git（体积大）。
建议方式：
1) 本地保存于你的数据备份目录；
2) 或使用 Git LFS 上传（见 UPLOAD_TO_GITHUB.md）。

## RecSys_Web 运行核心（建议）
- RecSys_Web/region_recommendations_nlp_v5_filtered.csv
- RecSys_Web/steam_games_meta.csv
- RecSys_Web/region_game_profile_v2.csv
- RecSys_Web/anime_recommendations_v8_filtered.csv
- RecSys_Web/anime_score_profile.csv
- RecSys_Web/anime_creator_profile.csv
- RecSys_Web/anime_assets_v2.csv
- RecSys_Web/BGM&MAL&ANK_Anime_Final.csv
- RecSys_Web/manga_recommendations_v4_filtered.csv
- RecSys_Web/manga_base_profile.csv
- RecSys_Web/manga_score_profile.csv
- RecSys_Web/manga_assets_v2.csv
- RecSys_Web/BGM&MAL&CS_books_FINAL.csv
- RecSys_Web/acg_portal.sqlite3
- RecSys_Web/research_metrics.json
- RecSys_Web/translation_cache.jsonl

## 原始/上游评论数据（可选）
- 3. Game/Steam_Reviews.csv
- (Anime) bangumi_reviews.csv / mal_anime_reviews.csv / anikore_reviews_final.csv
- (Comic) bangumi_comic_reviews.csv / mal_reviews_comic.csv / BGM&MAL&CS_CSreviews_FINAL.csv

## Bangumi 用户 JSON
- 不建议上传几十万 JSON；建议保留合并后的 CSV。
- 本仓库仅保留少量本地兜底样本（如需要）。
