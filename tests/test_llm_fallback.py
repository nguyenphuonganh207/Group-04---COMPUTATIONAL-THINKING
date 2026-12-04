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
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("SMART_RECEIPT_LLM_MIN_CONF", raising=False)


def enable(monkeypatch, reply, calls=None):
    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def fake(name, store):
        if calls is not None:
            calls.append((name, store))
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(llm, "_call_llm", fake)


def reply(category, confidence):
    return json.dumps({"category": category, "confidence": confidence, "reason": "x"})


def test_mac_dinh_tat_khong_goi_api(monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "_call_llm", lambda n, s: calls.append(n) or reply("06", 0.9))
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


def test_chap_nhan_google_api_key(monkeypatch):
    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("GOOGLE_API_KEY", "k")
    assert llm.is_enabled()


def test_loi_429_thu_lai_roi_thanh_cong(monkeypatch):
    """Gói miễn phí hay trả 429: thử lại, lần sau OK thì dùng kết quả."""
    import io
    import json as _json
    import urllib.error

    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    calls = {"n": 0}

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            text = reply("02", 0.9)
            return _json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}}]}).encode()

    def fake_urlopen(req, timeout=0):
        calls["n"] += 1
        assert req.headers.get("X-goog-api-key") == "k"
        assert "generativelanguage.googleapis.com" in req.full_url
        if calls["n"] == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(b"{}"))
        return FakeResp()

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    assert cat.categorize("ASAHI SUPER DRY") == ("02", 0.8)
    assert calls["n"] == 2


def test_loi_429_het_luot_thu_lai_thi_giu_other(monkeypatch):
    import io
    import urllib.error

    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)

    def always_429(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(b"{}"))

    monkeypatch.setattr(llm.urllib.request, "urlopen", always_429)
    assert cat.categorize("QQQ FOUR") == ("Other", 0.0)
    assert not llm.CACHE_PATH.exists()


def test_prefill_batch_tu_choi_placeholder_key(monkeypatch):
    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "<dán_key_của_bạn_vào_đây>")
    info = llm.prefill_batch([("ASAHI SUPER DRY", "BAR")])
    assert info["batches"] == 0
    assert info["error"] and "không hợp lệ" in info["error"]


def test_prefill_batch_luu_cache_va_tiet_kiem_luot_goi(monkeypatch):
    monkeypatch.setenv("SMART_RECEIPT_LLM", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
    batch_calls = []

    def fake_batch(items):
        batch_calls.append(items)
        return json.dumps([
            {"id": idx, "category": "02" if "ASAHI" in name else "03", "confidence": 0.92, "reason": "ok"}
            for idx, name, _ in items
        ])

    monkeypatch.setattr(llm, "_call_llm_batch", fake_batch)
    info = llm.prefill_batch(
        [("ASAHI SUPER DRY", "BAR"), ("SWIMWEAR", "TARGET"), ("DISC 10%", "SHOP")],
        batch_size=10,
        pause_seconds=0,
    )
    assert info == {"batches": 1, "cached_new": 2, "error": None}
    assert len(batch_calls) == 1
    # Sau khi prefill, classify() đọc thẳng từ cache (0 lần gọi _call_llm lẻ)
    monkeypatch.setattr(llm, "_call_llm", lambda n, s: (_ for _ in ()).throw(AssertionError("phải trúng cache")))
    assert llm.classify("ASAHI SUPER DRY", "BAR") == ("02", 0.8)
    assert llm.classify("SWIMWEAR", "TARGET") == ("03", 0.8)


def test_khop_yeu_duoi_hybrid_gate_duoc_chuyen_llm_va_fallback_ve_luat(monkeypatch):
    # "CHOCLATE" khớp fuzzy OCR (0.70 < HYBRID_RULE_MIN_CONF=0.80) -> hỏi LLM khi bật
    calls = []
    enable(monkeypatch, reply("11", 0.92), calls)
    assert cat.categorize("CHOCLATE") == ("11", 0.8)
    assert len(calls) == 1
    # Nếu LLM lỗi mạng (món chưa có trong cache), vẫn giữ kết quả luật ("01", 0.7) chứ không làm rơi về Other
    enable(monkeypatch, OSError("timeout"))
    assert cat.categorize("BISCIUT") == ("01", 0.7)