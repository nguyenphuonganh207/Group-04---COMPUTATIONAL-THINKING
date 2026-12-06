import React, { useEffect, useMemo, useState } from "react";
import { tokenStore } from "../api/client.js";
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

// Số liệu thực tế từ Bao_cao_So_sanh_5_Model_Final_Thu.md (701 món / 200 đơn Test)
const MODELS_BENCHMARK = {
  upgraded: [
    { id: "M1 (Rule thô)", arch: "Khớp từ khóa nguyên từ (Dev 100)", acc: "34.2%", sroie: "73.6%", wild: "16.2%", f1: "0.411", other: "60.9%", api: "0%" },
    { id: "M2 (Rule v8)", arch: "Ngữ cảnh + Fuzzy OCR + Từ điển mở rộng", acc: "53.8%", sroie: "97.7%", wild: "33.7%", f1: "0.583", other: "39.2%", api: "0%" },
    { id: "M3 (Classical ML)", arch: "TF-IDF + LogisticRegression (Train 420 dev)", acc: "27.8%", sroie: "36.8%", wild: "23.7%", f1: "0.175", other: "69.9%", api: "0%" },
    { id: "M4 (Agent thuần)", arch: "Gemini 3.5 Flash-Lite (100% mặt hàng)", acc: "88.4%", sroie: "87.7%", wild: "88.8%", f1: "0.891", other: "7.8%", api: "100% (701)" },
    { id: "M5 (Hybrid v8)", arch: "Rule v8 (conf ≥ 0.80) + Gemini + Auto-Learn", acc: "85.9%", sroie: "95.0%", wild: "81.7%", f1: "0.880", other: "6.7%", api: "54.2% (-45.8%)", best: true },
  ],
  frozen: [
    { id: "M1 (Rule thô)", arch: "Khớp từ khóa nguyên từ (Dev 120)", acc: "30.0%", sroie: "74.1%", wild: "9.8%", f1: "0.361", other: "70.6%", api: "0%" },
    { id: "M2 (Rule v7)", arch: "Ngữ cảnh + Fuzzy OCR (Offline)", acc: "46.6%", sroie: "97.7%", wild: "23.3%", f1: "0.492", other: "45.2%", api: "0%" },
    { id: "M3 (Classical ML)", arch: "TF-IDF + LogisticRegression (Train 323 dev)", acc: "20.8%", sroie: "49.1%", wild: "7.9%", f1: "0.227", other: "81.6%", api: "0%" },
    { id: "M4 (Agent thuần)", arch: "Gemini 3.5 Flash-Lite (100% mặt hàng)", acc: "88.4%", sroie: "87.7%", wild: "88.8%", f1: "0.891", other: "7.8%", api: "100% (701)" },
    { id: "M5 (Hybrid đóng băng)", arch: "Rule v7 (conf ≥ 0.60) + Gemini cho Other", acc: "79.0%", sroie: "95.0%", wild: "71.7%", f1: "0.802", other: "6.8%", api: "45.2% (-54.8%)", best: true },
  ],
};

// Số liệu thực tế từ guardrail_milestone1_report.md (200 đơn Test + 35 Negative)
const GUARDRAIL_TRADEOFF = [
  { threshold: "3 / 8", recall: "85.5% (171/200)", split: "SROIE 80/80 · Wild 91/120", spec: "40.00% (14/35)", leaked: "21 mẫu lọt", note: "Quá lỏng — để lọt 60% mẫu giả (Menu, Báo giá)" },
  { threshold: "4 / 8", recall: "73.0% (146/200)", split: "SROIE 80/80 · Wild 66/120", spec: "54.29% (19/35)", leaked: "16 mẫu lọt", note: "Tăng độ chặn nhưng vẫn lọt nhiều chứng từ B2B" },
  { threshold: "5 / 8 (Chốt)", recall: "59.5% (119/200)", split: "SROIE 80/80 · Wild 39/120", spec: "62.86% (22/35)", leaked: "13 mẫu (6 Hard)", note: "SROIE đạt 100%, WildReceipt giảm do lệch miền (GST/SST)", optimal: true },
  { threshold: "6 / 8", recall: "54.0% (108/200)", split: "SROIE 72/80 · Wild 36/120", spec: "68.57% (24/35)", leaked: "11 mẫu lọt", note: "Bắt đầu từ chối nhầm 8 hóa đơn SROIE hợp lệ" },
  { threshold: "7 / 8", recall: "50.5% (101/200)", split: "SROIE 71/80 · Wild 30/120", spec: "74.29% (26/35)", leaked: "9 mẫu lọt", note: "Quá khắt khe — mất gần một nửa hóa đơn thật" },
];

