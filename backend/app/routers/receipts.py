from __future__ import annotations

import copy
import re
import sys
import tempfile
import uuid
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from src.categorizer import (  # noqa: E402
    CATEGORY_OTHER,
    COICOP_NAMES,
    LEARNED_RULES,
    apply_correction,
    categorize_receipt,
    category_totals,
    clear_learned_rules,
    correction_count,
    corrections_per_receipt,
    needs_review,
    other_ratio,
)
from src.loader.loader import load_ocr_file  # noqa: E402
from src.pipeline.pipeline import Pipeline  # noqa: E402
from src.semantic_splitter.semantic_routing import build_lines  # noqa: E402

from .. import storage  # noqa: E402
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


class CorrectRequest(BaseModel):
    receipt_id: str
    item_index: int
    new_category: str
    learn: bool = True


class ManualLabelRequest(BaseModel):
    receipt_id: str
    item_index: int
    manual_label: str | None = None


class SaveWorkspaceRequest(BaseModel):
    receipt_id: str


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


def _extract_preview_lines(path: Path) -> list[dict[str, str]]:
    try:
        boxes = load_ocr_file(path).boxes
        lines = build_lines(boxes) if boxes else []
        return [
            {"region": str(ln.get("region", "BODY")), "text": str(ln.get("text", "")).strip()}
            for ln in lines
            if str(ln.get("text", "")).strip()
        ]
    except Exception:
        return []


def _method_tag(item: dict[str, Any]) -> str:
    cat = item.get("category")
    conf = float(item.get("confidence") or 0.0)
    if cat == CATEGORY_OTHER:
        return "other"
    if conf >= 0.99:
        return "user"
    if abs(conf - 0.85) < 0.01:
        return "learned"
    if abs(conf - 0.70) < 0.01 or abs(conf - 0.65) < 0.01:
        return "fuzzy_or_context"
    if conf <= 0.80:
        return "llm_or_context"
    return "rule"


