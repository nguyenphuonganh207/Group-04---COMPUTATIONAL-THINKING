from pathlib import PurePath

from fastapi import APIRouter, File, HTTPException, UploadFile

from parsers import decode_bytes, parse_csv, parse_txt
from schemas import ParseIssue, ParseResponse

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

    receipts, errors = [], []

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

        content = decode_bytes(raw)
        parse = parse_txt if ext == ".txt" else parse_csv
        parsed, issues = parse(name, content)
        receipts.extend(parsed)
        errors.extend(issues)

    return ParseResponse(receipts=receipts, errors=errors)