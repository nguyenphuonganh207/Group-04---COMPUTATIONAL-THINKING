"""Tests for the full 8-table Smart Receipt ERD ORM models and relationships."""
from __future__ import annotations

from datetime import date
import uuid

import pytest
from sqlalchemy import create_engine, event, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.models import (
    Base,
    Budget,
    CorrectionLog,
    GroundTruthSnapshot,
    LearnedRule,
    Receipt,
    ReceiptItem,
    ReceiptPayload,
    User,
)


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _record):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with SessionFactory() as session:
        yield session


def test_all_eight_erd_tables_registered():
    expected = {
        "users",
        "budgets",
        "learned_rules",
        "receipts",
        "receipt_payloads",
        "receipt_items",
        "ground_truth_snapshots",
        "correction_logs",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))


def test_full_erd_graph_and_relationships(db_session: Session):
    user = User(
        email="erd.tester@example.com",
        name="ERD Tester",
        auth_provider="google",
        google_sub="google-sub-erd-123",
        email_verified=True,
    )
    db_session.add(user)
    db_session.flush()

    budget = Budget(user_id=user.id, category_code="01", limit_cents=30000)
    rule = LearnedRule(
        user_id=user.id,
        scope="user",
        rule_type="item_category",
        pattern_key="PANADOL ACTIFAST",
        target_value="06",
        spatial_hint={"region": "BODY"},
        support_count=3,
        confidence=0.95,
    )
    receipt = Receipt(
        user_id=user.id,
        external_ref="X51005442361",
        store="F&P PHARMACY",
        receipt_date=date(2018, 4, 3),
        date_raw="03/04/18",
        date_ambiguous=True,
        currency="MYR",
        primary_category="06",
        subtotal_cents=3260,
        tax_cents=0,
        discount_cents=0,
        rounding_cents=0,
        extracted_total_cents=3260,
        calculated_total_cents=3260,
        total_candidates=[3260],
        guardrail_is_receipt=True,
        guardrail_score=7,
        guardrail_reasons=[],
        validation_status="OK",
        save_mode="auto",
        warnings=["Date 03/04/18 is ambiguous"],
        pipeline_version="v1.0",
    )
    db_session.add_all([budget, rule, receipt])
    db_session.flush()

    payload = ReceiptPayload(
        receipt_id=receipt.id,
        raw_text="F&P PHARMACY\nPANADOL ACTIFAST 25.00",
        semantic_lines=[{"text": "F&P PHARMACY", "region": "HEADER"}],
        ocr_boxes=[{"id": 0, "bbox": [10, 20, 100, 40]}],
    )
    item = ReceiptItem(
        receipt_id=receipt.id,
        item_index=0,
        name="PANADOL ACTIFAST 10S",
        normalized_name="panadol actifast 10s",
        quantity=2.0,
        unit_price_cents=1250,
        line_total_cents=2500,
        predicted_category="Other",
        manual_category="06",
        final_category="06",
        confidence=1.0,
        method="manual",
        was_edited=True,
        source_box_ids=[1, 2],
    )
    snapshot = GroundTruthSnapshot(
        receipt_id=receipt.id,
        user_id=user.id,
        trigger_event="user_edit",
        extracted_snapshot={"items": [{"category": "Other"}]},
        corrected_snapshot={"items": [{"category": "06"}]},
        edited_fields=["items[0].category"],
    )
    db_session.add_all([payload, item, snapshot])
    db_session.flush()

    log1 = CorrectionLog(
        receipt_id=receipt.id,
        gt_snapshot_id=snapshot.id,
        target_type="item",
        item_index=0,
        field_name="category",
        old_value="Other",
        new_value="06",
        from_confidence=0.3,
        triggered_rule_update=True,
    )
    log2 = CorrectionLog(
        receipt_id=receipt.id,
        gt_snapshot_id=snapshot.id,
        target_type="receipt",
        field_name="store",
        old_value="F&P PHARM",
        new_value="F&P PHARMACY",
    )
    db_session.add_all([log1, log2])
    db_session.commit()

    # Verify relationships
    db_session.refresh(user)
    assert len(user.budgets) == 1
    assert len(user.learned_rules) == 1
    assert len(user.receipts) == 1
    assert len(user.ground_truth_snapshots) == 1

    loaded_receipt = user.receipts[0]
    assert loaded_receipt.payload is not None
    assert loaded_receipt.payload.receipt_id == loaded_receipt.id
    assert len(loaded_receipt.items) == 1
    assert loaded_receipt.items[0].source_box_ids == [1, 2]
    assert len(loaded_receipt.correction_logs) == 2
    assert len(snapshot.correction_logs) == 2

    # Deleting snapshot sets gt_snapshot_id to NULL on correction_logs
    db_session.delete(snapshot)
    db_session.commit()
    remaining_logs = db_session.scalars(
        select(CorrectionLog).where(CorrectionLog.receipt_id == receipt.id)
    ).all()
    assert len(remaining_logs) == 2
    assert all(log.gt_snapshot_id is None for log in remaining_logs)

    # Deleting user cascades to receipts, payloads, items, budgets, rules, logs
    db_session.delete(user)
    db_session.commit()
    assert db_session.scalars(select(Receipt)).all() == []
    assert db_session.scalars(select(ReceiptPayload)).all() == []
    assert db_session.scalars(select(ReceiptItem)).all() == []
    assert db_session.scalars(select(Budget)).all() == []
    assert db_session.scalars(select(LearnedRule)).all() == []
    assert db_session.scalars(select(CorrectionLog)).all() == []


def test_budget_and_item_unique_constraints(db_session: Session):
    user = User(email="uniq@example.com", name="Unique User")
    db_session.add(user)
    db_session.flush()

    db_session.add(Budget(user_id=user.id, category_code="01", limit_cents=10000))
    db_session.flush()
    db_session.add(Budget(user_id=user.id, category_code="01", limit_cents=20000))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_foreign_keys_point_to_expected_targets(db_session: Session):
    inspector = inspect(db_session.get_bind())
    fk_map = {
        table: {(fk["constrained_columns"][0], fk["referred_table"]) for fk in inspector.get_foreign_keys(table)}
        for table in (
            "budgets",
            "learned_rules",
            "receipts",
            "receipt_payloads",
            "receipt_items",
            "ground_truth_snapshots",
            "correction_logs",
        )
    }
    assert fk_map["budgets"] == {("user_id", "users")}
    assert fk_map["learned_rules"] == {("user_id", "users")}
    assert fk_map["receipts"] == {("user_id", "users")}
    assert fk_map["receipt_payloads"] == {("receipt_id", "receipts")}
    assert fk_map["receipt_items"] == {("receipt_id", "receipts")}
    assert fk_map["ground_truth_snapshots"] == {("receipt_id", "receipts"), ("user_id", "users")}
    assert fk_map["correction_logs"] == {
        ("receipt_id", "receipts"),
        ("gt_snapshot_id", "ground_truth_snapshots"),
    }


def test_global_learned_rule_allows_null_user_id(db_session: Session):
    global_rule = LearnedRule(
        id=uuid.uuid4(),
        user_id=None,
        scope="global",
        rule_type="item_category",
        pattern_key="MINERAL WATER",
        target_value="01",
    )
    db_session.add(global_rule)
    db_session.commit()
    assert global_rule.user_id is None
