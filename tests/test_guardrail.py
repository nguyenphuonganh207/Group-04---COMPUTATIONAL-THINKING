"""Unit tests & negative sample evaluation for Receipt Guardrail (W1-11 & W1-12)."""
import csv
from pathlib import Path
from guardrail import check_receipt

NEG_DIR = Path(__file__).resolve().parent.parent / "data" / "negative_samples"


def _line(text: str, right_x: int = 400, region: str = "BODY", idx: int = 0) -> dict:
    return {
        "line_index": idx,
        "region": region,
        "text": text,
        "boxes": [{"text": text, "bbox": [50, idx * 30, right_x, idx * 30 + 20], "line_no": idx + 1}],
    }

def test_split_item_description_and_price_are_recognized():
    lines = [
        _line("SANYU STATIONERY SHOP", region="HEADER", idx=0),
        _line("DATE: 05/09/2017", region="HEADER", idx=1),
        _line("1. 2012-0013 PUNCH CARD WITH HOLE", idx=2),
        _line("1 X 11.9000 11.90 SR", idx=3),
        _line("2.2012-0011 WORKER'S CARD (1-15) 100'S", idx=4),
        _line("(WOC-115)", idx=5),
        _line("1 X 3.0000 3.00 SR", idx=6),
        _line("GST SUMMARY 0.84", region="FOOTER", idx=7),
        _line("TOTAL 14.90", region="FOOTER", idx=8),
    ]

    result = check_receipt(lines)
    print(result)

    assert result["is_receipt"] is True, f"Guardrail result: {result}"
    assert result["score"] >= 5

