import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault("DEMO_MODE", "true")
# Không ghi đè file results/categorizer/learned_rules.json thật khi chạy pytest
os.environ.setdefault("SMART_RECEIPT_LEARNED_RULES", "")
