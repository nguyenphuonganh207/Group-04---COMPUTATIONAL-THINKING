"""Generate 3 high-DPI (150 DPI, zero text overlap) English charts for the Final Report & Slides.

Run:
  python scripts/generate_final_charts_en.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "results" / "categorizer"

before = json.loads((OUT_DIR / "compare_test_200.json").read_text(encoding="utf-8"))["results"]
after = json.loads((OUT_DIR / "compare_test_200_after_dev100.json").read_text(encoding="utf-8"))["results"]

COICOP9 = ["01", "02", "03", "05", "06", "07", "09", "11", "13"]
COICOP_LABELS = [
    "01\nFood", "02\nAlcohol", "03\nClothing", "05\nHouse/DIY",
    "06\nHealth", "07\nTransport", "09\nStationery", "11\nRestaurant", "13\nPersonal",
]
KEYS = ["m1", "m2", "m3", "m4", "m5"]
NAMES = ["M1\nRaw Rule", "M2\nRule v8", "M3\nTF-IDF ML", "M4\nPure Agent", "M5\nHybrid (0.80)"]

plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]


def pct(pair):
    return 100.0 * pair[0] / pair[1] if pair[1] else 0.0


# ---- Chart 1: 5-Model Comparison (v8 after dev_100) ----
overall = [pct(after[k]["metrics"]["accuracy"]) for k in KEYS]
sroie = [pct(after[k]["by_source"]["SROIE"]["accuracy"]) for k in KEYS]
wild = [pct(after[k]["by_source"]["WildReceipt"]["accuracy"]) for k in KEYS]
other = [pct(after[k]["metrics"]["other_rate"]) for k in KEYS]
macro9 = [100.0 * sum(after[k]["metrics"]["per_class"][c]["f1"] for c in COICOP9) / 9 for k in KEYS]
llm_rate = [100.0 * after[k].get("sent", 0) / after[k]["metrics"]["n"] for k in KEYS]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 6.2))
x = np.arange(len(KEYS))
w = 0.27

b1 = ax1.bar(x - w, overall, w, label="Overall 200 Receipts (701 items)", color="#1e40af")
b2 = ax1.bar(x, sroie, w, label="SROIE – In-Domain (220)", color="#10b981")
b3 = ax1.bar(x + w, wild, w, label="WildReceipt – Cross-Domain (481)", color="#f97316")
for bars in (b1, b2, b3):
    for bar in bars:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 1.3, f"{h:.1f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
ax1.set_xticks(x)
ax1.set_xticklabels(NAMES, fontsize=9)
ax1.set_ylim(0, 114)
ax1.set_ylabel("Accuracy (%)")
ax1.set_title("A. Accuracy by Data Domain (%)", fontweight="bold", pad=48)
ax1.grid(axis="y", alpha=0.3)
ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.2, frameon=True)

b4 = ax2.bar(x - w, macro9, w, label="Macro-F1 (9/9 COICOP)", color="#6366f1")
b5 = ax2.bar(x, other, w, label="Other Rate (%)", color="#ef4444")
b6 = ax2.bar(x + w, llm_rate, w, label="Gemini API Calls (%)", color="#0ea5e9")
ax2.axhline(15, color="#dc2626", linestyle="--", linewidth=1.3, label="Target Other < 15%")
for bars in (b4, b5, b6):
    for bar in bars:
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 1.3, f"{h:.1f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
ax2.set_xticks(x)
ax2.set_xticklabels(NAMES, fontsize=9)
ax2.set_ylim(0, 114)
ax2.set_ylabel("Percentage (%)")
ax2.set_title("B. Macro-F1 (9 Classes), Other Rate & API Usage (%)", fontweight="bold", pad=48)
ax2.grid(axis="y", alpha=0.3)
ax2.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, fontsize=8.2, frameon=True)

fig.suptitle("5-Model COICOP Categorization Benchmark on 200 Multi-Domain Receipts (701 Items, Rule v8 + dev_100)", fontsize=12.2, fontweight="bold", y=0.98)
fig.tight_layout(rect=[0, 0, 1, 0.93])
p1 = OUT_DIR / "chart_5_models_comparison_en.png"
fig.savefig(p1, dpi=150)
plt.close(fig)

# ---- Chart 2: Per-class F1 across all 9 COICOP categories ----
fig, ax = plt.subplots(figsize=(13, 5.2))
xc = np.arange(len(COICOP9))
w2 = 0.19
plot_models = [
    ("m2", "M2 Rule v8", "#3b82f6"),
    ("m3", "M3 TF-IDF ML (dev_100)", "#f59e0b"),
    ("m5", "M5 Hybrid v8 (gate 0.80)", "#10b981"),
    ("m4", "M4 Pure Agent", "#8b5cf6"),
]
offsets = [-1.5 * w2, -0.5 * w2, 0.5 * w2, 1.5 * w2]
for (k, lbl, col), off in zip(plot_models, offsets):
    vals = [after[k]["metrics"]["per_class"][c]["f1"] * 100 for c in COICOP9]
    bars = ax.bar(xc + off, vals, w2, label=lbl, color=col)
    for bar in bars:
        h = bar.get_height()
        if h > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, h + 1.3, f"{h:.0f}", ha="center", va="bottom", fontsize=7.5)
        else:
            ax.text(bar.get_x() + bar.get_width() / 2, 1.5, "0", ha="center", va="bottom", fontsize=7.5, color="#b91c1c", fontweight="bold")
ax.set_xticks(xc)
ax.set_xticklabels(COICOP_LABELS, fontsize=9)
ax.set_ylim(0, 114)
ax.set_ylabel("F1-Score (%)")
ax.set_title("Per-Class F1-Score Across All 9/9 COICOP Categories (M5 Hybrid Macro-F1 = 0.880 vs. M4 = 0.891)", fontweight="bold", pad=32)
ax.grid(axis="y", alpha=0.3)
ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.01), fontsize=8.8, frameon=True)
fig.tight_layout()
p2 = OUT_DIR / "chart_per_class_f1_9_coicop_en.png"
fig.savefig(p2, dpi=150)
plt.close(fig)

# ---- Chart 3: Before vs After multi-domain dev_100 ----
fig, ax = plt.subplots(figsize=(10.5, 4.8))
ba_keys = ["m1", "m2", "m3", "m5", "m4"]
ba_names = ["M1\nRaw Rule", "M2\nRule (v7 → v8)", "M3\nTF-IDF ML", "M5\nHybrid (0.6→0.8)", "M4\nPure Agent"]
xb = np.arange(len(ba_keys))
wb = 0.34
b_vals = [pct(before[k]["metrics"]["accuracy"]) for k in ba_keys]
a_vals = [pct(after[k]["metrics"]["accuracy"]) for k in ba_keys]
bars_b = ax.bar(xb - wb / 2, b_vals, wb, label="Before: Single-Domain SROIE Dev (Zero-Shot Cross-Domain)", color="#94a3b8")
bars_a = ax.bar(xb + wb / 2, a_vals, wb, label="After: Multi-Domain dev_100 + Categorizer v8", color="#2563eb")
for bar in bars_b:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width() / 2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.5)
for idx, bar in enumerate(bars_a):
    h = bar.get_height()
    diff = a_vals[idx] - b_vals[idx]
    tag = f"{h:.1f}%\n(+{diff:.1f})" if diff > 0.05 else f"{h:.1f}%"
    ax.text(bar.get_x() + bar.get_width() / 2, h + 1.2, tag, ha="center", va="bottom", fontsize=8.2, fontweight="bold", color="#1e3a8a")
ax.set_xticks(xb)
ax.set_xticklabels(ba_names, fontsize=9.5)
ax.set_ylim(0, 108)
ax.set_ylabel("Overall Accuracy on 200 Test Receipts (%)")
ax.set_title("Impact of Multi-Domain Development Set Expansion (dev_100: +50 WildReceipt, 0% Test Overlap)", fontweight="bold", pad=32)
ax.grid(axis="y", alpha=0.3)
ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.01), fontsize=8.8, frameon=True)
fig.tight_layout()
p3 = OUT_DIR / "chart_before_after_dev100_en.png"
fig.savefig(p3, dpi=150)
plt.close(fig)

print("Generated English charts:", p1, p2, p3)
