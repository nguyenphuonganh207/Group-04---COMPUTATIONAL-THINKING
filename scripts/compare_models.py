"""So sánh các mô hình phân loại COICOP trên cùng một benchmark (F-02, Thư).

  M1  Rule thô        Cùng từ điển KEYWORDS, chỉ khớp NGUYÊN TỪ, không điểm, không ngữ cảnh store,
                      không fuzzy OCR, không gỡ xung đột. Hai nhóm hòa nhau -> Other.
  M2  Rule v7         categorize_item() hiện tại (ngưỡng 0.6, ngữ cảnh store, fuzzy OCR, gỡ xung đột).
                      Không gọi LLM, không dùng bộ nhớ tự học.
  M3  ML cổ điển      TF-IDF (char 3-5 gram trên tên + từ của tên/cửa hàng) + Logistic Regression
                      (class_weight=balanced). Có xác suất thật; xác suất cao nhất < 0.6 -> Other.
                      Cần scikit-learn. Huấn luyện CHỈ trên dòng dev; dòng dev được chấm bằng
                      cross-validation 5 phần (out-of-fold) nên không tự chấm bài mình đã học.
  M4  Agent thuần     Mọi dòng hàng đều hỏi Gemini, không dùng luật.
  M5  Hybrid          M2 chạy trước; chỉ dòng ra Other mới hỏi Gemini (kiến trúc đề xuất của nhóm).
  M4/M5 cần SMART_RECEIPT_LLM=1 và GEMINI_API_KEY; thiếu khóa thì ghi SKIPPED, KHÔNG báo số giả.

Chạy:
  python scripts/compare_models.py                        # dev + test v1 (test v1 đã rò rỉ, chỉ tham khảo)
  python scripts/compare_models.py --split dev --models m1,m2,m3
  python scripts/compare_models.py --bench data/benchmark/X.csv --split test --train-bench data/benchmark/items_240_master_labeled.csv

Ngoài bảng so sánh, script quét ngưỡng 0.30 -> 0.90 cho M2 (điểm luật) và M3 (xác suất): ghi CSV + biểu đồ
Coverage / Accuracy-trên-món-được-gán. Nếu bench có cột difficulty_tier thì in thêm accuracy theo tầng.

Kỷ luật held-out: TỪ CHỐI đọc file có tên chứa "test_v2" hoặc "stratified" trừ khi có --allow-heldout.
Bộ held-out chỉ được đo MỘT lần sau khi freeze (docs/Quy_trinh_held_out_moi.md). Script chỉ đọc dữ liệu.
"""
import argparse
import csv
import importlib.util
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

# So sánh phải tái lập được: không nạp bộ nhớ tự học của người dùng
os.environ.setdefault("SMART_RECEIPT_LEARNED_RULES", "")

