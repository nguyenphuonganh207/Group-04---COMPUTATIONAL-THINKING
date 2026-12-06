"""Update users with google_sub and create full Smart Receipt ERD tables.

Revision ID: 0001_smart_receipt_erd
Revises:
Create Date: 2026-12-05
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_smart_receipt_erd"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONBType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def _table_exists(inspector: sa.Inspector, table_name: str) -> bool:
    return table_name in inspector.get_table_names()


def _column_names(inspector: sa.Inspector, table_name: str) -> set[str]:
    return {col["name"] for col in inspector.get_columns(table_name)}


def _index_names(inspector: sa.Inspector, table_name: str) -> set[str]:
    return {idx["name"] for idx in inspector.get_indexes(table_name)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # 1. users (already exists on Supabase -> alter safely; create if fresh DB)
    if not _table_exists(inspector, "users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("auth_provider", sa.String(length=16), nullable=False, server_default="local"),
            sa.Column("google_sub", sa.String(length=128), nullable=True),
            sa.Column("password_hash", sa.String(length=255), nullable=True),
            sa.Column("avatar_url", sa.Text(), nullable=True),
            sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint(
                "auth_provider IN ('local', 'google', 'both')",
                name="ck_users_auth_provider",
            ),
        )
        op.create_index("ix_users_email", "users", ["email"], unique=True)
        op.create_index("ix_users_google_sub", "users", ["google_sub"], unique=True)
    else:
        user_cols = _column_names(inspector, "users")
        if "google_sub" not in user_cols:
            op.add_column("users", sa.Column("google_sub", sa.String(length=128), nullable=True))
            # Backfill from legacy firebase_uid column if it still exists on Supabase
            if "firebase_uid" in user_cols:
                op.execute(
                    sa.text(
                        "UPDATE users SET google_sub = firebase_uid "
                        "WHERE google_sub IS NULL AND firebase_uid IS NOT NULL"
                    )
                )
        user_indexes = _index_names(inspector, "users")
        if "ix_users_google_sub" not in user_indexes:
            op.create_index("ix_users_google_sub", "users", ["google_sub"], unique=True)

    # 2. budgets
    if not _table_exists(inspector, "budgets"):
        op.create_table(
            "budgets",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "user_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("category_code", sa.String(length=32), nullable=False),
            sa.Column("limit_cents", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("user_id", "category_code", name="uq_budgets_user_category"),
            sa.CheckConstraint("limit_cents >= 0", name="ck_budgets_limit_non_negative"),
        )
        op.create_index("ix_budgets_user_id", "budgets", ["user_id"])

    # 3. learned_rules
    if not _table_exists(inspector, "learned_rules"):
        op.create_table(
            "learned_rules",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "user_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("scope", sa.String(length=16), nullable=False, server_default="user"),
            sa.Column("rule_type", sa.String(length=32), nullable=False),
            sa.Column("pattern_key", sa.String(length=255), nullable=False),
            sa.Column("target_value", sa.String(length=64), nullable=False),
            sa.Column("spatial_hint", JSONBType, nullable=True),
            sa.Column("support_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint("scope IN ('user', 'global')", name="ck_learned_rules_scope"),
            sa.CheckConstraint(
                "confidence >= 0.0 AND confidence <= 1.0",
                name="ck_learned_rules_confidence_range",
            ),
            sa.CheckConstraint("support_count >= 0", name="ck_learned_rules_support_non_negative"),
        )
        op.create_index("ix_learned_rules_user_id", "learned_rules", ["user_id"])
        op.create_index("ix_learned_rules_scope", "learned_rules", ["scope"])
        op.create_index("ix_learned_rules_rule_type", "learned_rules", ["rule_type"])
        op.create_index("ix_learned_rules_pattern_key", "learned_rules", ["pattern_key"])

    # 4. receipts
    if not _table_exists(inspector, "receipts"):
        op.create_table(
            "receipts",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "user_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("external_ref", sa.String(length=128), nullable=True),
            sa.Column("store", sa.String(length=255), nullable=True),
            sa.Column("receipt_date", sa.Date(), nullable=True),
            sa.Column("date_raw", sa.String(length=64), nullable=True),
            sa.Column("date_ambiguous", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("currency", sa.String(length=8), nullable=False, server_default="MYR"),
            sa.Column("primary_category", sa.String(length=16), nullable=True),
            sa.Column("subtotal_cents", sa.Integer(), nullable=True),
            sa.Column("tax_cents", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("discount_cents", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("rounding_cents", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("extracted_total_cents", sa.Integer(), nullable=True),
            sa.Column("calculated_total_cents", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_candidates", JSONBType, nullable=False, server_default="[]"),
            sa.Column("guardrail_is_receipt", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("guardrail_score", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("guardrail_reasons", JSONBType, nullable=False, server_default="[]"),
            sa.Column("validation_status", sa.String(length=20), nullable=False, server_default="NEEDS_REVIEW"),
            sa.Column("save_mode", sa.String(length=20), nullable=False, server_default="auto"),
            sa.Column("is_user_edited", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("edit_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("warnings", JSONBType, nullable=False, server_default="[]"),
            sa.Column("pipeline_version", sa.String(length=32), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint(
                "validation_status IN ('OK', 'NEEDS_REVIEW', 'REJECTED')",
                name="ck_receipts_validation_status",
            ),
            sa.CheckConstraint(
                "guardrail_score >= 0 AND guardrail_score <= 8",
                name="ck_receipts_guardrail_score",
            ),
            sa.CheckConstraint("edit_count >= 0", name="ck_receipts_edit_count_non_negative"),
        )
        op.create_index("ix_receipts_user_id", "receipts", ["user_id"])
        op.create_index("ix_receipts_external_ref", "receipts", ["external_ref"])
        op.create_index("ix_receipts_receipt_date", "receipts", ["receipt_date"])
        op.create_index("ix_receipts_primary_category", "receipts", ["primary_category"])
        op.create_index("ix_receipts_validation_status", "receipts", ["validation_status"])

    # 5. receipt_payloads (1-to-1 with receipts)
    if not _table_exists(inspector, "receipt_payloads"):
        op.create_table(
            "receipt_payloads",
            sa.Column(
                "receipt_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("receipts.id", ondelete="CASCADE"),
                primary_key=True,
                nullable=False,
            ),
            sa.Column("raw_text", sa.Text(), nullable=True),
            sa.Column("semantic_lines", JSONBType, nullable=True),
            sa.Column("ocr_boxes", JSONBType, nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. receipt_items
    if not _table_exists(inspector, "receipt_items"):
        op.create_table(
            "receipt_items",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "receipt_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("receipts.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("item_index", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("normalized_name", sa.String(length=255), nullable=True),
            sa.Column("quantity", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("unit_price_cents", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("line_total_cents", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("predicted_category", sa.String(length=16), nullable=True),
            sa.Column("manual_category", sa.String(length=16), nullable=True),
            sa.Column("final_category", sa.String(length=16), nullable=False, server_default="Other"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("method", sa.String(length=32), nullable=True),
            sa.Column("was_edited", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("source_box_ids", JSONBType, nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("receipt_id", "item_index", name="uq_receipt_items_receipt_index"),
            sa.CheckConstraint(
                "confidence >= 0.0 AND confidence <= 1.0",
                name="ck_receipt_items_confidence_range",
            ),
            sa.CheckConstraint("item_index >= 0", name="ck_receipt_items_index_non_negative"),
        )
        op.create_index("ix_receipt_items_receipt_id", "receipt_items", ["receipt_id"])
        op.create_index("ix_receipt_items_final_category", "receipt_items", ["final_category"])

    # 7. ground_truth_snapshots
    if not _table_exists(inspector, "ground_truth_snapshots"):
        op.create_table(
            "ground_truth_snapshots",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "receipt_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("receipts.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "user_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("trigger_event", sa.String(length=32), nullable=False),
            sa.Column("extracted_snapshot", JSONBType, nullable=False),
            sa.Column("corrected_snapshot", JSONBType, nullable=False),
            sa.Column("edited_fields", JSONBType, nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_ground_truth_snapshots_receipt_id", "ground_truth_snapshots", ["receipt_id"])
        op.create_index("ix_ground_truth_snapshots_user_id", "ground_truth_snapshots", ["user_id"])

    # 8. correction_logs
    if not _table_exists(inspector, "correction_logs"):
        op.create_table(
            "correction_logs",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "receipt_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("receipts.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "gt_snapshot_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey("ground_truth_snapshots.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("target_type", sa.String(length=32), nullable=False),
            sa.Column("item_index", sa.Integer(), nullable=True),
            sa.Column("box_index", sa.Integer(), nullable=True),
            sa.Column("field_name", sa.String(length=64), nullable=False),
            sa.Column("old_value", sa.Text(), nullable=True),
            sa.Column("new_value", sa.Text(), nullable=True),
            sa.Column("from_confidence", sa.Float(), nullable=True),
            sa.Column("triggered_rule_update", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint(
                "from_confidence IS NULL OR (from_confidence >= 0.0 AND from_confidence <= 1.0)",
                name="ck_correction_logs_from_confidence_range",
            ),
        )
        op.create_index("ix_correction_logs_receipt_id", "correction_logs", ["receipt_id"])
        op.create_index("ix_correction_logs_gt_snapshot_id", "correction_logs", ["gt_snapshot_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    for table_name in (
        "correction_logs",
        "ground_truth_snapshots",
        "receipt_items",
        "receipt_payloads",
        "receipts",
        "learned_rules",
        "budgets",
    ):
        if _table_exists(inspector, table_name):
            op.drop_table(table_name)

    if _table_exists(inspector, "users"):
        user_indexes = _index_names(inspector, "users")
        if "ix_users_google_sub" in user_indexes:
            op.drop_index("ix_users_google_sub", table_name="users")
        user_cols = _column_names(inspector, "users")
        if "google_sub" in user_cols:
            op.drop_column("users", "google_sub")