def _load_raw_ocr_as_lines(txt_path: Path) -> list:
    raw_boxes = []
    for line_no, raw in enumerate(txt_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        p = raw.split(",", 8)
        coords = list(map(int, p[:8]))
        xs, ys = coords[0::2], coords[1::2]
        raw_boxes.append({
            "text": p[8].strip(),
            "bbox": [min(xs), min(ys), max(xs), max(ys)],
            "line_no": line_no,
        })

    # Group boxes on the same horizontal band into SemanticLines
    raw_boxes.sort(key=lambda b: (b["bbox"][1], b["bbox"][0]))
    grouped = []
    for b in raw_boxes:
        cy = (b["bbox"][1] + b["bbox"][3]) / 2
        placed = False
        for g in grouped:
            g_cy = sum((x["bbox"][1] + x["bbox"][3]) / 2 for x in g) / len(g)
            if abs(cy - g_cy) <= 15:
                g.append(b)
                placed = True
                break
        if not placed:
            grouped.append([b])

    lines = []
    for idx, g in enumerate(grouped):
        g.sort(key=lambda x: x["bbox"][0])
        lines.append({
            "line_index": idx,
            "region": "BODY",
            "text": " ".join(x["text"] for x in g),
            "boxes": g,
        })
    return lines


def test_valid_receipt_passes():
    lines = [
        _line("F&P PHARMACY", right_x=300, region="HEADER", idx=0),
        _line("DATE: 03/04/18", right_x=250, region="HEADER", idx=1),
        _line("2 x PANADOL ACTIFAST 25.00", right_x=420, region="BODY", idx=2),
        _line("MINERAL WATER 500ML 2.60", right_x=422, region="BODY", idx=3),
        _line("VITAMIN C 10.00", right_x=419, region="BODY", idx=4),
        _line("GST 6% 2.26", right_x=420, region="FOOTER", idx=5),
        _line("TOTAL 39.86", right_x=421, region="FOOTER", idx=6),
    ]
    res = check_receipt(lines)
    assert res["is_receipt"] is True
    assert res["score"] == 8
    assert res["reasons"] == []


def test_item_price_with_trailing_currency_symbol():
    lines = [
        _line("DATE: 03/04/18", region="HEADER", idx=0),
        _line("WOx PERF-BRS MS 5.00 $", idx=1),
        _line("TAX 0.28", region="FOOTER", idx=2),
        _line("TOTAL 5.28", region="FOOTER", idx=3),
    ]
    assert check_receipt(lines)["is_receipt"] is True


def test_total_date_tax_without_items_is_rejected():
    """W1-11 criterion: total (+3) + date (+1) + tax (+1) = 5, but 0 items -> MUST reject."""
    lines = [
        _line("ACME SERVICES SDN BHD", right_x=300, region="HEADER", idx=0),
        _line("DATE: 15/03/2018", right_x=240, region="HEADER", idx=1),
        _line("GST 6% 3.00", right_x=400, region="FOOTER", idx=2),
        _line("TOTAL 53.00", right_x=400, region="FOOTER", idx=3),
    ]
    res = check_receipt(lines)
    assert res["score"] >= 5
    assert res["is_receipt"] is False
    assert any("no item line" in r.lower() for r in res["reasons"])


def test_total_qty_does_not_count_as_total_amount():
    lines = [
        _line("SOME SHOP", idx=0),
        _line("TOTAL QTY 3", idx=1),
        _line("ITEM A 5.00", idx=2),
    ]
    res = check_receipt(lines)
    assert res["is_receipt"] is False
    assert any("TOTAL" in r for r in res["reasons"])


def test_empty_or_malformed_input():
    res = check_receipt([])
    assert res["is_receipt"] is False
    assert res["score"] == 0
    assert len(res["reasons"]) > 0

# ---------------- extra tests (edge cases & safety nets) ----------------

def test_regex_sources_have_no_control_chars():
    """Guards against '\\b' being saved as a backspace char (regexes then never match)."""
    from guardrail import checker
    for name in ("SUBTOTAL_RE", "TOTAL_AMOUNT_RE", "DATE_RE", "TAX_KW_RE", "PRICE_END_RE", "NON_ITEM_LINE_RE"):
        pat = getattr(checker, name).pattern
        assert not any(ord(c) < 32 for c in pat), f"{name} contains a control character"
    raw = Path(checker.__file__).read_bytes()
    assert b"\x08" not in raw


def test_subtotal_alone_is_not_total():
    res = check_receipt([_line("ITEM A 5.00", idx=0), _line("SUB TOTAL 5.00", idx=1)])
    assert any("Missing TOTAL" in r for r in res["reasons"])
    assert res["is_receipt"] is False


def test_gst_glued_to_percent_is_tax_not_item():
    from guardrail import checker
    assert checker.TAX_KW_RE.search("GST6% 2.26")
    assert not checker._is_item_like_line("GST6% 2.26")


def test_total_and_tax_lines_are_not_items():
    from guardrail import checker
    for t in ("TOTAL 39.86", "GRAND TOTAL RM 39.86", "CASH 50.00", "CHANGE 10.14", "ROUNDING 0.02"):
        assert not checker._is_item_like_line(t), t
    assert checker._is_item_like_line("VITAMIN C 10.00")


def test_date_formats():
    from guardrail import checker
    for t in ("DATE: 03/04/18", "2018-03-12", "12 MAR 2018", "12-03-2018"):
        assert checker.DATE_RE.search(t), t
    assert not checker.DATE_RE.search("GST REG NO: 001928374650")


def test_total_variants_with_amount():
    from guardrail import checker
    for t in ("TOTAL 39.86", "Total: RM39.86", "TOTAL (RM) 39.86", "GRAND TOTAL 1,039.86"):
        assert checker._has_total_amount(t), t
    for t in ("TOTAL QTY 3", "TOTAL ITEMS 12 5.00", "TOTAL PACKAGES 3"):
        assert not checker._has_total_amount(t), t


def test_valid_receipt_without_boxes_uses_fallback():
    lines = [
        {"text": "DATE: 03/04/18"},
        {"text": "COLA 2.60"}, {"text": "MILK 5.00"}, {"text": "BREAD 3.50"},
        {"text": "GST 6% 0.60"}, {"text": "TOTAL 11.70"},
    ]
    assert check_receipt(lines)["is_receipt"] is True


def test_min_score_parameter_respected():
    lines = [_line("COLA 2.60", idx=0), _line("TOTAL 2.60", idx=1)]
    # total (+3) + 2 aligned price lines (+2) = 5
    assert check_receipt(lines, min_score=5)["is_receipt"] is True
    assert check_receipt(lines, min_score=6)["is_receipt"] is False


def test_non_dict_lines_ignored():
    assert check_receipt([None, "x", 3])["is_receipt"] is False


def test_neg02_rejected_for_missing_items_not_low_score():
    res = check_receipt(_load_raw_ocr_as_lines(NEG_DIR / "neg_02_invoice_no_items.txt"))
    assert res["score"] >= 5
    assert any("no item line" in r.lower() for r in res["reasons"])


def test_every_manifest_entry_has_file_and_description():
    with (NEG_DIR / "manifest.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        assert (NEG_DIR / row["filename"]).exists(), row["filename"]
        assert row["description"].strip()
    on_disk = {p.name for p in NEG_DIR.glob("neg_*.txt")}
    assert on_disk == {r["filename"] for r in rows}