// Số liệu chính thức từ bang_f03_test_200.md (05/12/2026 · Cache replay, 0 live API calls)
const ITEM_PARSER_BENCHMARK = [
  { metric: "Items Strict F1 (Tên + SL + Tiền)", rule: "26.5% (P: 29.4% / R: 24.2%)", hybrid: "37.5% (P: 41.9% / R: 33.9%)", diff: "+11.0 pp", note: "Cải thiện mạnh khớp tên món & số lượng (682 item có số tiền)", best: true },
  { metric: "Items Amount-only F1 (Chỉ tính tiền)", rule: "61.7% (P: 68.3% / R: 56.3%)", hybrid: "62.1% (P: 69.5% / R: 56.2%)", diff: "+0.4 pp", note: "Arbiter chặn 14 ca lệch tiền & lọc 35 ứng viên giá trên 6 đơn" },
  { metric: "Arithmetic OK (Tổng 200 đơn)", rule: "67/200 (33.5%)", hybrid: "70/200 (35.0%)", diff: "+3 đơn (+1.5 pp)", note: "Cứu 3 đơn SROIE (X51005806703, X51006401836, X51007103691)" },
  { metric: "↳ Riêng tập SROIE (80 đơn sạch)", rule: "62/80 (77.5%)", hybrid: "65/80 (81.3%)", diff: "+3 đơn (+3.8 pp)", note: "Không có hóa đơn nào bị regression từ OK sang lỗi" },
  { metric: "↳ Riêng tập WildReceipt (120 đơn)", rule: "5/120 (4.2%)", hybrid: "5/120 (4.2%)", diff: "0", note: "OCR mờ đọc nhầm '$' thành số; checker chủ động gắn cờ NEEDS_REVIEW" },
  { metric: "NEEDS_REVIEW (Tổng 200 đơn)", rule: "133/200 (66.5%)", hybrid: "130/200 (65.0%)", diff: "-3 đơn (-1.5 pp)", note: "131/200 đơn (65.5%) không tạo LLM prompt (104 not_triggered + 27 skipped)" },
];

