from __future__ import annotations

import copy
import json
import re
import sys
import tempfile
import uuid
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from src.categorizer import (  # noqa: E402
    CATEGORY_OTHER,
    COICOP_NAMES,
    LEARNED_RULES,
    LEARNED_TOKENS,
    apply_correction,
    categorize_receipt,
    category_totals,
    clear_learned_rules,
    correction_count,
    corrections_per_receipt,
    learn_correction,
    learned_rules_file,
    load_learned_rules,
    needs_review,
    normalize_name,
    other_ratio,
    unlearn_correction,
)
from src.categorizer import llm_fallback  # noqa: E402
from src.loader.loader import load_ocr_file  # noqa: E402
from src.pipeline.pipeline import Pipeline  # noqa: E402
from src.semantic_splitter.semantic_routing import build_lines  # noqa: E402

from .. import storage  # noqa: E402
from ..database import get_db  # noqa: E402
from ..deps import get_optional_user, use_db_store  # noqa: E402
from ..models import User  # noqa: E402
from ..services import receipt_db_service as db_svc  # noqa: E402
from .manual_labels import (  # noqa: E402
    ManualLabelStore,
    display_label,
    item_name,
    with_display_categories,
)

router = APIRouter(prefix="/receipts", tags=["receipts"])

_PIPELINE = Pipeline()
_MANUAL = ManualLabelStore()
_RECORDS: dict[str, dict[str, Any]] = {}
_LINES: dict[str, list[dict[str, Any]]] = {}
_LOGS: dict[str, list[dict[str, Any]]] = {}
_INITIAL_TOTALS: dict[str, dict[str, int]] = {}
_REPORTED_LABELS: dict[str, dict[int, dict[str, Any]]] = {}
_LABEL_REPORTS: list[dict[str, Any]] = []
_WORKSPACE_IDS: list[str] = []
_LOADED_DATA_DIR: str | None = None

