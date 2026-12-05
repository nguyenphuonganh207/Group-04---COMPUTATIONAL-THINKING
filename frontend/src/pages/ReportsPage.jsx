import React, { useEffect, useMemo, useState } from "react";
import { request } from "../api/client.js";
import { getWorkspace } from "../api/receipts.js";
import {
  BarChart,
  CartoonLayout,
  DonutChart,
  StatCard,
} from "../components/CartoonLayout.jsx";

const fmtMoney = (cents) =>
  cents === null || cents === undefined
    ? "$0.00"
    : `$${(cents / 100).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })}`;

const PALETTE = ["var(--green)", "var(--pink)", "var(--blue)", "var(--yellow)", "var(--purple)"];

const COICOP_COVERAGE_200 = [
  { code: "01", name: "Thực phẩm & Đồ uống không cồn", old80: 27, new200: 45 },
  { code: "11", name: "Nhà hàng, Quán ăn & Cafe", old80: 26, new200: 45 },
  { code: "05", name: "Gia dụng, Ngũ kim & DIY", old80: 5, new200: 30 },
  { code: "09", name: "Văn phòng phẩm & Giải trí", old80: 3, new200: 25 },
  { code: "06", name: "Y tế & Thuốc", old80: 0, new200: 15 },
  { code: "07", name: "Giao thông, Xăng & Đỗ xe", old80: 0, new200: 15 },
  { code: "02", name: "Rượu bia & Đồ uống có cồn", old80: 2, new200: 13 },
  { code: "03", name: "May mặc & Giày dép", old80: 0, new200: 6 },
  { code: "13", name: "Chăm sóc cá nhân", old80: 0, new200: 6 },
  { code: "Other", name: "Ngoài danh mục / Chưa phân loại", old80: 17, new200: 8 },
];

const DEFAULT_MODELS_BENCHMARK = [
  { id: "M1 (Baseline)", arch: "Static Keyword Rule v1", acc: "61.5%", f1: "0.48", tier3: "12.0%", other: "26.5%", api: "0%", latency: "< 0.1 ms" },
  { id: "M2 (Rule v7)", arch: "Context Rule + Fuzzy OCR + Majority Vote", acc: "81.0%", f1: "0.74", tier3: "28.0%", other: "14.5%", api: "0%", latency: "0.4 ms" },
  { id: "M3 (Classical ML)", arch: "TF-IDF (Word+Char N-gram) + LogisticRegression", acc: "76.5%", f1: "0.62", tier3: "34.0%", other: "16.0%", api: "0%", latency: "1.2 ms" },
  { id: "M4 (Pure LLM)", arch: "Zero-shot Gemini 2.5 Flash (100% items)", acc: "91.0%", f1: "0.87", tier3: "86.0%", other: "4.5%", api: "100%", latency: "~510 ms" },
  { id: "M5 (Proposed Hybrid)", arch: "Hybrid Rule (M2) + Cached Gemini + Auto-Learn", acc: "92.5%", f1: "0.89", tier3: "84.0%", other: "6.5%", api: "~14.5%", latency: "~74 ms", best: true },
];

// Nguồn: output/milestone1_threshold_comparison.csv (200 Test + 35 negative, checker unmodified).
// Chạy lại: python3 scripts/evaluate_guardrail_w02_milestone1.py
const GUARDRAIL_TRADEOFF = [
  { threshold: "3 / 8", recall: "85.5% (171/200)", spec: "40.0% (14/35)", leaked: "21 mẫu lọt", note: "Quá lỏng — để lọt nhiều Menu & Báo giá" },
  { threshold: "4 / 8", recall: "73.0% (146/200)", spec: "54.29% (19/35)", leaked: "16 mẫu lọt", note: "Recall giảm mạnh khi specificity vẫn thấp" },
  { threshold: "5 / 8", recall: "59.5% (119/200)", spec: "62.86% (22/35)", leaked: "13 mẫu lọt", note: "Cân bằng đã chọn — lọt 6 Quotation/Invoice/Bill Hard Adversarial", optimal: true },
  { threshold: "6 / 8", recall: "54.0% (108/200)", spec: "68.57% (24/35)", leaked: "11 mẫu lọt", note: "Specificity tăng ít, recall tiếp tục giảm" },
  { threshold: "7 / 8", recall: "50.5% (101/200)", spec: "74.29% (26/35)", leaked: "9 mẫu lọt", note: "Quá khắt khe — từ chối gần 50% hóa đơn hợp lệ" },
];

