"""LLM-assisted item parser (hybrid).

The rule-based parser (parser.py) always runs first. When its result looks
suspicious (see needs_llm), the BODY lines are sent to an LLM that returns the
item names and quantities. The answer is accepted only if its amounts equal
the amounts found by the rules, or if every amount it uses is really printed
in the receipt text (so it can drop a junk "item" or add a missed one, but can
never compute or invent a number). In every other case (no key, quota, bad
JSON, unprinted amounts, invented words) the rule-based items are returned
unchanged.

Settings are read from environment variables when they are needed:
    GEMINI_API_KEY                   API key (required for any LLM call)
    SMART_RECEIPT_LLM_MODEL          model name (default: gemini-3.5-flash-lite)
    SMART_RECEIPT_LLM_CACHE          cache folder (default: llm_cache)
    SMART_RECEIPT_LLM_MIN_INTERVAL   seconds between API calls (default: 5)
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import re
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

from .money import to_cents
from .parser import _is_weak_name, parse_items

logger = logging.getLogger(__name__)

# Change this whenever the prompt changes, so old cached answers are not reused.
PROMPT_VERSION = "v2"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
MAX_BODY_LINES = 120  # longer bodies are not sent to the LLM
MAX_CONSECUTIVE_FAILURES = 3  # after this many failed calls the LLM is switched off

#: Counters for the last run (printed by the evaluation script).
STATS: Counter = Counter()
#: Short descriptions of answers rejected because the amounts differ.
REJECTS: List[str] = []
#: Short descriptions of answers accepted although the amounts differ from the rules.
CHANGES: List[str] = []
_state: Dict[str, Any] = {"client": None, "last_call": 0.0, "failures": 0, "disabled": False}

# ---- settings ---------------------------------------------------------------
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _api_key() -> str:
    return (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()


def _model() -> str:
    return os.environ.get("SMART_RECEIPT_LLM_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def _cache_dir() -> Path:
    env_dir = os.environ.get("SMART_RECEIPT_LLM_CACHE")
    if env_dir:
        return Path(env_dir)
    app_data = os.environ.get("APP_DATA_DIR")
    if app_data:
        return Path(app_data) / "llm_item_cache"
    return Path("llm_cache")


def _min_interval() -> float:
    return float(os.environ.get("SMART_RECEIPT_LLM_MIN_INTERVAL", "5"))


def _max_attempts() -> int:
    try:
        return max(1, int(os.environ.get("SMART_RECEIPT_LLM_MAX_ATTEMPTS", "4")))
    except ValueError:
        return 4


def _initial_retry_delay() -> float:
    try:
        return max(0.5, float(os.environ.get("SMART_RECEIPT_LLM_RETRY_DELAY", "20")))
    except ValueError:
        return 20.0


def require_api_key() -> None:
    """Stop with a clear message when the key is missing (used by scripts)."""
    if not _api_key():
        raise SystemExit("GEMINI_API_KEY is not set in this PowerShell window.")


# ---- prompt -----------------------------------------------------------------
_RULES = """You read the ITEM section of a shop receipt. The text comes from OCR: one row per line, in reading order.
Return ONLY a JSON list. Each element is {"name": string, "quantity": number, "line_total": integer}.
line_total is in cents (12.50 -> 1250).