_DEFAULT_BUDGETS: dict[str, Any] = {
    "monthly_total_cents": 150000,  # RM 1,500.00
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
_BUDGETS: dict[str, Any] = copy.deepcopy(_DEFAULT_BUDGETS)

SAMPLES: list[dict[str, str]] = [
    {
        "id": "X51005442361",
        "label": "X51005442361 – TIME LESS KITCHENETTE (Nhà hàng + Bia Asahi Other)",
        "path": "raw/box/X51005442361.txt",
    },
    {
        "id": "sample_receipt",
        "label": "sample_receipt – F&P PHARMACY (Panadol 06, Nước 01, Mystery Other)",
        "path": "data/sample_receipt.txt",
    },
    {
        "id": "X51005676535",
        "label": "X51005676535 – SYARIKAT PERNIAGAAN GIN KEE (Vật liệu 05, 2-line item)",
        "path": "raw/box/X51005676535.txt",
    },
    {
        "id": "X51008164992",
        "label": "X51008164992 – ONE ONE THREE SEAFOOD RESTAURANT (Nhà hàng 11, Review)",
        "path": "raw/box/X51008164992.txt",
    },
    {
        "id": "X51005757346",
        "label": "Demo Tự học #1: X51005757346 – MR. D.I.Y. (23/03/2018 · Sửa Other -> 05)",
        "path": "raw/box/X51005757346.txt",
    },
    {
        "id": "X51007103641",
        "label": "Demo Tự học #2: X51007103641 – MR. D.I.Y. (19/04/2018 · Kiểm chứng learned_rules.json)",
        "path": "raw/box/X51007103641.txt",
    },
    {
        "id": "neg_01_restaurant_menu",
        "label": "neg_01_restaurant_menu – Mẫu không phải hóa đơn (Guardrail REJECTED)",
        "path": "data/negative_samples/neg_01_restaurant_menu.txt",
    },
]


class AnalyzeRequest(BaseModel):
    sample_id: str | None = None
    filename: str | None = None
    raw_text: str | None = None
    auto_save: bool = True
    use_llm: bool | None = None


class ItemEdit(BaseModel):
    index: int
    name: str | None = None
    quantity: float | None = None
    unit_price: int | None = None
    line_total: int | None = None


class UpdateReceiptRequest(BaseModel):
    store: str | None = None
    date: str | None = None
    extracted_total_cents: int | None = None
    items: list[ItemEdit] | None = None
    manual_labels: dict[int, str | None] | None = None


class SaveWorkspaceRequest(UpdateReceiptRequest):
    receipt_id: str | None = None


class CorrectRequest(BaseModel):
    receipt_id: str
    item_index: int
    new_category: str
    learn: bool = True


class ManualLabelRequest(BaseModel):
    receipt_id: str
    item_index: int
    manual_label: str | None = None
    learn: bool = True


class ReportWrongLabelRequest(BaseModel):
    receipt_id: str
    item_index: int
    new_category: str
    reason: str | None = None
    learn: bool = False


class BudgetUpdateRequest(BaseModel):
    monthly_total_cents: int | None = None
    category_code: str | None = None
    amount_cents: int | None = None


class ImportedReceiptItem(BaseModel):
    merchant: str
    date: str
    total: Decimal | float | int | str
    category: str | None = None
    currency: str = "USD"
    notes: str | None = None
    items: list[str] = Field(default_factory=list)
    source_file: str = "uploaded_receipt.txt"
    source_row: int | None = None
    warnings: list[str] = Field(default_factory=list)
    guardrail_status: str | None = None
    guardrail_score: int | None = None
    guardrail_reasons: list[str] = Field(default_factory=list)


class ImportParsedRequest(BaseModel):
    receipts: list[ImportedReceiptItem] = Field(default_factory=list)


def _extract_preview_lines_and_boxes(
    path: Path,
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    try:
        boxes = load_ocr_file(path).boxes or []
        lines = build_lines(boxes) if boxes else []
        preview = [
            {"region": str(ln.get("region", "BODY")), "text": str(ln.get("text", "")).strip()}
            for ln in lines
            if str(ln.get("text", "")).strip()
        ]
        return preview, boxes
    except Exception:
        return [], []


def _extract_preview_lines(path: Path) -> list[dict[str, str]]:
    preview, _ = _extract_preview_lines_and_boxes(path)
    return preview


def _to_ocr_box_text(raw_text: str) -> str:
    """Chuyển text hóa đơn thường sang định dạng 8 tọa độ OCR để đi qua đủ Pipeline 7 bước."""
    rows = []
    top = 10
    for ln in raw_text.splitlines():
        text = ln.strip()
        if not text:
            continue
        rows.append(f"0,{top},400,{top},400,{top + 14},0,{top + 14},{text}")
        top += 20
    return "\n".join(rows)


def _process_raw_text(
    raw_text: str, rid: str
) -> tuple[dict[str, Any], list[dict[str, str]], list[dict[str, Any]]]:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tf:
        tf.write(raw_text)
        tmp_path = Path(tf.name)
    try:
        loaded = load_ocr_file(tmp_path)
        if not loaded.boxes:
            synthetic = _to_ocr_box_text(raw_text)
            if synthetic:
                tmp_path.write_text(synthetic, encoding="utf-8")
        rec = _PIPELINE.process_file(tmp_path)
        rec["receipt_id"] = rid
        rec["date"] = _coerce_iso_date(rec.get("date"))
        preview_lines, ocr_boxes = _extract_preview_lines_and_boxes(tmp_path)
        return rec, preview_lines, ocr_boxes
    finally:
        tmp_path.unlink(missing_ok=True)


def _matched_learned_token(name: str) -> bool:
    if not LEARNED_TOKENS:
        return False
    words = normalize_name(name).split()
    for w in words:
        for tok in LEARNED_TOKENS:
            if w == tok or (len(w) >= 5 and len(tok) >= 5 and (w in tok or tok in w)):
                return True
    return False


def _method_tag(item: dict[str, Any]) -> str:
    cat = item.get("category")
    conf = float(item.get("confidence") or 0.0)
    if cat == CATEGORY_OTHER:
        return "other"
    if conf >= 0.99:
        return "user"
    norm = normalize_name(item.get("name") or "")
    if abs(conf - 0.85) < 0.01 or norm in LEARNED_RULES:
        return "learned"
    if abs(conf - 0.70) < 0.01 and _matched_learned_token(item.get("name") or ""):
        return "learned_token"
    if abs(conf - 0.70) < 0.01 or abs(conf - 0.65) < 0.01:
        return "fuzzy_or_context"
    if conf <= 0.80:
        return "llm_or_context"
    return "rule"


def _label_reports_file() -> Path:
    return storage.get_app_data_dir() / "label_reports.json"


def _persist_label_reports() -> None:
    path = _label_reports_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(_LABEL_REPORTS, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        pass


def _persist_state() -> None:
    storage.save_workspace_state({
        "seeded": True,
        "records": _RECORDS,
        "lines": _LINES,
        "logs": _LOGS,
        "initial_totals": _INITIAL_TOTALS,
        "reported_labels": {
            rid: {str(k): v for k, v in items.items()}
            for rid, items in _REPORTED_LABELS.items()
        },
        "label_reports": _LABEL_REPORTS,
        "workspace_ids": _WORKSPACE_IDS,
        "budgets": _BUDGETS,
        "manual_labels": _MANUAL.export_raw(),
        "learned_rules": dict(LEARNED_RULES),
    })


def reload_store() -> None:
    """Reset in-memory state and reload from APP_DATA_DIR (seeding defaults if empty)."""
    global _LOADED_DATA_DIR
    _RECORDS.clear()
    _LINES.clear()
    _LOGS.clear()
    _INITIAL_TOTALS.clear()
    _REPORTED_LABELS.clear()
    _LABEL_REPORTS.clear()
    _WORKSPACE_IDS.clear()
    _MANUAL.clear_all()
    _BUDGETS.clear()
    _BUDGETS.update(copy.deepcopy(_DEFAULT_BUDGETS))
    clear_learned_rules(persist=False)
    load_learned_rules()

    saved = storage.load_workspace_state()
    if saved and saved.get("seeded"):
        _RECORDS.update(saved.get("records") or {})
        _LINES.update(saved.get("lines") or {})
        _LOGS.update(saved.get("logs") or {})
        _INITIAL_TOTALS.update(saved.get("initial_totals") or {})
        for rid, rep_map in (saved.get("reported_labels") or {}).items():
            if isinstance(rep_map, dict):
                _REPORTED_LABELS[rid] = {int(k): v for k, v in rep_map.items()}
        if isinstance(saved.get("label_reports"), list):
            _LABEL_REPORTS.extend(saved["label_reports"])
        _WORKSPACE_IDS.extend(saved.get("workspace_ids") or [])
        saved_budgets = saved.get("budgets")
        if isinstance(saved_budgets, dict):
            if isinstance(saved_budgets.get("monthly_total_cents"), int):
                _BUDGETS["monthly_total_cents"] = saved_budgets["monthly_total_cents"]
            if isinstance(saved_budgets.get("by_category_cents"), dict):
                _BUDGETS["by_category_cents"].update(saved_budgets["by_category_cents"])
        _MANUAL.load_raw(saved.get("manual_labels"))
        saved_rules = saved.get("learned_rules")
        if isinstance(saved_rules, dict):
            LEARNED_RULES.update({str(k): str(v) for k, v in saved_rules.items()})
        _LOADED_DATA_DIR = str(storage.get_app_data_dir())
        return

    with llm_fallback.llm_override(False):
        for s in SAMPLES[:4]:
            path = ROOT / s["path"]
            if not path.exists():
                continue
            rec = _PIPELINE.process_file(path)
            rec["date"] = _coerce_iso_date(rec.get("date"))
            categorize_receipt(rec)
            rid = rec["receipt_id"]
            _MANUAL.clear(rid)
            _RECORDS[rid] = copy.deepcopy(rec)
            _LINES[rid] = _extract_preview_lines(path)
            _LOGS[rid] = []
            _INITIAL_TOTALS[rid] = category_totals(rec)
            if rid not in _WORKSPACE_IDS:
                _WORKSPACE_IDS.append(rid)

    _LOADED_DATA_DIR = str(storage.get_app_data_dir())
    _persist_state()


def _ensure_seeded() -> None:
    current_dir = str(storage.get_app_data_dir())
    if _LOADED_DATA_DIR == current_dir:
        return
    reload_store()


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


def _coerce_iso_date(value: str | None) -> str | None:
    """Convert raw OCR date strings (e.g. '23-03-18', '28 MAR 18') to ISO YYYY-MM-DD."""
    if value is None:
        return None
    cleaned = " ".join(str(value).strip().split())
    if not cleaned:
        return None
    for fmt in _OCR_DATE_FORMATS:
        try:
            parsed = datetime.strptime(cleaned, fmt).date()
            if 1990 <= parsed.year <= 2039:
                return parsed.isoformat()
        except ValueError:
            continue
    return cleaned


def _validate_iso_date(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Ngày hóa đơn phải theo định dạng YYYY-MM-DD (VD: 2026-12-04).",
        ) from exc
    return parsed.isoformat()


def _recompute_validation(rec: dict[str, Any]) -> None:
    guard = rec.get("guardrail") or {}
    if not guard.get("is_receipt", True):
        rec.setdefault("validation", {})["status"] = "REJECTED"
        return

    totals = rec.setdefault("totals", {})
    items = rec.get("items") or []
    tax = int(totals.get("tax") or 0)
    discount = int(totals.get("discount") or 0)
    rounding = int(totals.get("rounding") or 0)
    ext_total = totals.get("extracted_total")
    tol = max(min(abs(rounding), 10), 1)
    if items:
        subtotal = sum(int(it.get("line_total") or 0) for it in items)
        tax_excl = subtotal + tax - discount + rounding
        tax_incl = subtotal - discount + rounding
        if ext_total is not None and abs(int(ext_total) - tax_incl) <= abs(int(ext_total) - tax_excl):
            totals["calculated_total"] = tax_incl
        else:
            totals["calculated_total"] = tax_excl
    elif ext_total is not None:
        totals["calculated_total"] = int(ext_total)
    else:
        totals["calculated_total"] = 0

    warnings: list[str] = []
    if not rec.get("store"):
        warnings.append("Thiếu tên cửa hàng — vui lòng nhập trước khi lưu.")
    if not rec.get("date"):
        warnings.append("Thiếu ngày hóa đơn — vui lòng nhập theo dạng YYYY-MM-DD.")
    calc_total = totals.get("calculated_total")
    if ext_total is None:
        warnings.append("Thiếu tổng tiền hóa đơn — vui lòng kiểm tra hoặc nhập tay.")
    elif items and abs(int(ext_total) - int(calc_total)) > tol:
        warnings.append(
            f"Tổng tiền ({ext_total / 100:.2f}) chưa khớp tổng các món ({calc_total / 100:.2f})."
        )

    rec["validation"] = {
        "status": "OK" if not warnings else "NEEDS_REVIEW",
        "warnings": warnings,
    }


def _apply_manual_label(
    receipt_id: str,
    item_index: int,
    manual_label: str | None,
    *,
    learn: bool = True,
) -> None:
    rec = _RECORDS.get(receipt_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {receipt_id}")

    items = rec.get("items") or []
    if not 0 <= item_index < len(items):
        raise HTTPException(status_code=400, detail=f"Mặt hàng #{item_index} không tồn tại")

    item = items[item_index]
    if item.get("category") != CATEGORY_OTHER:
        raise HTTPException(
            status_code=400,
            detail="Chỉ gán tay cho mặt hàng có nhãn dự đoán Other",
        )
    if manual_label is not None and manual_label not in COICOP_NAMES:
        raise HTTPException(status_code=400, detail=f"Mã COICOP không hợp lệ: {manual_label}")

    _MANUAL.set(receipt_id, item_index, manual_label)
    if learn:
        if manual_label is not None:
            learn_correction(item.get("name") or "", manual_label)
        else:
            unlearn_correction(item.get("name") or "")


def _apply_receipt_edits(receipt_id: str, body: UpdateReceiptRequest) -> None:
    rec = _RECORDS.get(receipt_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {receipt_id}")

    fields_set = body.model_fields_set
    if "store" in fields_set:
        cleaned_store = (body.store or "").strip()
        rec["store"] = cleaned_store or None
    if "date" in fields_set:
        rec["date"] = _validate_iso_date(body.date)
        rec["date_ambiguous"] = False
    if "extracted_total_cents" in fields_set:
        if body.extracted_total_cents is not None and body.extracted_total_cents < 0:
            raise HTTPException(status_code=400, detail="Tổng tiền không được âm.")
        rec.setdefault("totals", {})["extracted_total"] = body.extracted_total_cents

    if body.items:
        items = rec.get("items") or []
        for edit in body.items:
            if not 0 <= edit.index < len(items):
                raise HTTPException(status_code=400, detail=f"Mặt hàng #{edit.index} không tồn tại")
            it = items[edit.index]
            if edit.name is not None:
                cleaned_name = edit.name.strip()
                if not cleaned_name:
                    raise HTTPException(status_code=400, detail="Tên mặt hàng không được để trống.")
                it["name"] = cleaned_name
            if edit.quantity is not None:
                if edit.quantity <= 0:
                    raise HTTPException(status_code=400, detail="Số lượng phải lớn hơn 0.")
                it["quantity"] = edit.quantity
            if edit.unit_price is not None:
                if edit.unit_price < 0:
                    raise HTTPException(status_code=400, detail="Đơn giá không được âm.")
                it["unit_price"] = edit.unit_price
            if edit.line_total is not None:
                if edit.line_total < 0:
                    raise HTTPException(status_code=400, detail="Thành tiền mặt hàng không được âm.")
                it["line_total"] = edit.line_total
            elif edit.quantity is not None or edit.unit_price is not None:
                it["line_total"] = int(round(float(it.get("quantity") or 1) * int(it.get("unit_price") or 0)))

    if body.manual_labels:
        for idx, code in body.manual_labels.items():
            _apply_manual_label(receipt_id, int(idx), code, learn=True)

    _recompute_validation(rec)


def _serialize_state(receipt_id: str) -> dict[str, Any]:
    rec = _RECORDS[receipt_id]
    log = _LOGS.get(receipt_id, [])
    labels = _MANUAL.get(receipt_id)
    reported_map = _REPORTED_LABELS.get(receipt_id, {})
    items_out = []
    for idx, it in enumerate(rec.get("items") or []):
        predicted = it.get("category")
        manual = labels.get(idx)
        rep = reported_map.get(idx)
        if rep is not None:
            shown = rep["new_category"]
            method_tag = "reported"
        elif manual is not None:
            shown = display_label(predicted, manual)
            method_tag = "manual"
        else:
            shown = display_label(predicted, None)
            method_tag = _method_tag(it)
        is_other_predicted = predicted == CATEGORY_OTHER
        items_out.append({
            **it,
            "index": idx,
            "can_edit_category": is_other_predicted,
            "needs_review": False if (manual or rep) else needs_review(it),
            "method": method_tag,
            "predicted_label": predicted,
            "manual_label": manual,
            "reported_label": rep["new_category"] if rep else None,
            "report_reason": rep.get("reason") if rep else None,
            "display_label": shown,
            "category_name": COICOP_NAMES.get(shown, "Chưa xác định (Cần người dùng gán nhãn)"),
        })
    view = _view_rec(receipt_id, rec)
    curr_totals = category_totals(view)
    init_totals = _INITIAL_TOTALS.get(receipt_id, curr_totals)
    return {
        "record": {**rec, "items": items_out},
        "saved": receipt_id in _WORKSPACE_IDS,
        "semantic_lines": _LINES.get(receipt_id, []),
        "category_totals_before": init_totals,
        "category_totals": curr_totals,
        "sum_before": sum(init_totals.values()),
        "sum_after": sum(curr_totals.values()),
        "other_ratio": round(other_ratio(view.get("items") or []), 4),
        "manual_label_count": len(labels),
        "reported_label_count": len(reported_map),
        "correction_count": correction_count(log),
        "corrections_log": log,
        "learned_rules": dict(LEARNED_RULES),
        "learned_tokens": dict(LEARNED_TOKENS),
        "learned_rules_count": len(LEARNED_RULES),
        "learned_rules_file": learned_rules_file(),
        "coicop_names": COICOP_NAMES,
    }


def _view_rec(receipt_id: str, rec: dict[str, Any]) -> dict[str, Any]:
    labels = _MANUAL.get(receipt_id)
    reported_map = _REPORTED_LABELS.get(receipt_id, {})
    if not labels and not reported_map:
        return rec
    merged: dict[int, str] = dict(labels or {})
    for idx, rep in reported_map.items():
        merged[int(idx)] = rep["new_category"]
    return {
        **rec,
        "items": with_display_categories(rec.get("items") or [], merged),
    }


@router.get("/categories")
def get_categories(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    categories = db_svc.list_db_categories(db)
    coicop_from_db = {c["code"]: c["name"] for c in categories if c["code"] != CATEGORY_OTHER} or COICOP_NAMES
    if use_db_store(user):
        learned_rules, learned_tokens = db_svc.load_user_learned_maps(db, user.id)
        return {
            "categories": categories,
            "coicop_names": coicop_from_db,
            "other": CATEGORY_OTHER,
            "learned_rules": learned_rules,
            "learned_tokens": learned_tokens,
            "learned_rules_count": len(learned_rules),
            "learned_rules_file": None,
        }
    return {
        "categories": categories,
        "coicop_names": coicop_from_db,
        "other": CATEGORY_OTHER,
        "learned_rules": dict(LEARNED_RULES),
        "learned_tokens": dict(LEARNED_TOKENS),
        "learned_rules_count": len(LEARNED_RULES),
        "learned_rules_file": learned_rules_file(),
    }


@router.get("/learned-rules")
def list_learned_rules(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        rules = db_svc.list_user_learned_rules(db, user.id)
        return {"count": len(rules), "rules": rules}
    rules = [
        {
            "scope": "demo",
            "rule_type": "item_name",
            "pattern_key": k,
            "target_value": v,
            "confidence": 0.85,
            "is_active": True,
        }
        for k, v in sorted(LEARNED_RULES.items())
    ]
    return {"count": len(rules), "rules": rules}


@router.get("/samples")
def list_samples() -> list[dict[str, str]]:
    return [s for s in SAMPLES if (ROOT / s["path"]).exists()]


@router.get("/llm-status")
def get_llm_status() -> dict[str, Any]:
    configured = llm_fallback.is_configured()
    return {
        "configured": configured,
        "default_enabled": llm_fallback.is_enabled(),
        "model": llm_fallback._model(),
        "stages": ["item_parser", "categorizer"],
    }


@router.get("/export-csv")
def export_workspace_csv(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    ws = db_svc.get_user_workspace(db, user.id) if use_db_store(user) else _get_demo_workspace()
    csv_text = db_svc.build_workspace_csv(ws)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="smart_receipt_batch_export.csv"'},
    )


def _get_demo_workspace() -> dict[str, Any]:
    _ensure_seeded()
    receipts_list = [_serialize_state(rid) for rid in _WORKSPACE_IDS if rid in _RECORDS]

    agg_before: dict[str, int] = {}
    agg_after: dict[str, int] = {}
    agg_item_counts: dict[str, int] = {}
    all_items: list[dict[str, Any]] = []
    accepted_count = 0
    review_receipt_count = 0
    rejected_count = 0
    total_spent_cents = 0

    for st in receipts_list:
        rec = st["record"]
        status = (rec.get("validation") or {}).get("status")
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
        for it in st["record"].get("items") or []:
            shown = {**it, "category": it.get("display_label", it["category"])}
            all_items.append(shown)
            cat_code = shown["category"]
            agg_item_counts[cat_code] = agg_item_counts.get(cat_code, 0) + 1

    active_logs = {rid: _LOGS.get(rid, []) for rid in _WORKSPACE_IDS if rid in _RECORDS}
    total_corrections = sum(len(v) for v in active_logs.values())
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
            "monthly_budget_cents": _BUDGETS["monthly_total_cents"],
            "budget_left_cents": _BUDGETS["monthly_total_cents"] - total_spent_cents,
            "total_items": len(all_items),
            "other_items_count": other_items_count,
            "overall_other_ratio": round(other_ratio(all_items), 4),
            "total_corrections": total_corrections,
            "avg_corrections_per_receipt": round(corrections_per_receipt(active_logs), 2),
        },
        "reports": {
            "category_totals_before": agg_before,
            "category_totals_after": agg_after,
            "category_item_counts": agg_item_counts,
            "sum_before": sum(agg_before.values()),
            "sum_after": sum(agg_after.values()),
        },
        "budgets": _BUDGETS,
        "learned_rules": dict(LEARNED_RULES),
        "learned_tokens": dict(LEARNED_TOKENS),
        "learned_rules_count": len(LEARNED_RULES),
        "coicop_names": COICOP_NAMES,
    }


@router.get("/workspace")
def get_workspace(
    category: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        return db_svc.get_user_workspace(
            db, user.id, category=category, date_from=date_from, date_to=date_to
        )
    ws = _get_demo_workspace()
    ws["categories"] = db_svc.list_db_categories(db)
    if category or date_from or date_to:
        filtered = []
        for st in ws["receipts"]:
            rec = st["record"]
            rec_date = rec.get("date") or ""
            if date_from and (not rec_date or rec_date < date_from):
                continue
            if date_to and (not rec_date or rec_date > date_to):
                continue
            if category:
                codes = {it.get("display_label", it.get("category")) for it in rec.get("items") or []}
                if category not in codes:
                    continue
            filtered.append(st)
        ws["receipts"] = filtered
    return ws


@router.post("/analyze")
def analyze_receipt(
    body: AnalyzeRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    preview_lines: list[dict[str, str]] = []
    ocr_boxes: list[dict[str, Any]] = []
    raw_text_for_db: str | None = None

    with llm_fallback.llm_override(body.use_llm):
        effective_llm = llm_fallback.is_enabled()
        if body.sample_id:
            sample = next((s for s in SAMPLES if s["id"] == body.sample_id), None)
            if not sample or not (ROOT / sample["path"]).exists():
                raise HTTPException(status_code=404, detail=f"Không tìm thấy mẫu {body.sample_id}")
            target_path = ROOT / sample["path"]
            rec = _PIPELINE.process_file(target_path)
            rec["date"] = _coerce_iso_date(rec.get("date"))
            preview_lines, ocr_boxes = _extract_preview_lines_and_boxes(target_path)
            try:
                raw_text_for_db = target_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                raw_text_for_db = None
        elif body.raw_text and body.raw_text.strip():
            rid = Path(body.filename or "UPLOADED_RECEIPT").stem
            rec, preview_lines, ocr_boxes = _process_raw_text(body.raw_text, rid)
            raw_text_for_db = body.raw_text
        else:
            raise HTTPException(status_code=400, detail="Cần chọn hóa đơn mẫu hoặc tải lên file .txt OCR.")

        if use_db_store(user):
            learned_rules, learned_tokens = db_svc.categorize_receipt_for_user(db, user.id, rec)
            state = db_svc.create_receipt_from_pipeline(
                db,
                user.id,
                rec,
                raw_text=raw_text_for_db,
                preview_lines=preview_lines,
                ocr_boxes=ocr_boxes,
                save_mode="auto" if body.auto_save else "draft",
                learned_rules=learned_rules,
                learned_tokens=learned_tokens,
            )
            state["ai_mode"] = "hybrid" if effective_llm else "offline"
            state["llm_configured"] = llm_fallback.is_configured()
            return state

        _ensure_seeded()
        categorize_receipt(rec)
        rid = rec["receipt_id"]
        _RECORDS[rid] = copy.deepcopy(rec)
        _LINES[rid] = preview_lines
        _LOGS[rid] = []
        _MANUAL.clear(rid)
        _REPORTED_LABELS.pop(rid, None)
        _INITIAL_TOTALS[rid] = category_totals(rec)
        if body.auto_save and rid not in _WORKSPACE_IDS:
            _WORKSPACE_IDS.insert(0, rid)
        _persist_state()
        state = _serialize_state(rid)
        state["ai_mode"] = "hybrid" if effective_llm else "offline"
        state["llm_configured"] = llm_fallback.is_configured()
        return state


_TRAILING_AMOUNT_RE = re.compile(r"^(.*?)(?:\s+(?:RM|SGD|USD|\$)?\s*(\d+(?:\.\d{1,2})?))\s*$")


def _to_cents(value: Decimal | float | int | str) -> int:
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Giá trị tổng tiền không hợp lệ: {value}") from exc
    return max(0, int((dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))


def _build_imported_items(raw_items: list[str], total_cents: int, fallback_name: str) -> list[dict[str, Any]]:
    cleaned = [line.strip() for line in raw_items if isinstance(line, str) and line.strip()]
    if not cleaned:
        return [{
            "name": fallback_name or "Receipt purchase",
            "quantity": 1,
            "unit_price": total_cents,
            "line_total": total_cents,
        }]

    parsed: list[dict[str, Any]] = []
    has_any_amount = False
    for line in cleaned:
        match = _TRAILING_AMOUNT_RE.match(line)
        if match and match.group(1).strip():
            amount = _to_cents(match.group(2))
            has_any_amount = True
            parsed.append({
                "name": match.group(1).strip(),
                "quantity": 1,
                "unit_price": amount,
                "line_total": amount,
            })
        else:
            parsed.append({
                "name": line,
                "quantity": 1,
                "unit_price": 0,
                "line_total": 0,
            })

    if not has_any_amount:
        per_item = total_cents // len(parsed)
        remainder = total_cents - per_item * len(parsed)
        for idx, item in enumerate(parsed):
            amt = per_item + (remainder if idx == 0 else 0)
            item["unit_price"] = amt
            item["line_total"] = amt
    return parsed


@router.post("/import-parsed")
def import_parsed_receipts(
    body: ImportParsedRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Lưu danh sách hóa đơn đã qua bước Parse/Review vào Workspace chung (BE-03)."""
    if not body.receipts:
        raise HTTPException(status_code=400, detail="Danh sách hóa đơn cần lưu đang rỗng.")

    is_db = use_db_store(user)
    if not is_db:
        _ensure_seeded()

    saved_ids: list[str] = []
    skipped: list[dict[str, str]] = []

    for idx, item in enumerate(body.receipts):
        g_status = (item.guardrail_status or "").strip().upper()
        if g_status == "REJECTED":
            skipped.append({
                "source_file": item.source_file,
                "merchant": item.merchant,
                "reason": "Guardrail REJECTED",
            })
            continue

        total_cents = _to_cents(item.total)
        items_list = _build_imported_items(item.items, total_cents, item.merchant)
        calc_total = sum(it["line_total"] for it in items_list)

        base_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(item.source_file).stem).strip("_") or "RECEIPT"
        row_suffix = f"_r{item.source_row}" if item.source_row is not None else ""
        rid = f"IMP_{base_stem}{row_suffix}_{uuid.uuid4().hex[:6]}"

        val_status = "NEEDS_REVIEW" if (item.warnings or g_status == "NEEDS_REVIEW") else "OK"
        rec: dict[str, Any] = {
            "receipt_id": rid,
            "source_file": item.source_file,
            "currency": item.currency or "USD",
            "notes": item.notes,
            "guardrail": {
                "is_receipt": True,
                "score": item.guardrail_score if item.guardrail_score is not None else 5,
                "reasons": list(item.guardrail_reasons),
            },
            "store": item.merchant.strip() or "Unknown Merchant",
            "date": item.date,
            "items": items_list,
            "totals": {
                "extracted_total": total_cents,
                "calculated_total": calc_total,
            },
            "validation": {
                "status": val_status,
                "warnings": list(item.warnings),
            },
        }
        preview = [
            {"region": "BODY", "text": text}
            for text in item.items
            if isinstance(text, str) and text.strip()
        ]

        if is_db:
            learned_rules, learned_tokens = db_svc.categorize_receipt_for_user(db, user.id, rec)
            if item.category and item.category in COICOP_NAMES:
                for line_item in rec["items"]:
                    if line_item.get("category") == CATEGORY_OTHER:
                        line_item["category"] = item.category
                        line_item["confidence"] = 0.99
            created = db_svc.create_receipt_from_pipeline(
                db,
                user.id,
                rec,
                raw_text="\n".join(t for t in item.items if isinstance(t, str)),
                preview_lines=preview,
                ocr_boxes=None,
                save_mode="import",
                learned_rules=learned_rules,
                learned_tokens=learned_tokens,
            )
            saved_ids.append(created["record"]["receipt_id"])
            continue

        categorize_receipt(rec)
        if item.category and item.category in COICOP_NAMES:
            for line_item in rec["items"]:
                if line_item.get("category") == CATEGORY_OTHER:
                    line_item["category"] = item.category
                    line_item["confidence"] = 0.99

        _RECORDS[rid] = copy.deepcopy(rec)
        _LINES[rid] = preview
        _LOGS[rid] = []
        _MANUAL.clear(rid)
        _INITIAL_TOTALS[rid] = category_totals(rec)
        if rid not in _WORKSPACE_IDS:
            _WORKSPACE_IDS.insert(0, rid)
        saved_ids.append(rid)

    if not is_db and saved_ids:
        _persist_state()

    ws = db_svc.get_user_workspace(db, user.id) if is_db else _get_demo_workspace()
    return {
        "saved_ids": saved_ids,
        "saved_count": len(saved_ids),
        "skipped": skipped,
        "workspace": ws,
    }


@router.post("/save")
def save_to_workspace(
    body: SaveWorkspaceRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        rid = body.receipt_id
        if rid:
            receipt = db_svc.get_receipt_for_user(db, user.id, rid, load_payload=True)
            if not receipt.guardrail_is_receipt:
                raise HTTPException(
                    status_code=400,
                    detail="Hóa đơn bị Guardrail từ chối (REJECTED), không thể lưu vào Workspace.",
                )
            if receipt.save_mode == "draft":
                receipt.save_mode = "manual"
            has_edits = bool(body.model_fields_set - {"receipt_id"})
            if has_edits:
                saved_state = db_svc.apply_receipt_edits_db(
                    db, user.id, receipt, body, trigger_event="save_with_edits"
                )
            else:
                db.commit()
                learned_rules, learned_tokens = db_svc.load_user_learned_maps(db, user.id)
                saved_state = db_svc.serialize_db_receipt(receipt, learned_rules, learned_tokens)
        elif body.store or body.extracted_total_cents is not None:
            saved_state = db_svc.create_manual_receipt_db(
                db,
                user.id,
                store=body.store,
                date_str=body.date,
                extracted_total_cents=body.extracted_total_cents,
            )
        else:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {rid}")

        ws = db_svc.get_user_workspace(db, user.id)
        ws["saved_receipt"] = saved_state
        return ws

    _ensure_seeded()
    rid = body.receipt_id
    if rid and rid in _RECORDS:
        rec = _RECORDS[rid]
        if not (rec.get("guardrail") or {}).get("is_receipt", True):
            raise HTTPException(
                status_code=400,
                detail="Hóa đơn bị Guardrail từ chối (REJECTED), không thể lưu vào Workspace.",
            )
        has_edits = bool(body.model_fields_set - {"receipt_id"})
        if has_edits:
            _apply_receipt_edits(rid, body)
    elif not rid and (body.store or body.extracted_total_cents is not None):
        rid = f"MANUAL_{uuid.uuid4().hex[:8].upper()}"
        cleaned_store = (body.store or "").strip() or None
        validated_date = _validate_iso_date(body.date)
        total_cents = body.extracted_total_cents
        if total_cents is not None and total_cents < 0:
            raise HTTPException(status_code=400, detail="Tổng tiền không được âm.")
        rec = {
            "receipt_id": rid,
            "guardrail": {"is_receipt": True, "score": 8, "reasons": ["Manual entry"]},
            "store": cleaned_store,
            "date": validated_date,
            "date_ambiguous": False,
            "items": [],
            "totals": {
                "subtotal": total_cents,
                "tax": 0,
                "discount": 0,
                "rounding": 0,
                "extracted_total": total_cents,
                "total_candidates": [total_cents] if total_cents is not None else [],
                "calculated_total": total_cents or 0,
            },
            "validation": {"status": "OK", "warnings": []},
        }
        _RECORDS[rid] = rec
        _LINES[rid] = []
        _LOGS[rid] = []
        _MANUAL.clear(rid)
        _INITIAL_TOTALS[rid] = {}
        _recompute_validation(rec)
    else:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {rid}")

    if rid not in _WORKSPACE_IDS:
        _WORKSPACE_IDS.insert(0, rid)
    _persist_state()
    ws = _get_demo_workspace()
    ws["saved_receipt"] = _serialize_state(rid)
    return ws


@router.delete("/workspace/{receipt_id}")
def delete_from_workspace(
    receipt_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        return db_svc.delete_receipt_db(db, user.id, receipt_id)
    _ensure_seeded()
    if receipt_id in _WORKSPACE_IDS:
        _WORKSPACE_IDS.remove(receipt_id)
        _persist_state()
    return _get_demo_workspace()


@router.post("/correct")
def correct_item(
    body: CorrectRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        return db_svc.apply_correction_db(
            db, user.id, body.receipt_id, body.item_index, body.new_category, learn=body.learn
        )
    _ensure_seeded()
    rid = body.receipt_id
    if rid not in _RECORDS:
        raise HTTPException(status_code=404, detail=f"Chưa nạp hóa đơn {rid}. Hãy bấm Phân tích trước.")
    rec = _RECORDS[rid]
    items = rec.get("items") or []
    if not 0 <= body.item_index < len(items):
        raise HTTPException(status_code=400, detail=f"Mặt hàng #{body.item_index} không tồn tại")
    if items[body.item_index].get("category") != CATEGORY_OTHER:
        raise HTTPException(
            status_code=400,
            detail="Chỉ cho phép sửa nhãn mặt hàng thuộc nhóm Other để lưu vào learned_rules.json",
        )
    log = _LOGS.setdefault(rid, [])
    try:
        apply_correction(rec, body.item_index, body.new_category, log, learn=body.learn)
    except (IndexError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _persist_state()
    return _serialize_state(rid)


@router.post("/manual-label")
def set_manual_label(
    body: ManualLabelRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        return db_svc.apply_manual_label_db(
            db, user.id, body.receipt_id, body.item_index, body.manual_label, learn=body.learn
        )
    _ensure_seeded()
    _apply_manual_label(body.receipt_id, body.item_index, body.manual_label, learn=body.learn)
    _persist_state()
    return _serialize_state(body.receipt_id)


@router.post("/report-label")
def report_wrong_label(
    body: ReportWrongLabelRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Report a misclassified item (AI, Rule, or Learned) and immediately fix its label."""
    if body.new_category not in COICOP_NAMES or body.new_category == CATEGORY_OTHER:
        raise HTTPException(status_code=400, detail=f"Mã COICOP không hợp lệ: {body.new_category}")
    cleaned_reason = (body.reason or "").strip()[:300] or None

    if use_db_store(user):
        return db_svc.report_wrong_label_db(
            db,
            user.id,
            body.receipt_id,
            body.item_index,
            body.new_category,
            reason=cleaned_reason,
            learn=body.learn,
        )

    _ensure_seeded()
    rid = body.receipt_id
    if rid not in _RECORDS:
        raise HTTPException(status_code=404, detail=f"Chưa nạp hóa đơn {rid}.")
    rec = _RECORDS[rid]
    items = rec.get("items") or []
    if not 0 <= body.item_index < len(items):
        raise HTTPException(status_code=400, detail=f"Mặt hàng #{body.item_index} không tồn tại")

    it = items[body.item_index]
    predicted = it.get("category") or CATEGORY_OTHER
    prev_rep = _REPORTED_LABELS.get(rid, {}).get(body.item_index)
    prev_shown = (
        prev_rep["new_category"]
        if prev_rep is not None
        else (_MANUAL.get(rid).get(body.item_index) or predicted)
    )
    source_method = _method_tag(it)
    conf = float(it.get("confidence") or 0.0)
    now_iso = datetime.now(timezone.utc).isoformat()

    report_entry = {
        "reported_at": now_iso,
        "receipt_id": rid,
        "item_index": body.item_index,
        "item_name": item_name(it),
        "predicted_category": predicted,
        "previous_category": prev_shown,
        "source_method": source_method,
        "confidence": conf,
        "new_category": body.new_category,
        "reason": cleaned_reason,
        "learned": bool(body.learn),
    }
    _REPORTED_LABELS.setdefault(rid, {})[body.item_index] = report_entry
    _LABEL_REPORTS.append(report_entry)
    _LOGS.setdefault(rid, []).append({
        "type": "report_wrong_label",
        "item_index": body.item_index,
        "item_name": item_name(it),
        "from_category": predicted,
        "to_category": body.new_category,
        "from_method": source_method,
        "from_confidence": conf,
        "reason": cleaned_reason,
        "learned": bool(body.learn),
        "timestamp": now_iso,
    })
    if body.learn:
        learn_correction(item_name(it), body.new_category)
    _persist_label_reports()
    _persist_state()
    return _serialize_state(rid)


@router.get("/label-reports")
def list_label_reports(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        reports = db_svc.list_label_reports_db(db, user.id)
        return {"count": len(reports), "reports": reports}
    _ensure_seeded()
    return {"count": len(_LABEL_REPORTS), "reports": list(reversed(_LABEL_REPORTS))}


@router.get("/manual-labels/export")
def export_manual_labels(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        return db_svc.export_manual_labels_db(db, user.id)
    _ensure_seeded()
    pairs = []
    for rid in sorted(_MANUAL.receipt_ids()):
        items = _RECORDS.get(rid, {}).get("items") or []
        for index, code in sorted(_MANUAL.get(rid).items()):
            if index < len(items):
                pairs.append({
                    "receipt_id": rid,
                    "item_index": index,
                    "item_name": item_name(items[index]),
                    "predicted_label": items[index].get("category"),
                    "manual_label": code,
                })
    return {"count": len(pairs), "pairs": pairs}


@router.post("/budgets")
def update_budget(
    body: BudgetUpdateRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        db_svc.upsert_user_budget(
            db,
            user.id,
            monthly_total_cents=body.monthly_total_cents,
            category_code=body.category_code,
            amount_cents=body.amount_cents,
        )
        return db_svc.get_user_workspace(db, user.id)
    _ensure_seeded()
    if body.monthly_total_cents is not None and body.monthly_total_cents >= 0:
        _BUDGETS["monthly_total_cents"] = body.monthly_total_cents
    if body.category_code and body.amount_cents is not None and body.amount_cents >= 0:
        _BUDGETS["by_category_cents"][body.category_code] = body.amount_cents
    _persist_state()
    return _get_demo_workspace()


@router.post("/clear-learned")
def reset_learned(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        db_svc.clear_user_learned_rules(db, user.id)
        learned_rules, learned_tokens = db_svc.load_user_learned_maps(db, user.id)
        return {
            "learned_rules": learned_rules,
            "learned_tokens": learned_tokens,
            "learned_rules_count": len(learned_rules),
        }
    _ensure_seeded()
    clear_learned_rules()
    _persist_state()
    return {
        "learned_rules": dict(LEARNED_RULES),
        "learned_tokens": dict(LEARNED_TOKENS),
        "learned_rules_count": len(LEARNED_RULES),
    }


@router.get("/{receipt_id}/payload")
def get_receipt_payload(
    receipt_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        return db_svc.get_receipt_payload_db(db, user.id, receipt_id)
    _ensure_seeded()
    if receipt_id not in _RECORDS:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {receipt_id}")
    return {
        "receipt_id": receipt_id,
        "raw_text": None,
        "semantic_lines": _LINES.get(receipt_id, []),
        "ocr_boxes": [],
        "created_at": None,
    }


@router.get("/{receipt_id}/snapshots")
def get_receipt_snapshots(
    receipt_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        snaps = db_svc.get_receipt_snapshots_db(db, user.id, receipt_id)
        return {"receipt_id": receipt_id, "count": len(snaps), "snapshots": snaps}
    _ensure_seeded()
    if receipt_id not in _RECORDS:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {receipt_id}")
    return {"receipt_id": receipt_id, "count": 0, "snapshots": []}


@router.get("/{receipt_id}/corrections")
def get_receipt_corrections(
    receipt_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        logs = db_svc.get_receipt_corrections_db(db, user.id, receipt_id)
        return {"receipt_id": receipt_id, "count": len(logs), "corrections": logs}
    _ensure_seeded()
    if receipt_id not in _RECORDS:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {receipt_id}")
    logs = _LOGS.get(receipt_id, [])
    return {"receipt_id": receipt_id, "count": len(logs), "corrections": logs}


@router.get("/{receipt_id}")
def get_receipt_detail(
    receipt_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        receipt = db_svc.get_receipt_for_user(db, user.id, receipt_id, load_payload=True)
        learned_rules, learned_tokens = db_svc.load_user_learned_maps(db, user.id)
        return db_svc.serialize_db_receipt(receipt, learned_rules, learned_tokens)
    _ensure_seeded()
    if receipt_id not in _RECORDS:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {receipt_id}")
    return _serialize_state(receipt_id)


@router.patch("/{receipt_id}")
def update_receipt(
    receipt_id: str,
    body: UpdateReceiptRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if use_db_store(user):
        receipt = db_svc.get_receipt_for_user(db, user.id, receipt_id, load_payload=True)
        return db_svc.apply_receipt_edits_db(db, user.id, receipt, body, trigger_event="patch_edit")
    _ensure_seeded()
    _apply_receipt_edits(receipt_id, body)
    _persist_state()
    return _serialize_state(receipt_id)
