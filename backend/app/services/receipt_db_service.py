"""Full ERD PostgreSQL/SQLAlchemy service layer for real (non-demo) user accounts.

All reads and writes for non-demo accounts flow through the 8 ERD tables:
  users, budgets, learned_rules, receipts, receipt_payloads,
  receipt_items, ground_truth_snapshots, correction_logs.
"""
from __future__ import annotations

import copy
import csv
import io
import threading
import uuid
from datetime import date, datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from src.categorizer import (
    CATEGORY_OTHER,
    COICOP_NAMES,
    LEARNED_CONFIDENCE,
    LEARNED_RULES,
    LEARNED_TOKEN_CONFIDENCE,
    LEARNED_TOKENS,
    categorize_receipt,
    needs_review,
    normalize_name,
    other_ratio,
)
from src.categorizer.categorizer import _oov_tokens

from ..models import (
    Budget,
    Category,
    CorrectionLog,
    DEFAULT_CATEGORIES,
    GroundTruthSnapshot,
    LearnedRule,
    Receipt,
    ReceiptItem,
    ReceiptPayload,
)

MONTHLY_TOTAL_CODE = "MONTHLY_TOTAL"
PIPELINE_VERSION = "v8-hybrid"

DEFAULT_BUDGETS: dict[str, Any] = {
    "monthly_total_cents": 150000,
    "by_category_cents": {
        "01": 30000,
        "02": 15000,
        "03": 15000,
        "05": 25000,
        "06": 15000,
        "07": 15000,
        "09": 15000,
        "11": 60000,
        "13": 10000,
    },
}

_CATEGORIZER_LOCK = threading.Lock()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_OCR_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%d.%m.%Y",
    "%d-%m-%y",
    "%d/%m/%y",
    "%d.%m.%y",
    "%d %b %Y",
    "%d %b %y",
    "%b %d, %Y",
    "%b %d %Y",
)


