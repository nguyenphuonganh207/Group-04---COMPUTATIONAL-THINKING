import atexit
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault("DEMO_MODE", "true")
# Always isolate pytest to an in-memory SQLite DB so tests never touch Supabase.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

if "APP_DATA_DIR" not in os.environ:
    _TEST_DATA_DIR = tempfile.mkdtemp(prefix="smart_receipt_test_data_")
    os.environ["APP_DATA_DIR"] = _TEST_DATA_DIR
    atexit.register(shutil.rmtree, _TEST_DATA_DIR, True)

# Không ghi đè file results/categorizer/learned_rules.json thật khi chạy pytest
os.environ.setdefault("SMART_RECEIPT_LEARNED_RULES", "")
