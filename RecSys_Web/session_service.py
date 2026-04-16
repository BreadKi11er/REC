from __future__ import annotations

import json
import os
import secrets
from datetime import datetime, timezone
from typing import Any, Dict


class SessionService:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.session_dir = os.path.join(base_dir, "saved_sessions")
        os.makedirs(self.session_dir, exist_ok=True)

    def _session_path(self, session_id: str) -> str:
        safe_id = "".join(ch for ch in session_id if ch.isalnum() or ch in {"-", "_"})
        return os.path.join(self.session_dir, f"{safe_id}.json")

    def save_session(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        session_id = secrets.token_urlsafe(8)
        data = {
            "session_id": session_id,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }
        path = self._session_path(session_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return data

    def load_session(self, session_id: str) -> Dict[str, Any]:
        path = self._session_path(session_id)
        if not os.path.exists(path):
            raise FileNotFoundError("session_not_found")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
