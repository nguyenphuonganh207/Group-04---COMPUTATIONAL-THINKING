import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env without overriding explicit process environment variables (e.g. pytest / Docker)
_BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(_BACKEND_DIR / ".env", override=False)


def _flag(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes"}


def _normalize_database_url(raw: str) -> str:
    url = raw.strip()
    if not url:
        return ""
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    if "supabase.com" in url and "sslmode=" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}sslmode=require"
    return url


def _default_app_data_dir() -> Path:
    raw = os.getenv("APP_DATA_DIR", "").strip()
    return Path(raw) if raw else (ROOT_DIR / "output" / "app_data")


@dataclass(frozen=True)
class Settings:
    # Dev-only fallback. Always set SECRET_KEY outside local development.
    secret_key: str = os.getenv("SECRET_KEY", "dev-only-secret-change-me-in-production-0123456789")
    algorithm: str = "HS256"
    access_token_minutes: int = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
    demo_mode: bool = field(default_factory=lambda: _flag("DEMO_MODE", "true"))
    cors_origins: list[str] = field(
        default_factory=lambda: [
            o.strip()
            for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
            if o.strip()
        ]
    )
    database_url: str = field(
        default_factory=lambda: _normalize_database_url(os.getenv("DATABASE_URL", ""))
    )
    app_data_dir: Path = field(default_factory=_default_app_data_dir)
    google_client_id: str = field(
        default_factory=lambda: os.getenv("GOOGLE_CLIENT_ID", "").strip()
    )


def get_app_data_dir() -> Path:
    """Resolve APP_DATA_DIR dynamically so tests/env overrides take effect cleanly."""
    raw = os.getenv("APP_DATA_DIR", "").strip()
    return Path(raw) if raw else settings.app_data_dir


def get_google_client_id() -> str:
    """Resolve GOOGLE_CLIENT_ID dynamically so tests/env overrides take effect cleanly."""
    env_val = os.getenv("GOOGLE_CLIENT_ID")
    if env_val is not None:
        return env_val.strip()
    return settings.google_client_id


settings = Settings()