Rules:
1. One element per purchased item. Do not output totals, subtotals, tax (GST, SST, VAT), service charge, rounding, cash, change, payment or counts of items.
2. line_total is the final amount charged for the item (quantity already included). Copy it from the text. Never compute or invent a number: every line_total must be printed in the lines. If a line prints several amounts (for example the price without tax, the tax and the price with tax), take the right-most amount: the final charge for the line, tax included.
3. Do not output discount lines or any negative amount.
4. The name can be printed on the line before OR after the line that holds the code, quantity and prices. Use the same placement for all items of one receipt. Every item gets its own name line; never give one name to two items. When a name continues on the next line, join the parts with one space.
5. Name: remove tax or section codes at the start (SR, SR:, SF) and at the end (*S, @, a lone 1). Remove item codes written before the name (for example I00100000056- or a barcode of 8 or more digits). Keep codes that are part of the product name (G-D2, SA-107, sizes such as 3/4"). Also remove what is not part of the product name at the start of the name: a menu, table or list code (such as C7 or 7#), a bracketed tag (such as [KS]) and a quantity. Keep a code that is part of the product name, such as the A3 in a paper size. Keep the original spelling and upper case. Do not translate or correct the name.
6. quantity is the number of units bought (for example 2 in "2 x 5.90 11.80"). For fuel it is the printed number of litres. If nothing is printed, use 1.
7. If an item has no name on the receipt, use an empty string.
8. Do not skip an item only because its name looks unusual (for example a package, a card or a membership): every line with a charged amount is an item unless rule 1 excludes it."""

_EXAMPLES = [
    (
        ["8239 1 15.00", '11" DRILL BIT SET G-D2', "8240 3 9.50 28.50", 'MASKING TAPE 2"'],
        [('11" DRILL BIT SET G-D2', 1, 1500), ('MASKING TAPE 2"', 3, 2850)],
    ),
    (
        ["SR I00100000056-FRIED RICE 8.00", "SPONGE PAD 4S *S 2.50", "2 x AIR HOSE @ 6.00 12.00"],
        [("FRIED RICE", 1, 800), ("SPONGE PAD 4S", 1, 250), ("AIR HOSE", 2, 1200)],
    ),
    (
        ["BUBBLE TEA 2 x 5.90 11.80", "SERVICE CHARGE 10% 1.18", "MILK 1L 6.50", "TOTAL ITEMS 3"],
        [("BUBBLE TEA", 2, 1180), ("MILK 1L", 1, 650)],
    ),
]


_EXAMPLES.extend([
    (
        ["WIDGET CASE 2 PCS 5.00 10.00 10.60 SR", "BATTERY AA 4S 1 PKT 3.00 3.00 3.18 SR"],
        [("WIDGET CASE", 2, 1060), ("BATTERY AA 4S", 1, 318)],
    ),
    (
        ["2 8841 18.50 37.00", "COTTON TOWEL SET", "(LARGE, BLUE)", "1 8842 4.90", "FLOOR MAT"],
        [("COTTON TOWEL SET (LARGE, BLUE)", 2, 3700), ("FLOOR MAT", 1, 490)],
    ),
    (
        ["C7 CHICKEN RICE 2 x 6.50 13.00", "C12 ICED LEMON TEA 3.20", "7#PAINT BRUSH 4.00",
         "[KS]OLIVE OIL 1L 15.90", "A3 DRAWING PAD 40S 12.00", "1 CHEESE ROLL 2.80"],
        [("CHICKEN RICE", 2, 1300), ("ICED LEMON TEA", 1, 320), ("PAINT BRUSH", 1, 400),
         ("OLIVE OIL 1L", 1, 1590), ("A3 DRAWING PAD 40S", 1, 1200), ("CHEESE ROLL", 1, 280)],
    ),
])


def build_prompt(lines: List[str]) -> str:
    """Rules, three invented examples (not taken from the dataset) and the receipt lines."""
    parts = [_RULES]
    for number, (example_lines, answer) in enumerate(_EXAMPLES, start=1):
        rows = [{"name": n, "quantity": q, "line_total": t} for n, q, t in answer]
        parts.append(f"Example {number} input:\n" + "\n".join(example_lines))
        parts.append(f"Example {number} output:\n" + json.dumps(rows, ensure_ascii=False))
    parts.append("Receipt input:\n" + "\n".join(lines))
    parts.append("Receipt output:")
    return "\n\n".join(parts)


# ---- calling the model, with cache -------------------------------------------
def _call_model_rest(prompt: str, key: str, timeout: int = 25) -> str:
    """Zero-dependency Gemini REST call via urllib (used when google-genai is not installed)."""
    gen_cfg: Dict[str, Any] = {"temperature": 0, "responseMimeType": "application/json"}
    if "2.5-flash" in _model():
        gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": gen_cfg,
    }
    url = f"{API_BASE}/{_model()}:generateContent"
    payload = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _call_model(prompt: str) -> Optional[str]:
    """Send the prompt to Gemini. Return the raw text, or None when it failed."""
    key = _api_key()
    if not key:
        return None

    use_sdk = False
    types = None
    try:
        from google import genai  # imported late: the rule-based path needs no package
        from google.genai import types as _genai_types
        types = _genai_types
        if _state["client"] is None:
            _state["client"] = genai.Client(api_key=key)
        use_sdk = True
    except ImportError:
        use_sdk = False
    except Exception as exc:  # noqa: BLE001
        logger.warning("google-genai client init failed (%s); using REST fallback", exc)
        use_sdk = False

    attempts = _max_attempts()
    delay = _initial_retry_delay()
    for attempt in range(attempts):
        wait = _min_interval() - (time.monotonic() - _state["last_call"])
        if wait > 0:
            time.sleep(wait)  # stay under the free-tier request rate
        _state["last_call"] = time.monotonic()
        try:
            if use_sdk and types is not None:
                response = _state["client"].models.generate_content(
                    model=_model(),
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0, response_mime_type="application/json"
                    ),
                )
                return response.text
            return _call_model_rest(prompt, key)
        except Exception as exc:  # noqa: BLE001 - quota, network and key errors all end the same way
            message = str(exc)
            if isinstance(exc, urllib.error.HTTPError):
                message = f"HTTP {exc.code}: {message}"
            retryable = any(c in message for c in ("429", "500", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE"))
            logger.warning("LLM call failed (attempt %d): %s", attempt + 1, message[:200])
            if not retryable or attempt == attempts - 1:
                return None
            time.sleep(delay)
            delay *= 2
    return None


def _ask(prompt: str) -> Optional[str]:
    """Return the model answer for a prompt, from the cache when possible."""
    key = hashlib.sha256(f"{_model()}|{PROMPT_VERSION}|{prompt}".encode("utf-8")).hexdigest()
    path = _cache_dir() / f"{key}.json"
    if path.exists():
        try:
            answer = json.loads(path.read_text(encoding="utf-8"))["response"]
            STATS["cache_hit"] += 1
            return answer
        except (OSError, ValueError, KeyError):
            pass  # unreadable cache file: ask again
    if _state["disabled"]:
        STATS["skipped_llm_disabled"] += 1
        return None
    STATS["api_call"] += 1
    text = _call_model(prompt)
    if text is None:
        STATS["api_error"] += 1
        _state["failures"] += 1
        if _state["failures"] >= MAX_CONSECUTIVE_FAILURES:
            _state["disabled"] = True
            logger.warning("LLM switched off after %d failed calls; rule-based items are used", _state["failures"])
        return None
    _state["failures"] = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"model": _model(), "prompt_version": PROMPT_VERSION, "response": text}, ensure_ascii=False),
        encoding="utf-8",
    )
    return text


# ---- reading and checking the answer ------------------------------------------
def _parse_answer(text: str) -> Optional[List[Dict[str, Any]]]:
    """Turn the raw answer into a list of {name, quantity, line_total}, or None if malformed."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        data = json.loads(cleaned)
    except ValueError:
        return None
    if isinstance(data, dict):
        data = data.get("items")  # tolerate {"items": [...]}
    if not isinstance(data, list):
        return None
    items = []
    for row in data:
        if not isinstance(row, dict):
            return None
        total = row.get("line_total")
        if isinstance(total, bool) or not isinstance(total, (int, float)) or not math.isfinite(total):
            return None
        qty = row.get("quantity")
        if isinstance(qty, bool) or not isinstance(qty, (int, float)) or not math.isfinite(qty) or qty <= 0:
            qty = 1
        qty = int(qty) if float(qty).is_integer() else float(qty)
        name = row.get("name")
        name = " ".join(name.split()) if isinstance(name, str) else ""
        items.append({"name": name, "quantity": qty, "line_total": int(round(total))})
    return items


PRINTED_PRICE = re.compile(r"(?<![\d.])\d+\.\d{2}(?!\d)")


def _printed_amounts(lines: List[str]) -> set:
    """Every price printed in the receipt text, in cents (a number with two decimals)."""
    return {to_cents(m.group()) for line in lines for m in PRINTED_PRICE.finditer(line)}


def _alnum(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def _names_come_from_text(items: List[Dict[str, Any]], lines: List[str]) -> bool:
    """Every word of every name must appear in the receipt text (the LLM must not invent words)."""
    body = _alnum(" ".join(lines))
    for item in items:
        for word in item["name"].split():
            token = _alnum(word)
            if token and token not in body:
                return False
    return True


def _merge(rule_items: List[dict], llm_items: List[Dict[str, Any]]) -> List[dict]:
    """LLM names and quantities with the rule-based unit price when it is still valid."""
    pool = list(rule_items)
    merged = []
    for item in llm_items:
        hit = next((k for k, r in enumerate(pool) if r["line_total"] == item["line_total"]), None)
        unit_price = None
        quantity = item["quantity"]
        if hit is not None:
            rule_item = pool.pop(hit)
            # If the rule mathematically verified quantity * unit_price == line_total,
            # trust the rule quantity over the LLM (which may confuse delivery columns like ISS vs SALE).
            if rule_item.get("unit_price") is not None:
                quantity = rule_item["quantity"]
                unit_price = rule_item["unit_price"]
        merged.append({"name": item["name"], "quantity": quantity,
                       "unit_price": unit_price, "line_total": item["line_total"]})
    return merged

# ---- arithmetic arbiter ----------------------------------------------------------
# When the rule items and the LLM items disagree on the amounts, the printed total
# decides: if only the rule items add up to it, the LLM answer is not used.

#: Printed totals and the arithmetic check for the receipt being parsed. The caller
#: sets them before the item parser runs. Without them the arbiter does nothing.
_context: Dict[str, Any] = {"totals": None, "check": None}

def set_context(totals: Optional[Dict[str, Any]], check: Any) -> None:
    """Set the totals and the arithmetic check function (None, None clears them)."""
    _context["totals"] = totals
    _context["check"] = check

def _passes_arithmetic(items: List[dict]) -> Optional[bool]:
    """True/False from the arithmetic check, or None when it cannot be run."""
    totals, check = _context["totals"], _context["check"]
    if not totals or check is None:
        return None
    full = [{"name": i["name"], "quantity": i["quantity"], "unit_price": i.get("unit_price"),
             "line_total": i["line_total"], "category": "Other", "confidence": 0.0}
            for i in items]
    try:
        return check(full, dict(totals)).get("status") == "OK"
    except Exception:  # noqa: BLE001 - a broken check must never break parsing
        STATS["arbiter_error"] += 1
        return None

def _rule_wins_by_total(rule_items: List[dict], llm_items: List[Dict[str, Any]]) -> bool:
    """True only when the rule items add up to the printed total and the LLM items do not."""
    if _passes_arithmetic(rule_items) is not True:
        return False
    negatives = [i for i in rule_items if i["line_total"] < 0]  # discount lines stay as the rules found them
    return _passes_arithmetic(_merge(rule_items, llm_items) + negatives) is False


def _dropped_rule_items(rule_items: List[dict], llm_items: List[Dict[str, Any]]) -> Optional[List[dict]]:
    """Rule items whose amount the LLM answer lacks, when putting them back fixes the sum.

    Return None when nothing was dropped or the sum still does not match the printed total.
    """
    covered = Counter(i["line_total"] for i in llm_items)
    restored = []
    for item in rule_items:
        amount = item["line_total"]
        if amount < 0:
            continue  # discount lines are added back by the caller
        if covered[amount] > 0:
            covered[amount] -= 1  # an LLM item already has this amount
        else:
            restored.append(item)
    negatives = [i for i in rule_items if i["line_total"] < 0]
    combined = _merge(rule_items, llm_items) + restored + negatives
    if restored and _passes_arithmetic(combined) is True:
        return restored
    return None

# ---- when to ask the LLM --------------------------------------------------------
# Names that look like leftovers of codes. Asking the LLM is harmless (its answer is
# checked), so these patterns can be generous.
CODE_LIKE_NAME = re.compile(
    r"^(?:SR|SF|SV)\b"          # tax or section code before the name ("SR: ...")
    r"|^(?:\d+\s*[.)#:]|[A-Z]{1,3}\d{1,3}\s|\d{1,3}\s+\D|[:.\-]\s*\S)"  # "1. X", "29#X", "B1 X", "1 X", ":X"
    r"|\bI\d{6,}-"              # item code ("I00100000056-PORK")
    r"|^DPT\.\d+$"              # department code ("DPT.05")
    r"|\d{8,}"                  # barcode
    r"|\*[A-Z]{0,2}\s*$"        # tax marker at the end ("*S")
    r"|\s@\s*\d*\s*$"           # "@" or "@ 1" at the end
    r"|\d+\.\d{2}"              # a price inside the name
)

# A name made only of unit words means the real name is on another line ("NOS", "BTL").
UNIT_WORDS = {"NOS", "BTL", "PKT", "PCS", "PC", "ROLL", "BOX", "BOXS", "SET", "PAIR", "KG", "UNIT", "UNI"}

def _only_unit_words(name: str) -> bool:
    words = re.findall(r"[A-Za-z]+", name.upper())
    return bool(words) and all(w in UNIT_WORDS for w in words)

def needs_llm(items: List[dict]) -> bool:
    """True when no items were parsed or at least one rule-based name is suspicious."""
    if not items:
        return True
    for item in items:
        name = (item.get("name") or "").strip()
        if not name or _is_weak_name(name) or _only_unit_words(name) or CODE_LIKE_NAME.search(name):
            return True
    return False

# ---- public API -------------------------------------------------------------------
# Added before the receipt text when the first answer was an empty list.
_EMPTY_ANSWER_HINT = "Note: this receipt has purchased items, so the list must not be empty.\n\n"


def _retry_empty_answer(lines: List[str]) -> Optional[List[Dict[str, Any]]]:
    """Ask once more, with a hint, after an empty list for a receipt that has priced lines.

    Return the parsed answer, or None when the retry gives nothing usable.
    """
    STATS["retry_empty"] += 1
    prompt = build_prompt(lines).replace("Receipt input:\n", _EMPTY_ANSWER_HINT + "Receipt input:\n", 1)
    answer = _ask(prompt)
    parsed = _parse_answer(answer) if answer is not None else None
    if parsed:
        STATS["retry_empty_ok"] += 1
    return parsed or None


def refine_items(rule_items: List[dict], body_lines: List[dict]) -> List[dict]:
    """Ask the LLM for names and quantities and keep its answer only if it passes the checks."""
    lines = [ln.get("text", "").strip() for ln in body_lines
             if ln.get("region") == "BODY" and ln.get("text", "").strip()]
    if not lines or len(lines) > MAX_BODY_LINES:
        STATS["skipped"] += 1
        return rule_items

    answer = _ask(build_prompt(lines))
    if answer is None:
        STATS["fallback_no_answer"] += 1
        return rule_items
    parsed = _parse_answer(answer)
    if parsed is None:
        STATS["rejected_format"] += 1
        return rule_items

    if not parsed and any(i["line_total"] > 0 for i in rule_items):
        parsed = _retry_empty_answer(lines) or parsed  # an empty list is not trusted when lines have prices
    # Money check: zero and negative amounts are left out of the comparison.
    llm_items = [i for i in parsed if i["line_total"] > 0]
    rule_money = Counter(i["line_total"] for i in rule_items if i["line_total"] > 0)
    llm_money = Counter(i["line_total"] for i in llm_items)
    restored: List[dict] = []  # rule items put back by the arbiter (see _dropped_rule_items)
    if rule_money != llm_money:
        only_rule = sorted((rule_money - llm_money).elements())
        only_llm = sorted((llm_money - rule_money).elements())
        note = f"rules only {only_rule} | LLM only {only_llm} | first line: {lines[0][:40]!r}"
        printed = _printed_amounts(lines)
        too_few = len(llm_items) * 2 < sum(rule_money.values())
        if not llm_items or too_few or any(a not in printed for a in llm_money):
            STATS["rejected_amounts"] += 1  # empty, far fewer items, or a number that is not printed
            REJECTS.append(note)
            return rule_items
        if _rule_wins_by_total(rule_items, llm_items):
            restored = _dropped_rule_items(rule_items, llm_items) or []
            if not restored:  # putting the dropped items back does not fix the sum either
                STATS["rejected_by_total"] += 1  # rule items add up to the printed total, LLM items do not
                REJECTS.append("[by total] " + note)
                return rule_items
            STATS["rescued_by_total"] += 1  # keep the LLM names, put back the items it dropped
        STATS["amounts_changed"] += 1
        CHANGES.append(note)
    if not _names_come_from_text(llm_items, lines):
        STATS["rejected_names"] += 1
        return rule_items

    STATS["accepted"] += 1
    negatives = [i for i in rule_items if i["line_total"] < 0]  # discount lines stay as the rules found them
    # Items with line_total == 0 are stripped by the `> 0` filter and never merged;
    # put them back unless the arbiter already restored them (avoid duplicates).
    # Guard: only carry back items whose name is real and printed in the OCR text.
    # Phantom rule artefacts (names made of numbers or codes) are silently dropped.
    restored_amounts = Counter(i["line_total"] for i in restored)
    zero_items = []
    for item in rule_items:
        if item["line_total"] == 0:
            name = (item.get("name") or "").strip()
            real_name = (name
                         and not _is_weak_name(name)
                         and _names_come_from_text([item], lines))
            if restored_amounts[0] > 0:
                restored_amounts[0] -= 1  # this zero slot is taken by a restored item
            elif real_name:
                zero_items.append(item)
    return _merge(rule_items, llm_items) + restored + zero_items + negatives

def parse_items_hybrid(lines: List[dict]) -> List[dict]:
    """Rule-based parser first; the LLM only when the result looks suspicious."""
    items = parse_items(lines)
    if needs_llm(items):
        STATS["triggered"] += 1
        return refine_items(items, lines)
    STATS["not_triggered"] += 1
    return items

def parse_items_llm_all(lines: List[dict]) -> List[dict]:
    """Ask the LLM for every receipt (for comparison with the hybrid mode)."""
    STATS["triggered"] += 1
    return refine_items(parse_items(lines), lines)