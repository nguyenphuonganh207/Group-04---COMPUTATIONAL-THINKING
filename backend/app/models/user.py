"""User entity (Core: USER & BUDGET)."""
from __future__ import annotations

from typing import TYPE_CHECKING
import uuid

from sqlalchemy import Boolean, CheckConstraint, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin

if TYPE_CHECKING:
    from .budget import Budget
    from .learning import GroundTruthSnapshot, LearnedRule
    from .receipt import Receipt


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "auth_provider IN ('local', 'google', 'both')",
            name="ck_users_auth_provider",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)

    auth_provider: Mapped[str] = mapped_column(String(16), default="local", nullable=False)
    google_sub: Mapped[str | None] = mapped_column(
        String(128), unique=True, nullable=True, index=True
    )

    # Local auth (NULL for pure Google users)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships (1-to-many)
    receipts: Mapped[list[Receipt]] = relationship(
        "Receipt",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    budgets: Mapped[list[Budget]] = relationship(
        "Budget",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    learned_rules: Mapped[list[LearnedRule]] = relationship(
        "LearnedRule",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    ground_truth_snapshots: Mapped[list[GroundTruthSnapshot]] = relationship(
        "GroundTruthSnapshot",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
