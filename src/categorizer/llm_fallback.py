"""LLM fallback cho categorizer: chỉ dùng cho item mà bộ luật/từ điển xếp vào Other.

Mặc định TẮT. Bật bằng biến môi trường:
    SMART_RECEIPT_LLM=1
    GEMINI_API_KEY=<khóa của bạn>            (lấy miễn phí tại https://aistudio.google.com/apikey;
                                              cũng nhận GOOGLE_API_KEY; không ghi khóa vào repo)
    SMART_RECEIPT_LLM_MODEL=gemini-3.5-flash-lite (tùy chọn)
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
import contextlib
import contextvars
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

PROMPT_VERSION = "v2-gemini"
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
LLM_MAX_CONF = 0.8
TIMEOUT_SECONDS = 20
BATCH_TIMEOUT_SECONDS = 45
MAX_RETRIES = 2          # thử lại khi gặp 429 (hết RPM gói miễn phí) hoặc 503 (quá tải)
RETRY_WAIT_SECONDS = 6
LAST_ERROR = None        # lưu lỗi gần nhất (không chứa API key) để script báo rõ thay vì im lặng ra Other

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


_LLM_OVERRIDE: contextvars.ContextVar[bool | None] = contextvars.ContextVar(
    "_SMART_RECEIPT_LLM_OVERRIDE", default=None
)


@contextlib.contextmanager
def llm_override(enabled: bool | None):
    """Temporarily override SMART_RECEIPT_LLM for the current request/context (thread-safe)."""
    token = _LLM_OVERRIDE.set(enabled)
    try:
        yield
    finally:
        _LLM_OVERRIDE.reset(token)


def _api_key():
    return (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()


def is_configured():
    key = _api_key()
    return bool(key) and _validate_api_key(key) is None


def is_enabled():
    override = _LLM_OVERRIDE.get()
    if override is False:
        return False
    if override is True:
        return is_configured()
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


def _validate_api_key(key):
    """Kiểm tra nhanh khóa trước khi gửi mạng để báo lỗi rõ nếu còn placeholder hoặc ký tự tiếng Việt."""
    if not key:
        return "thiếu GEMINI_API_KEY"
    if any(ch in key for ch in "<> ") or not key.isascii():
        return "GEMINI_API_KEY không hợp lệ (đang là chuỗi mẫu có dấu '<...>' hoặc ký tự tiếng Việt — hãy dán khóa thật từ aistudio.google.com/apikey)"
    return None


def _http_error_detail(exc):
    code = getattr(exc, "code", "")
    msg = ""
    try:
        raw = exc.read().decode("utf-8", errors="ignore")
        obj = json.loads(raw)
        msg = (obj.get("error") or {}).get("message") or raw[:200]
    except Exception:
        msg = str(exc)
    return f"HTTP {code}: {msg}".strip()


def _post_gemini(system_prompt, user_text, timeout=TIMEOUT_SECONDS):
    global LAST_ERROR
    key = _api_key()
    key_err = _validate_api_key(key)
    if key_err:
        LAST_ERROR = key_err
        raise ValueError(key_err)
    gen_cfg = {"temperature": 0, "responseMimeType": "application/json"}
    if "2.5-flash" in _model():
        gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}  # phân loại đơn giản: tắt "suy nghĩ" cho nhanh
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_text}]}],
        "generationConfig": gen_cfg,
    }
    url = f"{API_BASE}/{_model()}:generateContent"
    payload = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", "x-goog-api-key": key}

    for attempt in range(MAX_RETRIES + 1):
        req = urllib.request.Request(url, data=payload, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            LAST_ERROR = None
            break
        except urllib.error.HTTPError as exc:
            LAST_ERROR = _http_error_detail(exc)
            if exc.code in (429, 503) and attempt < MAX_RETRIES:
                time.sleep(RETRY_WAIT_SECONDS * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, OSError) as exc:
            LAST_ERROR = f"Lỗi mạng: {exc}"
            raise
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _call_llm(name, store):
    """Gọi Gemini API, trả về chuỗi JSON thô của mô hình. Tách riêng để test có thể thay thế."""
    return _post_gemini(SYSTEM_PROMPT, f"Item: {name}\nStore: {store or 'unknown'}", timeout=TIMEOUT_SECONDS)


BATCH_SYSTEM_PROMPT = (
    SYSTEM_PROMPT.rsplit("Reply with JSON only:", 1)[0]
    + 'You will receive a numbered list of items. Reply ONLY with a JSON array matching every id: '
    '[{"id": 1, "category": "<code or Other>", "confidence": <0..1>, "reason": "<short>"}]'
)


def _call_llm_batch(batch_items):
    """Gọi Gemini API cho 1 lô nhiều mặt hàng (batch_items = [(id, name, store), ...])."""
    lines = [f'{idx}. Item: {name} | Store: {store or "unknown"}' for idx, name, store in batch_items]
    return _post_gemini(BATCH_SYSTEM_PROMPT, "\n".join(lines), timeout=BATCH_TIMEOUT_SECONDS)


def _parse_batch(raw):
    """Trả về dict {id: (category, confidence)} hợp lệ từ JSON array của mô hình."""
    try:
        arr = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    if isinstance(arr, dict):
        arr = arr.get("items") or arr.get("results") or []
    if not isinstance(arr, list):
        return {}
    out = {}
    for obj in arr:
        if not isinstance(obj, dict) or "id" not in obj:
            continue
        try:
            idx = int(obj["id"])
            cat = str(obj["category"]).strip()
            conf = max(0.0, min(1.0, float(obj["confidence"])))
        except (ValueError, KeyError, TypeError):
            continue
        if cat == "Other" or cat in ALLOWED:
            out[idx] = (cat, conf)
    return out


def prefill_batch(pairs, batch_size=25, pause_seconds=4.5, progress=None):
    """Nạp trước cache theo lô (mặc định 25 món/request) để tránh hết quota RPM/RPD gói miễn phí.

    Trả về dict {"batches": số request HTTP đã gửi, "cached_new": số món mới lưu cache, "error": str | None}.
    Nếu khóa sai hoặc lỗi HTTP 400/401/403/404 thì dừng ngay ở lô đầu và trả về thông báo lỗi rõ ràng.
    """
    global LAST_ERROR
    if not is_enabled():
        return {"batches": 0, "cached_new": 0, "error": "thiếu SMART_RECEIPT_LLM=1 hoặc GEMINI_API_KEY"}
    key_err = _validate_api_key(_api_key())
    if key_err:
        LAST_ERROR = key_err
        return {"batches": 0, "cached_new": 0, "error": key_err}

    cache = _load_cache()
    todo = []
    seen = set()
    for name, store in pairs:
        if not re.search(r"[A-Za-z]{2,}", name) or NON_GOODS_RE.search(name):
            continue
        k = _cache_key(name, store)
        if k in cache or k in seen:
            continue
        seen.add(k)
        todo.append((name, store, k))

    if not todo:
        return {"batches": 0, "cached_new": 0, "error": None}

    n_batches = (len(todo) + batch_size - 1) // batch_size
    batches_sent = 0
    cached_new = 0
    for b_idx in range(n_batches):
        chunk = todo[b_idx * batch_size:(b_idx + 1) * batch_size]
        req_items = [(i + 1, name, store) for i, (name, store, _) in enumerate(chunk)]
        if progress:
            progress(f"[Gemini batch {b_idx + 1}/{n_batches}] gửi {len(chunk)} món...")
        try:
            raw = _call_llm_batch(req_items)
            batches_sent += 1
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError) as exc:
            err = LAST_ERROR or str(exc)
            return {"batches": batches_sent, "cached_new": cached_new, "error": err}
        parsed = _parse_batch(raw)
        for i, (_, _, k) in enumerate(chunk, 1):
            if i in parsed:
                cache[k] = {"category": parsed[i][0], "confidence": parsed[i][1]}
                cached_new += 1
        if parsed:
            _save_cache()
        if b_idx + 1 < n_batches and pause_seconds > 0:
            time.sleep(pause_seconds)
    return {"batches": batches_sent, "cached_new": cached_new, "error": None}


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
