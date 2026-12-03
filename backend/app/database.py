from __future__ import annotations

from collections.abc import Generator
import uuid

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .config import settings
from .models import Base, User
from .security import hash_password

DEMO_USER_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")
DEMO_EMAIL = "alex.morgan@example.com"

DB_URL = settings.database_url or "sqlite:///./smart_receipt_dev.db"


def _build_engine():
    if DB_URL.startswith("sqlite"):
        kwargs: dict = {"connect_args": {"check_same_thread": False}}
        if DB_URL in ("sqlite://", "sqlite:///:memory:"):
            kwargs["poolclass"] = StaticPool
        return create_engine(DB_URL, **kwargs)
    return create_engine(
        DB_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db() -> None:
    """Create tables (Phase 1: `users`) if missing and seed the demo account when DEMO_MODE=true."""
    Base.metadata.create_all(bind=engine)
    if settings.demo_mode:
        with SessionLocal() as db:
            existing = db.scalar(select(User).where(User.email == DEMO_EMAIL))
            if existing is None:
                db.add(
                    User(
                        id=DEMO_USER_ID,
                        email=DEMO_EMAIL,
                        name="Alex Morgan",
                        password_hash=hash_password("demopassword"),
                        auth_provider="local",
                        email_verified=True,
                        is_demo=True,
                    )
                )
                db.commit()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a DB session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
