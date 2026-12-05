from __future__ import annotations

from collections.abc import Generator
import uuid

from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .config import settings
from .models import Base, Category, DEFAULT_CATEGORIES, User
from .security import hash_password

DEMO_USER_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")
DEMO_EMAIL = "alex.morgan@example.com"

DB_URL = settings.database_url or "sqlite:///./smart_receipt_dev.db"


def _build_engine():
    if DB_URL.startswith("sqlite"):
        kwargs: dict = {"connect_args": {"check_same_thread": False}}
        if DB_URL in ("sqlite://", "sqlite:///:memory:"):
            kwargs["poolclass"] = StaticPool
        sqlite_engine = create_engine(DB_URL, **kwargs)

        @event.listens_for(sqlite_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return sqlite_engine
    return create_engine(
        DB_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )

engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

def _ensure_existing_users_columns() -> None:
    """Safely add new columns to an existing `users` table (e.g. Supabase) before querying."""
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    cols = {c["name"] for c in inspector.get_columns("users")}
    indexes = {i["name"] for i in inspector.get_indexes("users")}
    with engine.begin() as conn:
        if "google_sub" not in cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN google_sub VARCHAR(128)"))
            if "firebase_uid" in cols:
                conn.execute(
                    text(
                        "UPDATE users SET google_sub = firebase_uid "
                        "WHERE google_sub IS NULL AND firebase_uid IS NOT NULL"
                    )
                )
        if "ix_users_google_sub" not in indexes:
            conn.execute(
                text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_google_sub ON users (google_sub)")
            )


def _seed_default_categories(db: Session) -> None:
    existing_codes = set(db.scalars(select(Category.code)).all())
    added = False
    for row in DEFAULT_CATEGORIES:
        if row["code"] not in existing_codes:
            db.add(Category(**row))
            added = True
    if added:
        db.commit()


def init_db() -> None:
    _ensure_existing_users_columns()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        _seed_default_categories(db)
        if settings.demo_mode:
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
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
