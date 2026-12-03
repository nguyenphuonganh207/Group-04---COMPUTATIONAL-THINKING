"""Firebase Admin SDK helper for verifying Google Sign-In ID tokens."""
from __future__ import annotations

import json
from typing import Any

from fastapi import HTTPException, status

from .config import settings

_firebase_app = None


def _get_firebase_auth():
    global _firebase_app
    try:
        import firebase_admin
        from firebase_admin import auth as fb_auth
        from firebase_admin import credentials
    except ImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="firebase-admin is not installed on the server.",
        ) from exc

    if _firebase_app is None:
        if firebase_admin._apps:
            _firebase_app = firebase_admin.get_app()
        elif settings.firebase_credentials_json:
            cred_info = json.loads(settings.firebase_credentials_json)
            _firebase_app = firebase_admin.initialize_app(credentials.Certificate(cred_info))
        elif settings.firebase_credentials_path:
            _firebase_app = firebase_admin.initialize_app(
                credentials.Certificate(settings.firebase_credentials_path)
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Firebase Auth is not configured. Set FIREBASE_CREDENTIALS_PATH "
                    "or FIREBASE_CREDENTIALS_JSON in backend/.env."
                ),
            )
    return fb_auth


def verify_firebase_id_token(id_token: str) -> dict[str, Any]:
    """Verify a Firebase ID token and return decoded claims (uid, email, name, picture, ...)."""
    fb_auth = _get_firebase_auth()
    try:
        decoded = fb_auth.verify_id_token(id_token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Firebase ID token.",
        ) from exc

    if not decoded.get("email"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google account does not expose an email address.",
        )
    return decoded
