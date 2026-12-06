"""Khung pipeline: từ một file .txt OCR đến một bản ghi cuối.

Thứ tự gọi (theo hợp đồng schema):

    load -> splitter -> guardrail -> header_footer -> item_parser
    -> categorizer -> arithmetic -> bản ghi cuối

Mỗi bước (trừ ``load``) là một *stage* được tra trong ``STAGES``. Pipeline thử
import module thật; nếu chưa có thì dùng stub trong ``stubs.py`` (dữ liệu mẫu).
Khi có code thật ``module.function`` thì pipeline tự dùng bản thật.

Chạy::

    python -m src data/sample_receipt.txt
    python -m data/ -o output/
"""
from __future__ import annotations

import argparse
import importlib
import json
import logging
import os
import sys
import threading
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set

from ..schema import stubs
from ..loader.loader import PathLike, load_ocr_file, receipt_id_from_path
from ..schema.schema import (
    CATEGORY_OTHER,
    STATUS_NEEDS_REVIEW,
    STATUS_OK,
    STATUS_REJECTED,
    empty_record,
    validate_record,
)

logger = logging.getLogger(__name__)
_ITEM_LLM_LOCK = threading.Lock()


def _should_use_item_llm() -> bool:
    """True when hybrid LLM is enabled for item_parser (follows SMART_RECEIPT_LLM & llm_override)."""
    explicit = os.environ.get("SMART_RECEIPT_ITEM_LLM", "").strip().lower()
    if explicit in ("0", "false", "off", "no"):
        return False
    try:
        from ..categorizer import llm_fallback
        return bool(llm_fallback.is_enabled())
    except Exception:  # noqa: BLE001
        return False


@dataclass(frozen=True)
class StageSpec:
    """Mô tả một bước: module thật cần có và stub thay thế."""

    name: str
    module: str
    function: str
    stub: Callable[..., Any]
    owner: str


STAGES: Dict[str, StageSpec] = {
    s.name: s
    for s in (
        StageSpec("splitter", "src.semantic_splitter.semantic_routing", "build_lines",
                  stubs.stub_build_lines, "Khôi (W1-03)"),
        StageSpec("guardrail", "src.guardrail.checker", "check_receipt",
                  stubs.stub_check_receipt, "Nguyên (W1-11)"),
        StageSpec("header_footer", "src.header_footer.extractor", "extract_header_footer",
                  stubs.stub_extract_header_footer, "Khôi (W1-04)"),
        StageSpec("item_parser", "src.item_parser.parser", "parse_items",
                  stubs.stub_parse_items, "Hà (W1-05)"),
        StageSpec("categorizer", "src.categorizer.categorizer", "categorize",
                  stubs.stub_categorize, "Thư (W1-07)"),
        StageSpec("arithmetic", "src.arithmetic", "check_arithmetic",
                  stubs.stub_check_arithmetic, "Hà (W1-06)"),
    )
}


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _int_or(v: Any, default: Optional[int]) -> Optional[int]:
    if _is_int(v):
        return v
    if isinstance(v, float):
        return int(round(v))
    return default


def _dedupe(items: Sequence[str]) -> List[str]:
    seen: Set[str] = set()
    out: List[str] = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


