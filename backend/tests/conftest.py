import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault("DEMO_MODE", "true")
# Always isolate pytest to an in-memory SQLite DB so tests never touch Supabase.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
