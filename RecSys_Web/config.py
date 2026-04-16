import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = BASE_DIR

REGION_ORDER = ["cn", "jp", "en"]
TOPN_DEFAULT = 12
TOPN_MAX = 20
SUGGEST_LIMIT_DEFAULT = 8
SUGGEST_LIMIT_MAX = 20
SEARCH_LIMIT_DEFAULT = 12
SEARCH_LIMIT_MAX = 20

# =========================
# 游戏
# =========================
GAME_RECOMMEND_FILES = {
    "final": os.path.join(DATA_DIR, "region_recommendations_nlp_v5_filtered.csv"),
    "v5": os.path.join(DATA_DIR, "region_recommendations_nlp_v5_filtered.csv"),
}
GAME_META_PATH = os.path.join(DATA_DIR, "steam_games_meta.csv")
GAME_PROFILE_PATH = os.path.join(DATA_DIR, "region_game_profile_v2.csv")

# =========================
# 动画
# =========================
ANIME_RECOMMEND_FILES = {
    "final": os.path.join(DATA_DIR, "anime_recommendations_v8_filtered.csv"),
    "v8": os.path.join(DATA_DIR, "anime_recommendations_v8_filtered.csv"),
}
ANIME_SCORE_PATH = os.path.join(DATA_DIR, "anime_score_profile.csv")
ANIME_CREATOR_PATH = os.path.join(DATA_DIR, "anime_creator_profile.csv")
ANIME_ASSETS_PATH = os.path.join(DATA_DIR, "anime_assets_v2.csv")
ANIME_MASTER_PATH = os.path.join(DATA_DIR, "BGM&MAL&ANK_Anime_Final.csv")

# =========================
# 漫画
# =========================
MANGA_RECOMMEND_FILES = {
    "final": os.path.join(DATA_DIR, "manga_recommendations_v4_filtered.csv"),
    "v4": os.path.join(DATA_DIR, "manga_recommendations_v4_filtered.csv"),
}
MANGA_SCORE_PATH = os.path.join(DATA_DIR, "manga_score_profile.csv")
MANGA_BASE_PATH = os.path.join(DATA_DIR, "manga_base_profile.csv")
MANGA_ASSETS_PATH = os.path.join(DATA_DIR, "manga_assets_v2.csv")
MANGA_MASTER_PATH = os.path.join(DATA_DIR, "BGM&MAL&CS_books_FINAL.csv")

# =========================
# Steam 个性化推荐
# =========================
STEAM_API_BASE = os.environ.get("STEAM_API_BASE", "https://api.steampowered.com").strip()
STEAM_WEB_API_KEY = os.environ.get("STEAM_WEB_API_KEY", "7546DAB746BFB2D50B63714F1BDD7C90").strip()

STEAM_TOPN_DEFAULT = 12
STEAM_TOPN_MAX = 20
STEAM_SOURCE_LIMIT = 30
STEAM_GRAPH_EDGE_LIMIT = 24
STEAM_PPR_ALPHA = 0.22
STEAM_PPR_STEPS = 10
STEAM_PPR_MAX_ACTIVE = int(os.environ.get("STEAM_PPR_MAX_ACTIVE", "6000"))
STEAM_RECENT_COUNT = 20

# =========================
# Bangumi 个性化推荐
# =========================
BANGUMI_API_BASE = os.environ.get("BANGUMI_API_BASE", "https://api.bgm.tv").strip()
BANGUMI_ACCESS_TOKEN = os.environ.get("BANGUMI_ACCESS_TOKEN", "eTslUB5ZrNcTLnxnp48VqXdElbEZy92zon4qjIjs").strip()
BANGUMI_REQUEST_TIMEOUT = int(os.environ.get("BANGUMI_REQUEST_TIMEOUT", "20"))
BANGUMI_COLLECTION_PAGE_SIZE = int(os.environ.get("BANGUMI_COLLECTION_PAGE_SIZE", "50"))
BANGUMI_SOURCE_LIMIT = int(os.environ.get("BANGUMI_SOURCE_LIMIT", "40"))
BANGUMI_TOPN_DEFAULT = 12
BANGUMI_TOPN_MAX = 20
BANGUMI_LOCAL_USERS_DIR = os.environ.get(
    "BANGUMI_LOCAL_USERS_DIR",
    os.path.normpath(os.path.join(BASE_DIR, "..", "..", "bangumi-catch-main", "users", "users")),
).strip()

# =========================
# 翻译配置
# =========================
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
OPENAI_BASE_URL = os.environ.get(
    "OPENAI_BASE_URL",
    "https://api.mnapi.com/v1/chat/completions",
).strip()
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-5-nano").strip()
