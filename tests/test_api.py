from item_parser import run


def _line(region, text):
    return {"region": region, "text": text}


BODY_LINES = [
    _line("BODY", "2 x PANADOL 25.00"),
    _line("BODY", "MINERAL WATER 2.60"),
    _line("BODY", "MYSTERY ITEM 5.00"),
]


def test_ok_receipt():
    lines = BODY_LINES + [_line("FOOTER", "TOTAL 32.60")]
    result = run(lines, [3260])
    assert result["validation"]["status"] == "OK"
    assert len(result["items"]) == 3
    assert result["totals"]["calculated_total"] == 3260
    assert result["totals"]["extracted_total"] == 3260


def test_mismatch_needs_review():
    result = run(BODY_LINES, [3280])
    assert result["validation"]["status"] == "NEEDS_REVIEW"
    assert result["totals"]["calculated_total"] == 3260


def test_footer_tax_is_counted():
    lines = [_line("BODY", "COLA 10.00"), _line("FOOTER", "GST 6% 0.60")]
    result = run(lines, [1060])
    assert result["totals"]["tax"] == 60
    assert result["validation"]["status"] == "OK"


def test_malformed_line_does_not_crash():
    lines = [None, "garbage", _line("BODY", "COLA 2.60")]
    result = run(lines, [260])
    skipped = [w for w in result["validation"]["warnings"] if "skipped" in w]
    assert len(skipped) == 2
    assert result["validation"]["status"] == "OK"


def test_empty_input_does_not_crash():
    result = run([], [])
    assert result["items"] == []
    assert result["totals"]["extracted_total"] is None
    assert result["validation"]["status"] == "NEEDS_REVIEW"
    assert run(None)["validation"]["status"] == "NEEDS_REVIEW"


def test_output_matches_schema_keys():
    result = run(BODY_LINES, [3260])
    assert set(result) == {"items", "totals", "validation"}
    assert set(result["totals"]) == {
        "subtotal", "tax", "discount", "rounding",
        "extracted_total", "total_candidates", "calculated_total",
    }
    assert set(result["validation"]) == {"status", "warnings"}

def test_package_exports_pipeline_names():
    import item_parser

    assert callable(item_parser.parse_items)
    assert callable(item_parser.run)