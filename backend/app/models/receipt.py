"""Receipt, ReceiptPayload, and ReceiptItem entities (PIPELINE & OCR-EXTRACTION)."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, CreatedAtMixin, JSONBType, TimestampMixin

if TYPE_CHECKING:
    from .learning import CorrectionLog, GroundTruthSnapshot
    from .user import User


class Receipt(TimestampMixin, Base):
    __tablename__ = "receipts"
    __table_args__ = (
        CheckConstraint(
            "validation_status IN ('OK', 'NEEDS_REVIEW', 'REJECTED')",
            name="ck_receipts_validation_status",
        ),
        CheckConstraint(
            "guardrail_score >= 0 AND guardrail_score <= 8",
            name="ck_receipts_guardrail_score",
        ),
        CheckConstraint("edit_count >= 0", name="ck_receipts_edit_count_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    external_ref: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    store: Mapped[str | None] = mapped_column(String(255), nullable=True)
    receipt_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    date_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    date_ambiguous: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="MYR", nullable=False)
    primary_category: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)

    # Monetary totals stored in smallest currency unit (cents)
    subtotal_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tax_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    discount_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rounding_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extracted_total_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    calculated_total_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_candidates: Mapped[list[int]] = mapped_column(JSONBType, default=list, nullable=False)

    # Guardrail & validation metadata
    guardrail_is_receipt: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    guardrail_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    guardrail_reasons: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    validation_status: Mapped[str] = mapped_column(
        String(20), default="NEEDS_REVIEW", nullable=False, index=True
    )

    # Persistence & edit tracking
    save_mode: Mapped[str] = mapped_column(String(20), default="auto", nullable=False)
    is_user_edited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    edit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    warnings: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    pipeline_version: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Relationships
    user: Mapped[User] = relationship("User", back_populates="receipts")
    payload: Mapped[ReceiptPayload | None] = relationship(
        "ReceiptPayload",
        back_populates="receipt",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    items: Mapped[list[ReceiptItem]] = relationship(
        "ReceiptItem",
        back_populates="receipt",
        order_by="ReceiptItem.item_index",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    ground_truth_snapshots: Mapped[list[GroundTruthSnapshot]] = relationship(
        "GroundTruthSnapshot",
        back_populates="receipt",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    correction_logs: Mapped[list[CorrectionLog]] = relationship(
        "CorrectionLog",
        back_populates="receipt",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ReceiptPayload(CreatedAtMixin, Base):
    """1-to-1 heavy raw OCR payload separated from receipts for fast list queries."""

    __tablename__ = "receipt_payloads"

    receipt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("receipts.id", ondelete="CASCADE"),
        primary_key=True,
    )
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    semantic_lines: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONBType, nullable=True)
    ocr_boxes: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONBType, nullable=True)

    receipt: Mapped[Receipt] = relationship("Receipt", back_populates="payload")


class ReceiptItem(TimestampMixin, Base):
    __tablename__ = "receipt_items"
    __table_args__ = (
        UniqueConstraint("receipt_id", "item_index", name="uq_receipt_items_receipt_index"),
        CheckConstraint(
            "confidence >= 0.0 AND confidence <= 1.0",
            name="ck_receipt_items_confidence_range",
        ),
        CheckConstraint("item_index >= 0", name="ck_receipt_items_index_non_negative"),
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
    item_index: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    quantity: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    unit_price_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    line_total_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    predicted_category: Mapped[str | None] = mapped_column(String(16), nullable=True)
    manual_category: Mapped[str | None] = mapped_column(String(16), nullable=True)
    final_category: Mapped[str] = mapped_column(String(16), default="Other", nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    method: Mapped[str | None] = mapped_column(String(32), nullable=True)
    was_edited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_box_ids: Mapped[list[int] | None] = mapped_column(JSONBType, nullable=True)

    receipt: Mapped[Receipt] = relationship("Receipt", back_populates="items")
