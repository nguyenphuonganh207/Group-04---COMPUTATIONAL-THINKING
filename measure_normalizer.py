"""W2-02 – Đo độ tin cậy của normalizer.

Trả lời hai câu hỏi mà tài liệu công việc yêu cầu:
  1. Normalizer sửa ĐÚNG bao nhiêu token số bị OCR nhầm?
  2. Normalizer có làm ĐỔI từ thường (COLA, F&P PHARMACY, ...) hay không?

Cách chạy (từ thư mục gốc project, nơi có thư mục src/):

    python measure_normalizer.py                     # chỉ đo trên bộ mẫu + dữ liệu giả lập
    python measure_normalizer.py data/dev/           # thêm đo trên file .txt SROIE thật
    python measure_normalizer.py data/dev/ --out normalizer_report.json
    python measure_normalizer.py --n 5000 --seed 7   # đổi số mẫu giả lập / hạt giống ngẫu nhiên

Mã thoát: 0 = không có từ thường nào bị đổi; 1 = có từ thường bị đổi (dùng làm cổng kiểm tra).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.loader.loader import load_ocr_file
    from src.normalizer.normalizer import fix_numeric_token, normalize_text, parse_money
except ImportError as exc:
    raise SystemExit(
        f"Không import được module của nhóm: {exc}\n"
        "Hãy chạy từ thư mục gốc project (nơi có thư mục src/) "
        "và kiểm tra mỗi thư mục trong src/ có file __init__.py."
    )

# --------------------------------------------------------------------------- #
# 1. Bộ mẫu có nhãn tay
# --------------------------------------------------------------------------- #
#: (đầu vào bị OCR nhầm, kết quả mong đợi)
MUST_FIX: List[Tuple[str, str]] = [
    ("2.6O", "2.60"), ("25.4S", "25.45"), ("1O.5O", "10.50"), ("RM2.6O", "RM2.60"),
    ("l2.50", "12.50"), ("1,234.5O", "1234.50"), ("2,6O", "2.60"), ("(2.6O)", "(2.60)"),
    ("1O0", "100"), ("-2.5S", "-2.55"), ("1I.00", "11.00"), ("3.B0", "3.80"),
]

#: Các token KHÔNG được đổi.
MUST_KEEP: List[str] = [
    "COLA", "F&P", "PHARMACY", "TOTAL", "GST", "SUBTOTAL", "CASH", "CHANGE", "BISCUIT",
    "BOLOGNESE", "SOBI", "BOSS", "OLIO", "ISLAND", "SOLID", "BLOSSOM", "SDN", "BHD",
    "10S", "500ML", "B52", "BOSS.15", "S.50", "03/04/18", "12-03-2018", "2.60", "12",
    "TEL:03-1234567", "NO.", "SALAD", "OIL", "BOOK",
]

#: Chữ số -> ký tự OCR hay nhầm (chiều ngược lại của bảng sửa lỗi).
DIGIT_TO_CONFUSABLE = {"0": "O", "1": ("l", "I"), "5": "S", "8": "B"}


# --------------------------------------------------------------------------- #
# 2. Đo trên dữ liệu giả lập
# --------------------------------------------------------------------------- #
def _random_price(rng: random.Random) -> str:
    return f"{rng.randint(0, 999)}.{rng.randint(0, 99):02d}"


def _corrupt(price: str, rng: random.Random, n_errors: int) -> Tuple[str, List[int]]:
    """Gây nhầm OCR tại n vị trí chữ số; trả về (chuỗi lỗi, các vị trí đã đổi)."""
    chars = list(price)
    candidates = [i for i, c in enumerate(chars) if c in DIGIT_TO_CONFUSABLE]
    if len(candidates) < n_errors:
        return price, []
    positions = rng.sample(candidates, n_errors)
    for i in positions:
        sub = DIGIT_TO_CONFUSABLE[chars[i]]
        chars[i] = rng.choice(sub) if isinstance(sub, tuple) else sub
    return "".join(chars), sorted(positions)


def measure_synthetic(n: int, seed: int) -> Dict:
    """Lấy giá thật -> gây lỗi OCR -> xem normalizer khôi phục được bao nhiêu."""
    rng = random.Random(seed)
    result: Dict = {}
    for n_errors in (1, 2):
        total = correct = 0
        failures: List[Dict] = []
        by_kind: Dict[str, List[int]] = defaultdict(lambda: [0, 0])  # kind -> [đúng, tổng]
        while total < n:
            price = _random_price(rng)
            noisy, pos = _corrupt(price, rng, n_errors)
            if not pos:
                continue
            total += 1
            got = fix_numeric_token(noisy)
            ok = got == price and parse_money(noisy) == parse_money(price)
            correct += ok
            kind = "lỗi ở ký tự đầu" if 0 in pos else "lỗi ở vị trí khác"
            by_kind[kind][1] += 1
            by_kind[kind][0] += ok
            if not ok and len(failures) < 15:
                failures.append({"original": price, "noisy": noisy, "got": got})
        result[f"{n_errors}_error"] = {
            "total": total,
            "correct": correct,
            "accuracy": round(correct / total, 4),
            "by_kind": {k: {"correct": v[0], "total": v[1],
                            "accuracy": round(v[0] / v[1], 4)} for k, v in by_kind.items()},
            "failure_examples": failures,
        }
    return result


# --------------------------------------------------------------------------- #
# 3. Bộ mẫu có nhãn tay
# --------------------------------------------------------------------------- #
def measure_labeled() -> Dict:
    fix_failures = [
        {"input": raw, "expected": exp, "got": normalize_text(raw)}
        for raw, exp in MUST_FIX if normalize_text(raw) != exp
    ]
    keep_failures = [
        {"input": tok, "got": normalize_text(tok)}
        for tok in MUST_KEEP if normalize_text(tok) != tok
    ]
    return {
        "must_fix": {"total": len(MUST_FIX), "correct": len(MUST_FIX) - len(fix_failures),
                     "failures": fix_failures},
        "must_keep": {"total": len(MUST_KEEP), "changed": len(keep_failures),
                      "failures": keep_failures},
    }


# --------------------------------------------------------------------------- #
# 4. Đo trên file SROIE thật
# --------------------------------------------------------------------------- #
def measure_real(data_dir: Path, max_examples: int = 40) -> Dict:
    files = sorted(data_dir.glob("*.txt"))
    word_tokens = word_changed = 0
    digit_tokens = digit_changed = 0
    idempotence_violations = 0
    word_violations: Counter = Counter()
    changes: Counter = Counter()

    for f in files:
        for box in load_ocr_file(f, normalize=False).boxes:
            for tok in box["text"].split():
                new = normalize_text(tok)
                has_digit = any(c.isdigit() for c in tok)
                if has_digit:
                    digit_tokens += 1
                    if new != tok:
                        digit_changed += 1
                        changes[(tok, new)] += 1
                else:
                    word_tokens += 1
                    if new != tok:
                        word_changed += 1
                        word_violations[(tok, new)] += 1
                if normalize_text(new) != new:
                    idempotence_violations += 1

    return {
        "files": len(files),
        "word_tokens": word_tokens,
        "word_tokens_changed": word_changed,
        "word_violations": [{"token": a, "became": b, "count": c}
                            for (a, b), c in word_violations.most_common(max_examples)],
        "tokens_with_digits": digit_tokens,
        "tokens_with_digits_changed": digit_changed,
        # Danh sách này để NGƯỜI xem lại: mỗi dòng "trước -> sau" có hợp lý không?
        "changes_to_review": [{"before": a, "after": b, "count": c}
                              for (a, b), c in changes.most_common(max_examples)],
        "idempotence_violations": idempotence_violations,
    }


# --------------------------------------------------------------------------- #
# 5. In báo cáo
# --------------------------------------------------------------------------- #
def _pct(a: int, b: int) -> str:
    return f"{100 * a / b:.2f}%" if b else "n/a"


def print_report(rep: Dict) -> None:
    lab = rep["labeled"]
    print("=" * 66)
    print("BÁO CÁO NORMALIZER")
    print("=" * 66)

    print("\n[1] Bộ mẫu có nhãn tay")
    mf, mk = lab["must_fix"], lab["must_keep"]
    print(f"  Sửa đúng      : {mf['correct']}/{mf['total']} ({_pct(mf['correct'], mf['total'])})")
    print(f"  Từ bị đổi nhầm: {mk['changed']}/{mk['total']} token cần giữ nguyên")
    for f in mf["failures"]:
        print(f"    ✗ sửa sai : {f['input']!r} -> {f['got']!r} (mong đợi {f['expected']!r})")
    for f in mk["failures"]:
        print(f"    ✗ bị đổi  : {f['input']!r} -> {f['got']!r}")

    print("\n[2] Dữ liệu giả lập (giá thật + lỗi OCR gây ra, có hạt giống cố định)")
    for key, label in (("1_error", "1 chữ bị nhầm / token"), ("2_error", "2 chữ bị nhầm / token")):
        s = rep["synthetic"][key]
        print(f"  {label}: {s['correct']}/{s['total']} đúng ({_pct(s['correct'], s['total'])})")
        for kind, v in s["by_kind"].items():
            print(f"      - {kind}: {v['correct']}/{v['total']} ({_pct(v['correct'], v['total'])})")
        for ex in s["failure_examples"][:5]:
            print(f"      ✗ {ex['original']} --OCR--> {ex['noisy']} --sửa--> {ex['got']}")

    real = rep.get("real")
    if real:
        print(f"\n[3] Dữ liệu SROIE thật ({real['files']} file)")
        print(f"  Token chữ (không có số) bị đổi: {real['word_tokens_changed']}/{real['word_tokens']}"
              f" ({_pct(real['word_tokens_changed'], real['word_tokens'])})")
        for v in real["word_violations"][:10]:
            print(f"    ✗ {v['token']!r} -> {v['became']!r} (x{v['count']})")
        print(f"  Token có số được sửa: {real['tokens_with_digits_changed']}/{real['tokens_with_digits']}"
              " (cần xem tay danh sách bên dưới)")
        for v in real["changes_to_review"][:15]:
            print(f"    {v['before']!r:>14} -> {v['after']!r:<14} (x{v['count']})")
        print(f"  Vi phạm tính ổn định (chuẩn hóa 2 lần ra khác 1 lần): {real['idempotence_violations']}")
    else:
        print("\n[3] Chưa đo dữ liệu thật (thêm đường dẫn thư mục .txt để đo).")

    print("\n" + "-" * 66)
    print("KẾT LUẬN:", "ĐẠT – không từ thường nào bị đổi." if rep["passed"]
          else "CHƯA ĐẠT – có từ thường bị đổi, xem các dòng ✗ ở trên.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Đo normalizer (W2-02).")
    ap.add_argument("data_dir", nargs="?", help="thư mục chứa file .txt SROIE (tùy chọn)")
    ap.add_argument("--n", type=int, default=1000, help="số mẫu giả lập mỗi loại (mặc định 1000)")
    ap.add_argument("--seed", type=int, default=42, help="hạt giống ngẫu nhiên (mặc định 42)")
    ap.add_argument("--out", help="ghi báo cáo ra file .json")
    args = ap.parse_args(argv)

    report: Dict = {
        "labeled": measure_labeled(),
        "synthetic": measure_synthetic(args.n, args.seed),
    }
    if args.data_dir:
        d = Path(args.data_dir)
        if not d.is_dir():
            print(f"Không tìm thấy thư mục: {d}", file=sys.stderr)
            return 1
        report["real"] = measure_real(d)

    changed = report["labeled"]["must_keep"]["changed"]
    changed += report.get("real", {}).get("word_tokens_changed", 0)
    report["passed"] = changed == 0

    print_report(report)
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nĐã ghi {args.out}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