HERE = Path(__file__).resolve().parents[1]
BENCH_SCRIPT = HERE / "scripts" / "bench_categorizer.py"
DEFAULT_BENCH = HERE / "data" / "benchmark" / "items_240_master_labeled.csv"
GT_PATH = HERE / "data" / "splits" / "ground_truth.json"
OUT_DIR = HERE / "results" / "categorizer"
OTHER = "Other"
M3_THRESHOLD = 0.6          # cùng ngưỡng với luật để so công bằng
SWEEP = [round(0.30 + 0.05 * i, 2) for i in range(13)]  # 0.30 .. 0.90
MODEL_TITLES = {
    "m1": "M1 Rule thô (khớp nguyên từ)",
    "m2": "M2 Rule v7 (ngữ cảnh + fuzzy OCR)",
    "m3": "M3 ML (TF-IDF + LogReg)",
    "m4": "M4 Agent thuần (Gemini mọi dòng)",
    "m5": "M5 Hybrid (Rule v8 >=0.80 + Gemini)",
}


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_rows(bench_path, split):
    with open(bench_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if split != "all":
        rows = [r for r in rows if r.get("split") == split]
    gt = {}
    if GT_PATH.exists():
        gt = {k: (v or {}).get("store") for k, v in json.loads(GT_PATH.read_text(encoding="utf-8")).items()}
    for r in rows:
        r["_store"] = (r.get("store_hint") or "").strip() or gt.get(r.get("receipt_id")) or None
    return rows


# ---------------------------------------------------------------- M1, M2
def make_m1(cat):
    """Tra từ điển thô: nhóm có nhiều từ khớp nguyên từ nhất; hòa hoặc không khớp -> Other."""
    exact = {code: set(words) for code, words in cat.KEYWORDS.items()}

    def predict(name, store=None):
        words = set(cat.normalize_name(name).split())
        hits = {code: len(words & kws) for code, kws in exact.items() if words & kws}
        if not hits:
            return OTHER, 0.0
        ranked = sorted(hits.items(), key=lambda kv: -kv[1])
        if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
            return OTHER, 0.0
        return ranked[0][0], 0.9

    return predict


def make_m2(cat):
    cat.clear_learned_rules(persist=False)  # công bằng: bộ nhớ tự học không lọt vào M2

    def predict(name, store=None):
        return cat.categorize_item(name, store=store)

    return predict


# ---------------------------------------------------------------- M4, M5 (cần LLM)
def _llm_or_reason(cat):
    llm = cat._get_llm()
    if not llm.is_enabled():
        return None, "thiếu SMART_RECEIPT_LLM=1 hoặc GEMINI_API_KEY"
    return llm, None


def make_m4(cat):
    """Agent thuần: trả (predict, None) hoặc (None, lý do bỏ qua). predict.sent đếm số dòng gửi LLM."""
    llm, reason = _llm_or_reason(cat)
    if llm is None:
        return None, reason
    sent = [0]

    def predict(name, store=None):
        sent[0] += 1
        hit = llm.classify(name, store)
        return hit if hit is not None else (OTHER, 0.0)

    predict.llm, predict.sent = llm, sent
    return predict, None


def make_m5(cat):
    """Hybrid: luật trước; chỉ dòng ra Other hoặc khớp yếu (< HYBRID_RULE_MIN_CONF) mới hỏi LLM."""
    llm, reason = _llm_or_reason(cat)
    if llm is None:
        return None, reason
    cat.clear_learned_rules(persist=False)
    gate = getattr(cat, "HYBRID_RULE_MIN_CONF", 0.8)
    sent = [0]

    def predict(name, store=None):
        code, conf = cat.categorize_item(name, store=store)
        if code != OTHER and conf >= gate:
            return code, conf
        sent[0] += 1
        hit = llm.classify(name, store)
        return hit if hit is not None else (code, conf)

    predict.llm, predict.sent = llm, sent
    return predict, None


# ---------------------------------------------------------------- M3 (ML cổ điển)
def _sklearn():
    try:
        import numpy  # noqa: F401
        import scipy.sparse as sp
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import KFold
    except ImportError:
        return None
    return sp, TfidfVectorizer, LogisticRegression, KFold


def _m3_texts(cat, rows):
    names = [cat.normalize_name(r["raw_line"]) for r in rows]
    words = [n + " " + " ".join("S_" + w for w in re.findall(r"[A-Z]{3,}", (r["_store"] or "").upper()))
             for n, r in zip(names, rows)]
    return names, words


def _m3_fit(cat, rows, libs):
    sp, Tfidf, LogReg, _ = libs
    names, words = _m3_texts(cat, rows)
    vc = Tfidf(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
    vw = Tfidf(token_pattern=r"[A-Z0-9_]{2,}", sublinear_tf=True, lowercase=False)  # văn bản đã viết hoa
    X = sp.hstack([vc.fit_transform(names), vw.fit_transform(words)]).tocsr()
    clf = LogReg(C=10.0, max_iter=3000, class_weight="balanced")
    clf.fit(X, [r["coicop_label"] for r in rows])
    return vc, vw, clf, sp


def _m3_scores(cat, model, rows):
    vc, vw, clf, sp = model
    names, words = _m3_texts(cat, rows)
    proba = clf.predict_proba(sp.hstack([vc.transform(names), vw.transform(words)]).tocsr())
    out = []
    for p in proba:
        i = int(p.argmax())
        out.append((str(clf.classes_[i]), float(p[i])))
    return out


def m3_scores(cat, train_rows, eval_rows, seed=42, folds=5):
    """(label, prob) cho từng dòng eval. Dòng nằm trong tập train được chấm out-of-fold (không rò rỉ)."""
    libs = _sklearn()
    if libs is None:
        return None, "chưa cài scikit-learn (pip install scikit-learn)", {}
    KFold = libs[3]
    t0 = time.perf_counter()
    full = _m3_fit(cat, train_rows, libs)
    train_s = time.perf_counter() - t0
    train_ids = {r["item_id"] for r in train_rows}
    oof = {}
    if any(r["item_id"] in train_ids for r in eval_rows):
        kf = KFold(n_splits=min(folds, len(train_rows)), shuffle=True, random_state=seed)
        for tr, te in kf.split(train_rows):
            sub = [train_rows[i] for i in tr]
            if len({r["coicop_label"] for r in sub}) < 2:
                continue
            m = _m3_fit(cat, sub, libs)
            for i, s in zip(te, _m3_scores(cat, m, [train_rows[i] for i in te])):
                oof[train_rows[i]["item_id"]] = s
    t0 = time.perf_counter()
    scored = _m3_scores(cat, full, eval_rows)
    infer_ms = (time.perf_counter() - t0) * 1000 / max(len(eval_rows), 1)
    scores = []
    for r, s in zip(eval_rows, scored):
        scores.append(oof.get(r["item_id"], (OTHER, 0.0)) if r["item_id"] in train_ids else s)
    return scores, None, {"train_s": train_s, "ms_per_item": infer_ms, "train_rows": len(train_rows),
                          "out_of_fold_rows": sum(r["item_id"] in train_ids for r in eval_rows)}


# ---------------------------------------------------------------- chỉ số
def prf(preds, truths, label):
    tp = sum(p == label and t == label for p, t in zip(preds, truths))
    fp = sum(p == label and t != label for p, t in zip(preds, truths))
    fn = sum(p != label and t == label for p, t in zip(preds, truths))
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": prec, "recall": rec, "f1": f1, "support": tp + fn}


def compute_metrics(preds, truths):
    n = len(truths)
    known = [(p, t) for p, t in zip(preds, truths) if t != OTHER]
    labels = sorted(set(truths) - {OTHER})
    per_class = {lab: prf(preds, truths, lab) for lab in labels}
    macro = sum(m["f1"] for m in per_class.values()) / len(per_class) if per_class else 0.0
    return {
        "n": n,
        "accuracy": [sum(p == t for p, t in zip(preds, truths)), n],
        "other_rate": [sum(p == OTHER for p in preds), n],
        "known_accuracy": [sum(p == t for p, t in known), len(known)],
        "macro_f1": macro,
        "classes_in_truth": labels,
        "per_class": per_class,
    }


def tier_accuracy(preds, rows):
    tiers = {}
    for p, r in zip(preds, rows):
        t = (r.get("difficulty_tier") or "").strip()
        if t:
            ok, n = tiers.get(t, (0, 0))
            tiers[t] = (ok + (p == r["coicop_label"]), n + 1)
    return {t: list(v) for t, v in sorted(tiers.items())}


def source_breakdown(preds, rows):
    """Tách accuracy / tỷ lệ Other theo nguồn dữ liệu (SROIE vs WildReceipt) nếu có cột source."""
    by = {}
    for p, r in zip(preds, rows):
        s = (r.get("source") or "").strip()
        if not s:
            continue
        rec = by.setdefault(s, {"ok": 0, "other": 0, "n": 0})
        rec["ok"] += int(p == r["coicop_label"])
        rec["other"] += int(p == OTHER)
        rec["n"] += 1
    return {s: {"accuracy": [v["ok"], v["n"]], "other_rate": [v["other"], v["n"]]} for s, v in sorted(by.items())}


def run_predict(predict, rows):
    t0 = time.perf_counter()
    preds = [predict(r["raw_line"], r["_store"])[0] for r in rows]
    return preds, (time.perf_counter() - t0) * 1000 / max(len(rows), 1)


def sweep_rows(cat, rows, truths, m3_scores_):
    """Quét ngưỡng: M2 (điểm luật) và M3 (xác suất). coverage = tỷ lệ món được gán nhóm."""
    out = []
    old = cat.THRESHOLD
    try:
        for t in SWEEP:
            cat.THRESHOLD = t
            p2 = [cat.categorize_item(r["raw_line"], store=r["_store"])[0] for r in rows]
            out.append(_sweep_row("M2", t, p2, truths))
            if m3_scores_ is not None:
                p3 = [lab if prob >= t else OTHER for lab, prob in m3_scores_]
                out.append(_sweep_row("M3", t, p3, truths))
    finally:
        cat.THRESHOLD = old
    return out


def _sweep_row(model, t, preds, truths):
    n = len(truths)
    assigned = [(p, y) for p, y in zip(preds, truths) if p != OTHER]
    return {"model": model, "threshold": t, "coverage": len(assigned) / n,
            "assigned_accuracy": (sum(p == y for p, y in assigned) / len(assigned)) if assigned else None,
            "accuracy": sum(p == y for p, y in zip(preds, truths)) / n}


def write_sweep(sweep, out_base):
    csv_path = out_base.with_name(out_base.name + "_sweep.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["model", "threshold", "coverage", "assigned_accuracy", "accuracy"])
        w.writeheader()
        w.writerows(sweep)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return csv_path, None
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for model, style in (("M2", "o-"), ("M3", "s--")):
        pts = [r for r in sweep if r["model"] == model]
        if not pts:
            continue
        axes[0].plot([r["threshold"] for r in pts], [r["coverage"] * 100 for r in pts], style, label=model)
        ap = [(r["threshold"], r["assigned_accuracy"] * 100) for r in pts if r["assigned_accuracy"] is not None]
        axes[1].plot([a for a, _ in ap], [b for _, b in ap], style, label=model)
    axes[0].set_title("Coverage (% món được gán nhóm)")
    axes[1].set_title("Accuracy trên món được gán (%)")
    for ax in axes:
        ax.axvline(0.6, color="grey", linestyle=":", label="ngưỡng 0.6")
        ax.set_xlabel("Ngưỡng")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.suptitle("Quét ngưỡng: M2 (điểm luật) vs M3 (xác suất ML)")
    fig.tight_layout()
    png_path = out_base.with_name(out_base.name + "_sweep.png")
    fig.savefig(png_path, dpi=130)
    plt.close(fig)
    return csv_path, png_path


# ---------------------------------------------------------------- báo cáo
def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.1f}%)" if b else "n/a"


def render_markdown(results, meta, sweep=None):
    ok = {k: r for k, r in results.items() if r.get("status") == "OK"}
    out = [f"# So sánh mô hình COICOP ({meta['bench']}, split={meta['split']})", ""]
    out.append(f"- Số dòng hàng hóa: {meta['n_goods']} (loại {meta['n_nongoods']} dòng không phải hàng hóa)")
    in_scope = meta.get("in_scope_classes", meta["classes"])
    extra = meta.get("extra_classes", [])
    out.append(f"- Nhóm COICOP có trong nhãn thật: {', '.join(in_scope)} ({len(in_scope)}/9)" +
               (f" | Ngoài 9 nhóm: {', '.join(extra)}" if extra else ""))
    if meta["missing_classes"]:
        out.append(f"- **Nhóm KHÔNG có mẫu nào (không đo được):** {', '.join(meta['missing_classes'])}")
    out += ["", "| Mô hình | Accuracy | Known acc | Tỷ lệ Other | Macro-F1 | ms/dòng | Gửi LLM |",
            "|---|---|---|---|---|---|---|"]
    for key, res in results.items():
        title = MODEL_TITLES[key]
        if res.get("status") != "OK":
            out.append(f"| {title} | {res.get('status', 'SKIPPED')}: {res['reason']} | | | | | |")
            continue
        m = res["metrics"]
        if "sent" in res:
            b_note = f", {res['batch_calls']} batch HTTP" if res.get("batch_calls") else ""
            sent = f"{res['sent']}/{m['n']} ({res.get('api_calls', 0)} mới{b_note})"
        else:
            sent = "0"
        out.append(f"| {title} | {pct(*m['accuracy'])} | {pct(*m['known_accuracy'])} | {pct(*m['other_rate'])} "
                   f"| {m['macro_f1']:.3f} | {res['ms_per_item']:.2f} | {sent} |")
    if ok:
        keys = list(ok)
        out += ["", "## F1 theo nhóm", "", "| Nhóm | Support | " + " | ".join(k.upper() for k in keys) + " |",
                "|---|---|" + "---|" * len(keys)]
        for lab in meta["classes"]:
            sup = ok[keys[0]]["metrics"]["per_class"][lab]["support"]
            out.append(f"| {lab} | {sup} | " + " | ".join(f"{ok[k]['metrics']['per_class'][lab]['f1']:.2f}" for k in keys) + " |")
        tiers = sorted({t for r in ok.values() for t in r.get("tiers", {})})
        if tiers:
            out += ["", "## Accuracy theo tầng độ khó", "", "| Tầng | " + " | ".join(k.upper() for k in keys) + " |",
                    "|---|" + "---|" * len(keys)]
            for t in tiers:
                out.append(f"| {t} | " + " | ".join(pct(*ok[k]["tiers"][t]) if t in ok[k].get("tiers", {}) else "-" for k in keys) + " |")
        sources = sorted({s for r in ok.values() for s in r.get("by_source", {})})
        if sources:
            out += ["", "## Phân tách theo nguồn dữ liệu (Accuracy / Other)", "",
                    "| Nguồn | " + " | ".join(k.upper() for k in keys) + " |",
                    "|---|" + "---|" * len(keys)]
            for s in sources:
                cells = []
                for k in keys:
                    sb = ok[k].get("by_source", {}).get(s)
                    cells.append(f"{pct(*sb['accuracy'])} / Other {100 * sb['other_rate'][0] / sb['other_rate'][1]:.1f}%" if sb else "-")
                out.append(f"| {s} | " + " | ".join(cells) + " |")
    if "m3" in ok:
        info = ok["m3"].get("info", {})
        out += ["", f"> M3: huấn luyện trên {info.get('train_rows')} dòng dev ({info.get('train_s', 0):.2f}s); "
                    f"{info.get('out_of_fold_rows', 0)} dòng dev trong bảng được chấm out-of-fold (5-fold). "
                    f"Không áp ngưỡng (chỉ argmax) accuracy = {pct(*info['argmax_accuracy'])}; phần chênh so với bảng "
                    f"là do ngưỡng {M3_THRESHOLD} chuyển món sang Other."]
    if sweep:
        out += ["", "## Quét ngưỡng (M2 điểm luật vs M3 xác suất)", "",
                "| Ngưỡng | M2 coverage | M2 acc/được gán | M3 coverage | M3 acc/được gán |", "|---|---|---|---|---|"]
        by = {(r["model"], r["threshold"]): r for r in sweep}

        def fmt(r, k):
            return "-" if r is None or r[k] is None else f"{100 * r[k]:.1f}%"

        for t in SWEEP:
            a, b = by.get(("M2", t)), by.get(("M3", t))
            out.append(f"| {t:.2f} | {fmt(a, 'coverage')} | {fmt(a, 'assigned_accuracy')} | {fmt(b, 'coverage')} | {fmt(b, 'assigned_accuracy')} |")
        out.append("\n> Điểm luật của M2 rời rạc (0.65/0.70/0.75/0.90...), nên đường cong có bậc; xác suất M3 liên tục.")
    out += ["", "> Macro-F1 = trung bình F1 của các nhóm COICOP có mẫu (không tính Other). Cỡ mẫu nhỏ nên khoảng tin cậy rộng; "
                "đo trên item rời, không có Receipt-level Majority Vote."]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bench", type=Path, default=DEFAULT_BENCH)
    ap.add_argument("--train-bench", type=Path, default=DEFAULT_BENCH, help="nguồn dòng dev để huấn luyện M3")
    ap.add_argument("--split", default="all", choices=["dev", "test", "all"])
    ap.add_argument("--models", default="m1,m2,m3,m4,m5")
    ap.add_argument("--no-sweep", action="store_true")
    ap.add_argument("--batch-size", type=int, default=25, help="số món gộp mỗi request Gemini (mặc định 25 để tiết kiệm RPM/RPD)")
    ap.add_argument("--batch-pause", type=float, default=4.5, help="số giây nghỉ giữa 2 batch Gemini (gói miễn phí)")
    ap.add_argument("--exclude-exposed", action="store_true", help="loại dòng thuộc hóa đơn đã phơi nhiễm ở test v1 (exposed=1)")
    ap.add_argument("--only-source", default="", help="chỉ đo một nguồn dữ liệu, ví dụ WildReceipt hoặc SROIE")
    ap.add_argument("--allow-heldout", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT_DIR / "compare_models")
    args = ap.parse_args()

    if any(t in args.bench.name.lower() for t in ("test_v2", "stratified", "test_200")) and not args.allow_heldout:
        sys.exit("Từ chối: đây là bộ held-out. Chỉ đo MỘT lần sau khi freeze, kèm --allow-heldout.")
    wanted = [m.strip().lower() for m in args.models.split(",") if m.strip()]
    unknown = [m for m in wanted if m not in MODEL_TITLES]
    if unknown:
        sys.exit(f"Mô hình không hỗ trợ: {unknown}. Có: {sorted(MODEL_TITLES)}")

    bench = _load_module("bench_categorizer", BENCH_SCRIPT)
    cat = bench.load_cat()
    master = bench.MASTER_BENCH.resolve()
    rows_all = load_rows(args.bench, args.split)
    if args.exclude_exposed:
        rows_all = [r for r in rows_all if r.get("exposed") != "1"]
    if args.only_source:
        rows_all = [r for r in rows_all if r.get("source", "").lower() == args.only_source.lower()]
    rows = [r for r in rows_all if not bench.is_nongoods(r, args.bench.resolve() == master)]
    truths = [r["coicop_label"] for r in rows]
    if not rows:
        sys.exit("Không có dòng hàng hóa nào để đo.")

    makers = {"m1": lambda c: (make_m1(c), None), "m2": lambda c: (make_m2(c), None),
              "m4": make_m4, "m5": make_m5}
    results, m3_s = {}, None
    for key in wanted:
        if key == "m3":
            tr_all = load_rows(args.train_bench, "dev")
            train = [r for r in tr_all if not bench.is_nongoods(r, args.train_bench.resolve() == master)
                     and r["coicop_label"].strip() and r["coicop_label"] != OTHER]
            m3_s, reason, info = m3_scores(cat, train, rows)
            if m3_s is None:
                results[key] = {"status": "SKIPPED", "reason": reason}
                continue
            preds = [lab if prob >= M3_THRESHOLD else OTHER for lab, prob in m3_s]
            info["argmax_accuracy"] = [sum(lab == y for (lab, _), y in zip(m3_s, truths)), len(truths)]  # bỏ ngưỡng, tách hiệu ứng ngưỡng
            res = {"status": "OK", "ms_per_item": info["ms_per_item"], "info": info}
        else:
            predict, reason = makers[key](cat)
            if predict is None:
                results[key] = {"status": "SKIPPED", "reason": reason}
                continue
            llm = getattr(predict, "llm", None)
            before = len(llm._load_cache()) if llm is not None else 0
            batch_info = {"batches": 0, "cached_new": 0, "error": None}
            if llm is not None and hasattr(llm, "prefill_batch") and args.batch_size > 1:
                if key == "m4":
                    target_pairs = [(r["raw_line"], r["_store"]) for r in rows]
                else:
                    cat.clear_learned_rules(persist=False)
                    gate = getattr(cat, "HYBRID_RULE_MIN_CONF", 0.8)
                    target_pairs = []
                    for r in rows:
                        c, cf = cat.categorize_item(r["raw_line"], store=r["_store"])
                        if c == OTHER or cf < gate:
                            target_pairs.append((r["raw_line"], r["_store"]))
                t_batch = time.perf_counter()
                batch_info = llm.prefill_batch(
                    target_pairs,
                    batch_size=args.batch_size,
                    pause_seconds=args.batch_pause,
                    progress=lambda msg: print(msg, flush=True),
                )
                batch_elapsed_ms = (time.perf_counter() - t_batch) * 1000
                if batch_info.get("error"):
                    if len(llm._load_cache()) == before:
                        results[key] = {"status": "ERROR", "reason": batch_info["error"]}
                        print(f"[!] {key.upper()} dừng vì lỗi API: {batch_info['error']}", flush=True)
                        continue
                    print(f"[!] {key.upper()} tạm dừng giữa chừng do lỗi API ({batch_info['error']}). "
                          f"Đã lưu {batch_info['cached_new']} món vào cache — chờ 1 phút rồi chạy lại để tiếp tục!", flush=True)
                    results[key] = {"status": "PARTIAL", "reason": f"Đã cache {batch_info['cached_new']} món rồi gặp lỗi: {batch_info['error']}"}
                    continue
            else:
                batch_elapsed_ms = 0.0
            preds, ms = run_predict(predict, rows)
            if batch_info.get("batches", 0) > 0:
                ms = (batch_elapsed_ms + ms * len(rows)) / max(len(rows), 1)
            res = {"status": "OK", "ms_per_item": ms}
            if llm is not None:
                res["sent"] = predict.sent[0]
                res["api_calls"] = len(llm._load_cache()) - before
                res["batch_calls"] = batch_info.get("batches", 0)
                if batch_info.get("error"):
                    res["warning"] = batch_info["error"]
        res["metrics"] = compute_metrics(preds, truths)
        res["tiers"] = tier_accuracy(preds, rows)
        res["by_source"] = source_breakdown(preds, rows)
        res["confusion"] = {f"{t}->{p}": c for (t, p), c in Counter(zip(truths, preds)).items() if t != p}
        results[key] = res

    sweep = None
    if not args.no_sweep and ("m2" in wanted or "m3" in wanted):
        sweep = sweep_rows(cat, rows, truths, m3_s)

    classes = sorted(set(truths) - {OTHER})
    in_scope = [c for c in classes if c in cat.COICOP_NAMES]
    extra = [c for c in classes if c not in cat.COICOP_NAMES]
    meta = {"bench": args.bench.name, "split": args.split, "n_goods": len(rows),
            "n_nongoods": len(rows_all) - len(rows), "classes": classes,
            "in_scope_classes": in_scope, "extra_classes": extra,
            "missing_classes": sorted(set(cat.COICOP_NAMES) - set(in_scope)),
            "exclude_exposed": args.exclude_exposed, "only_source": args.only_source or None,
            "threshold": cat.THRESHOLD, "label_counts": dict(sorted(Counter(truths).items()))}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    paths = [args.out.with_suffix(".json"), args.out.with_suffix(".md")]
    if sweep:
        csv_path, png_path = write_sweep(sweep, args.out)
        paths += [csv_path] + ([png_path] if png_path else [])
    paths[0].write_text(json.dumps({"meta": meta, "results": results, "sweep": sweep}, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    md = render_markdown(results, meta, sweep)
    paths[1].write_text(md, encoding="utf-8")
    print(md)
    print("Đã ghi:\n  " + "\n  ".join(str(p) for p in paths))


if __name__ == "__main__":
    main()