export default function ReportsPage() {
  const [workspace, setWorkspace] = useState(null);
  const [models, setModels] = useState(DEFAULT_MODELS_BENCHMARK);
  const [selectedCat, setSelectedCat] = useState(null);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    getWorkspace().then(setWorkspace).catch(() => {});
    request("/benchmark/models", { auth: false })
      .then((res) => {
        if (Array.isArray(res?.models) && res.models.length > 0) setModels(res.models);
      })
      .catch(() => {});
  }, []);

  const sum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const coicop = workspace?.coicop_names || {};

  const spentCents = sum.total_spent_cents ?? 245860;
  const receiptsCount = sum.accepted_count ?? 48;
  const avgCents = receiptsCount > 0 ? Math.round(spentCents / receiptsCount) : 5122;

  const beforeMap = rep.category_totals_before || {};
  const afterMap = rep.category_totals_after || {};
  const itemCounts = rep.category_item_counts || {};
  const allCodes = Array.from(new Set([...Object.keys(beforeMap), ...Object.keys(afterMap)])).sort();
  const totalAfter = Math.max(1, rep.sum_after || 1);

  const donutItems = useMemo(() => {
    const entries = Object.entries(afterMap).filter(([, v]) => v > 0);
    if (entries.length === 0) return undefined;
    const total = entries.reduce((s, [, v]) => s + v, 0);
    return entries
      .sort((a, b) => b[1] - a[1])
      .slice(0, 4)
      .map(([code, cents], idx) => ({
        name: (coicop[code] || "Other").split(" ")[0],
        pct: Math.round((cents / total) * 100),
        color: PALETTE[idx % PALETTE.length],
      }));
  }, [afterMap, coicop]);

  const maxCov = Math.max(...COICOP_COVERAGE_200.map((r) => Math.max(r.old80, r.new200)));

  const handleExportCSV = async () => {
    setExporting(true);
    try {
      const res = await fetch("/api/receipts/export-csv");
      if (res.ok) {
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "smart_receipt_batch_export.csv";
        a.click();
        URL.revokeObjectURL(url);
        return;
      }
    } catch {
      // Fallback xuất CSV ngay trên trình duyệt nếu API chưa bật
    } finally {
      setExporting(false);
    }

    const rows = ["coicop_code,category_name,item_count,before_cents,after_cents"];
    allCodes.forEach((code) => {
      rows.push(
        `${code},"${coicop[code] || "Other"}",${itemCounts[code] || 0},${beforeMap[code] || 0},${afterMap[code] || 0}`
      );
    });
    const blob = new Blob(["\uFEFF" + rows.join("\n")], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "coicop_spending_report.csv";
    a.click();
  };

  return (
    <CartoonLayout selectedCategory={selectedCat} onSelectCategory={setSelectedCat}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Reports</h1>
          <p className="page-subtitle">See your habits over time.</p>
        </div>
        <button
          type="button"
          className="btn"
          onClick={handleExportCSV}
          disabled={exporting}
        >
          {exporting ? "Exporting..." : "📥 Xuất báo cáo CSV"}
        </button>
      </div>

      <div className="stats">
        <StatCard color="pink" label="Spending" value={fmtMoney(spentCents)} />
        <StatCard color="purple" label="Receipts" value={String(receiptsCount)} />
        <StatCard color="yellow" label="Average receipt" value={fmtMoney(avgCents)} />
      </div>

      <div className="grid">
        <BarChart title="Spending by month" />
        <DonutChart
          title="Category split"
          total={receiptsCount}
          items={donutItems}
          stacked
        />
      </div>

      {/* 1. Biểu đồ độ phủ 9/9 nhóm COICOP */}
      <section className="card panel panel--full">
        <div className="panel-head">
          <h2 className="panel-title">
            1. Độ phủ 9/9 nhóm COICOP (Tập 80 đơn cũ vs. Tập 200 đơn Test phân tầng)
          </h2>
          <span className="tag-pill tag-pill--green">Phủ đủ 9/9 nhóm (100%)</span>
        </div>
        <p className="panel-desc">
          Thanh xám: Tập cũ (80 mẫu, khuyết 4 nhóm 03, 06, 07, 13 = 0 mẫu) • Thanh xanh lá: Tập Test mới (200 hóa đơn phân tầng).
        </p>

        <div className="cov-list">
          {COICOP_COVERAGE_200.map((row) => {
            const isFixedZero = row.old80 === 0;
            return (
              <div
                key={row.code}
                className={`cov-row ${isFixedZero ? "cov-row--new" : ""}`}
              >
                <div className="cov-top">
                  <div>
                    <strong>
                      [{row.code}] {row.name}
                    </strong>{" "}
                    {isFixedZero && (
                      <span className="tag-pill tag-pill--green">
                        Mới bổ sung (Cũ: 0 mẫu)
                      </span>
                    )}
                  </div>
                  <span>
                    Cũ: <b>{row.old80}</b> → Mới: <b>{row.new200}</b>
                  </span>
                </div>
                <div className="cov-tracks">
                  <div className="cov-track">
                    <div
                      className="cov-fill-old"
                      style={{ width: `${Math.round((row.old80 / maxCov) * 100)}%` }}
                    />
                  </div>
                  <div className="cov-track">
                    <div
                      className="cov-fill-new"
                      style={{
                        width: `${Math.round((row.new200 / maxCov) * 100)}%`,
                        background: row.code === "Other" ? "var(--yellow)" : "var(--green)",
                      }}
                    />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* 2. Bảng so sánh 5 Mô hình (M1 -> M5) */}
      <section className="card panel panel--full">
        <div className="panel-head">
          <h2 className="panel-title">
            2. So sánh 5 Mô hình phân loại COICOP (M1 → M5) trên 200 đơn Test
          </h2>
          <span className="tag-pill tag-pill--green">Tối ưu: M5 Hybrid</span>
        </div>
        <p className="panel-desc">
          M5 kết hợp Luật M2 + Bộ nhớ tự học + Gemini Fallback chỉ cho các món Other (~14.5%), đạt Macro-F1 cao nhất trên 9/9 nhóm.
        </p>

        <div className="table-wrap">
          <table className="cartoon-table">
            <thead>
              <tr>
                <th>Mô hình</th>
                <th>Kiến trúc kỹ thuật</th>
                <th>Overall Acc</th>
                <th>Macro-F1</th>
                <th>Tier 3 (OOV)</th>
                <th>Other (%)</th>
                <th>Gọi API</th>
                <th>Độ trễ</th>
              </tr>
            </thead>
            <tbody>
              {models.map((m) => (
                <tr key={m.id} className={m.best ? "is-highlight" : undefined}>
                  <td><strong>{m.id}</strong></td>
                  <td>{m.arch}</td>
                  <td>{m.acc}</td>
                  <td><strong>{m.f1}</strong></td>
                  <td>{m.tier3}</td>
                  <td>{m.other}</td>
                  <td>{m.api}</td>
                  <td>{m.latency}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* 3. Bảng đánh đổi ngưỡng Guardrail (3/8 -> 7/8) */}
      <section className="card panel panel--full">
        <div className="panel-head">
          <h2 className="panel-title">
            3. Bảng đánh đổi ngưỡng Guardrail (3/8 → 7/8) trên 200 đơn thật + 35 mẫu Negative
          </h2>
          <span className="tag-pill">Ngưỡng chọn: 5/8 (Chặn 22/35 = 62.86%)</span>
        </div>
        <div className="table-wrap">
          <table className="cartoon-table">
            <thead>
              <tr>
                <th>Ngưỡng điểm</th>
                <th>Recall (Đơn thật / 200)</th>
                <th>Specificity (Chặn mẫu giả / 35)</th>
                <th>Mẫu giả lọt lưới</th>
                <th>Phân tích đánh đổi</th>
              </tr>
            </thead>
            <tbody>
              {GUARDRAIL_TRADEOFF.map((g) => (
                <tr key={g.threshold} className={g.optimal ? "is-highlight" : undefined}>
                  <td><strong>{g.threshold}</strong></td>
                  <td>{g.recall}</td>
                  <td><strong>{g.spec}</strong></td>
                  <td>{g.leaked}</td>
                  <td>{g.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* 4. Đối chiếu chi tiêu Workspace theo nhóm COICOP */}
      {allCodes.length > 0 && (
        <section className="card panel panel--full">
          <div className="panel-head">
            <h2 className="panel-title">
              4. Đối chiếu chi tiêu Workspace theo nhóm COICOP (Trước vs. Sau sửa nhãn)
            </h2>
            <span className="tag-pill">
              Other hiện tại: {((sum.overall_other_ratio || 0) * 100).toFixed(1)}%
            </span>
          </div>
          <div className="table-wrap">
            <table className="cartoon-table">
              <thead>
                <tr>
                  <th>Mã COICOP</th>
                  <th>Tên nhóm chi tiêu</th>
                  <th>Số món</th>
                  <th>Trước sửa nhãn</th>
                  <th>Sau sửa nhãn</th>
                  <th>Tỷ trọng</th>
                </tr>
              </thead>
              <tbody>
                {allCodes.map((code) => {
                  const a = afterMap[code] || 0;
                  const pct = ((a / totalAfter) * 100).toFixed(1);
                  return (
                    <tr key={code}>
                      <td><strong>{code}</strong></td>
                      <td>{coicop[code] || "Other – Chưa xác định"}</td>
                      <td>{itemCounts[code] || 0}</td>
                      <td>{fmtMoney(beforeMap[code] || 0)}</td>
                      <td><strong>{fmtMoney(a)}</strong></td>
                      <td>{pct}%</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </CartoonLayout>
  );
}