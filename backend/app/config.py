import os
from dataclasses import dataclass, field


def _flag(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes"}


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
            for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
            if o.strip()
        ]
    )


settings = Settings()
