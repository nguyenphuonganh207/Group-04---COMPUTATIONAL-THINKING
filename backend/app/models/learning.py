"""Self-learning and feedback entities: LearnedRule, GroundTruthSnapshot, CorrectionLog."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, CreatedAtMixin, JSONBType, TimestampMixin

if TYPE_CHECKING:
    from .receipt import Receipt
    from .user import User


class LearnedRule(TimestampMixin, Base):
    __tablename__ = "learned_rules"
    __table_args__ = (
        CheckConstraint("scope IN ('user', 'global')", name="ck_learned_rules_scope"),
        CheckConstraint(
            "confidence >= 0.0 AND confidence <= 1.0",
            name="ck_learned_rules_confidence_range",
        ),
        CheckConstraint("support_count >= 0", name="ck_learned_rules_support_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    # Nullable when scope == 'global'; linked to users.id for user-scoped rules
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    scope: Mapped[str] = mapped_column(String(16), default="user", nullable=False, index=True)
    rule_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    pattern_key: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    target_value: Mapped[str] = mapped_column(String(64), nullable=False)
    spatial_hint: Mapped[dict[str, Any] | None] = mapped_column(JSONBType, nullable=True)
    support_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped[User | None] = relationship("User", back_populates="learned_rules")


class GroundTruthSnapshot(CreatedAtMixin, Base):
    __tablename__ = "ground_truth_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    receipt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("receipts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    trigger_event: Mapped[str] = mapped_column(String(32), nullable=False)
    extracted_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False)
    corrected_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONBType, nullable=False)
    edited_fields: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)

    receipt: Mapped[Receipt] = relationship("Receipt", back_populates="ground_truth_snapshots")
    user: Mapped[User] = relationship("User", back_populates="ground_truth_snapshots")
    correction_logs: Mapped[list[CorrectionLog]] = relationship(
        "CorrectionLog",
        back_populates="gt_snapshot",
    )


class CorrectionLog(CreatedAtMixin, Base):
    __tablename__ = "correction_logs"
    __table_args__ = (
        CheckConstraint(
            "from_confidence IS NULL OR (from_confidence >= 0.0 AND from_confidence <= 1.0)",
            name="ck_correction_logs_from_confidence_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    receipt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("receipts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    gt_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("ground_truth_snapshots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    item_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    box_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    field_name: Mapped[str] = mapped_column(String(64), nullable=False)
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    from_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    triggered_rule_update: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    receipt: Mapped[Receipt] = relationship("Receipt", back_populates="correction_logs")
    gt_snapshot: Mapped[GroundTruthSnapshot | None] = relationship(
        "GroundTruthSnapshot",
        back_populates="correction_logs",
    )
