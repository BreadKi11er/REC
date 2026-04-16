# 上传 GitHub 指南（含大文件方案）

## 0) 进入瘦身仓库
```powershell
cd "E:\【资料】\毕设\Main\pythonProject\_github_upload_slim"
```

## 1) 初始化并首次提交
```powershell
git init
git branch -M main
git add .
git commit -m "init: slim code-only repo for graduation project"
```

如果提示没有身份信息：
```powershell
git config user.name "你的GitHub用户名"
git config user.email "你的GitHub邮箱"
```
然后重试 commit。

## 2) 在 GitHub 创建私有仓库
例如仓库名：`acg-portal-graduation`

## 3) 绑定远程并推送
```powershell
git remote add origin https://github.com/<你的用户名>/acg-portal-graduation.git
git push -u origin main
```

---

## 大文件上传（GitHub 有限制时的正确方式）

GitHub 普通 Git 限制：
- 单文件 >100MB 会被拒绝
- 仓库过大也不推荐

因此大数据请用 Git LFS：

```powershell
git lfs install
```

按需跟踪大文件类型（示例）：
```powershell
git lfs track "*.csv"
git lfs track "*.jsonl"
git lfs track "*.sqlite3"
git lfs track "*.db"
```

然后编辑 `.gitignore`，把你要上传的具体数据文件从忽略列表中移除，再执行：
```powershell
git add .gitattributes
# 再 add 你想上传的数据文件
git add RecSys_Web/steam_games_meta.csv
git add RecSys_Web/region_game_profile_v2.csv
git commit -m "data: add core files via git lfs"
git push
```

你也可以不改 `.gitignore`，直接强制加入（推荐，最省事）：
```powershell
git add -f RecSys_Web/region_recommendations_nlp_v5_filtered.csv
git add -f RecSys_Web/steam_games_meta.csv
git add -f RecSys_Web/region_game_profile_v2.csv
git add -f RecSys_Web/anime_recommendations_v8_filtered.csv
git add -f RecSys_Web/anime_score_profile.csv
git add -f RecSys_Web/anime_creator_profile.csv
git add -f RecSys_Web/anime_assets_v2.csv
git add -f RecSys_Web/BGM&MAL&ANK_Anime_Final.csv
git add -f RecSys_Web/manga_recommendations_v4_filtered.csv
git add -f RecSys_Web/manga_base_profile.csv
git add -f RecSys_Web/manga_score_profile.csv
git add -f RecSys_Web/manga_assets_v2.csv
git add -f RecSys_Web/BGM&MAL&CS_books_FINAL.csv
git add -f RecSys_Web/acg_portal.sqlite3
git add -f RecSys_Web/translation_cache.jsonl
git add -f RecSys_Web/research_metrics.json
```

---

## 推荐上传策略（答辩期最稳）
1. 先推“代码仓库”（当前瘦身版）保证可随时恢复代码。
2. 再分批用 LFS 推必要数据，不要一次性全推。
3. 超大原始数据（如 Steam_Reviews.csv、海量 JSON）建议放网盘/移动硬盘，并在 README 写下载说明。
