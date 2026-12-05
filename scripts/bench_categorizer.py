"""Đo categorizer trên benchmark của Thư (W2-08) và toàn bộ tập benchmark 240 item.

  python scripts/bench_categorizer.py dev      # đo trên dev (được phép chỉnh từ điển/ngưỡng dựa vào kết quả này)
  python scripts/bench_categorizer.py freeze   # khóa tham số: ghi params_frozen.json (kèm mã băm categorizer.py + dev)
  python scripts/bench_categorizer.py test_v2  # đo held-out MỚI (data/benchmark/test_v2_labeled.csv), chỉ chạy được MỘT lần.
                           # TỪ CHỐI nếu chưa khóa, categorizer.py/dev/nhãn test_v2 đã đổi sau khi khóa, hoặc đã chạy rồi.
                           # Quy trình: gán nhãn test_v2 -> freeze -> test_v2. Không sửa gì giữa freeze và test_v2.
  python scripts/bench_categorizer.py test     # (test v1 ĐÃ BỊ RÒ RỈ, chỉ tham khảo) TỪ CHỐI nếu chưa khóa, hoặc categorizer.py/dev đã đổi sau khi khóa,
                           # hoặc test đã chạy rồi (--force để chạy lại, lần chạy lại được ghi log)

Quy ước đo (theo quy tắc 7 của định nghĩa nhãn):
  - "hàng hóa" = dòng KHÔNG có căn cứ "Dòng không phải hàng hóa". Đây là số chính.
  - Tên item = raw_line (xấp xỉ; trên dev đã kiểm tra trùng kết quả với name do parser của Hà tạo ra).
  - corrections/receipt (mô phỏng) = số item dự đoán khác nhãn thật, chia số receipt.
"""
import csv, hashlib, importlib.util, json, os, re, sys

# Benchmark phải tái lập được: không nạp bộ nhớ tự học của người dùng (learned_rules.json)
os.environ.setdefault("SMART_RECEIPT_LEARNED_RULES", "")
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]   # gốc repo (script nằm trong scripts/)
CAT = HERE / "src" / "categorizer" / "categorizer.py"
BENCH = HERE / "data" / "benchmark" / "assign_Thu_80.csv"
MASTER_BENCH = HERE / "data" / "benchmark" / "items_240_master_labeled.csv"
GT_PATH = HERE / "data" / "splits" / "ground_truth.json"
FROZEN = HERE / "results" / "categorizer" / "params_frozen.json"
TESTLOG = HERE / "results" / "categorizer" / "test_log.json"
# Bộ test v2 (held-out mới, xem scripts/make_fresh_test.py). Test v1 (assign_Thu_80 split test) đã bị dùng để
# chỉnh từ điển sau khi chạy, nên chỉ còn giá trị tham khảo.
TEST2 = HERE / "data" / "benchmark" / "test_v2_labeled.csv"
TESTLOG2 = HERE / "results" / "categorizer" / "test_v2_log.json"
TEST2_MIN_ROWS = 80
TARGET = 0.15
NONGOODS = "Dòng không phải hàng hóa"
NONGOODS_MASTER_RE = re.compile(
    r"không phải hàng hóa|dòng giảm giá|dòng tổng|dòng khuyến mãi|dòng hoàn tiền"
    r"|dòng số lượng|dòng chi tiết|dòng đơn giá|thiếu tên|không có tên sản phẩm|chỉ có mã vạch",
    re.IGNORECASE,
)


def is_nongoods(r, is_master=False):
    rat = r.get("rationale", "")
    if is_master:
        return bool(NONGOODS_MASTER_RE.search(rat))
    return NONGOODS in rat


def load_cat():
    spec = importlib.util.spec_from_file_location("categorizer", CAT)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def rows(split, bench_path=BENCH):
    with open(bench_path, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r["split"] == split]