def _persist_state() -> None:
    storage.save_workspace_state({
        "seeded": True,
        "records": _RECORDS,
        "lines": _LINES,
        "logs": _LOGS,
        "initial_totals": _INITIAL_TOTALS,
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
    _WORKSPACE_IDS.clear()
    _MANUAL.clear_all()
    _BUDGETS.clear()
    _BUDGETS.update(copy.deepcopy(_DEFAULT_BUDGETS))
    clear_learned_rules()

    saved = storage.load_workspace_state()
    if saved and saved.get("seeded"):
        _RECORDS.update(saved.get("records") or {})
        _LINES.update(saved.get("lines") or {})
        _LOGS.update(saved.get("logs") or {})
        _INITIAL_TOTALS.update(saved.get("initial_totals") or {})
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

    for s in SAMPLES[:4]:
        path = ROOT / s["path"]
        if not path.exists():
            continue
        rec = _PIPELINE.process_file(path)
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


def _serialize_state(receipt_id: str) -> dict[str, Any]:
    rec = _RECORDS[receipt_id]
    log = _LOGS.get(receipt_id, [])
    labels = _MANUAL.get(receipt_id)
    items_out = []
    for idx, it in enumerate(rec.get("items") or []):
        predicted = it.get("category")
        manual = labels.get(idx)
        shown = display_label(predicted, manual)
        items_out.append({
            **it,
            "index": idx,
            "needs_review": False if manual else needs_review(it),
            "method": "manual" if manual else _method_tag(it),
            "predicted_label": predicted,
            "manual_label": manual,
            "display_label": shown,
            "category_name": COICOP_NAMES.get(shown, "Chưa xác định (Cần người dùng gán nhãn)"),
        })
    view = _view_rec(receipt_id, rec)
    curr_totals = category_totals(view)
    init_totals = _INITIAL_TOTALS.get(receipt_id, curr_totals)
    return {
        "record": {**rec, "items": items_out},
        "semantic_lines": _LINES.get(receipt_id, []),
        "category_totals_before": init_totals,
        "category_totals": curr_totals,
        "sum_before": sum(init_totals.values()),
        "sum_after": sum(curr_totals.values()),
        "other_ratio": round(other_ratio(view.get("items") or []), 4),
        "manual_label_count": len(labels),
        "correction_count": correction_count(log),
        "corrections_log": log,
        "learned_rules": dict(LEARNED_RULES),
        "coicop_names": COICOP_NAMES,
    }


def _view_rec(receipt_id: str, rec: dict[str, Any]) -> dict[str, Any]:
    labels = _MANUAL.get(receipt_id)
    if not labels:
        return rec
    return {
        **rec,
        "items": with_display_categories(rec.get("items") or [], labels),
    }


@router.get("/categories")
def get_categories() -> dict[str, Any]:
    return {
        "coicop_names": COICOP_NAMES,
        "other": CATEGORY_OTHER,
        "learned_rules": dict(LEARNED_RULES),
    }


@router.get("/samples")
def list_samples() -> list[dict[str, str]]:
    return [s for s in SAMPLES if (ROOT / s["path"]).exists()]


@router.get("/workspace")
def get_workspace() -> dict[str, Any]:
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
        "coicop_names": COICOP_NAMES,
    }


@router.post("/analyze")
def analyze_receipt(body: AnalyzeRequest) -> dict[str, Any]:
    _ensure_seeded()
    preview_lines: list[dict[str, str]] = []
    if body.sample_id:
        sample = next((s for s in SAMPLES if s["id"] == body.sample_id), None)
        if not sample or not (ROOT / sample["path"]).exists():
            raise HTTPException(status_code=404, detail=f"Không tìm thấy mẫu {body.sample_id}")
        target_path = ROOT / sample["path"]
        rec = _PIPELINE.process_file(target_path)
        preview_lines = _extract_preview_lines(target_path)
    elif body.raw_text and body.raw_text.strip():
        rid = Path(body.filename or "UPLOADED_RECEIPT").stem
        with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tf:
            tf.write(body.raw_text)
            tmp_path = Path(tf.name)
        try:
            rec = _PIPELINE.process_file(tmp_path)
            rec["receipt_id"] = rid
            preview_lines = _extract_preview_lines(tmp_path)
        finally:
            tmp_path.unlink(missing_ok=True)
    else:
        raise HTTPException(status_code=400, detail="Cần chọn hóa đơn mẫu hoặc tải lên file .txt OCR.")

    categorize_receipt(rec)
    rid = rec["receipt_id"]
    _RECORDS[rid] = copy.deepcopy(rec)
    _LINES[rid] = preview_lines
    _LOGS[rid] = []
    _MANUAL.clear(rid)
    _INITIAL_TOTALS[rid] = category_totals(rec)
    if body.auto_save and rid not in _WORKSPACE_IDS:
        _WORKSPACE_IDS.insert(0, rid)
    _persist_state()
    return _serialize_state(rid)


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
def import_parsed_receipts(body: ImportParsedRequest) -> dict[str, Any]:
    """Lưu danh sách hóa đơn đã qua bước Parse/Review vào Workspace chung (BE-03)."""
    _ensure_seeded()
    if not body.receipts:
        raise HTTPException(status_code=400, detail="Danh sách hóa đơn cần lưu đang rỗng.")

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
        categorize_receipt(rec)
        if item.category and item.category in COICOP_NAMES:
            for line_item in rec["items"]:
                if line_item.get("category") == CATEGORY_OTHER:
                    line_item["category"] = item.category
                    line_item["confidence"] = 0.99

        _RECORDS[rid] = copy.deepcopy(rec)
        _LINES[rid] = [
            {"region": "BODY", "text": text}
            for text in item.items
            if isinstance(text, str) and text.strip()
        ]
        _LOGS[rid] = []
        _MANUAL.clear(rid)
        _INITIAL_TOTALS[rid] = category_totals(rec)
        if rid not in _WORKSPACE_IDS:
            _WORKSPACE_IDS.insert(0, rid)
        saved_ids.append(rid)

    if saved_ids:
        _persist_state()

    return {
        "saved_ids": saved_ids,
        "saved_count": len(saved_ids),
        "skipped": skipped,
        "workspace": get_workspace(),
    }


@router.post("/save")
def save_to_workspace(body: SaveWorkspaceRequest) -> dict[str, Any]:
    _ensure_seeded()
    rid = body.receipt_id
    if rid not in _RECORDS:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {rid}")
    if rid not in _WORKSPACE_IDS:
        _WORKSPACE_IDS.insert(0, rid)
        _persist_state()
    return get_workspace()


@router.delete("/workspace/{receipt_id}")
def delete_from_workspace(receipt_id: str) -> dict[str, Any]:
    _ensure_seeded()
    if receipt_id in _WORKSPACE_IDS:
        _WORKSPACE_IDS.remove(receipt_id)
        _persist_state()
    return get_workspace()


@router.post("/correct")
def correct_item(body: CorrectRequest) -> dict[str, Any]:
    _ensure_seeded()
    rid = body.receipt_id
    if rid not in _RECORDS:
        raise HTTPException(status_code=404, detail=f"Chưa nạp hóa đơn {rid}. Hãy bấm Phân tích trước.")
    rec = _RECORDS[rid]
    log = _LOGS.setdefault(rid, [])
    try:
        apply_correction(rec, body.item_index, body.new_category, log, learn=body.learn)
    except (IndexError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _persist_state()
    return _serialize_state(rid)


@router.post("/manual-label")
def set_manual_label(body: ManualLabelRequest) -> dict[str, Any]:
    _ensure_seeded()
    rec = _RECORDS.get(body.receipt_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hóa đơn {body.receipt_id}")

    items = rec.get("items") or []
    if not 0 <= body.item_index < len(items):
        raise HTTPException(status_code=400, detail=f"Mặt hàng #{body.item_index} không tồn tại")

    item = items[body.item_index]
    if item.get("category") != CATEGORY_OTHER:
        raise HTTPException(status_code=400, detail="Chỉ gán tay cho mặt hàng có nhãn dự đoán Other")
    if body.manual_label is not None and body.manual_label not in COICOP_NAMES:
        raise HTTPException(status_code=400, detail=f"Mã COICOP không hợp lệ: {body.manual_label}")

    _MANUAL.set(body.receipt_id, body.item_index, body.manual_label)
    _persist_state()
    return _serialize_state(body.receipt_id)


@router.get("/manual-labels/export")
def export_manual_labels() -> dict[str, Any]:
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
def update_budget(body: BudgetUpdateRequest) -> dict[str, Any]:
    _ensure_seeded()
    if body.monthly_total_cents is not None and body.monthly_total_cents >= 0:
        _BUDGETS["monthly_total_cents"] = body.monthly_total_cents
    if body.category_code and body.amount_cents is not None and body.amount_cents >= 0:
        _BUDGETS["by_category_cents"][body.category_code] = body.amount_cents
    _persist_state()
    return get_workspace()


@router.post("/clear-learned")
def reset_learned() -> dict[str, Any]:
    _ensure_seeded()
    clear_learned_rules()
    _persist_state()
    return {"learned_rules": dict(LEARNED_RULES)}
