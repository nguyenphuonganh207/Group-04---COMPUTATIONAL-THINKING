"""Kiểm toán độ phủ & rò rỉ của bộ nhãn tay (hand_labelled_*.csv). CHỈ ĐỌC nhãn; không chạy bộ phân loại.

  python scripts/coverage_audit.py                       # in bảng + ghi results/coverage_audit.md
  python scripts/coverage_audit.py --test data/benchmark/hand_labelled/hand_labelled_test_200.csv

Quy tắc độ phủ (mỗi quy tắc in PASS/FAIL kèm số liệu):
  R1  Phủ nhãn      Đủ 9/9 nhóm COICOP, mỗi nhóm >= FLOOR món có nhãn.
  R2  Độ tin cậy    Cảnh báo nhóm có < CI_N món (khoảng tin cậy Wilson 95% quá rộng để kết luận theo nhóm).
  R3  Không rò rỉ   Hóa đơn test không trùng hóa đơn dev; không trùng hóa đơn đã dùng chỉnh từ điển.
  R4  Đa dạng       Không chuỗi cửa hàng nào chiếm > MAX_STORE_SHARE số hóa đơn test.
  R5  Đa miền       >= 2 nguồn dữ liệu, mỗi nguồn >= MIN_SOURCE_SHARE số món.
  R6  Đa bố cục     Có đủ: món tách dòng, giảm giá, thuế/làm tròn/phí phục vụ, món không giá.
"""
import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
HL = HERE / "data" / "benchmark" / "hand_labelled"
COICOP9 = ["01", "02", "03", "05", "06", "07", "09", "11", "13"]
FLOOR, CI_N, MAX_STORE_SHARE, MIN_SOURCE_SHARE = 10, 30, 0.05, 0.15
NOISE_LINE = re.compile(r"TAX\s+INVOICE|INVOICE|RECEIPT|CASH\s*BILL|WELCOME|COPY|THANK|GST\s*(?:REG|ID|NO)", re.I)


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def wilson_half_width(p, n, z=1.96):
    if n == 0:
        return float("nan")
    denom = 1 + z * z / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom


def store_key(lines):
    """Chuỗi cửa hàng xấp xỉ: 2 từ chữ cái đầu của dòng đầu giống tên (trong 8 dòng đầu)."""
    for t in lines[:8]:
        letters = sum(c.isalpha() for c in t)
        if letters >= 4 and letters / max(len(t), 1) >= 0.6 and not NOISE_LINE.search(t):
            words = re.findall(r"[A-Z0-9]+", t.upper())
            return " ".join(words[:2]) if words else None
    return None


