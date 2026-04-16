from __future__ import annotations

import os
import secrets
import traceback
from datetime import datetime
from typing import Any, Dict

from flask import jsonify, request
from werkzeug.utils import secure_filename

from config import (
    ANIME_ASSETS_PATH,
    ANIME_CREATOR_PATH,
    ANIME_MASTER_PATH,
    ANIME_RECOMMEND_FILES,
    ANIME_SCORE_PATH,
    GAME_META_PATH,
    GAME_PROFILE_PATH,
    GAME_RECOMMEND_FILES,
    MANGA_ASSETS_PATH,
    MANGA_BASE_PATH,
    MANGA_MASTER_PATH,
    MANGA_RECOMMEND_FILES,
    MANGA_SCORE_PATH,
)


def _extract_token() -> str:
    raw = (request.headers.get("Authorization", "") or "").strip()
    if raw.lower().startswith("bearer "):
        return raw[7:].strip()
    return (request.headers.get("X-Auth-Token", "") or "").strip()


def register_portal_routes(
    app,
    portal_service,
    research_service,
    content_service=None,
    dataset_base_dir: str = "",
    on_user_profile_updated=None,
):
    dataset_root = os.path.abspath(str(dataset_base_dir or os.path.dirname(os.path.abspath(__file__))))

    def _resolve_user(required: bool = False, admin: bool = False):
        token = _extract_token()
        user = portal_service.resolve_token(token)
        if required and not user:
            raise PermissionError("auth_required")
        if admin and (not user or user.get("role") != "admin"):
            raise PermissionError("admin_required")
        return user, token

    def _json_error(exc: Exception, default_code: int = 400):
        message = str(exc)
        expected = (
            message in {"auth_required", "invalid_credentials", "admin_required"}
            or message.endswith("_forbidden")
            or ("not_found" in message)
        )
        if not expected:
            traceback.print_exc()
        if message in {"auth_required", "invalid_credentials"}:
            return jsonify({"success": False, "message": message}), 401
        if message == "admin_required" or message.endswith("_forbidden"):
            return jsonify({"success": False, "message": message}), 403
        if "not_found" in message:
            return jsonify({"success": False, "message": message}), 404
        return jsonify({"success": False, "message": message}), default_code

    def _format_mtime(ts: float | None) -> str:
        if not ts:
            return ""
        try:
            return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            return ""

    def _build_dataset_targets() -> Dict[str, Dict[str, str]]:
        def _pick_primary_model(files: Dict[str, str], fallback_key: str) -> tuple[str, str]:
            if not isinstance(files, dict):
                return fallback_key, ""
            for key in ("final", "default", "latest", "current"):
                path = str(files.get(key, "") or "").strip()
                if path:
                    return key, path
            for key, path in files.items():
                p = str(path or "").strip()
                if p:
                    return str(key), p
            return fallback_key, ""

        raw_items: list[Dict[str, str]] = []
        game_model, game_path = _pick_primary_model(GAME_RECOMMEND_FILES or {}, "game")
        anime_model, anime_path = _pick_primary_model(ANIME_RECOMMEND_FILES or {}, "anime")
        manga_model, manga_path = _pick_primary_model(MANGA_RECOMMEND_FILES or {}, "manga")

        raw_items.extend(
            [
                {
                    "key": "game_recommend_current",
                    "label": f"游戏推荐结果（当前：{game_model}）",
                    "path": game_path,
                    "description": "游戏相似推荐主结果表（source_app_id/region/rank），用于游戏相似推荐与随机种子推荐。",
                },
                {
                    "key": "anime_recommend_current",
                    "label": f"动画推荐结果（当前：{anime_model}）",
                    "path": anime_path,
                    "description": "动画相似推荐主结果表（source_anime_uid/region/rank），用于动画相似推荐与随机种子推荐。",
                },
                {
                    "key": "manga_recommend_current",
                    "label": f"漫画推荐结果（当前：{manga_model}）",
                    "path": manga_path,
                    "description": "漫画相似推荐主结果表（source_manga_uid/region/rank），用于漫画相似推荐与随机种子推荐。",
                },
            ]
        )

        raw_items.extend(
            [
                {
                    "key": "game_meta",
                    "label": "游戏元数据（Steam）",
                    "path": GAME_META_PATH,
                    "description": "Steam 游戏基础信息（名称/简介/标签/封面），用于搜索候选、详情页与推荐卡片展示。",
                },
                {
                    "key": "game_profile",
                    "label": "游戏画像数据",
                    "path": GAME_PROFILE_PATH,
                    "description": "Steam 区域评价画像（好评率/评论量/Wilson），用于游戏评分、排序和分布统计。",
                },
                {
                    "key": "anime_score",
                    "label": "动画评分画像",
                    "path": ANIME_SCORE_PATH,
                    "description": "动画评分与热度画像特征，用于详情指标、分布统计与候选质量评估。",
                },
                {
                    "key": "anime_creator",
                    "label": "动画创作者画像",
                    "path": ANIME_CREATOR_PATH,
                    "description": "动画创作者与制作信息画像，与评分画像合并后用于推荐解释与相似度特征。",
                },
                {
                    "key": "anime_assets",
                    "label": "动画资产索引",
                    "path": ANIME_ASSETS_PATH,
                    "description": "动画封面/外链/展示文案索引，优先服务搜索结果卡片与详情图文展示。",
                },
                {
                    "key": "anime_master",
                    "label": "动画主数据表",
                    "path": ANIME_MASTER_PATH,
                    "description": "BGM/MAL/ANK 融合主表，用于条目对齐、标题补齐和评分字段补充。",
                },
                {
                    "key": "manga_score",
                    "label": "漫画评分画像",
                    "path": MANGA_SCORE_PATH,
                    "description": "漫画评分与热度画像特征，用于详情指标、分布统计与候选质量评估。",
                },
                {
                    "key": "manga_base",
                    "label": "漫画基础画像",
                    "path": MANGA_BASE_PATH,
                    "description": "漫画题材、作者等基础画像字段，用于相似度特征与推荐解释。",
                },
                {
                    "key": "manga_assets",
                    "label": "漫画资产索引",
                    "path": MANGA_ASSETS_PATH,
                    "description": "漫画封面/外链/展示文案索引，优先服务搜索结果卡片与详情图文展示。",
                },
                {
                    "key": "manga_master",
                    "label": "漫画主数据表",
                    "path": MANGA_MASTER_PATH,
                    "description": "BGM/MAL/CS 融合主表，用于条目对齐、标题补齐和评分字段补充。",
                },
            ]
        )

        targets: Dict[str, Dict[str, str]] = {}
        seen_paths: set[str] = set()
        for item in raw_items:
            key = str(item.get("key", "") or "").strip()
            label = str(item.get("label", "") or "").strip()
            raw_path = str(item.get("path", "") or "").strip()
            description = str(item.get("description", "") or "").strip()
            abs_path = os.path.abspath(str(raw_path or ""))
            if not abs_path:
                continue
            if not abs_path.startswith(dataset_root):
                continue
            if abs_path in seen_paths:
                continue
            seen_paths.add(abs_path)
            targets[key] = {"key": key, "label": label, "path": abs_path, "description": description}
        return targets

    def _dataset_status_item(meta: Dict[str, str]) -> Dict[str, Any]:
        path = str(meta.get("path", "") or "")
        exists = os.path.isfile(path)
        stat = os.stat(path) if exists else None
        try:
            relative = os.path.relpath(path, dataset_root)
        except Exception:
            relative = path
        return {
            "key": meta.get("key", ""),
            "label": meta.get("label", ""),
            "description": meta.get("description", ""),
            "path": path,
            "path_relative": relative.replace("\\", "/"),
            "exists": bool(exists),
            "size_bytes": int(stat.st_size) if stat else 0,
            "updated_at": _format_mtime(stat.st_mtime if stat else None),
        }

    @app.get("/api/research/summary")
    def research_summary():
        try:
            return jsonify(research_service.get_summary())
        except Exception as exc:
            return _json_error(exc, 500)

    @app.get("/api/auth/me")
    def auth_me():
        try:
            user, _ = _resolve_user(required=False)
            return jsonify({"success": True, "authenticated": bool(user), "user": user})
        except Exception as exc:
            return _json_error(exc, 401)

    @app.post("/api/auth/register")
    def auth_register():
        try:
            body = request.get_json(silent=True) or {}
            data = portal_service.register_user(
                username=body.get("username", ""),
                password=body.get("password", ""),
                display_name=body.get("display_name", ""),
            )
            return jsonify({"success": True, **data})
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/auth/login")
    def auth_login():
        try:
            body = request.get_json(silent=True) or {}
            data = portal_service.login_user(
                username=body.get("username", ""),
                password=body.get("password", ""),
            )
            return jsonify({"success": True, **data})
        except Exception as exc:
            return _json_error(exc, 401)

    @app.post("/api/auth/logout")
    def auth_logout():
        try:
            _, token = _resolve_user(required=False)
            portal_service.logout(token)
            return jsonify({"success": True})
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/user/profile/update")
    def user_profile_update():
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            updated = portal_service.update_user_profile(int(user["id"]), body)
            if callable(on_user_profile_updated):
                try:
                    on_user_profile_updated(updated.get("user") or {}, body)
                except Exception:
                    traceback.print_exc()
            return jsonify(updated)
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/forum/overview")
    def forum_overview():
        try:
            return jsonify(portal_service.get_forum_overview())
        except Exception as exc:
            return _json_error(exc, 500)

    @app.get("/api/forum/posts")
    def forum_posts():
        try:
            user, _ = _resolve_user(required=False)
            data = portal_service.list_forum_posts(
                category=request.args.get("category", ""),
                sort=request.args.get("sort", "latest"),
                q=request.args.get("q", ""),
                page=request.args.get("page", 1),
                page_size=request.args.get("page_size", 12),
                viewer_id=(user or {}).get("id"),
            )
            return jsonify(data)
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/forum/posts")
    def forum_post_create():
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            data = portal_service.create_forum_post(int(user["id"]), body)
            return jsonify(data)
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/forum/posts/<int:post_id>")
    def forum_post_detail(post_id: int):
        try:
            user, _ = _resolve_user(required=False)
            return jsonify(portal_service.get_forum_post(post_id, viewer_id=(user or {}).get("id")))
        except Exception as exc:
            return _json_error(exc, 404)

    @app.post("/api/forum/posts/<int:post_id>/comments")
    def forum_post_comment(post_id: int):
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.add_forum_comment(int(user["id"]), post_id, body))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/forum/comments/<int:comment_id>/vote")
    def forum_comment_vote(comment_id: int):
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            vote = body.get("vote", 0)
            return jsonify(portal_service.vote_forum_comment(int(user["id"]), comment_id, vote))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/forum/comments/<int:comment_id>/update")
    def forum_comment_update(comment_id: int):
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            return jsonify(
                portal_service.update_forum_comment(
                    int(user["id"]),
                    comment_id,
                    body,
                    is_admin=bool((user or {}).get("role") == "admin"),
                )
            )
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/forum/comments/<int:comment_id>/delete")
    def forum_comment_delete(comment_id: int):
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(
                portal_service.delete_forum_comment(
                    int(user["id"]),
                    comment_id,
                    is_admin=bool((user or {}).get("role") == "admin"),
                )
            )
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/forum/posts/<int:post_id>/report")
    def forum_post_report(post_id: int):
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.report_forum_post(int(user["id"]), post_id, body))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/forum/comments/<int:comment_id>/report")
    def forum_comment_report(comment_id: int):
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.report_forum_comment(int(user["id"]), comment_id, body))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/forum/posts/<int:post_id>/like")
    def forum_post_like(post_id: int):
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(portal_service.toggle_forum_like(int(user["id"]), post_id))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/forum/posts/<int:post_id>/favorite")
    def forum_post_favorite(post_id: int):
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(portal_service.toggle_forum_favorite(int(user["id"]), post_id))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/forum/favorites")
    def forum_favorites():
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(
                portal_service.list_user_favorite_posts(
                    int(user["id"]),
                    page=request.args.get("page", 1),
                    page_size=request.args.get("page_size", 20),
                )
            )
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/news/overview")
    def news_overview():
        try:
            return jsonify(portal_service.get_news_overview())
        except Exception as exc:
            return _json_error(exc, 500)

    @app.get("/api/news/items")
    def news_items():
        try:
            source_list = [str(x).strip() for x in request.args.getlist("sources") if str(x).strip()]
            if not source_list:
                source_list = [str(x).strip() for x in request.args.getlist("sources[]") if str(x).strip()]
            if not source_list:
                raw_sources = str(request.args.get("sources", "") or "").strip()
                if raw_sources:
                    source_list = [x.strip() for x in raw_sources.split(",") if x.strip()]
            featured_only = str(request.args.get("featured_only", "0") or "0").strip().lower() in {"1", "true", "yes", "on"}
            translate = str(request.args.get("translate", "0") or "0").strip().lower() in {"1", "true", "yes", "on"}
            target_lang = str(request.args.get("target_lang", "zh") or "zh").strip()
            return jsonify(
                portal_service.list_news_items(
                    source_name=request.args.get("source", ""),
                    source_names=source_list,
                    q=request.args.get("q", ""),
                    page=request.args.get("page", 1),
                    page_size=request.args.get("page_size", 12),
                    featured_only=featured_only,
                    translate=translate,
                    target_lang=target_lang,
                    translate_limit=request.args.get("translate_limit", 10),
                )
            )
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/news/items/<int:news_id>")
    def news_item_detail(news_id: int):
        try:
            translate = str(request.args.get("translate", "0") or "0").strip().lower() in {"1", "true", "yes", "on"}
            target_lang = str(request.args.get("target_lang", "zh") or "zh").strip()
            return jsonify(portal_service.get_news_item(news_id, translate=translate, target_lang=target_lang))
        except Exception as exc:
            return _json_error(exc, 404)

    @app.get("/api/news/items/<int:news_id>/comments")
    def news_item_comments(news_id: int):
        try:
            return jsonify(
                portal_service.list_news_comments(
                    news_id,
                    page=request.args.get("page", 1),
                    page_size=request.args.get("page_size", 20),
                )
            )
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/news/items/<int:news_id>/comments")
    def news_item_comment_create(news_id: int):
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.add_news_comment(int(user["id"]), news_id, body))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/news/refresh")
    def news_refresh():
        try:
            _resolve_user(required=True, admin=True)
            body = request.get_json(silent=True) or {}
            limit = body.get("limit_per_source", 10)
            return jsonify(portal_service.refresh_news_with_record(limit_per_source=limit, trigger="manual"))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/users/<int:user_id>/profile")
    def user_profile_public(user_id: int):
        try:
            return jsonify(portal_service.get_public_user_profile(user_id))
        except Exception as exc:
            return _json_error(exc, 404)

    @app.get("/api/mail/inbox")
    def mail_inbox():
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(
                portal_service.list_internal_messages(
                    int(user["id"]),
                    box="inbox",
                    page=request.args.get("page", 1),
                    page_size=request.args.get("page_size", 20),
                )
            )
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/mail/sent")
    def mail_sent():
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(
                portal_service.list_internal_messages(
                    int(user["id"]),
                    box="sent",
                    page=request.args.get("page", 1),
                    page_size=request.args.get("page_size", 20),
                )
            )
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/mail/send")
    def mail_send():
        try:
            user, _ = _resolve_user(required=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.send_internal_message(int(user["id"]), body))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/mail/<int:message_id>/read")
    def mail_mark_read(message_id: int):
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(portal_service.mark_internal_message_read(int(user["id"]), message_id))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/mail/read_all")
    def mail_mark_all_read():
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(portal_service.mark_all_internal_messages_read(int(user["id"])))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/notifications/summary")
    def notification_summary():
        try:
            user, _ = _resolve_user(required=True)
            return jsonify(portal_service.get_notification_summary(int(user["id"])))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/admin/overview")
    def admin_overview():
        try:
            _resolve_user(required=True, admin=True)
            return jsonify(portal_service.get_admin_overview())
        except Exception as exc:
            return _json_error(exc, 403)

    @app.post("/api/admin/posts/<int:post_id>/update")
    def admin_post_update(post_id: int):
        try:
            _resolve_user(required=True, admin=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.update_post_admin(post_id, body))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/admin/users/<int:user_id>/update")
    def admin_user_update(user_id: int):
        try:
            _resolve_user(required=True, admin=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.update_user_admin(user_id, body))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/admin/news/<int:news_id>/update")
    def admin_news_update(news_id: int):
        try:
            _resolve_user(required=True, admin=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.update_news_admin(news_id, body))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/admin/news/refresh-config")
    def admin_news_refresh_config():
        try:
            _resolve_user(required=True, admin=True)
            return jsonify(portal_service.get_news_refresh_config())
        except Exception as exc:
            return _json_error(exc, 403)

    @app.post("/api/admin/news/refresh-config")
    def admin_news_refresh_config_update():
        try:
            _resolve_user(required=True, admin=True)
            body = request.get_json(silent=True) or {}
            return jsonify(portal_service.update_news_refresh_config(body, updated_by="admin"))
        except Exception as exc:
            return _json_error(exc, 400)

    @app.get("/api/admin/datasets/status")
    def admin_dataset_status():
        try:
            _resolve_user(required=True, admin=True)
            items = [_dataset_status_item(item) for item in _build_dataset_targets().values()]
            items.sort(key=lambda x: (0 if x.get("exists") else 1, str(x.get("label", ""))))
            return jsonify({"success": True, "items": items})
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/admin/datasets/reload")
    def admin_dataset_reload():
        try:
            _resolve_user(required=True, admin=True)
            if content_service is None or not hasattr(content_service, "reload_data"):
                raise RuntimeError("dataset_reload_not_supported")
            result = content_service.reload_data()
            return jsonify({"success": True, "result": result})
        except Exception as exc:
            return _json_error(exc, 400)

    @app.post("/api/admin/datasets/upload")
    def admin_dataset_upload():
        try:
            _resolve_user(required=True, admin=True)
            targets = _build_dataset_targets()
            target_key = str(request.form.get("target_key", "") or "").strip()
            if not target_key:
                raise ValueError("missing_target_key")
            target_meta = targets.get(target_key)
            if not target_meta:
                raise ValueError("invalid_target_key")

            upload = request.files.get("file")
            if upload is None or not str(upload.filename or "").strip():
                raise ValueError("missing_upload_file")

            target_path = str(target_meta.get("path", "") or "")
            target_dir = os.path.dirname(target_path)
            if not target_path or not target_dir:
                raise ValueError("invalid_target_path")
            os.makedirs(target_dir, exist_ok=True)

            safe_name = secure_filename(str(upload.filename or "").strip()) or "dataset_upload"
            incoming_ext = os.path.splitext(safe_name)[1].lower()
            target_ext = os.path.splitext(target_path)[1].lower()
            if target_ext and incoming_ext and target_ext != incoming_ext:
                raise ValueError(f"file_ext_mismatch_expected_{target_ext}")
            if incoming_ext and incoming_ext not in {".csv", ".json", ".txt"}:
                raise ValueError("unsupported_file_ext")

            tmp_name = f".uploading_{target_key}_{secrets.token_hex(6)}{target_ext or incoming_ext}"
            tmp_path = os.path.join(target_dir, tmp_name)
            try:
                upload.save(tmp_path)
                if not os.path.isfile(tmp_path) or os.path.getsize(tmp_path) <= 0:
                    raise ValueError("empty_upload_file")
                os.replace(tmp_path, target_path)
            finally:
                if os.path.isfile(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except Exception:
                        pass

            do_reload = str(request.form.get("reload", "1") or "1").strip().lower() in {"1", "true", "yes", "on"}
            reload_result: Dict[str, Any] = {}
            if do_reload:
                if content_service is None or not hasattr(content_service, "reload_data"):
                    raise RuntimeError("dataset_reload_not_supported")
                reload_result = content_service.reload_data()

            return jsonify(
                {
                    "success": True,
                    "target": _dataset_status_item(target_meta),
                    "reloaded": bool(do_reload),
                    "reload_result": reload_result,
                }
            )
        except Exception as exc:
            return _json_error(exc, 400)
