from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _upload_text(filename: str, content: str):
    return client.post(
        "/api/receipts/parse",
        files=[("files", (filename, content, "text/plain"))],
    )


def _ocr_row(text: str, top: int) -> str:
    return f"0,{top},200,{top},200,{top + 10},0,{top + 10},{text}"


def test_txt_receipt_is_parsed_and_guardrail_accepts():
    content = """SANYU STATIONERY SHOP
DATE: 2025-01-05
PUNCH CARD 11.90
WORKER CARD 3.00
PEN SET 2.50
GST 0.84 SGD
TOTAL 18.24 SGD
"""

    response = _upload_text("receipt.txt", content)

    assert response.status_code == 200
    result = response.json()
    assert len(result["receipts"]) == 1
    assert result["guardrail_results"][0]["status"] == "ACCEPTED"
    assert result["guardrail_results"][0]["is_receipt"] is True


def test_statement_receipt_is_rejected_by_guardrail():
    content = """ACME STATEMENT OF ACCOUNT
DATE: 2025-01-05
MILK 2.00
TOTAL 2.00
BALANCE B/F 50.00
"""

    response = _upload_text("statement.txt", content)

    assert response.status_code == 200
    guardrail = response.json()["guardrail_results"][0]
    assert guardrail["status"] == "REJECTED"
    assert guardrail["is_receipt"] is False
    assert guardrail["reasons"]
    assert any("defaulted to USD" in reason for reason in guardrail["reasons"])


def test_missing_date_is_returned_for_manual_review():
    response = _upload_text("incomplete.txt", "SHOP\nMILK 2.00\nTOTAL 2.00 SGD\n")

    assert response.status_code == 200
    result = response.json()
    assert result["guardrail_results"][0]["status"] == "NEEDS_REVIEW"
    assert result["errors"][0]["message"].startswith("Could not find a date")


def test_structured_csv_is_parsed_without_running_ocr_guardrail():
    response = client.post(
        "/api/receipts/parse",
        files=[(
            "files",
            ("receipts.csv", "merchant,date,total,currency\nMarket,2025-01-05,18.24,SGD\n", "text/csv"),
        )],
    )

    assert response.status_code == 200
    result = response.json()
    assert len(result["receipts"]) == 1
    assert result["guardrail_results"][0]["status"] == "NOT_RUN"
    assert result["guardrail_results"][0]["is_receipt"] is None


def test_raw_ocr_box_text_is_extracted_and_checked():
    content = "\n".join([
        _ocr_row("SANYU STATIONERY SHOP", 0),
        _ocr_row("DATE: 2025-01-05", 20),
        _ocr_row("PUNCH CARD 11.90", 40),
        _ocr_row("WORKER CARD 3.00", 60),
        _ocr_row("PEN SET 2.50", 80),
        _ocr_row("GST 0.84 SGD", 100),
        _ocr_row("TOTAL 18.24 SGD", 120),
    ])

    response = _upload_text("ocr-box.txt", content)

    assert response.status_code == 200
    result = response.json()
    assert result["receipts"][0]["merchant"] == "SANYU STATIONERY SHOP"
    assert result["guardrail_results"][0]["status"] == "ACCEPTED"
    assert result["guardrail_results"][0]["score"] >= 5


def test_malformed_ocr_box_row_is_reported_for_review():
    content = "\n".join([
        _ocr_row("SANYU STATIONERY SHOP", 0),
        "not,a,valid,ocr,row",
        _ocr_row("DATE: 2025-01-05", 20),
        _ocr_row("MILK 2.00", 40),
        _ocr_row("TOTAL 2.00 SGD", 60),
    ])

    response = _upload_text("partial-ocr.txt", content)

    assert response.status_code == 200
    result = response.json()
    assert result["guardrail_results"][0]["status"] == "NEEDS_REVIEW"
    assert any("OCR line 2" in issue["message"] for issue in result["errors"])


def test_ocr_box_without_total_does_not_infer_largest_number():
    content = "\n".join([
        _ocr_row("TAN WOON YANN", 0),
        _ocr_row("DATE: 2018-12-25", 20),
        _ocr_row("DOCUMENT NO : 9556939040116", 40),
        _ocr_row("1 PC ITEM 3.50", 60),
    ])

    response = _upload_text("missing-total.txt", content)

    assert response.status_code == 200
    result = response.json()
    assert result["receipts"] == []
    assert result["guardrail_results"][0]["status"] == "NEEDS_REVIEW"
    assert result["errors"][0]["message"] == "Could not find a TOTAL line"


def test_non_utf8_ocr_text_is_processed_with_review_warning():
    content = "\n".join([
        _ocr_row("CAFÉ SHOP", 0),
        _ocr_row("DATE: 2025-01-05", 20),
        _ocr_row("MILK 2.00 SGD", 40),
        _ocr_row("TOTAL 2.00 SGD", 60),
    ]).encode("latin-1")
    response = client.post(
        "/api/receipts/parse",
        files=[("files", ("legacy-ocr.txt", content, "text/plain"))],
    )

    assert response.status_code == 200
    result = response.json()
    assert result["guardrail_results"][0]["status"] == "NEEDS_REVIEW"
    assert any("latin-1 fallback" in reason for reason in result["guardrail_results"][0]["reasons"])