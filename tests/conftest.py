"""Cấu hình pytest dùng chung: bộ nhớ tự học KHÔNG được đọc/ghi file thật (results/categorizer/learned_rules.json).

Phải đặt biến môi trường trước khi categorizer được import (nó nạp file lúc import).
"""
import os
import tempfile

os.environ["SMART_RECEIPT_LEARNED_RULES"] = os.path.join(
    tempfile.mkdtemp(prefix="smart_receipt_tests_"), "learned_rules.json"
)
