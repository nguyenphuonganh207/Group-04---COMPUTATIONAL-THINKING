import sys
from pathlib import Path, PurePath

from fastapi import APIRouter, File, HTTPException, UploadFile

ROOT_DIR = Path(__file__).resolve().parents[3]
for _p in (ROOT_DIR, ROOT_DIR / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from src.guardrail import check_receipt  # noqa: E402

from .parsers import decode_bytes_with_warning, parse_csv, parse_ocr_box_text, parse_txt
from .schemas import GuardrailResult, ParseIssue, ParseResponse

router = APIRouter(prefix="/api/receipts", tags=["receipts"])

MAX_FILES = 20
MAX_SIZE = 10 * 1024 * 1024  # 10 MB — khớp với frontend


@router.post("/parse", response_model=ParseResponse)
async def parse_receipts(files: list[UploadFile] = File(...)):
    """Bước 1 -> 2: nhận file TXT/CSV, trả về danh sách hóa đơn để review.

    Chưa lưu gì vào database — chỉ lưu khi người dùng xác nhận ở bước 3.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Up to {MAX_FILES} files at a time")

    receipts, errors, guardrail_results = [], [], []

    for upload in files:
        name = PurePath(upload.filename or "unnamed").name  # chống path traversal
        ext = PurePath(name).suffix.lower()

        if ext not in (".txt", ".csv"):
            errors.append(ParseIssue(file=name, message="Only .txt or .csv files"))
            continue

        raw = await upload.read(MAX_SIZE + 1)
        if len(raw) > MAX_SIZE:
            errors.append(ParseIssue(file=name, message="File is larger than 10 MB"))
            continue

        content, decode_warning = decode_bytes_with_warning(raw)
        file_issues = []
        if decode_warning:
            file_issues.append(ParseIssue(file=name, message=decode_warning))

        if ext == ".txt":
            content, ocr_lines, ocr_errors, is_box_text = parse_ocr_box_text(content)
            file_issues.extend(
                ParseIssue(file=name, message=message) for message in ocr_errors
            )
            guardrail_lines = ocr_lines if is_box_text else [
                {"text": line.strip(), "region": "BODY"}
                for line in content.splitlines()
                if line.strip()
            ]
        else:
            guardrail_lines = []

        if ext == ".txt":
            parsed, issues = parse_txt(
                name,
                content,
                allow_largest_amount_fallback=not is_box_text,
            )
        else:
            parsed, issues = parse_csv(name, content)
        file_issues.extend(issues)
        receipts.extend(parsed)
        errors.extend(file_issues)

        if ext == ".csv":
            guardrail_results.append(GuardrailResult(
                file=name,
                status="NOT_RUN",
                reasons=["Guardrail is for OCR text receipts; structured CSV was not screened."]
                + [issue.message for issue in file_issues],
            ))
            continue

        try:
            result = check_receipt(guardrail_lines)
            reasons = list(result["reasons"])
            reasons.extend(issue.message for issue in file_issues)
            reasons.extend(warning for receipt in parsed for warning in receipt.warnings)

            if file_issues or not parsed:
                status = "NEEDS_REVIEW"
            elif not result["is_receipt"]:
                status = "REJECTED"
            elif any(receipt.warnings for receipt in parsed):
                status = "NEEDS_REVIEW"
            else:
                status = "ACCEPTED"

            guardrail_results.append(GuardrailResult(
                file=name,
                status=status,
                is_receipt=result["is_receipt"],
                score=result["score"],
                reasons=reasons,
            ))
        except Exception as exc:
            guardrail_results.append(GuardrailResult(
                file=name,
                status="NEEDS_REVIEW",
                reasons=[f"Guardrail processing failed: {type(exc).__name__}: {exc}"],
            ))

    return ParseResponse(
        receipts=receipts,
        errors=errors,
        guardrail_results=guardrail_results,
    )