export default function ReportsPage() {
  const [workspace, setWorkspace] = useState(null);
  const [catPhase, setCatPhase] = useState("upgraded");
  const [selectedCat, setSelectedCat] = useState(null);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    getWorkspace().then(setWorkspace).catch(() => {});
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
  const models = MODELS_BENCHMARK[catPhase];

  const handleExportCSV = async () => {
    setExporting(true);
    try {
      const token = tokenStore.get();
      const res = await fetch("/api/receipts/export-csv", {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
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
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "coicop_spending_report.csv";
    a.click();
    URL.revokeObjectURL(url);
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
          Thanh xám: Tập cũ (80 mẫu, khuyết 4 nhóm 03, 06, 07, 13 = 0 mẫu) • Thanh xanh lá: Tập Test mới (200 hóa đơn phân tầng, 701 món).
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
            2. So sánh 5 Mô hình phân loại COICOP (M1 → M5) trên 200 đơn Test (701 món)
          </h2>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn"
              onClick={() => setCatPhase("upgraded")}
              style={{
                padding: "6px 12px",
                fontSize: "13px",
                background: catPhase === "upgraded" ? "var(--green)" : "#fff",
              }}
            >
              Sau nâng cấp (Dev 100 + v8)
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => setCatPhase("frozen")}
              style={{
                padding: "6px 12px",
                fontSize: "13px",
                background: catPhase === "frozen" ? "var(--green)" : "#fff",
              }}
            >
              Mốc đóng băng (Dev 120 + v7)
            </button>
          </div>
        </div>
        <p className="panel-desc">
          Sau khi bổ sung 50 đơn WildReceipt vào tập dev và nâng ngưỡng tin luật Hybrid lên 0.80, M5 đạt 85.9% Accuracy (Macro-F1 0.880), thắng/hòa M4 ở 5/9 nhóm COICOP và tiết kiệm 45.8% lượt gọi API.
        </p>

        <div className="table-wrap">
          <table className="cartoon-table">
            <thead>
              <tr>
                <th>Mô hình</th>
                <th>Kiến trúc kỹ thuật</th>
                <th>Overall Acc</th>
                <th>SROIE (220)</th>
                <th>WildReceipt (481)</th>
                <th>Macro-F1</th>
                <th>Other (&lt;15%)</th>
                <th>Gửi API</th>
              </tr>
            </thead>
            <tbody>
              {models.map((m) => (
                <tr key={m.id} className={m.best ? "is-highlight" : undefined}>
                  <td><strong>{m.id}</strong></td>
                  <td>{m.arch}</td>
                  <td><strong>{m.acc}</strong></td>
                  <td>{m.sroie}</td>
                  <td>{m.wild}</td>
                  <td><strong>{m.f1}</strong></td>
                  <td>{m.other}</td>
                  <td>{m.api}</td>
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
          <span className="tag-pill">Ngưỡng vận hành: 5/8 (Recall 59.5% · Spec 62.86%)</span>
        </div>
        <p className="panel-desc">
          SROIE đạt 100% (80/80) tại ngưỡng 5/8, trong khi WildReceipt đạt 32.5% (39/120) do khác biệt miền dữ liệu (luật tối ưu cho hóa đơn Malaysia có GST/SST); 6/7 Hard Negatives B2B lọt qua ngưỡng.
        </p>
        <div className="table-wrap">
          <table className="cartoon-table">
            <thead>
              <tr>
                <th>Ngưỡng điểm</th>
                <th>Recall (Đơn thật / 200)</th>
                <th>Phân rã theo miền</th>
                <th>Specificity (Chặn giả / 35)</th>
                <th>Mẫu giả lọt lưới</th>
                <th>Phân tích thực nghiệm</th>
              </tr>
            </thead>
            <tbody>
              {GUARDRAIL_TRADEOFF.map((g) => (
                <tr key={g.threshold} className={g.optimal ? "is-highlight" : undefined}>
                  <td><strong>{g.threshold}</strong></td>
                  <td><strong>{g.recall}</strong></td>
                  <td>{g.split}</td>
                  <td><strong>{g.spec}</strong></td>
                  <td>{g.leaked}</td>
                  <td>{g.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* 4. Đánh giá Item Parser: Rule-only vs. Hybrid LLM */}
      <section className="card panel panel--full">
        <div className="panel-head">
          <h2 className="panel-title">
            4. Chặng Item Parser (F-03): Rule-only vs. Hybrid (Cache Replay)
          </h2>
          <span className="tag-pill tag-pill--green">Không tạo LLM prompt: 65.5% (131/200)</span>
        </div>
        <p className="panel-desc">
          Đo trên snapshot parser hiện tại với 200 đơn Test (cache replay gemini-3.5-flash-lite, 0 live API calls): Items Strict F1 tăng +11.0 pp (26.5% → 37.5%), SROIE đạt 81.3% (65/80) Arithmetic OK, và Arbiter chặn 14/69 prompt lệch số tiền.
        </p>
        <div className="table-wrap">
          <table className="cartoon-table">
            <thead>
              <tr>
                <th>Chỉ số đánh giá</th>
                <th>Rule-only</th>
                <th>Hybrid (Trigger + Arbiter)</th>
                <th>Chênh lệch</th>
                <th>Ghi chú kỹ thuật</th>
              </tr>
            </thead>
            <tbody>
              {ITEM_PARSER_BENCHMARK.map((item) => (
                <tr key={item.metric} className={item.best ? "is-highlight" : undefined}>
                  <td><strong>{item.metric}</strong></td>
                  <td>{item.rule}</td>
                  <td><strong>{item.hybrid}</strong></td>
                  <td>{item.diff}</td>
                  <td>{item.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* 5. Đối chiếu chi tiêu Workspace theo nhóm COICOP */}
      {allCodes.length > 0 && (
        <section className="card panel panel--full">
          <div className="panel-head">
            <h2 className="panel-title">
              5. Đối chiếu chi tiêu Workspace theo nhóm COICOP (Trước vs. Sau sửa nhãn)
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
