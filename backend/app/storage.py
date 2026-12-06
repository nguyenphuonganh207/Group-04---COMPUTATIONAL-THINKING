"""Atomic JSON persistence helpers backed by APP_DATA_DIR (BE-02)."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .config import get_app_data_dir

WORKSPACE_STATE_FILE = "workspace_state.json"
USERS_STATE_FILE = "users.json"


def _ensure_dir() -> Path:
    data_dir = get_app_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def load_workspace_state() -> dict[str, Any] | None:
    """Load persisted workspace state from APP_DATA_DIR, or None if not initialized."""
    return _read_json(get_app_data_dir() / WORKSPACE_STATE_FILE)


def save_workspace_state(state: dict[str, Any]) -> Path:
    """Atomically write workspace state (records, budgets, manual labels, learned rules)."""
    target = _ensure_dir() / WORKSPACE_STATE_FILE
    _atomic_write_json(target, state)
    return target


def load_users_state() -> dict[str, dict[str, Any]]:
    """Load persisted OAuth/app users from APP_DATA_DIR."""
    data = _read_json(get_app_data_dir() / USERS_STATE_FILE)
    if not data or not isinstance(data.get("users"), dict):
        return {}
    return data["users"]


def save_users_state(users: dict[str, dict[str, Any]]) -> Path:
    """Atomically write persisted users to APP_DATA_DIR."""
    target = _ensure_dir() / USERS_STATE_FILE
    _atomic_write_json(target, {"users": users})
    return target