def parse_iso_date_safe(value: str | None) -> date | None:
    if not value:
        return None
    cleaned = " ".join(str(value).strip().split())
    if not cleaned:
        return None
    for fmt in _OCR_DATE_FORMATS:
        try:
            parsed = datetime.strptime(cleaned, fmt).date()
            if 1990 <= parsed.year <= 2039:
                return parsed
        except ValueError:
            continue
    try:
        return datetime.strptime(cleaned[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def validate_iso_date_strict(value: str | None) -> date | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        return datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Ngày hóa đơn phải theo định dạng YYYY-MM-DD (VD: 2026-12-04).",
        ) from exc


def _clamp_guardrail_score(score: Any) -> int:
    try:
        val = int(score)
    except (TypeError, ValueError):
        return 0
    return max(0, min(8, val))


def _normalize_validation_status(status: str | None, is_receipt: bool) -> str:
    if not is_receipt:
        return "REJECTED"
    if status in ("OK", "NEEDS_REVIEW", "REJECTED"):
        return status
    return "NEEDS_REVIEW"


def _compute_primary_category(items: list[ReceiptItem]) -> str | None:
    if not items:
        return None
    totals: dict[str, int] = {}
    for it in items:
        cat = it.final_category or CATEGORY_OTHER
        totals[cat] = totals.get(cat, 0) + max(0, int(it.line_total_cents or 0))
    non_other = {k: v for k, v in totals.items() if k != CATEGORY_OTHER}
    pool = non_other or totals
    return max(pool.items(), key=lambda kv: kv[1])[0]


def _matched_token_in(name: str, token_map: dict[str, str]) -> bool:
    if not token_map:
        return False
    words = normalize_name(name).split()
    for w in words:
        for tok in token_map:
            if w == tok or (len(w) >= 5 and len(tok) >= 5 and (w in tok or tok in w)):
                return True
    return False


def _infer_method_tag(
    cat: str | None,
    conf: float,
    name: str,
    learned_rules: dict[str, str],
    learned_tokens: dict[str, str],
) -> str:
    if cat == CATEGORY_OTHER or not cat:
        return "other"
    if conf >= 0.99:
        return "user"
    norm = normalize_name(name or "")
    if abs(conf - LEARNED_CONFIDENCE) < 0.01 or norm in learned_rules:
        return "learned"
    if abs(conf - LEARNED_TOKEN_CONFIDENCE) < 0.01 and _matched_token_in(name, learned_tokens):
        return "learned_token"
    if abs(conf - 0.70) < 0.01 or abs(conf - 0.65) < 0.01:
        return "fuzzy_or_context"
    if conf <= 0.80:
        return "llm_or_context"
    return "rule"


def _recompute_receipt_validation(receipt: Receipt) -> None:
    if not receipt.guardrail_is_receipt:
        receipt.validation_status = "REJECTED"
        return

    items = list(receipt.items or [])
    ext_total = receipt.extracted_total_cents
    tax = int(receipt.tax_cents or 0)
    discount = int(receipt.discount_cents or 0)
    rounding = int(receipt.rounding_cents or 0)
    tol = max(min(abs(rounding), 10), 1)
    if items:
        subtotal = sum(int(it.line_total_cents or 0) for it in items)
        tax_excl = subtotal + tax - discount + rounding
        tax_incl = subtotal - discount + rounding
        if ext_total is not None and abs(int(ext_total) - tax_incl) <= abs(int(ext_total) - tax_excl):
            receipt.calculated_total_cents = tax_incl
        else:
            receipt.calculated_total_cents = tax_excl
    elif ext_total is not None:
        receipt.calculated_total_cents = int(ext_total)
    else:
        receipt.calculated_total_cents = 0

    warnings: list[str] = []
    if not receipt.store:
        warnings.append("Thiếu tên cửa hàng — vui lòng nhập trước khi lưu.")
    if not receipt.receipt_date:
        warnings.append("Thiếu ngày hóa đơn — vui lòng nhập theo dạng YYYY-MM-DD.")
    calc_total = receipt.calculated_total_cents
    if ext_total is None:
        warnings.append("Thiếu tổng tiền hóa đơn — vui lòng kiểm tra hoặc nhập tay.")
    elif items and abs(int(ext_total) - int(calc_total)) > tol:
        warnings.append(
            f"Tổng tiền ({ext_total / 100:.2f}) chưa khớp tổng các món ({calc_total / 100:.2f})."
        )

    receipt.warnings = warnings
    receipt.validation_status = "OK" if not warnings else "NEEDS_REVIEW"
    receipt.primary_category = _compute_primary_category(items)


def _snapshot_receipt(receipt: Receipt) -> dict[str, Any]:
    return {
        "store": receipt.store,
        "date": receipt.receipt_date.isoformat() if receipt.receipt_date else None,
        "extracted_total_cents": receipt.extracted_total_cents,
        "calculated_total_cents": receipt.calculated_total_cents,
        "validation_status": receipt.validation_status,
        "items": [
            {
                "item_index": it.item_index,
                "name": it.name,
                "quantity": it.quantity,
                "unit_price_cents": it.unit_price_cents,
                "line_total_cents": it.line_total_cents,
                "predicted_category": it.predicted_category,
                "manual_category": it.manual_category,
                "final_category": it.final_category,
            }
            for it in sorted(receipt.items, key=lambda x: x.item_index)
        ],
    }


# ---------------------------------------------------------------------------
# Learned Rules (DB-backed per user + global scope)
# ---------------------------------------------------------------------------

def load_user_learned_maps(
    db: Session, user_id: uuid.UUID
) -> tuple[dict[str, str], dict[str, str]]:
    """Return (exact_rules, oov_token_rules) active for user_id (user rules override global)."""
    rows = db.scalars(
        select(LearnedRule).where(
            LearnedRule.is_active.is_(True),
            (LearnedRule.scope == "global") | (LearnedRule.user_id == user_id),
        )
    ).all()

    exact: dict[str, str] = {}
    tokens: dict[str, str] = {}
    # Apply global first, then user-scoped so user rules always win
    ordered = sorted(rows, key=lambda r: 0 if r.scope == "global" else 1)
    for r in ordered:
        if r.target_value not in COICOP_NAMES:
            continue
        if r.rule_type == "item_name":
            exact[r.pattern_key] = r.target_value
        elif r.rule_type == "oov_token":
            tokens[r.pattern_key] = r.target_value
    return exact, tokens


def list_user_learned_rules(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(LearnedRule)
        .where(
            LearnedRule.is_active.is_(True),
            (LearnedRule.scope == "global") | (LearnedRule.user_id == user_id),
        )
        .order_by(LearnedRule.updated_at.desc())
    ).all()
    return [
        {
            "id": str(r.id),
            "scope": r.scope,
            "rule_type": r.rule_type,
            "pattern_key": r.pattern_key,
            "target_value": r.target_value,
            "support_count": r.support_count,
            "confidence": r.confidence,
            "is_active": r.is_active,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for r in rows
    ]


def categorize_receipt_for_user(
    db: Session, user_id: uuid.UUID, rec: dict[str, Any]
) -> tuple[dict[str, str], dict[str, str]]:
    """Run categorizer using ONLY the user's DB learned rules (isolated from Demo memory)."""
    user_exact, user_tokens = load_user_learned_maps(db, user_id)
    with _CATEGORIZER_LOCK:
        saved_rules = dict(LEARNED_RULES)
        saved_tokens = dict(LEARNED_TOKENS)
        try:
            LEARNED_RULES.clear()
            LEARNED_RULES.update(user_exact)
            LEARNED_TOKENS.clear()
            LEARNED_TOKENS.update(user_tokens)
            categorize_receipt(rec)
        finally:
            LEARNED_RULES.clear()
            LEARNED_RULES.update(saved_rules)
            LEARNED_TOKENS.clear()
            LEARNED_TOKENS.update(saved_tokens)
    return user_exact, user_tokens


def upsert_user_learned_rule(
    db: Session, user_id: uuid.UUID, item_name_str: str, category: str
) -> bool:
    norm = normalize_name(item_name_str)
    if not norm or category not in COICOP_NAMES:
        return False

    existing = db.scalar(
        select(LearnedRule).where(
            LearnedRule.user_id == user_id,
            LearnedRule.scope == "user",
            LearnedRule.rule_type == "item_name",
            LearnedRule.pattern_key == norm,
        )
    )
    if existing is not None:
        existing.target_value = category
        existing.support_count = int(existing.support_count or 0) + 1
        existing.confidence = LEARNED_CONFIDENCE
        existing.is_active = True
    else:
        db.add(
            LearnedRule(
                user_id=user_id,
                scope="user",
                rule_type="item_name",
                pattern_key=norm,
                target_value=category,
                support_count=1,
                confidence=LEARNED_CONFIDENCE,
                is_active=True,
            )
        )

    # Also learn OOV tokens (matching categorizer.py behavior)
    for tok in _oov_tokens(norm):
        tok_rule = db.scalar(
            select(LearnedRule).where(
                LearnedRule.user_id == user_id,
                LearnedRule.scope == "user",
                LearnedRule.rule_type == "oov_token",
                LearnedRule.pattern_key == tok,
            )
        )
        if tok_rule is not None:
            if tok_rule.target_value == category:
                tok_rule.support_count = int(tok_rule.support_count or 0) + 1
                tok_rule.is_active = True
            else:
                # Conflicting category for the same OOV token -> deactivate token rule
                tok_rule.is_active = False
        else:
            db.add(
                LearnedRule(
                    user_id=user_id,
                    scope="user",
                    rule_type="oov_token",
                    pattern_key=tok,
                    target_value=category,
                    support_count=1,
                    confidence=LEARNED_TOKEN_CONFIDENCE,
                    is_active=True,
                )
            )
    return True


def deactivate_user_learned_rule(
    db: Session, user_id: uuid.UUID, item_name_str: str
) -> bool:
    norm = normalize_name(item_name_str)
    if not norm:
        return False
    existing = db.scalar(
        select(LearnedRule).where(
            LearnedRule.user_id == user_id,
            LearnedRule.scope == "user",
            LearnedRule.rule_type == "item_name",
            LearnedRule.pattern_key == norm,
            LearnedRule.is_active.is_(True),
        )
    )
    if existing is None:
        return False
    existing.is_active = False
    for tok in _oov_tokens(norm):
        tok_rule = db.scalar(
            select(LearnedRule).where(
                LearnedRule.user_id == user_id,
                LearnedRule.scope == "user",
                LearnedRule.rule_type == "oov_token",
                LearnedRule.pattern_key == tok,
            )
        )
        if tok_rule is not None:
            tok_rule.support_count = max(0, int(tok_rule.support_count or 1) - 1)
            if tok_rule.support_count == 0:
                tok_rule.is_active = False
    return True


def clear_user_learned_rules(db: Session, user_id: uuid.UUID) -> None:
    db.execute(
        delete(LearnedRule).where(
            LearnedRule.user_id == user_id,
            LearnedRule.scope == "user",
        )
    )
    db.commit()


# ---------------------------------------------------------------------------
# Budgets (DB-backed per user)
# ---------------------------------------------------------------------------

def get_user_budgets(db: Session, user_id: uuid.UUID) -> dict[str, Any]:
    budgets = copy.deepcopy(DEFAULT_BUDGETS)
    rows = db.scalars(select(Budget).where(Budget.user_id == user_id)).all()
    for b in rows:
        if b.category_code == MONTHLY_TOTAL_CODE:
            budgets["monthly_total_cents"] = int(b.limit_cents)
        else:
            budgets["by_category_cents"][b.category_code] = int(b.limit_cents)
    return budgets


def upsert_user_budget(
    db: Session,
    user_id: uuid.UUID,
    *,
    monthly_total_cents: int | None = None,
    category_code: str | None = None,
    amount_cents: int | None = None,
) -> dict[str, Any]:
    def _upsert_one(code: str, limit_val: int) -> None:
        row = db.scalar(
            select(Budget).where(
                Budget.user_id == user_id,
                Budget.category_code == code,
            )
        )
        if row is not None:
            row.limit_cents = limit_val
        else:
            db.add(Budget(user_id=user_id, category_code=code, limit_cents=limit_val))

    if monthly_total_cents is not None and monthly_total_cents >= 0:
        _upsert_one(MONTHLY_TOTAL_CODE, int(monthly_total_cents))
    if category_code and amount_cents is not None and amount_cents >= 0:
        _upsert_one(category_code, int(amount_cents))

    db.commit()
    return get_user_budgets(db, user_id)


# ---------------------------------------------------------------------------
# Receipts, Payloads, Items, Snapshots, Correction Logs
# ---------------------------------------------------------------------------

def get_receipt_for_user(
    db: Session,
    user_id: uuid.UUID,
    receipt_id: str,
    *,
    load_payload: bool = True,
) -> Receipt:
    opts = [
        selectinload(Receipt.items),
        selectinload(Receipt.correction_logs),
    ]
    if load_payload:
        opts.append(selectinload(Receipt.payload))

    receipt: Receipt | None = None
    try:
        uid = uuid.UUID(str(receipt_id))
        receipt = db.scalar(
            select(Receipt)
            .options(*opts)
            .where(Receipt.id == uid, Receipt.user_id == user_id)
        )
    except ValueError:
        receipt = None

    if receipt is None:
        receipt = db.scalar(
            select(Receipt)
            .options(*opts)
            .where(Receipt.external_ref == str(receipt_id), Receipt.user_id == user_id)
            .order_by(Receipt.created_at.desc())
        )

    if receipt is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {receipt_id}")
    return receipt


def serialize_db_receipt(
    receipt: Receipt,
    learned_rules: dict[str, str],
    learned_tokens: dict[str, str],
) -> dict[str, Any]:
    sorted_items = sorted(receipt.items, key=lambda x: x.item_index)
    items_out: list[dict[str, Any]] = []
    init_totals: dict[str, int] = {}
    curr_totals: dict[str, int] = {}
    manual_count = 0
    reported_count = 0

    for it in sorted_items:
        predicted = it.predicted_category or CATEGORY_OTHER
        manual = it.manual_category
        shown = it.final_category or manual or predicted
        is_other_predicted = predicted == CATEGORY_OTHER
        is_reported = it.method == "reported"
        if is_reported:
            reported_count += 1
        elif manual:
            manual_count += 1

        lt = int(it.line_total_cents or 0)
        init_totals[predicted] = init_totals.get(predicted, 0) + lt
        curr_totals[shown] = curr_totals.get(shown, 0) + lt

        item_dict = {
            "id": str(it.id),
            "index": it.item_index,
            "name": it.name,
            "normalized_name": it.normalized_name,
            "quantity": it.quantity,
            "unit_price": it.unit_price_cents,
            "line_total": it.line_total_cents,
            "category": predicted,
            "confidence": it.confidence,
            "can_edit_category": is_other_predicted,
            "needs_review": False if (manual or is_reported) else needs_review({"category": shown, "confidence": it.confidence}),
            "method": it.method or ("manual" if manual else _infer_method_tag(predicted, it.confidence, it.name, learned_rules, learned_tokens)),
            "predicted_label": predicted,
            "manual_label": None if is_reported else manual,
            "reported_label": manual if is_reported else None,
            "display_label": shown,
            "category_name": COICOP_NAMES.get(shown, "Chưa xác định (Cần người dùng gán nhãn)"),
            "was_edited": it.was_edited,
        }
        items_out.append(item_dict)

    logs_out = [
        {
            "id": str(cl.id),
            "gt_snapshot_id": str(cl.gt_snapshot_id) if cl.gt_snapshot_id else None,
            "target_type": cl.target_type,
            "item_index": cl.item_index,
            "field_name": cl.field_name,
            "old_value": cl.old_value,
            "new_value": cl.new_value,
            "from_confidence": cl.from_confidence,
            "triggered_rule_update": cl.triggered_rule_update,
            "created_at": cl.created_at.isoformat() if cl.created_at else None,
        }
        for cl in sorted(receipt.correction_logs, key=lambda x: x.created_at)
    ]

    semantic_lines = (receipt.payload.semantic_lines or []) if receipt.payload else []
    view_items = [{"category": it["display_label"]} for it in items_out]

    record_out = {
        "receipt_id": str(receipt.id),
        "external_ref": receipt.external_ref,
        "store": receipt.store,
        "date": receipt.receipt_date.isoformat() if receipt.receipt_date else None,
        "date_raw": receipt.date_raw,
        "date_ambiguous": receipt.date_ambiguous,
        "currency": receipt.currency,
        "primary_category": receipt.primary_category,
        "guardrail": {
            "is_receipt": receipt.guardrail_is_receipt,
            "score": receipt.guardrail_score,
            "reasons": list(receipt.guardrail_reasons or []),
        },
        "items": items_out,
        "totals": {
            "subtotal": receipt.subtotal_cents,
            "tax": receipt.tax_cents,
            "discount": receipt.discount_cents,
            "rounding": receipt.rounding_cents,
            "extracted_total": receipt.extracted_total_cents,
            "total_candidates": list(receipt.total_candidates or []),
            "calculated_total": receipt.calculated_total_cents,
        },
        "validation": {
            "status": receipt.validation_status,
            "warnings": list(receipt.warnings or []),
        },
        "save_mode": receipt.save_mode,
        "is_user_edited": receipt.is_user_edited,
        "edit_count": receipt.edit_count,
        "pipeline_version": receipt.pipeline_version,
        "created_at": receipt.created_at.isoformat() if receipt.created_at else None,
    }

    return {
        "record": record_out,
        "saved": receipt.save_mode != "draft",
        "semantic_lines": semantic_lines,
        "category_totals_before": init_totals,
        "category_totals": curr_totals,
        "sum_before": sum(init_totals.values()),
        "sum_after": sum(curr_totals.values()),
        "other_ratio": round(other_ratio(view_items), 4),
        "manual_label_count": manual_count,
        "reported_label_count": reported_count,
        "correction_count": len(logs_out),
        "corrections_log": logs_out,
        "learned_rules": dict(learned_rules),
        "learned_tokens": dict(learned_tokens),
        "learned_rules_count": len(learned_rules),
        "learned_rules_file": None,
        "coicop_names": COICOP_NAMES,
    }


def create_receipt_from_pipeline(
    db: Session,
    user_id: uuid.UUID,
    rec: dict[str, Any],
    *,
    raw_text: str | None,
    preview_lines: list[dict[str, str]],
    ocr_boxes: list[dict[str, Any]] | None,
    save_mode: str,
    learned_rules: dict[str, str],
    learned_tokens: dict[str, str],
) -> dict[str, Any]:
    guard = rec.get("guardrail") or {}
    is_receipt = bool(guard.get("is_receipt", True))
    totals = rec.get("totals") or {}
    validation = rec.get("validation") or {}

    date_str = rec.get("date")
    parsed_date = parse_iso_date_safe(date_str)

    receipt = Receipt(
        user_id=user_id,
        external_ref=str(rec.get("receipt_id") or "")[:128] or None,
        store=(rec.get("store") or "").strip() or None,
        receipt_date=parsed_date,
        date_raw=str(date_str)[:64] if date_str else None,
        date_ambiguous=bool(rec.get("date_ambiguous", False)),
        currency=str(rec.get("currency") or "MYR")[:8],
        subtotal_cents=int(totals["subtotal"]) if totals.get("subtotal") is not None else None,
        tax_cents=int(totals.get("tax") or 0),
        discount_cents=int(totals.get("discount") or 0),
        rounding_cents=int(totals.get("rounding") or 0),
        extracted_total_cents=(
            int(totals["extracted_total"]) if totals.get("extracted_total") is not None else None
        ),
        calculated_total_cents=int(totals.get("calculated_total") or 0),
        total_candidates=[int(x) for x in (totals.get("total_candidates") or []) if isinstance(x, (int, float))],
        guardrail_is_receipt=is_receipt,
        guardrail_score=_clamp_guardrail_score(guard.get("score", 0)),
        guardrail_reasons=[str(r) for r in (guard.get("reasons") or [])],
        validation_status=_normalize_validation_status(validation.get("status"), is_receipt),
        save_mode=save_mode,
        is_user_edited=False,
        edit_count=0,
        warnings=[str(w) for w in (validation.get("warnings") or [])],
        pipeline_version=PIPELINE_VERSION,
    )

    items_models: list[ReceiptItem] = []
    for idx, it in enumerate(rec.get("items") or []):
        name = str(it.get("name") or "Item").strip() or "Item"
        predicted = str(it.get("category") or CATEGORY_OTHER)
        conf = max(0.0, min(1.0, float(it.get("confidence") or 0.0)))
        method = _infer_method_tag(predicted, conf, name, learned_rules, learned_tokens)
        items_models.append(
            ReceiptItem(
                item_index=idx,
                name=name[:255],
                normalized_name=normalize_name(name)[:255] or None,
                quantity=float(it.get("quantity") or 1.0),
                unit_price_cents=int(it.get("unit_price") or 0),
                line_total_cents=int(it.get("line_total") or 0),
                predicted_category=predicted,
                manual_category=None,
                final_category=predicted,
                confidence=conf,
                method=method,
                was_edited=False,
                source_box_ids=it.get("source_box_ids"),
            )
        )
    receipt.items = items_models
    receipt.primary_category = _compute_primary_category(items_models)
    receipt.payload = ReceiptPayload(
        raw_text=raw_text,
        semantic_lines=preview_lines,
        ocr_boxes=ocr_boxes,
    )

    db.add(receipt)
    db.commit()
    receipt = get_receipt_for_user(db, user_id, str(receipt.id), load_payload=True)
    return serialize_db_receipt(receipt, learned_rules, learned_tokens)


def create_manual_receipt_db(
    db: Session,
    user_id: uuid.UUID,
    *,
    store: str | None,
    date_str: str | None,
    extracted_total_cents: int | None,
) -> dict[str, Any]:
    cleaned_store = (store or "").strip() or None
    validated_date = validate_iso_date_strict(date_str)
    if extracted_total_cents is not None and extracted_total_cents < 0:
        raise HTTPException(status_code=400, detail="Tổng tiền không được âm.")

    receipt = Receipt(
        user_id=user_id,
        external_ref=f"MANUAL_{uuid.uuid4().hex[:8].upper()}",
        store=cleaned_store,
        receipt_date=validated_date,
        date_raw=validated_date.isoformat() if validated_date else None,
        date_ambiguous=False,
        currency="MYR",
        subtotal_cents=extracted_total_cents,
        tax_cents=0,
        discount_cents=0,
        rounding_cents=0,
        extracted_total_cents=extracted_total_cents,
        calculated_total_cents=int(extracted_total_cents or 0),
        total_candidates=[extracted_total_cents] if extracted_total_cents is not None else [],
        guardrail_is_receipt=True,
        guardrail_score=8,
        guardrail_reasons=["Manual entry"],
        validation_status="OK",
        save_mode="manual",
        is_user_edited=False,
        edit_count=0,
        warnings=[],
        pipeline_version=PIPELINE_VERSION,
    )
    receipt.payload = ReceiptPayload(raw_text=None, semantic_lines=[], ocr_boxes=None)
    _recompute_receipt_validation(receipt)

    db.add(receipt)
    db.commit()
    receipt = get_receipt_for_user(db, user_id, str(receipt.id), load_payload=True)
    learned_rules, learned_tokens = load_user_learned_maps(db, user_id)
    return serialize_db_receipt(receipt, learned_rules, learned_tokens)


def list_db_categories(db: Session) -> list[dict[str, Any]]:
    """Read active categories from the `categories` table ordered by sort_order, code."""
    rows = db.scalars(
        select(Category)
        .where(Category.is_active.is_(True))
        .order_by(Category.sort_order.asc(), Category.code.asc())
    ).all()
    if not rows:
        return [
            {
                "code": c["code"],
                "short_name": c["short_name"],
                "name": c["name"],
                "color": c["color"],
                "sort_order": c["sort_order"],
            }
            for c in DEFAULT_CATEGORIES
        ]
    return [
        {
            "code": c.code,
            "short_name": c.short_name,
            "name": c.name,
            "color": c.color,
            "sort_order": c.sort_order,
        }
        for c in rows
    ]


def get_user_workspace(
    db: Session,
    user_id: uuid.UUID,
    *,
    category: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    learned_rules, learned_tokens = load_user_learned_maps(db, user_id)
    budgets = get_user_budgets(db, user_id)
    categories = list_db_categories(db)

    query = (
        select(Receipt)
        .options(
            selectinload(Receipt.items),
            selectinload(Receipt.correction_logs),
            selectinload(Receipt.payload),
        )
        .where(
            Receipt.user_id == user_id,
            Receipt.save_mode != "draft",
        )
    )
    d_from = parse_iso_date_safe(date_from)
    d_to = parse_iso_date_safe(date_to)
    if d_from is not None:
        query = query.where(Receipt.receipt_date >= d_from)
    if d_to is not None:
        query = query.where(Receipt.receipt_date <= d_to)

    receipts = db.scalars(query.order_by(Receipt.created_at.desc())).all()
    if category:
        receipts = [
            r
            for r in receipts
            if r.primary_category == category
            or any((it.final_category or CATEGORY_OTHER) == category for it in r.items)
        ]

    receipts_list = [serialize_db_receipt(r, learned_rules, learned_tokens) for r in receipts]

    agg_before: dict[str, int] = {}
    agg_after: dict[str, int] = {}
    agg_item_counts: dict[str, int] = {}
    all_items: list[dict[str, Any]] = []
    accepted_count = 0
    review_receipt_count = 0
    rejected_count = 0
    total_spent_cents = 0
    total_corrections = 0

    for st in receipts_list:
        rec = st["record"]
        status = (rec.get("validation") or {}).get("status")
        total_corrections += st["correction_count"]
        if status == "REJECTED" or not (rec.get("guardrail") or {}).get("is_receipt", True):
            rejected_count += 1
            continue
        accepted_count += 1
        if status == "NEEDS_REVIEW":
            review_receipt_count += 1
        rec_total = (rec.get("totals") or {}).get("extracted_total")
        if rec_total is None:
            rec_total = (rec.get("totals") or {}).get("calculated_total") or 0
        total_spent_cents += rec_total

        for c, val in st["category_totals_before"].items():
            agg_before[c] = agg_before.get(c, 0) + val
        for c, val in st["category_totals"].items():
            agg_after[c] = agg_after.get(c, 0) + val
        for it in rec.get("items") or []:
            shown = {**it, "category": it.get("display_label", it["category"])}
            all_items.append(shown)
            cat_code = shown["category"]
            agg_item_counts[cat_code] = agg_item_counts.get(cat_code, 0) + 1

    avg_corr = (total_corrections / len(receipts_list)) if receipts_list else 0.0
    other_items_count = sum(1 for it in all_items if it.get("category") == CATEGORY_OTHER)

    return {
        "receipts": receipts_list,
        "summary": {
            "month": "November 2026",
            "total_receipts": len(receipts_list),
            "accepted_count": accepted_count,
            "review_receipt_count": review_receipt_count,
            "rejected_count": rejected_count,
            "total_spent_cents": total_spent_cents,
            "monthly_budget_cents": budgets["monthly_total_cents"],
            "budget_left_cents": budgets["monthly_total_cents"] - total_spent_cents,
            "total_items": len(all_items),
            "other_items_count": other_items_count,
            "overall_other_ratio": round(other_ratio(all_items), 4),
            "total_corrections": total_corrections,
            "avg_corrections_per_receipt": round(avg_corr, 2),
        },
        "reports": {
            "category_totals_before": agg_before,
            "category_totals_after": agg_after,
            "category_item_counts": agg_item_counts,
            "sum_before": sum(agg_before.values()),
            "sum_after": sum(agg_after.values()),
        },
        "budgets": budgets,
        "learned_rules": dict(learned_rules),
        "learned_tokens": dict(learned_tokens),
        "learned_rules_count": len(learned_rules),
        "categories": categories,
        "coicop_names": {c["code"]: c["name"] for c in categories if c["code"] != CATEGORY_OTHER} or COICOP_NAMES,
    }


def apply_receipt_edits_db(
    db: Session,
    user_id: uuid.UUID,
    receipt: Receipt,
    body: Any,
    *,
    trigger_event: str = "patch_edit",
) -> dict[str, Any]:
    before_snap = _snapshot_receipt(receipt)
    edited_fields: list[str] = []
    pending_logs: list[CorrectionLog] = []

    fields_set = body.model_fields_set
    if "store" in fields_set:
        cleaned_store = (body.store or "").strip() or None
        if cleaned_store != receipt.store:
            pending_logs.append(
                CorrectionLog(
                    receipt_id=receipt.id,
                    target_type="receipt",
                    field_name="store",
                    old_value=receipt.store,
                    new_value=cleaned_store,
                    triggered_rule_update=False,
                )
            )
            edited_fields.append("store")
            receipt.store = cleaned_store

    if "date" in fields_set:
        new_date = validate_iso_date_strict(body.date)
        old_date_str = receipt.receipt_date.isoformat() if receipt.receipt_date else None
        new_date_str = new_date.isoformat() if new_date else None
        if new_date != receipt.receipt_date:
            pending_logs.append(
                CorrectionLog(
                    receipt_id=receipt.id,
                    target_type="receipt",
                    field_name="receipt_date",
                    old_value=old_date_str,
                    new_value=new_date_str,
                    triggered_rule_update=False,
                )
            )
            edited_fields.append("receipt_date")
            receipt.receipt_date = new_date
            receipt.date_raw = new_date_str
        receipt.date_ambiguous = False

    if "extracted_total_cents" in fields_set:
        if body.extracted_total_cents is not None and body.extracted_total_cents < 0:
            raise HTTPException(status_code=400, detail="Tổng tiền không được âm.")
        if body.extracted_total_cents != receipt.extracted_total_cents:
            pending_logs.append(
                CorrectionLog(
                    receipt_id=receipt.id,
                    target_type="receipt",
                    field_name="extracted_total_cents",
                    old_value=str(receipt.extracted_total_cents) if receipt.extracted_total_cents is not None else None,
                    new_value=str(body.extracted_total_cents) if body.extracted_total_cents is not None else None,
                    triggered_rule_update=False,
                )
            )
            edited_fields.append("extracted_total_cents")
            receipt.extracted_total_cents = body.extracted_total_cents

    items_by_index = {it.item_index: it for it in receipt.items}

    if body.items:
        for edit in body.items:
            it = items_by_index.get(edit.index)
            if it is None:
                raise HTTPException(status_code=400, detail=f"Mặt hàng #{edit.index} không tồn tại")
            if edit.name is not None:
                cleaned_name = edit.name.strip()
                if not cleaned_name:
                    raise HTTPException(status_code=400, detail="Tên mặt hàng không được để trống.")
                if cleaned_name != it.name:
                    pending_logs.append(
                        CorrectionLog(
                            receipt_id=receipt.id,
                            target_type="item",
                            item_index=it.item_index,
                            field_name="name",
                            old_value=it.name,
                            new_value=cleaned_name,
                            triggered_rule_update=False,
                        )
                    )
                    edited_fields.append(f"items[{it.item_index}].name")
                    it.name = cleaned_name[:255]
                    it.normalized_name = normalize_name(cleaned_name)[:255] or None
                    it.was_edited = True
            if edit.quantity is not None:
                if edit.quantity <= 0:
                    raise HTTPException(status_code=400, detail="Số lượng phải lớn hơn 0.")
                if edit.quantity != it.quantity:
                    pending_logs.append(
                        CorrectionLog(
                            receipt_id=receipt.id,
                            target_type="item",
                            item_index=it.item_index,
                            field_name="quantity",
                            old_value=str(it.quantity),
                            new_value=str(edit.quantity),
                            triggered_rule_update=False,
                        )
                    )
                    edited_fields.append(f"items[{it.item_index}].quantity")
                    it.quantity = edit.quantity
                    it.was_edited = True
            if edit.unit_price is not None:
                if edit.unit_price < 0:
                    raise HTTPException(status_code=400, detail="Đơn giá không được âm.")
                if edit.unit_price != it.unit_price_cents:
                    pending_logs.append(
                        CorrectionLog(
                            receipt_id=receipt.id,
                            target_type="item",
                            item_index=it.item_index,
                            field_name="unit_price_cents",
                            old_value=str(it.unit_price_cents),
                            new_value=str(edit.unit_price),
                            triggered_rule_update=False,
                        )
                    )
                    edited_fields.append(f"items[{it.item_index}].unit_price_cents")
                    it.unit_price_cents = edit.unit_price
                    it.was_edited = True
            if edit.line_total is not None:
                if edit.line_total < 0:
                    raise HTTPException(status_code=400, detail="Thành tiền mặt hàng không được âm.")
                if edit.line_total != it.line_total_cents:
                    pending_logs.append(
                        CorrectionLog(
                            receipt_id=receipt.id,
                            target_type="item",
                            item_index=it.item_index,
                            field_name="line_total_cents",
                            old_value=str(it.line_total_cents),
                            new_value=str(edit.line_total),
                            triggered_rule_update=False,
                        )
                    )
                    edited_fields.append(f"items[{it.item_index}].line_total_cents")
                    it.line_total_cents = edit.line_total
                    it.was_edited = True
            elif edit.quantity is not None or edit.unit_price is not None:
                new_lt = int(round(float(it.quantity or 1) * int(it.unit_price_cents or 0)))
                if new_lt != it.line_total_cents:
                    it.line_total_cents = new_lt
                    it.was_edited = True

    if body.manual_labels:
        for raw_idx, code in body.manual_labels.items():
            idx = int(raw_idx)
            it = items_by_index.get(idx)
            if it is None:
                raise HTTPException(status_code=400, detail=f"Mặt hàng #{idx} không tồn tại")
            if (it.predicted_category or CATEGORY_OTHER) != CATEGORY_OTHER:
                raise HTTPException(
                    status_code=400,
                    detail="Chỉ gán tay cho mặt hàng có nhãn dự đoán Other",
                )
            if code is not None and code not in COICOP_NAMES:
                raise HTTPException(status_code=400, detail=f"Mã COICOP không hợp lệ: {code}")

            old_final = it.final_category
            it.manual_category = code
            it.final_category = code if code is not None else (it.predicted_category or CATEGORY_OTHER)
            it.method = "manual" if code is not None else "other"
            it.was_edited = True
            rule_updated = (
                upsert_user_learned_rule(db, user_id, it.name, code)
                if code is not None
                else deactivate_user_learned_rule(db, user_id, it.name)
            )
            pending_logs.append(
                CorrectionLog(
                    receipt_id=receipt.id,
                    target_type="item",
                    item_index=idx,
                    field_name="manual_category",
                    old_value=old_final,
                    new_value=it.final_category,
                    from_confidence=it.confidence,
                    triggered_rule_update=rule_updated,
                )
            )
            edited_fields.append(f"items[{idx}].manual_category")

    _recompute_receipt_validation(receipt)

    if pending_logs:
        after_snap = _snapshot_receipt(receipt)
        snapshot = GroundTruthSnapshot(
            receipt_id=receipt.id,
            user_id=user_id,
            trigger_event=trigger_event,
            extracted_snapshot=before_snap,
            corrected_snapshot=after_snap,
            edited_fields=edited_fields,
        )
        db.add(snapshot)
        db.flush()
        for cl in pending_logs:
            cl.gt_snapshot_id = snapshot.id
            db.add(cl)
        receipt.is_user_edited = True
        receipt.edit_count = int(receipt.edit_count or 0) + 1

    db.commit()
    receipt = get_receipt_for_user(db, user_id, str(receipt.id), load_payload=True)
    learned_rules, learned_tokens = load_user_learned_maps(db, user_id)
    return serialize_db_receipt(receipt, learned_rules, learned_tokens)


def apply_manual_label_db(
    db: Session,
    user_id: uuid.UUID,
    receipt_id: str,
    item_index: int,
    manual_label: str | None,
    *,
    learn: bool = True,
) -> dict[str, Any]:
    receipt = get_receipt_for_user(db, user_id, receipt_id, load_payload=True)
    items_by_index = {it.item_index: it for it in receipt.items}
    it = items_by_index.get(item_index)
    if it is None:
        raise HTTPException(status_code=400, detail=f"Mặt hàng #{item_index} không tồn tại")
    if (it.predicted_category or CATEGORY_OTHER) != CATEGORY_OTHER:
        raise HTTPException(
            status_code=400,
            detail="Chỉ gán tay cho mặt hàng có nhãn dự đoán Other",
        )
    if manual_label is not None and manual_label not in COICOP_NAMES:
        raise HTTPException(status_code=400, detail=f"Mã COICOP không hợp lệ: {manual_label}")

    before_snap = _snapshot_receipt(receipt)
    old_final = it.final_category
    it.manual_category = manual_label
    it.final_category = manual_label if manual_label is not None else CATEGORY_OTHER
    it.method = "manual" if manual_label is not None else "other"
    it.was_edited = True
    receipt.primary_category = _compute_primary_category(list(receipt.items))

    rule_updated = False
    if learn:
        if manual_label is not None:
            rule_updated = upsert_user_learned_rule(db, user_id, it.name, manual_label)
        else:
            rule_updated = deactivate_user_learned_rule(db, user_id, it.name)

    after_snap = _snapshot_receipt(receipt)
    snapshot = GroundTruthSnapshot(
        receipt_id=receipt.id,
        user_id=user_id,
        trigger_event="manual_label",
        extracted_snapshot=before_snap,
        corrected_snapshot=after_snap,
        edited_fields=[f"items[{item_index}].manual_category"],
    )
    db.add(snapshot)
    db.flush()
    db.add(
        CorrectionLog(
            receipt_id=receipt.id,
            gt_snapshot_id=snapshot.id,
            target_type="item",
            item_index=item_index,
            field_name="manual_category",
            old_value=old_final,
            new_value=it.final_category,
            from_confidence=it.confidence,
            triggered_rule_update=rule_updated,
        )
    )
    receipt.is_user_edited = True
    receipt.edit_count = int(receipt.edit_count or 0) + 1

    db.commit()
    receipt = get_receipt_for_user(db, user_id, str(receipt.id), load_payload=True)
    learned_rules, learned_tokens = load_user_learned_maps(db, user_id)
    return serialize_db_receipt(receipt, learned_rules, learned_tokens)


def apply_correction_db(
    db: Session,
    user_id: uuid.UUID,
    receipt_id: str,
    item_index: int,
    new_category: str,
    *,
    learn: bool = True,
) -> dict[str, Any]:
    receipt = get_receipt_for_user(db, user_id, receipt_id, load_payload=True)
    items_by_index = {it.item_index: it for it in receipt.items}
    it = items_by_index.get(item_index)
    if it is None:
        raise HTTPException(status_code=400, detail=f"Mặt hàng #{item_index} không tồn tại")
    if (it.predicted_category or CATEGORY_OTHER) != CATEGORY_OTHER:
        raise HTTPException(
            status_code=400,
            detail="Chỉ cho phép sửa nhãn mặt hàng thuộc nhóm Other để lưu vào learned_rules",
        )
    if new_category not in COICOP_NAMES:
        raise HTTPException(status_code=400, detail=f"Mã COICOP không hợp lệ: {new_category}")

    before_snap = _snapshot_receipt(receipt)
    old_final = it.final_category
    old_conf = it.confidence
    it.manual_category = new_category
    it.final_category = new_category
    it.confidence = 1.0
    it.method = "user"
    it.was_edited = True
    receipt.primary_category = _compute_primary_category(list(receipt.items))

    rule_updated = upsert_user_learned_rule(db, user_id, it.name, new_category) if learn else False

    after_snap = _snapshot_receipt(receipt)
    snapshot = GroundTruthSnapshot(
        receipt_id=receipt.id,
        user_id=user_id,
        trigger_event="correct_item",
        extracted_snapshot=before_snap,
        corrected_snapshot=after_snap,
        edited_fields=[f"items[{item_index}].category"],
    )
    db.add(snapshot)
    db.flush()
    db.add(
        CorrectionLog(
            receipt_id=receipt.id,
            gt_snapshot_id=snapshot.id,
            target_type="item",
            item_index=item_index,
            field_name="category",
            old_value=old_final,
            new_value=new_category,
            from_confidence=old_conf,
            triggered_rule_update=rule_updated,
        )
    )
    receipt.is_user_edited = True
    receipt.edit_count = int(receipt.edit_count or 0) + 1

    db.commit()
    receipt = get_receipt_for_user(db, user_id, str(receipt.id), load_payload=True)
    learned_rules, learned_tokens = load_user_learned_maps(db, user_id)
    return serialize_db_receipt(receipt, learned_rules, learned_tokens)


def delete_receipt_db(db: Session, user_id: uuid.UUID, receipt_id: str) -> dict[str, Any]:
    try:
        receipt = get_receipt_for_user(db, user_id, receipt_id, load_payload=False)
        db.delete(receipt)
        db.commit()
    except HTTPException:
        # Match demo delete behavior (idempotent if already deleted)
        pass
    return get_user_workspace(db, user_id)


def export_manual_labels_db(db: Session, user_id: uuid.UUID) -> dict[str, Any]:
    rows = db.scalars(
        select(ReceiptItem)
        .join(Receipt, Receipt.id == ReceiptItem.receipt_id)
        .where(
            Receipt.user_id == user_id,
            ReceiptItem.manual_category.is_not(None),
        )
        .order_by(Receipt.created_at.desc(), ReceiptItem.item_index.asc())
    ).all()
    pairs = [
        {
            "receipt_id": str(it.receipt_id),
            "item_index": it.item_index,
            "item_name": it.name,
            "predicted_label": it.predicted_category,
            "manual_label": it.manual_category,
        }
        for it in rows
    ]
    return {"count": len(pairs), "pairs": pairs}


def get_receipt_payload_db(db: Session, user_id: uuid.UUID, receipt_id: str) -> dict[str, Any]:
    receipt = get_receipt_for_user(db, user_id, receipt_id, load_payload=True)
    payload = receipt.payload
    return {
        "receipt_id": str(receipt.id),
        "raw_text": payload.raw_text if payload else None,
        "semantic_lines": (payload.semantic_lines or []) if payload else [],
        "ocr_boxes": (payload.ocr_boxes or []) if payload else [],
        "created_at": payload.created_at.isoformat() if payload and payload.created_at else None,
    }


def get_receipt_snapshots_db(db: Session, user_id: uuid.UUID, receipt_id: str) -> list[dict[str, Any]]:
    receipt = get_receipt_for_user(db, user_id, receipt_id, load_payload=False)
    snaps = db.scalars(
        select(GroundTruthSnapshot)
        .where(
            GroundTruthSnapshot.receipt_id == receipt.id,
            GroundTruthSnapshot.user_id == user_id,
        )
        .order_by(GroundTruthSnapshot.created_at.desc())
    ).all()
    return [
        {
            "id": str(s.id),
            "receipt_id": str(s.receipt_id),
            "trigger_event": s.trigger_event,
            "extracted_snapshot": s.extracted_snapshot,
            "corrected_snapshot": s.corrected_snapshot,
            "edited_fields": s.edited_fields,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
        for s in snaps
    ]


def get_receipt_corrections_db(db: Session, user_id: uuid.UUID, receipt_id: str) -> list[dict[str, Any]]:
    receipt = get_receipt_for_user(db, user_id, receipt_id, load_payload=False)
    logs = db.scalars(
        select(CorrectionLog)
        .where(CorrectionLog.receipt_id == receipt.id)
        .order_by(CorrectionLog.created_at.desc())
    ).all()
    return [
        {
            "id": str(cl.id),
            "receipt_id": str(cl.receipt_id),
            "gt_snapshot_id": str(cl.gt_snapshot_id) if cl.gt_snapshot_id else None,
            "target_type": cl.target_type,
            "item_index": cl.item_index,
            "box_index": cl.box_index,
            "field_name": cl.field_name,
            "old_value": cl.old_value,
            "new_value": cl.new_value,
            "from_confidence": cl.from_confidence,
            "triggered_rule_update": cl.triggered_rule_update,
            "created_at": cl.created_at.isoformat() if cl.created_at else None,
        }
        for cl in logs
    ]


def build_workspace_csv(workspace: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "receipt_id",
        "store",
        "date",
        "currency",
        "validation_status",
        "item_index",
        "item_name",
        "quantity",
        "unit_price_cents",
        "line_total_cents",
        "predicted_category",
        "final_category",
        "category_name",
    ])
    for st in workspace.get("receipts") or []:
        rec = st["record"]
        items = rec.get("items") or []
        if not items:
            writer.writerow([
                rec.get("receipt_id"),
                rec.get("store") or "",
                rec.get("date") or "",
                rec.get("currency") or "",
                (rec.get("validation") or {}).get("status") or "",
                "",
                "",
                "",
                "",
                (rec.get("totals") or {}).get("extracted_total") or 0,
                "",
                rec.get("primary_category") or "",
                "",
            ])
            continue
        for it in items:
            writer.writerow([
                rec.get("receipt_id"),
                rec.get("store") or "",
                rec.get("date") or "",
                rec.get("currency") or "",
                (rec.get("validation") or {}).get("status") or "",
                it.get("index"),
                it.get("name") or "",
                it.get("quantity") or 1,
                it.get("unit_price") or 0,
                it.get("line_total") or 0,
                it.get("predicted_label") or "",
                it.get("display_label") or "",
                it.get("category_name") or "",
            ])
    return "\ufeff" + buf.getvalue()


def report_wrong_label_db(
    db: Session,
    user_id: uuid.UUID,
    receipt_id: str,
    item_index: int,
    new_category: str,
    *,
    reason: str | None = None,
    learn: bool = False,
) -> dict[str, Any]:
    """Report a misclassified item (AI, Rule, or Learned) and immediately fix it in DB."""
    if new_category not in COICOP_NAMES or new_category == CATEGORY_OTHER:
        raise HTTPException(status_code=400, detail=f"Mã COICOP không hợp lệ: {new_category}")

    receipt = get_receipt_for_user(db, user_id, receipt_id, load_payload=True)
    items_by_index = {it.item_index: it for it in receipt.items}
    it = items_by_index.get(item_index)
    if it is None:
        raise HTTPException(status_code=400, detail=f"Mặt hàng #{item_index} không tồn tại")

    learned_rules, learned_tokens = load_user_learned_maps(db, user_id)
    before_snap = _snapshot_receipt(receipt)
    predicted = it.predicted_category or CATEGORY_OTHER
    old_final = it.final_category or predicted
    old_conf = float(it.confidence or 0.0)
    source_method = it.method or _infer_method_tag(
        predicted, old_conf, it.name, learned_rules, learned_tokens
    )

    it.manual_category = new_category
    it.final_category = new_category
    it.method = "reported"
    it.was_edited = True
    receipt.primary_category = _compute_primary_category(list(receipt.items))

    rule_updated = upsert_user_learned_rule(db, user_id, it.name, new_category) if learn else False

    after_snap = _snapshot_receipt(receipt)
    after_snap["report_meta"] = {
        "item_index": item_index,
        "item_name": it.name,
        "predicted_category": predicted,
        "previous_category": old_final,
        "source_method": source_method,
        "confidence": old_conf,
        "new_category": new_category,
        "reason": reason,
        "learned": bool(rule_updated),
    }

    snapshot = GroundTruthSnapshot(
        receipt_id=receipt.id,
        user_id=user_id,
        trigger_event="report_wrong_label",
        extracted_snapshot=before_snap,
        corrected_snapshot=after_snap,
        edited_fields=[f"items[{item_index}].reported_category"],
    )
    db.add(snapshot)
    db.flush()
    db.add(
        CorrectionLog(
            receipt_id=receipt.id,
            gt_snapshot_id=snapshot.id,
            target_type="item",
            item_index=item_index,
            field_name="reported_category",
            old_value=old_final,
            new_value=new_category,
            from_confidence=old_conf,
            triggered_rule_update=rule_updated,
        )
    )
    receipt.is_user_edited = True
    receipt.edit_count = int(receipt.edit_count or 0) + 1

    db.commit()
    receipt = get_receipt_for_user(db, user_id, str(receipt.id), load_payload=True)
    learned_rules, learned_tokens = load_user_learned_maps(db, user_id)
    return serialize_db_receipt(receipt, learned_rules, learned_tokens)


def list_label_reports_db(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(CorrectionLog)
        .join(Receipt, Receipt.id == CorrectionLog.receipt_id)
        .options(selectinload(CorrectionLog.gt_snapshot))
        .where(
            Receipt.user_id == user_id,
            CorrectionLog.field_name == "reported_category",
        )
        .order_by(CorrectionLog.created_at.desc())
    ).all()

    reports: list[dict[str, Any]] = []
    for cl in rows:
        meta = (
            (cl.gt_snapshot.corrected_snapshot or {}).get("report_meta")
            if cl.gt_snapshot and isinstance(cl.gt_snapshot.corrected_snapshot, dict)
            else None
        ) or {}
        reports.append({
            "reported_at": cl.created_at.isoformat() if cl.created_at else None,
            "receipt_id": str(cl.receipt_id),
            "item_index": cl.item_index,
            "item_name": meta.get("item_name") or "",
            "predicted_category": meta.get("predicted_category") or cl.old_value,
            "previous_category": cl.old_value,
            "source_method": meta.get("source_method") or "rule",
            "confidence": cl.from_confidence,
            "new_category": cl.new_value,
            "reason": meta.get("reason"),
            "learned": bool(cl.triggered_rule_update),
        })
    return reports