class Pipeline:
    """Khung pipeline.

    :param overrides: ``{stage_name: callable}`` ép dùng hàm cụ thể (hữu ích cho test).
    :param strict: True -> thiếu module thật hoặc module lỗi sẽ raise thay vì dùng stub.
    """

    def __init__(self, overrides: Optional[Dict[str, Callable[..., Any]]] = None,
                 strict: bool = False) -> None:
        self.overrides = dict(overrides or {})
        self.strict = strict
        self._resolved: Dict[str, Any] = {}
        #: Các stage dùng stub trong lần chạy gần nhất (để in ra/kiểm tra).
        self.stubs_used: Set[str] = set()

    # ---- tra mô-đun --------------------------------------------------------
    def _resolve(self, stage: str):
        """Trả về ``(callable, is_stub)``."""
        if stage in self.overrides:
            return self.overrides[stage], False
        if stage in self._resolved:
            return self._resolved[stage]
        spec = STAGES[stage]
        result = (spec.stub, True)
        try:
            func = getattr(importlib.import_module(spec.module), spec.function)
            result = (func, False)
        except ModuleNotFoundError as exc:
            if self.strict:
                raise
            if exc.name != spec.module:  # mô-đun thật có nhưng thiếu thư viện phụ thuộc
                logger.warning("Stage %s: cannot import %s (%s); using stub",
                               stage, spec.module, exc)
            else:
                logger.info("Stage %s: %s not found; using stub", stage, spec.module)
        except AttributeError:
            if self.strict:
                raise
            logger.warning("Stage %s: %s has no function %s(); using stub",
                           stage, spec.module, spec.function)
        self._resolved[stage] = result
        return result

    def _call(self, stage: str, args: tuple, warnings: List[str]) -> Any:
        func, is_stub = self._resolve(stage)
        if is_stub:
            self.stubs_used.add(stage)
        try:
            return func(*args)
        except Exception as exc:  # noqa: BLE001 - một mô-đun lỗi không được làm sập pipeline
            if self.strict or is_stub:
                raise
            logger.exception("Stage %s failed", stage)
            warnings.append(f"Stage {stage} failed ({type(exc).__name__}: {exc}); used sample stub")
            self.stubs_used.add(stage)
            return STAGES[stage].stub(*args)

    # ---- xử lý -------------------------------------------------------------
    def _complete_item(self, raw: Dict[str, Any], warnings: List[str],
                       store: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Đưa item thô của Hà về đúng schema (đủ trường, tiền là int)."""
        name = str(raw.get("name") or "").strip()
        qty = raw.get("quantity")
        if not _is_num(qty) or qty <= 0:
            qty = 1
        unit, line = _int_or(raw.get("unit_price"), None), _int_or(raw.get("line_total"), None)
        if unit is None and line is None:
            warnings.append(f"Item '{name}' skipped: no price")
            return None
        if line is None:
            line = int(round(qty * unit))
        elif unit is None:  # OCR chỉ có line total -> suy ngược đơn giá, không nhân số lượng lần hai
            unit = int(round(line / qty))

        category, confidence = raw.get("category"), raw.get("confidence")
        if category is None or confidence is None:
            func, is_stub = self._resolve("categorizer")
            if not is_stub and store is not None:
                try:
                    res = func(name, store=store)
                except TypeError:
                    res = self._call("categorizer", (name,), warnings)
                except Exception:  # noqa: BLE001
                    res = self._call("categorizer", (name,), warnings)
            else:
                res = self._call("categorizer", (name,), warnings)
            if isinstance(res, dict):
                category, confidence = res.get("category"), res.get("confidence")
            else:
                category, confidence = res
        if not isinstance(category, str) or not category:
            category = CATEGORY_OTHER
        confidence = float(confidence) if _is_num(confidence) else 0.0
        confidence = min(1.0, max(0.0, confidence))
        return {"name": name, "quantity": qty, "unit_price": unit, "line_total": line,
                "category": category, "confidence": confidence}

    def process_boxes(self, receipt_id: str, boxes: List[dict],
                      load_warnings: Optional[List[str]] = None) -> Dict[str, Any]:
        """Chạy toàn bộ pipeline từ danh sách box đã chuẩn hóa -> bản ghi cuối."""
        self.stubs_used = set()
        warnings: List[str] = list(load_warnings or [])
        rec = empty_record(receipt_id)

        if not boxes:
            rec["guardrail"]["reasons"] = ["No valid OCR boxes found"]
            rec["validation"]["warnings"] = _dedupe(warnings)
            return rec

        lines = self._call("splitter", (boxes,), warnings)

        guard = self._call("guardrail", (lines,), warnings) or {}
        score = guard.get("score")
        rec["guardrail"] = {
            "is_receipt": bool(guard.get("is_receipt")),
            "score": min(8, max(0, score)) if _is_int(score) else 0,
            "reasons": [str(r) for r in guard.get("reasons", [])],
        }
        if not rec["guardrail"]["is_receipt"]:
            # Từ chối: bỏ qua các mô-đun trích xuất, giữ store/date/total = null, items = [].
            rec["validation"] = {"status": STATUS_REJECTED, "warnings": _dedupe(warnings)}
            return rec

        hf = self._call("header_footer", (lines,), warnings) or {}
        rec["store"] = hf.get("store") or None
        rec["date"] = hf.get("date") or None
        rec["date_ambiguous"] = bool(hf.get("date_ambiguous")) and rec["date"] is not None
        if rec["date_ambiguous"]:
            warnings.append(f"Date {rec['date']} is ambiguous (DD/MM/YY vs MM/DD/YY)")
        warnings.extend(hf.get("warnings", []))

        cands = hf.get("total_candidates")
        totals = {
            "subtotal": _int_or(hf.get("subtotal"), None),
            "tax": _int_or(hf.get("tax"), 0),
            "discount": _int_or(hf.get("discount"), 0),
            "rounding": _int_or(hf.get("rounding"), 0),
            "extracted_total": _int_or(hf.get("extracted_total"), None),
            "total_candidates": [c for c in (cands or []) if _is_int(c)],
            "calculated_total": 0,
        }

        body = [ln for ln in lines if ln.get("region") == "BODY"]
        raw_items = None
        if "item_parser" not in self.overrides and _should_use_item_llm():
            try:
                from ..item_parser import llm_parser as _item_llm
                arith_func, _ = self._resolve("arithmetic")
                with _ITEM_LLM_LOCK:
                    _item_llm.set_context(dict(totals), arith_func)
                    try:
                        raw_items = _item_llm.parse_items_hybrid(body) or []
                    finally:
                        _item_llm.set_context(None, None)
            except Exception as exc:  # noqa: BLE001 - graceful fallback to rule parser
                logger.warning("Hybrid item_parser LLM failed (%s); falling back to rule parser", exc)
                raw_items = None
        if raw_items is None:
            raw_items = self._call("item_parser", (body,), warnings) or []
        items = [it for it in (self._complete_item(r, warnings, store=rec["store"]) for r in raw_items) if it]
        rec["items"] = items

        arith = self._call("arithmetic", (items, totals), warnings) or {}
        fallback_calc = sum(i["line_total"] for i in items) + totals["tax"] - totals["discount"]
        totals["calculated_total"] = _int_or(arith.get("calculated_total"), fallback_calc)
        if "extracted_total" in arith:  # Hà có thể chọn ứng viên total khớp
            totals["extracted_total"] = _int_or(arith["extracted_total"], totals["extracted_total"])
        warnings.extend(arith.get("warnings", []))
        rec["totals"] = totals

        status = arith.get("status")
        if status not in (STATUS_OK, STATUS_NEEDS_REVIEW):
            warnings.append(f"Arithmetic module returned invalid status {status!r}; set to NEEDS_REVIEW")
            status = STATUS_NEEDS_REVIEW
        rec["validation"] = {"status": status, "warnings": _dedupe(warnings)}
        return rec

    def process_file(self, path: PathLike) -> Dict[str, Any]:
        """Một file .txt OCR -> một bản ghi cuối (đã tự kiểm tra schema)."""
        loaded = load_ocr_file(path)
        rec = self.process_boxes(receipt_id_from_path(path), loaded.boxes, loaded.warnings)
        errors = validate_record(rec)
        if errors:  # lỗi lập trình ở một mô-đun nào đó -> báo rõ nhưng không làm mất kết quả
            logger.error("Record %s violates schema: %s", rec["receipt_id"], errors)
            rec["validation"]["warnings"].append(f"Schema violations: {errors}")
            if rec["validation"]["status"] == STATUS_OK:
                rec["validation"]["status"] = STATUS_NEEDS_REVIEW
        return rec


def write_json(record: Dict[str, Any], path: PathLike) -> None:
    Path(path).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_directory(input_dir: PathLike, output_dir: PathLike, pipeline: Optional[Pipeline] = None) -> Counter:
    """Chạy mọi file .txt trong thư mục; mỗi file ra một ``<receipt_id>.json``."""
    pipeline = pipeline or Pipeline()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary: Counter = Counter()
    for f in sorted(Path(input_dir).glob("*.txt")):
        try:
            rec = pipeline.process_file(f)
        except Exception as exc:  # noqa: BLE001 - một file hỏng không dừng cả lô
            logger.error("%s: failed (%s)", f.name, exc)
            summary["ERROR"] += 1
            continue
        write_json(rec, out / f"{rec['receipt_id']}.json")
        summary[rec["validation"]["status"]] += 1
    return summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m smart_receipt",
                                 description="Smart Receipt pipeline: file .txt OCR (SROIE) -> bản ghi JSON.")
    ap.add_argument("input", help="file .txt hoặc thư mục chứa các file .txt")
    ap.add_argument("-o", "--output", help="file .json (nếu input là file) hoặc thư mục (nếu input là thư mục)")
    ap.add_argument("--strict", action="store_true",
                    help="không dùng stub: thiếu mô-đun thật hoặc mô-đun lỗi thì dừng")
    ap.add_argument("-v", "--verbose", action="store_true", help="in log chi tiết")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")
    pipeline = Pipeline(strict=args.strict)
    src = Path(args.input)
    if not src.exists():
        print(f"Không tìm thấy: {src}", file=sys.stderr)
        return 1

    try:
        if src.is_dir():
            out_dir = args.output or "output"
            summary = run_directory(src, out_dir, pipeline)
            print(f"Đã xử lý {sum(summary.values())} file -> {out_dir}/  {dict(summary)}", file=sys.stderr)
            return 1 if summary.get("ERROR") else 0
        rec = pipeline.process_file(src)
    except (ModuleNotFoundError, AttributeError) as exc:
        print(f"--strict: thiếu mô-đun thật ({exc})", file=sys.stderr)
        return 1

    text = json.dumps(rec, ensure_ascii=False, indent=2)
    if args.output:
        write_json(rec, args.output)
        print(f"Đã ghi {args.output}", file=sys.stderr)
    else:
        print(text)
    if pipeline.stubs_used:
        used = ", ".join(f"{s} [{STAGES[s].owner}]" for s in sorted(pipeline.stubs_used))
        print(f"(!) Đang dùng bản ghi mẫu cho: {used}", file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
