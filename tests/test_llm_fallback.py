# test_llm_fallback.py - kiểm tra LLM fallback bằng bản giả (không gọi mạng thật)
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "categorizer"))

import categorizer as cat  # noqa: E402

llm = cat._get_llm()


@pytest.fixture(autouse=True)
def _isolate(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "CACHE_PATH", tmp_path / "llm_cache.json")
    monkeypatch.setattr(llm, "_cache", None)
    monkeypatch.delenv("SMART_RECEIPT_LLM", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("SMART_RECEIPT_LLM_MIN_CONF", raising=False)


def enable(monkeypatch, reply, calls=None):
    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    def fake(name, store):
        if calls is not None:
            calls.append((name, store))
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(llm, "_call_openai", fake)


def reply(category, confidence):
    return json.dumps({"category": category, "confidence": confidence, "reason": "x"})


def test_mac_dinh_tat_khong_goi_api(monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "_call_openai", lambda n, s: calls.append(n) or reply("06", 0.9))
    assert cat.categorize("MYSTERY ITEM XYZ") == ("Other", 0.0)
    assert calls == []


def test_thieu_khoa_thi_tat(monkeypatch):
    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    assert not llm.is_enabled()


def test_item_la_duoc_llm_phan_loai_va_tran_confidence(monkeypatch):
    enable(monkeypatch, reply("02", 0.97))
    assert cat.categorize("ASAHI SUPER DRY") == ("02", 0.8)


def test_item_da_nhan_ra_bang_luat_khong_goi_llm(monkeypatch):
    calls = []
    enable(monkeypatch, reply("06", 0.9), calls)
    assert cat.categorize("MILK 1L")[0] == "01"
    assert calls == []


def test_llm_noi_other_hoac_diem_thap_thi_giu_other(monkeypatch):
    enable(monkeypatch, reply("Other", 0.9))
    assert cat.categorize("ZZQ KLM")[0] == "Other"
    llm._cache = None
    enable(monkeypatch, reply("05", 0.4))
    assert cat.categorize("ZZQ KLM2")[0] == "Other"


def test_ma_la_hoac_json_hong_thi_giu_other(monkeypatch):
    enable(monkeypatch, reply("99", 0.9))
    assert cat.categorize("QQQ ONE")[0] == "Other"
    enable(monkeypatch, "khong phai json")
    assert cat.categorize("QQQ TWO")[0] == "Other"


def test_loi_mang_thi_giu_other_va_khong_cache(monkeypatch):
    enable(monkeypatch, OSError("mat mang"))
    assert cat.categorize("QQQ THREE") == ("Other", 0.0)
    assert not llm.CACHE_PATH.exists()


def test_cache_goi_mot_lan(monkeypatch):
    calls = []
    enable(monkeypatch, reply("13", 0.9), calls)
    assert cat.categorize("FOOBAR GLORP") == ("13", 0.8)
    assert cat.categorize("FOOBAR GLORP") == ("13", 0.8)
    assert len(calls) == 1
    assert llm.CACHE_PATH.exists()


def test_dong_khong_co_chu_khong_goi_api(monkeypatch):
    calls = []
    enable(monkeypatch, reply("05", 0.9), calls)
    assert cat.categorize("9556939040116 1.00 12.50")[0] == "Other"
    assert calls == []


def test_dong_giam_gia_disc_khong_goi_api(monkeypatch):
    calls = []
    enable(monkeypatch, reply("01", 0.9), calls)
    assert cat.categorize("DISC 10.00%") == ("Other", 0.0)
    assert calls == []


def test_categorize_receipt_truyen_ten_cua_hang(monkeypatch):
    calls = []
    enable(monkeypatch, reply("11", 0.9), calls)
    record = {
        "validation": {"status": "OK"},
        "guardrail": {"is_receipt": True},
        "store": "UNIHAKKA",
        "items": [{"name": "ZORBLAX KIMPO"}],
    }
    cat.categorize_receipt(record)
    assert record["items"][0]["category"] == "11"
    assert calls == [("ZORBLAX KIMPO", "UNIHAKKA")]
