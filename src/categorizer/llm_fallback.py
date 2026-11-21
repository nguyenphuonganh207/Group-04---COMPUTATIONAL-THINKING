"""LLM fallback cho categorizer: chỉ dùng cho item mà bộ luật/từ điển xếp vào Other.

Mặc định TẮT. Bật bằng biến môi trường:
    SMART_RECEIPT_LLM=1
    GEMINI_API_KEY=<khóa của bạn>            (lấy miễn phí tại https://aistudio.google.com/apikey;
                                              cũng nhận GOOGLE_API_KEY; không ghi khóa vào repo)
    SMART_RECEIPT_LLM_MODEL=gemini-2.5-flash (tùy chọn)
    SMART_RECEIPT_LLM_MIN_CONF=0.6           (tùy chọn, ngưỡng; chỉ chỉnh bằng dev)

Nguyên tắc:
  - Chỉ gửi TÊN item (và tên cửa hàng nếu có) lên API, không gửi giá hay ảnh hóa đơn.
  - Lỗi mạng, thiếu khóa, trả lời sai định dạng, mã lạ, điểm thấp => trả None (giữ Other).
  - Kết quả hợp lệ được cache vào results/categorizer/llm_cache.json để chạy lại giống nhau
    và không tốn lượt gọi lần hai (quan trọng với giới hạn RPM/RPD của gói miễn phí).
  - confidence từ LLM chỉ là điểm heuristic (không phải xác suất) và bị chặn trần LLM_MAX_CONF
    để luôn thấp hơn kết quả từ luật (0.9).
Chỉ dùng thư viện chuẩn (urllib), không cần cài thêm gói.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

PROMPT_VERSION = "v2-gemini"
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = "gemini-2.5-flash"
LLM_MAX_CONF = 0.8
TIMEOUT_SECONDS = 20
MAX_RETRIES = 2          # thử lại khi gặp 429 (hết RPM gói miễn phí) hoặc 503 (quá tải)
RETRY_WAIT_SECONDS = 6

CACHE_PATH = Path(__file__).resolve().parents[2] / "results" / "categorizer" / "llm_cache.json"

# Quy tắc 7: dòng giảm giá / thuế / làm tròn / thanh toán không phải hàng hóa -> giữ Other, không gọi API
NON_GOODS_RE = re.compile(
    r"\b(?:DISC(?:OUNT)?|ROUND(?:ING)?|SUB[\s-]*TOTAL|TOTAL|CASH|CHANGE|GST|VAT|SST|TAX)\b",
    re.I,
)

ALLOWED = {
    "01": "Food and non-alcoholic beverages (packaged food/drinks bought at a shop or supermarket)",
    "02": "Alcoholic beverages, tobacco (all beer/wine/spirits, even when sold in a restaurant)",
    "03": "Clothing and footwear",
    "05": "Furnishings, household equipment, routine household maintenance, hardware, DIY, paint, bags",
    "06": "Health (medicine, medical supplies, vitamins)",
    "07": "Transport (fuel, parking, transit card top-up)",
    "09": "Recreation and culture (toys, books, stationery, office supplies)",
    "11": "Restaurants (prepared food/drinks served at a restaurant/cafe or takeaway from one)",
    "13": "Personal care and miscellaneous goods and services (soap, shampoo, toothpaste, cosmetics, tissue)",
}

SYSTEM_PROMPT = (
    "You classify one line item from a Malaysian/Singaporean retail receipt (OCR text, often abbreviated "
    "or misspelled) into a COICOP 2018 Level-1 category.\n"
    "Allowed codes:\n" + "\n".join(f"- {k}: {v}" for k, v in ALLOWED.items()) + "\n"
    "- Other: you cannot tell what the product is.\n"
    "Rules:\n"
    "1. Classify by the real nature of the product, not by a single word or the brand.\n"
    "2. Prepared food/drinks sold at a restaurant or cafe, including takeaway, are 11. "
    "Packaged food/drinks bought in a shop are 01. Use the store name to decide when given.\n"
    "3. All beer, wine and spirits are 02.\n"
    "4. If the line has no product name (only codes/quantities) or is not goods (payment, rounding, "
    "discount, total, service like key cutting), answer Other.\n"
    "5. If you are not sure, answer Other. Never guess.\n"
    'Reply with JSON only: {"category": "<code or Other>", "confidence": <0..1>, "reason": "<short>"}'
)


def _api_key():
    return (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()


def is_enabled():
    return os.environ.get("SMART_RECEIPT_LLM", "").strip() in ("1", "true", "True", "yes") and bool(_api_key())


def _model():
    return os.environ.get("SMART_RECEIPT_LLM_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def _min_conf():
    try:
        return float(os.environ.get("SMART_RECEIPT_LLM_MIN_CONF", "0.6"))
    except ValueError:
        return 0.6


_cache = None


def _load_cache():
    global _cache
    if _cache is None:
        try:
            _cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _cache = {}
    return _cache


def _save_cache():
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(_cache, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    tmp.replace(CACHE_PATH)


def _cache_key(name, store):
    return f"{PROMPT_VERSION}|{_model()}|{(store or '').upper().strip()}|{name.upper().strip()}"


def _call_llm(name, store):
    """Gọi Gemini API, trả về chuỗi JSON thô của mô hình. Tách riêng để test có thể thay thế."""
    user = f"Item: {name}\nStore: {store or 'unknown'}"
    gen_cfg = {"temperature": 0, "responseMimeType": "application/json"}
    if "2.5-flash" in _model():
        gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}  # phân loại đơn giản: tắt "suy nghĩ" cho nhanh
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": gen_cfg,
    }
    url = f"{API_BASE}/{_model()}:generateContent"
    payload = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", "x-goog-api-key": _api_key()}

    for attempt in range(MAX_RETRIES + 1):
        req = urllib.request.Request(url, data=payload, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503) and attempt < MAX_RETRIES:
                time.sleep(RETRY_WAIT_SECONDS * (attempt + 1))
                continue
            raise
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _parse(raw):
    """Trả về (category, confidence) hợp lệ, hoặc None."""
    try:
        obj = json.loads(raw)
        cat = str(obj["category"]).strip()
        conf = float(obj["confidence"])
    except (ValueError, KeyError, TypeError):
        return None
    if cat != "Other" and cat not in ALLOWED:
        return None
    conf = max(0.0, min(1.0, conf))
    return cat, conf


def classify(name, store=None):
    """Trả về (category, confidence) từ LLM, hoặc None nếu tắt/lỗi/không chắc (khi đó giữ Other)."""
    if not is_enabled():
        return None
    # Dòng không có chữ (chỉ mã/số) hoặc dòng giảm giá/không phải hàng hóa thì không gọi API (quy tắc 6 & 7: Other)
    if not re.search(r"[A-Za-z]{2,}", name) or NON_GOODS_RE.search(name):
        return None

    cache = _load_cache()
    key = _cache_key(name, store)
    if key not in cache:
        try:
            parsed = _parse(_call_llm(name, store))
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError):
            return None  # lỗi tạm thời: không cache, lần sau thử lại
        if parsed is None:
            return None
        cache[key] = {"category": parsed[0], "confidence": parsed[1]}
        _save_cache()

    hit = cache[key]
    if hit["category"] == "Other" or hit["confidence"] < _min_conf():
        return None
    return hit["category"], round(min(hit["confidence"], LLM_MAX_CONF), 2)