def sha(path, split=None):
    if split is None:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]
    blob = json.dumps([(r["item_id"], r["raw_line"], r["coicop_label"]) for r in rows(split, path)], ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def pct(a, b): return f"{a}/{b} = {100 * a / b:.1f}%" if b else "n/a"


def measure(split, bench_path=BENCH):
    cat = load_cat()
    rs = rows(split, bench_path)
    is_master = (bench_path == MASTER_BENCH)
    gt_stores = {}
    if GT_PATH.exists():
        gt_stores = {k: (v or {}).get("store") for k, v in json.loads(GT_PATH.read_text(encoding="utf-8")).items()}
    out = {"split": split, "benchmark": bench_path.name, "params": {"THRESHOLD": cat.THRESHOLD}}
    for name, subset in (("hang_hoa", [r for r in rs if not is_nongoods(r, is_master)]), ("tat_ca", rs)):
        preds = [cat.categorize(r["raw_line"], store=r.get("store_hint") or gt_stores.get(r["receipt_id"])) for r in subset]
        n = len(subset)
        ok = sum(p[0] == r["coicop_label"] for p, r in zip(preds, subset))
        other = sum(p[0] == "Other" for p in preds)
        known = [(p, r) for p, r in zip(preds, subset) if r["coicop_label"] != "Other"]
        unk = [(p, r) for p, r in zip(preds, subset) if r["coicop_label"] == "Other"]
        # độ đúng theo sản phẩm khác nhau (tránh một sản phẩm lặp nhiều dòng làm số đẹp/xấu giả)
        keys = {}
        for p, r in zip(preds, subset):
            keys[(cat.normalize_name(r["raw_line"]), r["coicop_label"])] = p[0] == r["coicop_label"]
        wrong_per_receipt = defaultdict(int); seen = set()
        for p, r in zip(preds, subset):
            seen.add(r["receipt_id"]); wrong_per_receipt[r["receipt_id"]] += p[0] != r["coicop_label"]
        out[name] = {
            "n": n, "accuracy": [ok, n], "other_rate": [other, n],
            "known_accuracy": [sum(p[0] == r["coicop_label"] for p, r in known), len(known)],
            "known_to_other": [sum(p[0] == "Other" for p, r in known), len(known)],
            "known_wrong_group": [sum(p[0] not in ("Other", r["coicop_label"]) for p, r in known), len(known)],
            "unknown_to_other": [sum(p[0] == "Other" for p, r in unk), len(unk)],
            "distinct_accuracy": [sum(keys.values()), len(keys)],
            "corrections": [sum(wrong_per_receipt.values()), len(seen)],
            "errors": [{"item_id": r["item_id"], "raw_line": r["raw_line"][:60], "label": r["coicop_label"],
                        "pred": p[0], "conf": p[1]} for p, r in zip(preds, subset) if p[0] != r["coicop_label"]],
        }
    return out


def show(res, header=None):
    if header:
        print(f"=== {header} ===")
    for name, title in (("hang_hoa", "HÀNG HÓA (số chính, bỏ dòng không phải hàng hóa)"), ("tat_ca", "TẤT CẢ dòng")):
        m = res[name]; c = m["corrections"]
        print(f"[{title}] n={m['n']}")
        print(f"  accuracy              {pct(*m['accuracy'])}")
        print(f"  tỷ lệ Other           {pct(*m['other_rate'])}   (mục tiêu < {TARGET:.0%}: "
              f"{'ĐẠT' if m['other_rate'][0] / m['other_rate'][1] < TARGET else 'CHƯA ĐẠT'})")
        print(f"  item biết nhãn: đúng {pct(*m['known_accuracy'])}; vào Other {m['known_to_other'][0]}; sai nhóm {m['known_wrong_group'][0]}")
        print(f"  item lạ -> Other      {pct(*m['unknown_to_other'])}")
        print(f"  accuracy theo sản phẩm khác nhau {pct(*m['distinct_accuracy'])}")
        print(f"  corrections/receipt   {c[0]}/{c[1]} = {c[0] / c[1]:.2f}")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    (HERE / "results" / "categorizer").mkdir(parents=True, exist_ok=True)
    if cmd == "dev":
        res = measure("dev", BENCH)
        show(res, header="Benchmark của Thư (assign_Thu_80.csv - dev)")
        if MASTER_BENCH.exists():
            res_master = measure("dev", MASTER_BENCH)
            print()
            show(res_master, header="Benchmark tổng hợp 240 item (items_240_master_labeled.csv - dev 160 items)")
            res["master_dev_tat_ca"] = {
                k: res_master["tat_ca"][k]
                for k in ("n", "accuracy", "other_rate", "known_accuracy", "known_to_other", "corrections")
            }
        (HERE / "results" / "categorizer" / "dev_result.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print("\nLỗi trên hàng hóa (assign_Thu_80.csv):")
        for e in res["hang_hoa"]["errors"]:
            print(f"  {e['item_id']} {e['raw_line']!r:64} nhãn={e['label']:5} đoán={e['pred']:5} conf={e['conf']}")
    elif cmd == "freeze":
        if TESTLOG2.exists() and "--force" not in sys.argv:
            sys.exit("test_v2 đã chạy rồi: không được khóa lại. Dùng --force chỉ khi thật sự cần (sẽ bị ghi log).")
        res = measure("dev", BENCH)
        frozen_data = {
            "params": res["params"], "categorizer_sha": sha(CAT), "dev_sha": sha(BENCH, "dev"),
            "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "dev_hang_hoa": {k: res["hang_hoa"][k] for k in ("n", "accuracy", "other_rate", "corrections")},
        }
        if TEST2.exists():
            t2 = rows("test", TEST2)
            labeled = [r for r in t2 if r["coicop_label"].strip()]
            if len(labeled) < len(t2) or len(labeled) < TEST2_MIN_ROWS:
                sys.exit(f"test_v2 chưa gán nhãn đủ ({len(labeled)}/{len(t2)} dòng có nhãn, cần ít nhất {TEST2_MIN_ROWS} "
                         "và không còn dòng trống). Hoàn tất nhãn rồi mới freeze.")
            frozen_data["test_v2_sha"] = sha(TEST2, "test")
            frozen_data["test_v2_rows"] = len(t2)
        else:
            sys.exit(f"Chưa có {TEST2.name}: gán nhãn cho test_v2_to_label.csv rồi lưu thành {TEST2.name} trước khi freeze.")
        if MASTER_BENCH.exists():
            res_master = measure("dev", MASTER_BENCH)
            frozen_data["master_dev_160"] = {
                k: res_master["tat_ca"][k]
                for k in ("n", "accuracy", "other_rate", "known_accuracy", "known_to_other", "corrections")
            }
        FROZEN.write_text(json.dumps(frozen_data, indent=2), encoding="utf-8")
        print("Đã khóa tham số:", res["params"], "| categorizer sha", sha(CAT), "| dev sha", sha(BENCH, "dev"))
    elif cmd == "test":
        if not FROZEN.exists(): sys.exit("Chưa khóa tham số: chạy `python scripts/bench_categorizer.py freeze` trước.")
        fz = json.loads(FROZEN.read_text(encoding="utf-8"))
        if fz["categorizer_sha"] != sha(CAT): sys.exit("categorizer.py đã đổi sau khi khóa tham số. Chỉnh bằng dev rồi `freeze` lại; không chạy test.")
        if fz["dev_sha"] != sha(BENCH, "dev"): sys.exit("Nhãn/dòng dev đã đổi sau khi khóa. Chạy lại `dev` và `freeze`.")
        log = json.loads(TESTLOG.read_text(encoding="utf-8")) if TESTLOG.exists() else []
        if log and "--force" not in sys.argv: sys.exit(f"Test đã chạy {len(log)} lần (lần đầu {log[0]['at']}). Dùng --force nếu thật sự cần.")
        res = measure("test", BENCH); show(res)
        log.append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "forced": "--force" in sys.argv})
        TESTLOG.write_text(json.dumps(log, indent=1), encoding="utf-8")
        (HERE / "results" / "categorizer" / "test_result.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    elif cmd == "test_v2":
        if not FROZEN.exists(): sys.exit("Chưa khóa tham số: chạy `python scripts/bench_categorizer.py freeze` trước.")
        fz = json.loads(FROZEN.read_text(encoding="utf-8"))
        if "test_v2_sha" not in fz: sys.exit("Lần freeze này chưa khóa nhãn test_v2. Chạy lại `freeze` sau khi nhãn đã đủ.")
        if fz["categorizer_sha"] != sha(CAT): sys.exit("categorizer.py đã đổi sau khi khóa. Không chạy test_v2; chỉnh bằng dev rồi `freeze` lại.")
        if fz["dev_sha"] != sha(BENCH, "dev"): sys.exit("Nhãn/dòng dev đã đổi sau khi khóa. Chạy lại `dev` và `freeze`.")
        if not TEST2.exists() or fz["test_v2_sha"] != sha(TEST2, "test"):
            sys.exit("Nhãn test_v2 đã đổi sau khi khóa (hoặc thiếu file). Không sửa nhãn sau khi freeze.")
        if TESTLOG2.exists() and "--force" not in sys.argv:
            log = json.loads(TESTLOG2.read_text(encoding="utf-8"))
            sys.exit(f"test_v2 đã chạy {len(log)} lần (lần đầu {log[0]['at']}). Held-out chỉ được dùng một lần.")
        res = measure("test", TEST2)
        show(res, header="Held-out MỚI test_v2 (chạy một lần)")
        log = json.loads(TESTLOG2.read_text(encoding="utf-8")) if TESTLOG2.exists() else []
        log.append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "forced": "--force" in sys.argv,
                    "categorizer_sha": fz["categorizer_sha"], "test_v2_sha": fz["test_v2_sha"]})
        TESTLOG2.write_text(json.dumps(log, indent=1), encoding="utf-8")
        (HERE / "results" / "categorizer" / "test_v2_result.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
