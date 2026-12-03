"""Direct Google Identity Services / OAuth 2.0 ID Token verification (no Firebase).

Verifies Google ID tokens (`credential`) returned by Google Identity Services on the
frontend using Google's official `tokeninfo` endpoint with Python stdlib `urllib`,
keeping backend dependencies minimal and Docker-friendly.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

GOOGLE_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
VALID_GOOGLE_ISSUERS = frozenset({"accounts.google.com", "https://accounts.google.com"})


class GoogleAuthError(Exception):
    """Raised when a Google ID token cannot be verified or fails claim checks."""

    def __init__(self, message: str, *, status_code: int = 401) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class GoogleIdentity:
    sub: str
    email: str
    name: str
    picture: str | None = None
    email_verified: bool = True


def _fetch_tokeninfo(credential: str, timeout: float = 5.0) -> dict:
    query = urllib.parse.urlencode({"id_token": credential})
    url = f"{GOOGLE_TOKENINFO_URL}?{query}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        raise GoogleAuthError("Invalid or expired Google credential.", status_code=401) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GoogleAuthError(
            "Unable to reach Google token verification service.", status_code=503
        ) from exc
    except json.JSONDecodeError as exc:
        raise GoogleAuthError("Malformed response from Google token verification.", status_code=502) from exc


def verify_google_id_token(
    credential: str,
    expected_client_id: str,
    *,
    timeout: float = 5.0,
) -> GoogleIdentity:
    """Validate a Google ID token and return the verified Google user identity."""
    token = credential.strip()
    if not token:
        raise GoogleAuthError("Missing Google credential.", status_code=400)
    if not expected_client_id:
        raise GoogleAuthError(
            "Google Sign-In is not configured on the server (missing GOOGLE_CLIENT_ID).",
            status_code=503,
        )

    payload = _fetch_tokeninfo(token, timeout=timeout)

    aud = str(payload.get("aud") or "").strip()
    if aud != expected_client_id:
        raise GoogleAuthError("Google token audience does not match this application.", status_code=401)

    iss = str(payload.get("iss") or "").strip()
    if iss and iss not in VALID_GOOGLE_ISSUERS:
        raise GoogleAuthError("Google token issuer is not trusted.", status_code=401)

    exp_raw = payload.get("exp")
    if exp_raw is not None:
        try:
            if int(exp_raw) <= int(time.time()):
                raise GoogleAuthError("Google token has expired.", status_code=401)
        except ValueError as exc:
            raise GoogleAuthError("Google token has an invalid expiration claim.", status_code=401) from exc

    verified_raw = payload.get("email_verified")
    email_verified = (
        verified_raw is True
        or str(verified_raw).strip().lower() in {"true", "1", "yes"}
    )
    if not email_verified:
        raise GoogleAuthError("Google account email is not verified.", status_code=401)

    sub = str(payload.get("sub") or "").strip()
    email = str(payload.get("email") or "").strip().lower()
    if not sub or not email:
        raise GoogleAuthError("Google token is missing required user claims.", status_code=401)

    name = str(payload.get("name") or "").strip() or email.split("@", 1)[0]
    picture_val = payload.get("picture")
    picture = str(picture_val).strip() if isinstance(picture_val, str) and picture_val.strip() else None

    return GoogleIdentity(
        sub=sub,
        email=email,
        name=name,
        picture=picture,
        email_verified=True,
    )
