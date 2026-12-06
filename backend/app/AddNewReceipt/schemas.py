from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class ParsedReceipt(BaseModel):
    """Một hóa đơn sau khi parse, gửi về cho bước Review ở frontend."""

    merchant: str
    date: date
    total: Decimal
    category: str | None = None
    currency: str = "USD"
    notes: str | None = None
    items: list[str] = Field(default_factory=list)
    source_file: str
    source_row: int | None = None  # dòng trong CSV (bắt đầu từ 1 = dòng dữ liệu đầu)
    warnings: list[str] = Field(default_factory=list)  # chỗ cần người dùng kiểm tra lại


class ParseIssue(BaseModel):
    """Lỗi của 1 file hoặc 1 dòng CSV."""

    file: str
    row: int | None = None
    message: str


class GuardrailResult(BaseModel):
    file: str
    status: str
    is_receipt: bool | None = None
    score: int | None = None
    reasons: list[str] = Field(default_factory=list)


class ParseResponse(BaseModel):
    receipts: list[ParsedReceipt]
    errors: list[ParseIssue] = Field(default_factory=list)
    guardrail_results: list[GuardrailResult] = Field(default_factory=list)