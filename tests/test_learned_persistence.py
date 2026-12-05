"""Bộ nhớ tự học bền vững + học từ khóa ngoài từ điển (F-02). Không đụng file bộ nhớ thật."""
import importlib.util
import json
from pathlib import Path

import pytest

CAT_PATH = Path(__file__).resolve().parents[1] / "src" / "categorizer" / "categorizer.py"


def fresh_categorizer(monkeypatch, path):
    """Nạp một bản categorizer mới (như vừa khởi động lại server) với file bộ nhớ chỉ định."""
    monkeypatch.setenv("SMART_RECEIPT_LEARNED_RULES", str(path) if path is not None else "")
    spec = importlib.util.spec_from_file_location("_cat_fresh", CAT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_rules_survive_restart(monkeypatch, tmp_path):
    f = tmp_path / "learned.json"
    a = fresh_categorizer(monkeypatch, f)
    assert a.categorize_item("DOUBLE EXT BOX 10Y 40/016 CBD4110 *S")[0] == "Other"
    assert a.learn_correction("DOUBLE EXT BOX 10Y 40/016 CBD4110 *S", "05")
    assert f.exists()

    b = fresh_categorizer(monkeypatch, f)  # "khởi động lại"
    assert b.categorize_item("DOUBLE EXT BOX 10Y 40/016 CBD4110 *S") == ("05", b.LEARNED_CONFIDENCE)


def test_oov_token_helps_a_different_receipt(monkeypatch, tmp_path):
    a = fresh_categorizer(monkeypatch, tmp_path / "l.json")
    assert a.categorize_item("ASAHI 330ML")[0] == "Other"
    a.learn_correction("HH ASAHI 1+1/2 SR", "02")
    # tên khác hẳn nhưng cùng từ khóa đặc trưng (HHASAHI ~ ASAHI) -> nhận qua từ khóa, điểm thấp hơn khớp nguyên cụm
    assert a.categorize_item("ASAHI 330ML") == ("02", a.LEARNED_TOKEN_CONFIDENCE)
    assert a.LEARNED_TOKEN_CONFIDENCE < a.LEARNED_CONFIDENCE
    assert a.categorize_item("EXTENSION BOX")[0] == "Other"  # không lan sang món không liên quan


def test_alphanumeric_model_code_is_learned(monkeypatch, tmp_path):
    a = fresh_categorizer(monkeypatch, tmp_path / "l.json")
    a.learn_correction("DOUBLE EXT BOX 10Y 40/016 CBD4110 *S", "05")
    assert "CBD4110" in a.LEARNED_TOKENS
    assert a.categorize_item("EXTENSION BOX CBD4110")[0] == "05"


def test_generic_words_are_never_learned(monkeypatch, tmp_path):
    a = fresh_categorizer(monkeypatch, tmp_path / "l.json")
    a.learn_correction("DOUBLE SNORKELX", "05")
    assert "DOUBLE" not in a.LEARNED_TOKENS
    assert a.LEARNED_TOKENS.get("SNORKELX") == "05"
    assert a.categorize_item("DOUBLE MINT TEA")[0] != "05"


def test_token_corrected_to_two_groups_is_dropped(monkeypatch, tmp_path):
    a = fresh_categorizer(monkeypatch, tmp_path / "l.json")
    a.learn_correction("ZORBLAX ONE", "05")
    a.learn_correction("ZORBLAX TWO", "09")
    assert "ZORBLAX" not in a.LEARNED_TOKENS   # mơ hồ -> không đoán
    assert a.categorize_item("ZORBLAX THREE")[0] == "Other"


def test_dictionary_still_wins_over_learned_token(monkeypatch, tmp_path):
    a = fresh_categorizer(monkeypatch, tmp_path / "l.json")
    a.learn_correction("FOOBARZ ITEM", "05")
    assert a.categorize_item("MILK FOOBARZ")[0] == "01"   # từ điển trúng thì không dùng từ khóa học


def test_clear_removes_file_unless_session_only(monkeypatch, tmp_path):
    f = tmp_path / "l.json"
    a = fresh_categorizer(monkeypatch, f)
    a.learn_correction("QWERTYX ONE", "05")
    a.clear_learned_rules(persist=False)
    assert not a.LEARNED_RULES and f.exists()
    a.learn_correction("QWERTYX ONE", "05")
    a.clear_learned_rules()
    assert not a.LEARNED_RULES and not f.exists()


def test_empty_env_disables_saving(monkeypatch, tmp_path):
    a = fresh_categorizer(monkeypatch, None)
    assert a.learn_correction("QWERTYX ONE", "05")
    assert a.categorize_item("QWERTYX ONE")[0] == "05"   # vẫn nhớ trong phiên
    assert not list(tmp_path.iterdir())


def test_corrupted_or_foreign_file_does_not_crash(monkeypatch, tmp_path):
    f = tmp_path / "l.json"
    f.write_text("{not json", encoding="utf-8")
    a = fresh_categorizer(monkeypatch, f)
    assert a.LEARNED_RULES == {}
    f.write_text(json.dumps({"rules": {"FOO": "99", "BAR": "05"}, "token_votes": {"X": {"99": 1}}}), encoding="utf-8")
    b = fresh_categorizer(monkeypatch, f)
    assert b.LEARNED_RULES == {"BAR": "05"}               # mã ngoài 9 nhóm bị bỏ
    assert b.LEARNED_TOKENS == {}


def test_load_mutates_in_place_so_other_importers_see_it(monkeypatch, tmp_path):
    f = tmp_path / "l.json"
    a = fresh_categorizer(monkeypatch, f)
    alias = a.LEARNED_RULES            # như backend `from categorizer import LEARNED_RULES`
    a.learn_correction("QWERTYX ONE", "05")
    assert alias.get("QWERTYX ONE") == "05"
    a.clear_learned_rules(persist=False)
    assert alias == {}


@pytest.mark.parametrize("bad", ["", "99", None])
def test_invalid_category_is_rejected(monkeypatch, tmp_path, bad):
    a = fresh_categorizer(monkeypatch, tmp_path / "l.json")
    assert a.learn_correction("QWERTYX ONE", bad) is False
    assert not (tmp_path / "l.json").exists()