def receipts_of(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["receipt_id"]].append(r)
    return {k: sorted(v, key=lambda x: int(x["line_no"])) for k, v in by.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", type=Path, default=HL / "hand_labelled_test_200.csv")
    ap.add_argument("--dev", type=Path, default=HL / "hand_labelled_dev.csv")
    ap.add_argument("--out", type=Path, default=HERE / "results" / "coverage_audit.md")
    ap.add_argument("--only-batch", nargs="+", help="chỉ đối chiếu các batch này (ví dụ wildreceipt_120 = bộ test của Phương Anh)")
    args = ap.parse_args()
    for p in (args.test, args.dev):
        if not p.exists():
            sys.exit(f"Thiếu {p}. Lấy từ nhánh origin/data (git show origin/data:<file>).")

    test, dev = read(args.test), read(args.dev)
    if args.only_batch:
        test = [r for r in test if r["batch"] in args.only_batch]
        if not test:
            sys.exit(f"Không có dòng nào thuộc batch {args.only_batch}.")
    t_rec, d_rec = receipts_of(test), receipts_of(dev)
    t_items = [r for r in test if r["coicop"]]
    d_items = [r for r in dev if r["coicop"]]
    L = []
    P = L.append
    P(f"# Kiểm toán độ phủ & rò rỉ: {args.test.name}" + (f" (chỉ batch {', '.join(args.only_batch)})" if args.only_batch else "") + "\n")
    P(f"- Test: {len(t_rec)} hóa đơn, {len(t_items)} món có nhãn. Dev: {len(d_rec)} hóa đơn, {len(d_items)} món có nhãn.\n")

    # ---------------------------------------------------------- R1, R2 phủ nhãn + độ tin cậy
    cnt = Counter(r["coicop"] for r in t_items)
    P("## R1/R2 Phủ nhãn COICOP và độ tin cậy\n")
    P("| Nhóm | Món test | Món dev | ≥ sàn 10 | Nửa-khoảng tin cậy 95% nếu acc=90% |")
    P("|---|---|---|---|---|")
    dcnt = Counter(r["coicop"] for r in d_items)
    r1_ok, thin = True, []
    for g in COICOP9:
        n = cnt.get(g, 0)
        ok = n >= FLOOR
        r1_ok &= ok
        if n < CI_N:
            thin.append(g)
        hw = wilson_half_width(0.9, n)
        P(f"| {g} | {n} | {dcnt.get(g, 0)} | {'✓' if ok else '✗'} | {'±%.0f%%' % (100 * hw) if n else 'n/a'} |")
    extra = sorted(g for g in cnt if g not in COICOP9 + ["Other"])
    P(f"| Other | {cnt.get('Other', 0)} | {dcnt.get('Other', 0)} | | |")
    if extra:
        P(f"\n> Nhóm ngoài 9 nhóm đã chốt: {', '.join(f'{g} ({cnt[g]} món)' for g in extra)}. "
          "Phải quyết định: thêm nhóm vào hệ thống hoặc loại khỏi chỉ số (hiện không mô hình nào có nhãn đó).")
    P(f"\n**R1: {'PASS' if r1_ok else 'FAIL'}** (9/9 nhóm có ≥{FLOOR} món: {sum(cnt.get(g, 0) >= FLOOR for g in COICOP9)}/9). "
      f"**R2 cảnh báo:** nhóm {', '.join(thin) or 'không có'} có <{CI_N} món, chỉ nên báo cáo gộp, không kết luận riêng từng nhóm.\n")

    # ---------------------------------------------------------- R3 rò rỉ
    sroie_ids = {r["receipt_id"] for r in test if r["batch"] != "wildreceipt_120"}
    wild_ids = {r["receipt_id"] for r in test if r["batch"] == "wildreceipt_120"}
    sets = {"hand_labelled_dev (120 đơn)": set(d_rec)}
    splits = HERE / "data" / "splits" / "receipt_splits.json"
    if splits.exists():
        sp = json.loads(splits.read_text(encoding="utf-8"))
        sets["split dev cũ (240 đơn)"] = set(sp["dev"])
        sets["split test cũ (120 đơn)"] = set(sp["test"])
    master = HERE / "data" / "benchmark" / "items_240_master_labeled.csv"
    if master.exists():
        m = read(master)
        sets["master 240: đơn dev"] = {r["receipt_id"] for r in m if r["split"] == "dev"}
        sets["master 240: đơn test (đã dùng chỉnh từ điển)"] = {r["receipt_id"] for r in m if r["split"] == "test"}
    backup = HERE / "data" / "benchmark" / "backup_candidates.csv"
    if backup.exists():
        sets["backup_candidates"] = {r["receipt_id"] for r in read(backup)}
    P("## R3 Rò rỉ: hóa đơn SROIE trong test trùng với tập đã dùng\n")
    P(f"Test có {len(sroie_ids)} hóa đơn SROIE + {len(wild_ids)} hóa đơn WildReceipt (WildReceipt không có tập dev tương ứng).\n")
    P("| Tập đối chiếu | Số đơn trùng / SROIE test | Ghi chú |")
    P("|---|---|---|")
    leak = {}
    for name, s in sets.items():
        inter = sroie_ids & s
        leak[name] = inter
        P(f"| {name} | {len(inter)}/{len(sroie_ids)} | {'**RÒ RỈ**' if inter and ('dev' in name or 'đã dùng' in name) else ''} |")
    contaminated = (leak.get("hand_labelled_dev (120 đơn)", set()) | leak.get("split dev cũ (240 đơn)", set())
                    | leak.get("master 240: đơn dev", set()) | leak.get("master 240: đơn test (đã dùng chỉnh từ điển)", set()))
    wild_only = not sroie_ids
    if wild_only:
        P(f"\n**R3: KHÔNG ĐO ĐƯỢC** (không có hóa đơn SROIE để đối chiếu). WildReceipt không có tập dev tương ứng nên được coi là "
          "ngoài miền; chưa kiểm tra trùng ảnh gốc WildReceipt với dữ liệu nguồn đã dùng.\n")
    else:
        P(f"\n**R3: {'PASS' if not contaminated else 'FAIL'}**: {len(contaminated)}/{len(sroie_ids)} hóa đơn SROIE của test "
          "đã nằm trong dev hoặc đã được dùng để chỉnh từ điển.\n")

    # Mức độ phơi nhiễm: món của test nằm trong các hóa đơn đó, và món có dòng ĐÃ được gán nhãn/tinh chỉnh ở benchmark test v1
    exposed_rec = leak.get("master 240: đơn test (đã dùng chỉnh từ điển)", set())
    norm_words = lambda s: " ".join(w for w in re.sub(r"[^A-Z ]", " ", s.upper()).split() if len(w) >= 3)  # noqa: E731
    master_test = [r for r in read(master) if r["split"] == "test"] if master.exists() else []
    in_exposed = [r for r in t_items if r["receipt_id"] in exposed_rec]
    direct = [r for r in in_exposed if norm_words(r["name"]) and any(
        x["receipt_id"] == r["receipt_id"] and norm_words(r["name"]) in norm_words(x["raw_line"]) for x in master_test)]
    P(f"**Mức phơi nhiễm:** {len(in_exposed)}/{len(t_items)} món test ({100 * len(in_exposed) / max(len(t_items), 1):.0f}%) "
      f"nằm trong {len(exposed_rec)} hóa đơn đã dùng chỉnh từ điển; {len(direct)} món ({100 * len(direct) / max(len(t_items), 1):.1f}%) "
      "có dòng đã xuất hiện trực tiếp trong benchmark test v1. Cách xử lý: báo cáo kèm bản loại trừ các hóa đơn này "
      "(cột `exposed` trong file chuyển đổi, cờ `--exclude-exposed`).\n")

    # ---------------------------------------------------------- tên món trùng dev (cảnh báo rò rỉ mềm)
    def key(r):
        words = re.sub(r"[^A-Z ]", " ", (r["name"] or r["text"]).upper()).split()
        return " ".join(w for w in words if len(w) >= 3)

    dev_names = {key(r) for r in d_items if key(r)}
    seen_by_src = defaultdict(lambda: [0, 0])
    for r in t_items:
        src = "WildReceipt" if r["batch"] == "wildreceipt_120" else "SROIE"
        seen_by_src[src][1] += 1
        seen_by_src[src][0] += key(r) in dev_names
    P("**Tên món trùng một món trong dev (so theo từ chữ cái):** " +
      "; ".join(f"{s}: {a}/{b} ({100 * a / b:.0f}%)" for s, (a, b) in seen_by_src.items()) +
      ". Tỷ lệ cao nghĩa là test dễ vì dev đã thấy tên đó.\n")

    # ---------------------------------------------------------- R4 đa dạng cửa hàng
    stores = Counter()
    for rid, lines in t_rec.items():
        k = store_key([x["text"] for x in lines])
        stores[k or "(không xác định)"] += 1
    top = stores.most_common(6)
    share = top[0][1] / len(t_rec)
    P("## R4 Đa dạng cửa hàng (xấp xỉ theo 2 từ đầu của dòng tên)\n")
    P(f"- Số khóa cửa hàng khác nhau: {len(stores)} / {len(t_rec)} hóa đơn. Top: " +
      ", ".join(f"{k} ({n})" for k, n in top))
    P(f"\n**R4: {'PASS' if share <= MAX_STORE_SHARE else 'FAIL'}**: chuỗi lớn nhất chiếm {100 * share:.1f}% (trần {100 * MAX_STORE_SHARE:.0f}%).\n")

    # ---------------------------------------------------------- R5 đa miền
    src_items = Counter("WildReceipt (Mỹ, ảnh chụp)" if r["batch"] == "wildreceipt_120" else "SROIE (Malaysia)" for r in t_items)
    P("## R5 Đa miền dữ liệu\n")
    P("| Nguồn | Số món | Tỷ trọng | Nhóm có mặt |")
    P("|---|---|---|---|")
    r5_ok = len(src_items) >= 2
    for s, n in src_items.most_common():
        groups = Counter(r["coicop"] for r in t_items if ("WildReceipt" in s) == (r["batch"] == "wildreceipt_120"))
        r5_ok &= n / len(t_items) >= MIN_SOURCE_SHARE
        P(f"| {s} | {n} | {100 * n / len(t_items):.0f}% | " + ", ".join(f"{g}:{c}" for g, c in sorted(groups.items())) + " |")
    rare = {g: Counter(r["batch"] == "wildreceipt_120" for r in t_items if r["coicop"] == g) for g in ("02", "03", "13")}
    P("\n" + "; ".join(f"nhóm {g}: {c.get(True, 0)} món từ WildReceipt / {c.get(False, 0)} từ SROIE" for g, c in rare.items()) +
      ". Nếu nhóm hiếm gần như chỉ đến từ một nguồn thì accuracy theo nhóm bị lẫn với hiệu ứng miền.\n")
    P(f"**R5: {'PASS' if r5_ok else 'FAIL'}**\n")

    # ---------------------------------------------------------- R6 đa bố cục
    kinds = Counter(r["kind"] for r in test if r["kind"])
    notes = " | ".join(r["note"] for r in t_items)
    layout = {
        "món tách dòng (note 'name on line')": len(re.findall(r"name on line", notes)),
        "món không in giá (no price printed / meal component)": len(re.findall(r"no price printed|meal component", notes)),
        "dòng giảm giá (kind D)": kinds.get("D", 0),
        "dòng thuế (kind T)": kinds.get("T", 0),
        "dòng làm tròn (kind R)": kinds.get("R", 0),
        "dòng phí phục vụ (kind S)": kinds.get("S", 0),
        "món nhãn Other (không phải hàng hóa / không rõ)": cnt.get("Other", 0),
    }
    P("## R6 Đa bố cục\n")
    P("| Đặc trưng | Số lần |\n|---|---|")
    for k, v in layout.items():
        P(f"| {k} | {v} |")
    r6_ok = all(v > 0 for v in layout.values())
    if wild_only:
        P("\n**R6: KHÔNG ĐO ĐƯỢC**: batch WildReceipt chỉ được gán nhãn tên món + COICOP, không có nhãn loại dòng (T/R/D/S) "
          "hay ghi chú bố cục, nên các số 0 ở trên là do thiếu nhãn chứ không chứng minh bố cục đơn điệu.\n")
    else:
        P(f"\n**R6: {'PASS' if r6_ok else 'FAIL'}**\n")

    verdict = {"R1": r1_ok, "R4": share <= MAX_STORE_SHARE, "R5": r5_ok}
    if not wild_only:
        verdict.update({"R3": not contaminated, "R6": r6_ok})
    P("## Kết luận\n")
    P("| Quy tắc | Kết quả |\n|---|---|")
    for k, v in verdict.items():
        P(f"| {k} | {'PASS' if v else 'FAIL'} |")
    if wild_only:
        P("| R3, R6 | không đo được với batch này |")
    text = "\n".join(L) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(text)
    print(f"Đã ghi {args.out}")


if __name__ == "__main__":
    main()
