from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
import hashlib
import hmac
import json
import os
import random
import re
import threading
import time
import urllib.parse
import urllib.request

from utils import safe_str


class TranslationService:
    """
    Runtime translation service for missing Chinese fields.
    Provider can be switched by env TRANSLATION_PROVIDER:
      - baidu
      - tencent
      - none (default)
    """

    def __init__(self):
        def env_clean(key: str, default: str = "") -> str:
            raw = safe_str(os.environ.get(key, default))
            val = raw.strip()
            if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
                val = val[1:-1].strip()
            return val

        root = os.path.dirname(os.path.abspath(__file__))
        self.cache_path = env_clean("TRANSLATION_CACHE_PATH", os.path.join(root, "translation_cache.jsonl"))
        self.provider = env_clean("TRANSLATION_PROVIDER", "none").lower()
        self.enable_cache = os.environ.get("TRANSLATION_CACHE_ENABLE", "1").strip().lower() in {"1", "true", "yes", "on"}
        self.debug = os.environ.get("TRANSLATION_DEBUG", "0").strip().lower() in {"1", "true", "yes", "on"}

        # baidu
        self.baidu_app_id = env_clean("BAIDU_TRANSLATE_APP_ID", "")
        self.baidu_secret = env_clean("BAIDU_TRANSLATE_SECRET", "")
        self.baidu_url = env_clean("BAIDU_TRANSLATE_URL", "https://fanyi-api.baidu.com/api/trans/vip/translate")

        # tencent (TMT v2018-03-21)
        self.tencent_secret_id = env_clean("TENCENT_SECRET_ID", "")
        self.tencent_secret_key = env_clean("TENCENT_SECRET_KEY", "")
        self.tencent_region = env_clean("TENCENT_TRANSLATE_REGION", "ap-beijing")
        self.tencent_url = env_clean("TENCENT_TRANSLATE_URL", "https://tmt.tencentcloudapi.com")
        self.tencent_action = "TextTranslate"
        self.tencent_version = "2018-03-21"
        self.request_timeout = max(3, int(os.environ.get("TRANSLATION_TIMEOUT_SEC", "8")))
        self.retry_count = max(1, int(os.environ.get("TRANSLATION_RETRY", "1")))
        self.max_workers = max(1, min(8, int(os.environ.get("TRANSLATION_MAX_WORKERS", "4"))))
        try:
            self.tencent_min_interval_sec = max(0.0, float(os.environ.get("TRANSLATION_TENCENT_MIN_INTERVAL_SEC", "0.16")))
        except Exception:
            self.tencent_min_interval_sec = 0.16
        self._tencent_rate_lock = threading.Lock()
        self._tencent_last_request_ts = 0.0
        self.proxy = (
            env_clean("TRANSLATION_PROXY", "")
            or env_clean("CLASH_HTTP_PROXY", "")
            or env_clean("HTTPS_PROXY", "")
            or env_clean("HTTP_PROXY", "")
        )
        proxy_handler = urllib.request.ProxyHandler(
            {"http": self.proxy, "https": self.proxy}
        ) if self.proxy else urllib.request.ProxyHandler({})
        self._url_opener = urllib.request.build_opener(proxy_handler)
        # Default to nonblocking mode for lower API latency on recommendation endpoints.
        # Can be overridden by TRANSLATION_NONBLOCKING=0 for stricter synchronous translation.
        self.nonblocking = os.environ.get("TRANSLATION_NONBLOCKING", "1").strip().lower() in {"1", "true", "yes", "on"}

        self._cache_lock = threading.Lock()
        self._cache_loaded = False
        self._cache = {}
        self._executor = ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="translator")
        self._inflight_lock = threading.Lock()
        self._inflight: dict[str, Future] = {}
        self._stats_lock = threading.Lock()
        self._stats = {
            "submitted": 0,
            "dedup_join": 0,
            "cache_hit": 0,
            "online_ok": 0,
            "online_fail": 0,
            "prewarm_runs": 0,
        }
        self._prewarm = {
            "running": False,
            "label": "",
            "provider": self.provider,
            "total": 0,
            "done": 0,
            "ok": 0,
            "fail": 0,
            "started_at": 0.0,
            "finished_at": 0.0,
        }
        self._tag_dict = {
            "action": "动作",
            "adventure": "冒险",
            "comedy": "喜剧",
            "drama": "剧情",
            "romance": "恋爱",
            "fantasy": "奇幻",
            "sci-fi": "科幻",
            "science fiction": "科幻",
            "mystery": "悬疑",
            "thriller": "惊悚",
            "horror": "恐怖",
            "psychological": "心理",
            "historical": "历史",
            "military": "军事",
            "music": "音乐",
            "sports": "运动",
            "school": "校园",
            "slice of life": "日常",
            "supernatural": "超自然",
            "mecha": "机甲",
            "magic": "魔法",
            "isekai": "异世界",
            "seinen": "青年",
            "shounen": "少年",
            "shojo": "少女",
            "shoujo": "少女",
            "josei": "女性向",
            "ecchi": "卖肉",
            "harem": "后宫",
            "adult cast": "成年角色",
            "workplace": "职场",
            "space": "太空",
            "crime": "犯罪",
            "detective": "侦探",
            "martial arts": "武斗",
            "samurai": "武士",
            "ninja": "忍者",
            "survival": "生存",
            "post-apocalyptic": "后末日",
            "vampire": "吸血鬼",
            "original": "原创",
            "game": "游戏",
            "visual novel": "视觉小说",
            "web": "网络",
            "short": "短篇",
            "tv": "TV",
            "ova": "OVA",
            "ona": "ONA",
            "movie": "剧场版",
            "casual": "休闲",
            "strategy": "策略",
            "simulation": "模拟",
            "rpg": "角色扮演",
            "jrpg": "日式角色扮演",
            "action rpg": "动作角色扮演",
            "free": "免费",
            "free to play": "免费游玩",
            "singleplayer": "单人",
            "single-player": "单人",
            "multiplayer": "多人",
            "co-op": "合作",
            "cooperative": "合作",
            "early access": "抢先体验",
            "souls-like": "魂类",
            "metroidvania": "类银河战士恶魔城",
            "roguelike": "类 Rogue",
            "roguelite": "轻度 Rogue",
            "visual novel": "视觉小说",
            "sandbox": "沙盒",
            "open world": "开放世界",
            "turn-based": "回合制",
            "real-time": "即时制",
            "survival horror": "生存恐怖",
            "tower defense": "塔防",
            "rhythm": "音游",
            "platformer": "平台跳跃",
            "puzzle": "解谜",
            "shooter": "射击",
            "fps": "第一人称射击",
            "tps": "第三人称射击",
            "adventure game": "冒险游戏"
        }


    def _start_prewarm_state(self, total: int, label: str):
        with self._stats_lock:
            self._prewarm = {
                "running": True,
                "label": safe_str(label),
                "provider": self.provider,
                "total": int(total),
                "done": 0,
                "ok": 0,
                "fail": 0,
                "started_at": time.time(),
                "finished_at": 0.0,
            }

    def _tick_prewarm_state(self, ok_delta: int = 0, fail_delta: int = 0):
        with self._stats_lock:
            self._prewarm["done"] = int(self._prewarm.get("done", 0)) + 1
            self._prewarm["ok"] = int(self._prewarm.get("ok", 0)) + int(ok_delta)
            self._prewarm["fail"] = int(self._prewarm.get("fail", 0)) + int(fail_delta)

    def _finish_prewarm_state(self):
        with self._stats_lock:
            self._prewarm["running"] = False
            self._prewarm["finished_at"] = time.time()

    @property
    def has_free_translator(self) -> bool:
        return self.provider in {"baidu", "tencent"}

    @property
    def has_llm_translator(self) -> bool:
        return False

    @staticmethod
    def _is_chinese_text(text: str) -> bool:
        s = safe_str(text).strip()
        if not s:
            return True
        if re.search(r"[\u3040-\u30ff\u31f0-\u31ff]", s):
            return False
        cjk = len(re.findall(r"[\u4e00-\u9fff]", s))
        return cjk >= max(1, len(s) // 5)

    @staticmethod
    def _normalize_target_lang(target_lang: str) -> str:
        raw = safe_str(target_lang).strip().lower()
        mapping = {
            "zh": "zh",
            "zh-cn": "zh",
            "zh_hans": "zh",
            "zh-hans": "zh",
            "cn": "zh",
            "en": "en",
            "en-us": "en",
            "en-gb": "en",
            "ja": "ja",
            "jp": "ja",
            "ja-jp": "ja",
        }
        return mapping.get(raw, "zh")

    @staticmethod
    def _cache_key(text: str, target_lang: str = "zh") -> str:
        target = TranslationService._normalize_target_lang(target_lang)
        return hashlib.sha1(f"{target}:{safe_str(text).strip()}".encode("utf-8")).hexdigest()

    @staticmethod
    def _contains_japanese_kana(text: str) -> bool:
        return bool(re.search(r"[\u3040-\u30ff\u31f0-\u31ff]", safe_str(text)))

    @staticmethod
    def _is_english_like(text: str) -> bool:
        s = safe_str(text).strip()
        if not s:
            return True
        if re.search(r"[\u4e00-\u9fff\u3040-\u30ff\u31f0-\u31ff]", s):
            return False
        letters = re.findall(r"[A-Za-z]", s)
        if not letters:
            return False
        return len(letters) >= max(3, len(s) // 6)

    def _is_target_language_text(self, text: str, target_lang: str) -> bool:
        target = self._normalize_target_lang(target_lang)
        src = safe_str(text).strip()
        if not src:
            return True
        if target == "zh":
            return self._is_chinese_text(src)
        if target == "ja":
            return self._contains_japanese_kana(src)
        if target == "en":
            return self._is_english_like(src)
        return False

    @staticmethod
    def _split_long_text(text: str, max_chars: int = 900):
        src = safe_str(text).strip()
        if len(src) <= max_chars:
            return [src]
        parts = re.split(r"([。！？?!\n])", src)
        chunks = []
        cur = ""
        i = 0
        while i < len(parts):
            seg = parts[i] or ""
            if i + 1 < len(parts) and len(parts[i + 1]) <= 2:
                seg += parts[i + 1]
                i += 1
            if len(cur) + len(seg) > max_chars and cur:
                chunks.append(cur)
                cur = seg
            else:
                cur += seg
            i += 1
        if cur:
            chunks.append(cur)
        out = []
        for c in chunks:
            if len(c) <= max_chars:
                out.append(c)
            else:
                for j in range(0, len(c), max_chars):
                    out.append(c[j : j + max_chars])
        return [x for x in out if x]

    def _ensure_cache_loaded(self):
        if self._cache_loaded:
            return
        with self._cache_lock:
            if self._cache_loaded:
                return
            self._cache = {}
            if self.enable_cache and os.path.exists(self.cache_path):
                try:
                    with open(self.cache_path, "r", encoding="utf-8") as f:
                        for line in f:
                            row = safe_str(line).strip()
                            if not row:
                                continue
                            try:
                                obj = json.loads(row)
                            except Exception:
                                continue
                            k = safe_str(obj.get("k"))
                            v = safe_str(obj.get("dst") or obj.get("zh"))
                            if k and v:
                                self._cache[k] = v
                except Exception:
                    self._cache = {}
            self._cache_loaded = True

    def _append_cache(self, key: str, src: str, translated: str, target_lang: str = "zh"):
        if not self.enable_cache or not key or not translated:
            return
        with self._cache_lock:
            self._cache[key] = translated
            os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
            with open(self.cache_path, "a", encoding="utf-8") as f:
                f.write(
                    json.dumps(
                        {
                            "k": key,
                            "src": safe_str(src),
                            "dst": safe_str(translated),
                            "target": self._normalize_target_lang(target_lang),
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )

    def _stat_inc(self, key: str, value: int = 1):
        with self._stats_lock:
            self._stats[key] = int(self._stats.get(key, 0)) + int(value)

    def translate_tag_token(self, token: str) -> str:
        src = safe_str(token).strip()
        if not src:
            return ""
        if self._is_chinese_text(src):
            return src
        key = src.lower().strip()
        key = re.sub(r"\s+", " ", key)
        normalized = key.replace("_", " ").replace("/", " ").strip()
        return self._tag_dict.get(key) or self._tag_dict.get(normalized) or src

    def _submit_translate_future(self, key: str, src: str, target_lang: str = "zh") -> tuple[Future, bool]:
        with self._inflight_lock:
            existed = self._inflight.get(key)
            if existed is not None:
                self._stat_inc("dedup_join", 1)
                return existed, False

            fut = self._executor.submit(self._translate_online, src, target_lang)
            self._inflight[key] = fut
            self._stat_inc("submitted", 1)
            return fut, True

    def _translate_by_baidu(self, text: str, target_lang: str = "zh") -> str:
        if not self.baidu_app_id or not self.baidu_secret:
            return ""
        q = safe_str(text)
        salt = str(random.randint(100000, 999999))
        sign_raw = f"{self.baidu_app_id}{q}{salt}{self.baidu_secret}"
        sign = hashlib.md5(sign_raw.encode("utf-8")).hexdigest()
        target = self._normalize_target_lang(target_lang)
        baidu_target = {"zh": "zh", "en": "en", "ja": "jp"}.get(target, "zh")
        payload = urllib.parse.urlencode(
            {
                "q": q,
                "from": "auto",
                "to": baidu_target,
                "appid": self.baidu_app_id,
                "salt": salt,
                "sign": sign,
            }
        ).encode("utf-8")
        req = urllib.request.Request(url=self.baidu_url, method="POST", data=payload)
        try:
            with self._url_opener.open(req, timeout=self.request_timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            rows = data.get("trans_result") or []
            if not rows:
                return ""
            return safe_str(rows[0].get("dst"))
        except Exception:
            return ""

    @staticmethod
    def _tc3_sign(secret_key: str, date: str, service: str, string_to_sign: str) -> str:
        def _hmac_sha256(key, msg):
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

        secret_date = _hmac_sha256(("TC3" + secret_key).encode("utf-8"), date)
        secret_service = _hmac_sha256(secret_date, service)
        secret_signing = _hmac_sha256(secret_service, "tc3_request")
        return hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    def _wait_tencent_rate_limit(self):
        gap = float(self.tencent_min_interval_sec or 0.0)
        if gap <= 0:
            return
        with self._tencent_rate_lock:
            now = time.time()
            wait_sec = gap - (now - self._tencent_last_request_ts)
            if wait_sec > 0:
                time.sleep(wait_sec)
            self._tencent_last_request_ts = time.time()

    @staticmethod
    def _is_tencent_retryable_error(code: str) -> bool:
        text = safe_str(code).strip().lower()
        if not text:
            return False
        retryable_markers = (
            "requestlimitexceeded",
            "failedoperation.serviceisolate",
            "failedoperation.serviceunavailable",
            "internalerror",
            "limit",
            "throttle",
            "timeout",
            "resourceinsufficient",
            "gatewaytimeout",
            "networkerror",
        )
        return any(marker in text for marker in retryable_markers)

    def _translate_by_tencent(self, text: str, target_lang: str = "zh") -> str:
        if not self.tencent_secret_id or not self.tencent_secret_key:
            return ""
        service = "tmt"
        host = "tmt.tencentcloudapi.com"
        endpoint = self.tencent_url
        timestamp = int(time.time())
        date = time.strftime("%Y-%m-%d", time.gmtime(timestamp))

        target = self._normalize_target_lang(target_lang)
        tencent_target = {"zh": "zh", "en": "en", "ja": "ja"}.get(target, "zh")
        payload = {
            "SourceText": safe_str(text),
            "Source": "auto",
            "Target": tencent_target,
            "ProjectId": 0,
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        hashed_request_payload = hashlib.sha256(body).hexdigest()
        canonical_headers = f"content-type:application/json; charset=utf-8\nhost:{host}\n"
        signed_headers = "content-type;host"
        canonical_request = (
            "POST\n/\n\n"
            + canonical_headers
            + "\n"
            + signed_headers
            + "\n"
            + hashed_request_payload
        )
        algorithm = "TC3-HMAC-SHA256"
        credential_scope = f"{date}/{service}/tc3_request"
        string_to_sign = (
            f"{algorithm}\n{timestamp}\n{credential_scope}\n"
            + hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        )
        signature = self._tc3_sign(self.tencent_secret_key, date, service, string_to_sign)
        authorization = (
            f"{algorithm} Credential={self.tencent_secret_id}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )

        req = urllib.request.Request(
            url=endpoint,
            method="POST",
            data=body,
            headers={
                "Authorization": authorization,
                "Content-Type": "application/json; charset=utf-8",
                "Host": host,
                "X-TC-Action": self.tencent_action,
                "X-TC-Version": self.tencent_version,
                "X-TC-Region": self.tencent_region,
                "X-TC-Timestamp": str(timestamp),
            },
        )
        for idx in range(max(1, self.retry_count)):
            self._wait_tencent_rate_limit()
            try:
                with self._url_opener.open(req, timeout=self.request_timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                response_obj = data.get("Response") or {}
                err_obj = response_obj.get("Error") or {}
                err_code = safe_str(err_obj.get("Code")).strip()
                if err_code:
                    if self.debug:
                        err_msg = safe_str(err_obj.get("Message")).strip()
                        print(f"[translation/tencent] response error: {err_code} {err_msg}", flush=True)
                    if self._is_tencent_retryable_error(err_code):
                        time.sleep(min(2.0, 0.45 * (idx + 1)))
                        continue
                    return ""

                target = safe_str(response_obj.get("TargetText")).strip()
                if target:
                    return target
            except Exception as e:
                if self.debug:
                    print(f"[translation/tencent] request failed: {e}", flush=True)
                time.sleep(min(2.0, 0.35 * (idx + 1)))
                continue
        return ""

    def _translate_online(self, text: str, target_lang: str = "zh") -> str:
        target = self._normalize_target_lang(target_lang)
        if self.provider == "baidu":
            return self._translate_by_baidu(text, target)
        if self.provider == "tencent":
            src = safe_str(text).strip()
            if not src:
                return ""
            if len(src) <= 900:
                return self._translate_by_tencent(src, target)
            translated_parts = []
            for part in self._split_long_text(src, max_chars=900):
                translated = self._translate_by_tencent(part, target)
                translated_parts.append(translated if translated else part)
            return "".join(translated_parts)
        return ""

    def translate_text(self, text: str, target_lang: str = "zh") -> str:
        src = safe_str(text).strip()
        if not src:
            return ""
        target = self._normalize_target_lang(target_lang)
        if self._is_target_language_text(src, target):
            return src
        if self.provider == "none":
            return src

        self._ensure_cache_loaded()
        key = self._cache_key(src, target)
        cached = safe_str(self._cache.get(key))
        if cached and self._is_target_language_text(cached, target):
            self._stat_inc("cache_hit", 1)
            return cached

        if self.nonblocking:
            fut, owner = self._submit_translate_future(key, src, target)
            if owner:
                def _done_cb(done_fut: Future):
                    translated_local = ""
                    try:
                        translated_local = safe_str(done_fut.result()).strip()
                    except Exception:
                        translated_local = ""
                    finally:
                        with self._inflight_lock:
                            self._inflight.pop(key, None)
                    if translated_local and translated_local != src and self._is_target_language_text(translated_local, target):
                        self._append_cache(key, src, translated_local, target)
                        self._stat_inc("online_ok", 1)
                    else:
                        self._stat_inc("online_fail", 1)

                fut.add_done_callback(_done_cb)
            return src

        fut, owner = self._submit_translate_future(key, src, target)
        translated = ""
        timeout_sec = max(8, self.request_timeout * max(1, self.retry_count) + 3)
        try:
            translated = safe_str(fut.result(timeout=timeout_sec))
        except Exception:
            translated = ""
        finally:
            if owner:
                with self._inflight_lock:
                    self._inflight.pop(key, None)
        translated = safe_str(translated).strip()
        if not translated:
            self._stat_inc("online_fail", 1)
            return src

        self._stat_inc("online_ok", 1)
        self._append_cache(key, src, translated, target)
        return translated

    def translate_to_zh(self, text: str) -> str:
        return self.translate_text(text, target_lang="zh")

    def translate(self, text: str) -> str:
        return self.translate_to_zh(text)

    def maybe_translate(self, text: str) -> str:
        return self.translate_to_zh(text)

    def prewarm_texts(self, texts: list[str], limit: int = 0, label: str = "") -> dict:
        self._ensure_cache_loaded()
        if self.provider == "none":
            return {
                "success": True,
                "label": safe_str(label),
                "provider": self.provider,
                "candidates": 0,
                "cached_hits": 0,
                "skipped_chinese": 0,
                "ok": 0,
                "fail": 0,
                "message": "provider_none_skip",
            }

        unique_items: list[tuple[str, str]] = []
        seen_keys: set[str] = set()
        skipped_chinese = 0
        cached_hits = 0

        for raw in texts or []:
            src = safe_str(raw).strip()
            if not src:
                continue
            if self._is_chinese_text(src):
                skipped_chinese += 1
                continue
            key = self._cache_key(src)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            cached = safe_str(self._cache.get(key))
            if cached and self._is_chinese_text(cached):
                cached_hits += 1
                continue
            unique_items.append((key, src))
            if limit and len(unique_items) >= int(limit):
                break

        self._start_prewarm_state(total=len(unique_items), label=label)
        ok = 0
        fail = 0
        timeout_sec = max(8, self.request_timeout * max(1, self.retry_count) + 3)
        jobs: list[tuple[str, str, Future, bool]] = []
        for key, src in unique_items:
            fut, owner = self._submit_translate_future(key, src)
            jobs.append((key, src, fut, owner))

        for key, src, fut, owner in jobs:
            translated = ""
            try:
                translated = safe_str(fut.result(timeout=timeout_sec)).strip()
            except Exception:
                translated = ""
            finally:
                if owner:
                    with self._inflight_lock:
                        self._inflight.pop(key, None)

            if translated and translated != src and self._is_chinese_text(translated):
                self._append_cache(key, src, translated)
                ok += 1
                self._stat_inc("online_ok", 1)
                self._tick_prewarm_state(ok_delta=1)
            else:
                fail += 1
                self._stat_inc("online_fail", 1)
                self._tick_prewarm_state(fail_delta=1)

        self._finish_prewarm_state()
        self._stat_inc("prewarm_runs", 1)
        return {
            "success": True,
            "label": safe_str(label),
            "provider": self.provider,
            "candidates": len(unique_items),
            "cached_hits": cached_hits,
            "skipped_chinese": skipped_chinese,
            "ok": ok,
            "fail": fail,
        }

    def get_runtime_stats(self, include_cache: bool = True) -> dict:
        if include_cache:
            self._ensure_cache_loaded()
        with self._stats_lock:
            stats = dict(self._stats)
            prewarm = dict(self._prewarm)
        with self._inflight_lock:
            inflight = len(self._inflight)
        with self._cache_lock:
            cache_loaded = bool(self._cache_loaded)
            cache_size = len(self._cache) if cache_loaded else 0
        return {
            "provider": self.provider,
            "cache_path": self.cache_path,
            "cache_size": cache_size,
            "cache_loaded": cache_loaded,
            "max_workers": self.max_workers,
            "inflight": inflight,
            "stats": stats,
            "prewarm": prewarm,
        }

