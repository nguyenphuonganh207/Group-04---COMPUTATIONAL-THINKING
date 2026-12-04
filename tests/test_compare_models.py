"""Test cho scripts/compare_models.py (không gọi mạng, không cần API key)."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "compare_models.py"

_spec = importlib.util.spec_from_file_location("compare_models", SCRIPT)
cm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cm)


class FakeCat:
    KEYWORDS = {"01": ["MILK", "RICE"], "05": ["BAG", "RICE"], "06": ["PANADOL"]}
    THRESHOLD = 0.6

    @staticmethod
    def normalize_name(name):
        return name.upper()

    @staticmethod
    def clear_learned_rules(persist=True):
        pass

    @classmethod
    def categorize_item(cls, name, store=None):
        # luật giả: MILK -> 01 (0.9), BAG -> 05 (0.5, dưới ngưỡng mặc định), còn lại Other
        if "MILK" in name.upper():
            return ("01", 0.9) if 0.9 >= cls.THRESHOLD else ("Other", 0.9)
        if "BAG" in name.upper():
            return ("05", 0.5) if 0.5 >= cls.THRESHOLD else ("Other", 0.5)
        return "Other", 0.0


def fake_llm_cat(enabled, answers=None):
    class Llm:
        calls = []
        _cache = {}

        @staticmethod
        def is_enabled():
            return enabled

        @classmethod
        def classify(cls, name, store):
            cls.calls.append((name, store))
            return (answers or {}).get(name)

        @classmethod
        def _load_cache(cls):
            return cls._cache

    class Cat(FakeCat):
        @staticmethod
        def _get_llm():
            return Llm

    return Cat, Llm


# ---------------------------------------------------------------- M1 / metrics
def test_m1_exact_word_only():
    m1 = cm.make_m1(FakeCat)
    assert m1("MILK") == ("01", 0.9)
    assert m1("PANADOL") == ("06", 0.9)
    assert m1("BISCUITS")[0] == cm.OTHER          # không khớp tiền tố
    assert m1("MYSTERY ITEM")[0] == cm.OTHER


def test_m1_tie_between_groups_is_other():
    assert cm.make_m1(FakeCat)("RICE")[0] == cm.OTHER   # RICE ở cả 01 và 05 -> hòa -> Other


def test_metrics_macro_f1_excludes_other_and_counts_support():
    truths = ["01", "01", "06", "Other"]
    preds = ["01", "06", "06", "Other"]
    m = cm.compute_metrics(preds, truths)
    assert m["accuracy"] == [3, 4]
    assert m["classes_in_truth"] == ["01", "06"]
    assert m["per_class"]["01"]["recall"] == 0.5
    assert m["per_class"]["06"]["precision"] == 0.5
    assert abs(m["macro_f1"] - ((2 / 3 + 2 / 3) / 2)) < 1e-9
    assert m["known_accuracy"] == [2, 3]


def test_tier_accuracy_groups_by_difficulty():
    rows = [{"coicop_label": "01", "difficulty_tier": "Tier 1"}, {"coicop_label": "01", "difficulty_tier": "Tier 1"},
            {"coicop_label": "06", "difficulty_tier": "Tier 3"}, {"coicop_label": "06", "difficulty_tier": ""}]
    t = cm.tier_accuracy(["01", "06", "06", "06"], rows)
    assert t == {"Tier 1": [1, 2], "Tier 3": [1, 1]}     # dòng không có tầng bị bỏ


# ---------------------------------------------------------------- M4 / M5
def test_m4_and_m5_skipped_without_key():
    Cat, _ = fake_llm_cat(False)
    for make in (cm.make_m4, cm.make_m5):
        predict, reason = make(Cat)
        assert predict is None and "GEMINI_API_KEY" in reason


def test_m4_sends_every_item_and_maps_none_to_other():
    Cat, Llm = fake_llm_cat(True, {"NASI": ("11", 0.8)})
    predict, reason = cm.make_m4(Cat)
    assert reason is None
    assert predict("NASI", "CAFE") == ("11", 0.8)
    assert predict("???", None) == (cm.OTHER, 0.0)
    assert Llm.calls == [("NASI", "CAFE"), ("???", None)] and predict.sent[0] == 2


def test_m5_asks_llm_only_for_rule_other():
    Cat, Llm = fake_llm_cat(True, {"HH ASAHI": ("02", 0.8)})
    predict, _ = cm.make_m5(Cat)
    assert predict("MILK 1L", None) == ("01", 0.9)           # luật trúng -> không hỏi LLM
    assert predict("HH ASAHI", "BAR") == ("02", 0.8)         # luật ra Other -> hỏi LLM
    assert predict("???", None)[0] == cm.OTHER               # LLM cũng không biết -> giữ Other
    assert [c[0] for c in Llm.calls] == ["HH ASAHI", "???"]
    assert predict.sent[0] == 2


# ---------------------------------------------------------------- quét ngưỡng
def test_sweep_restores_threshold_and_tracks_coverage():
    rows = [{"raw_line": "MILK", "_store": None}, {"raw_line": "BAG", "_store": None},
            {"raw_line": "???", "_store": None}]
    truths = ["01", "05", "Other"]
    sw = cm.sweep_rows(FakeCat, rows, truths, [("01", 0.9), ("05", 0.55), ("Other", 0.2)])
    assert FakeCat.THRESHOLD == 0.6                           # luôn trả lại ngưỡng cũ
    m2 = {r["threshold"]: r for r in sw if r["model"] == "M2"}
    assert abs(m2[0.5]["coverage"] - 2 / 3) < 1e-9           # BAG (0.5) chỉ được gán khi ngưỡng <= 0.5
    assert abs(m2[0.6]["coverage"] - 1 / 3) < 1e-9
    m3 = {r["threshold"]: r for r in sw if r["model"] == "M3"}
    assert abs(m3[0.5]["coverage"] - 2 / 3) < 1e-9           # prob 0.9 và 0.55 qua ngưỡng 0.5; 0.2 thì không
    assert abs(m3[0.6]["coverage"] - 1 / 3) < 1e-9             # chỉ còn 0.9
    assert abs(m3[0.3]["coverage"] - 2 / 3) < 1e-9
    assert m3[0.3]["assigned_accuracy"] == 1.0                  # 01 và 05 đều đúng


# ---------------------------------------------------------------- M3 (cần scikit-learn)
def _rows(spec):
    return [{"item_id": f"I{i}", "raw_line": n, "coicop_label": y, "_store": s}
            for i, (n, y, s) in enumerate(spec)]


def test_m3_out_of_fold_for_train_rows_and_full_fit_for_new_rows():
    pytest.importorskip("sklearn")
    train = _rows([("MILK FRESH", "01", None), ("MILK CHOCOLATE", "01", None), ("BREAD WHOLEMEAL", "01", None),
                   ("PANADOL TABLET", "06", None), ("PANADOL SYRUP", "06", None), ("VITAMIN TABLET", "06", None)] * 2)
    for i, r in enumerate(train):
        r["item_id"] = f"T{i}"
    new = _rows([("FRESH MILK", "01", None), ("PANADOL EXTRA", "06", None)])
    scores, reason, info = cm.m3_scores(FakeCat, train, new + train[:3])
    assert reason is None and len(scores) == 5
    assert scores[0][0] == "01" and scores[1][0] == "06"      # dòng mới: mô hình học đủ để đúng
    assert info["out_of_fold_rows"] == 3                       # 3 dòng train chấm out-of-fold
    assert all(0.0 <= p <= 1.0 for _, p in scores)


def test_m3_uses_store_tokens_and_not_empty_word_vocab():
    """Hồi quy: vectorizer theo từ từng lowercase và regex chỉ khớp chữ HOA -> không có đặc trưng từ/cửa hàng."""
    pytest.importorskip("sklearn")
    train = _rows([("ITEM ALPHA", "01", "SUPERMARKET"), ("ITEM BETA", "01", "SUPERMARKET"),
                   ("ITEM GAMMA", "11", "SEAFOOD RESTAURANT"), ("ITEM DELTA", "11", "SEAFOOD RESTAURANT")] * 3)
    for i, r in enumerate(train):
        r["item_id"] = f"T{i}"
    libs = cm._sklearn()
    vc, vw, clf, sp = cm._m3_fit(FakeCat, train, libs)
    vocab = set(vw.vocabulary_)
    assert "S_SEAFOOD" in vocab and "S_SUPERMARKET" in vocab and "ITEM" in vocab
    # cùng tên hàng mơ hồ, chỉ khác cửa hàng -> mô hình phải phân biệt được
    a = cm._m3_scores(FakeCat, (vc, vw, clf, sp), _rows([("ITEM UNKNOWN", "x", "SEAFOOD RESTAURANT")]))[0]
    b = cm._m3_scores(FakeCat, (vc, vw, clf, sp), _rows([("ITEM UNKNOWN", "x", "SUPERMARKET")]))[0]
    assert a[0] == "11" and b[0] == "01"


def test_m3_reports_missing_sklearn(monkeypatch):
    monkeypatch.setattr(cm, "_sklearn", lambda: None)
    scores, reason, _ = cm.m3_scores(FakeCat, [], [])
    assert scores is None and "scikit-learn" in reason


# ---------------------------------------------------------------- held-out
def test_refuses_heldout_file_without_flag():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--bench", "data/benchmark/test_v2_labeled.csv"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert proc.returncode != 0
    assert "held-out" in (proc.stderr + proc.stdout)
