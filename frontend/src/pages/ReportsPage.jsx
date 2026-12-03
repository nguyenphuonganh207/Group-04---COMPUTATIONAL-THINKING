import { useEffect, useState } from "react";
import { clearLearned, getWorkspace } from "../api/receipts.js";
import { formatRM } from "../lib/format.js";

const DONUT_COLORS = ["#6f47e6", "#a5c868", "#f39c6b", "#b8aef5", "#56b4d3", "#e57373"];

export default function ReportsPage() {
  const [workspace, setWorkspace] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [clearingLearned, setClearingLearned] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    getWorkspace()
      .then((ws) => {
        if (active) setWorkspace(ws);
      })
      .catch((err) => {
        if (active) setError(err?.message || "Could not load reports.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleClearLearned() {
    if (clearingLearned) return;
    setClearingLearned(true);
    setError("");
    setStatusMessage("");
    try {
      await clearLearned();
      const ws = await getWorkspace();
      setWorkspace(ws);
      setStatusMessage("Cleared learned categorization rules.");
    } catch (err) {
      setError(err?.message || "Could not clear learned rules.");
    } finally {
      setClearingLearned(false);
    }
  }

  const sum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const coicop = workspace?.coicop_names || {};
  const beforeMap = rep.category_totals_before || {};
  const afterMap = rep.category_totals_after || {};
  const itemCounts = rep.category_item_counts || {};
  const totalAfter = Math.max(1, rep.sum_after || 0);
  const allCodes = Array.from(new Set([...Object.keys(beforeMap), ...Object.keys(afterMap)])).sort();
  const isTargetMet = (sum.overall_other_ratio || 0) < 0.15;
  const learnedCount = Object.keys(workspace?.learned_rules || {}).length;

  const maxBar = Math.max(
    1,
    ...allCodes.map((c) => Math.max(beforeMap[c] || 0, afterMap[c] || 0))
  );

  // Donut chart
  let accDeg = 0;
  const donutStops =
    rep.sum_after > 0
      ? allCodes.map((code, idx) => {
          const deg = ((afterMap[code] || 0) / totalAfter) * 360;
          const start = accDeg;
          accDeg += deg;
          return `${DONUT_COLORS[idx % DONUT_COLORS.length]} ${start.toFixed(1)}deg ${accDeg.toFixed(1)}deg`;
        })
      : [];
  const donutGradient = donutStops.length
    ? `conic-gradient(${donutStops.join(", ")})`
    : "conic-gradient(#e5e2f3 0deg 360deg)";

  const biggestCode = allCodes.reduce(
    (best, c) => ((afterMap[c] || 0) > (afterMap[best] || 0) ? c : best),
    allCodes[0] || ""
  );

  function exportReportCSV() {
    const header = ["COICOP", "Category", "Items", "Before_RM", "After_RM", "Share_Pct"];
    const rows = allCodes.map((code) => [
      code,
      coicop[code] || "Other",
      itemCounts[code] || 0,
      ((beforeMap[code] || 0) / 100).toFixed(2),
      ((afterMap[code] || 0) / 100).toFixed(2),
      rep.sum_after > 0 ? (((afterMap[code] || 0) / totalAfter) * 100).toFixed(1) : "0.0",
    ]);
    const csv = [header, ...rows]
      .map((r) => r.map((v) => `"${String(v).replaceAll('"', '""')}"`).join(","))
      .join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "coicop-report.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <div className="sr-breadcrumb">Workspace / Reports</div>
      <div className="sr-page-head">
        <div>
          <h1>Reports</h1>
          <p>A clearer picture of where your money goes (COICOP 2018 &amp; User-assisted Correction).</p>
        </div>
        <div className="sr-head-actions">
          <span className="sr-pill-btn" style={{ cursor: "default" }}>
            📅 {sum.month || "November 2026"}
          </span>
          {learnedCount > 0 && (
            <button
              type="button"
              className="sr-pill-btn"
              disabled={clearingLearned}
              onClick={handleClearLearned}
            >
              {clearingLearned ? "Clearing…" : `Clear learned (${learnedCount})`}
            </button>
          )}
          <button
            type="button"
            className="sr-pill-btn sr-pill-btn--primary"
            disabled={allCodes.length === 0}
            onClick={exportReportCSV}
          >
            ⬇ Export report
          </button>
        </div>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {statusMessage && (
        <p role="status" style={{ fontSize: 13, color: "#1f6b3b", marginBottom: 12 }}>
          {statusMessage}
        </p>
      )}

      {/* 3 thẻ KPI chuẩn thiết kế */}
      <section className="sr-kpi-grid">
        <div className="sr-kpi sr-kpi--purple">
          <div className="sr-kpi__top">
            <span>Fallback Other Ratio</span>
          </div>
          <div className="sr-kpi__val">
            {loading ? "…" : `${((sum.overall_other_ratio || 0) * 100).toFixed(1)}%`}
          </div>
          <div className="sr-kpi__sub">
            {sum.other_items_count || 0}/{sum.total_items || 0} món • Mục tiêu &lt; 15%:{" "}
            {isTargetMet ? "✓ Đạt" : "Cần gán thêm nhãn"}
          </div>
        </div>

        <div className="sr-kpi sr-kpi--mint">
          <div className="sr-kpi__top">
            <span>User-assisted Corrections</span>
          </div>
          <div className="sr-kpi__val">{loading ? "…" : sum.total_corrections || 0}</div>
          <div className="sr-kpi__sub">
            Trung bình {sum.avg_corrections_per_receipt || 0} lần/đơn • {learnedCount} quy tắc tự học
          </div>
        </div>

        <div className="sr-kpi sr-kpi--peach">
          <div className="sr-kpi__top">
            <span>Total Conservation Check</span>
          </div>
          <div className="sr-kpi__val">{loading ? "…" : formatRM(rep.sum_after || 0)}</div>
          <div className="sr-kpi__sub">
            Trước sửa {formatRM(rep.sum_before || 0)} = Sau sửa {formatRM(rep.sum_after || 0)} (
            {(rep.sum_before || 0) === (rep.sum_after || 0) ? "✓ Khớp 100%" : "Lệch"})
          </div>
        </div>
      </section>

      {/* Hàng biểu đồ đôi: Trước vs Sau sửa nhãn + Donut */}
      <section className="sr-two-col-chart">
        <div className="sr-card">
          <div className="sr-card__head">
            <h2>Spending by COICOP (Before vs After Label Fix)</h2>
            <div style={{ display: "flex", gap: 12, fontSize: 12, color: "var(--sr-muted)" }}>
              <span>🟣 Before</span>
              <span>🟪 After</span>
            </div>
          </div>

          {allCodes.length === 0 ? (
            <p className="muted" style={{ fontSize: 13, padding: "24px 0" }}>
              No categorized receipt items available yet.
            </p>
          ) : (
            <div
              style={{
                display: "grid",
                gridTemplateColumns: `repeat(${Math.max(1, allCodes.length)}, 1fr)`,
                gap: 14,
                alignItems: "end",
                height: 175,
                paddingTop: 18,
              }}
            >
              {allCodes.map((code) => {
                const b = beforeMap[code] || 0;
                const a = afterMap[code] || 0;
                return (
                  <div key={code} style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
                    <div style={{ display: "flex", alignItems: "flex-end", gap: 6, height: 120 }}>
                      <div
                        title={`Trước sửa: ${formatRM(b)}`}
                        style={{
                          width: 20,
                          height: `${Math.max(10, Math.round((b / maxBar) * 115))}px`,
                          borderRadius: 6,
                          background: "#d7cafe",
                        }}
                      />
                      <div
                        title={`Sau sửa: ${formatRM(a)}`}
                        style={{
                          width: 20,
                          height: `${Math.max(10, Math.round((a / maxBar) * 115))}px`,
                          borderRadius: 6,
                          background: "var(--sr-primary)",
                        }}
                      />
                    </div>
                    <strong style={{ fontSize: 12 }}>[{code}]</strong>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="sr-card">
          <div className="sr-card__head">
            <h2>Where it went</h2>
            <span style={{ fontSize: 12, color: "var(--sr-muted)" }}>Share of spending</span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 20, flexWrap: "wrap" }}>
            <div
              style={{
                width: 136,
                height: 136,
                borderRadius: "50%",
                background: donutGradient,
                display: "grid",
                placeItems: "center",
                flexShrink: 0,
              }}
            >
              <div
                style={{
                  width: 84,
                  height: 84,
                  borderRadius: "50%",
                  background: "#fff",
                  display: "grid",
                  placeItems: "center",
                  textAlign: "center",
                }}
              >
                <div>
                  <strong style={{ display: "block", fontSize: 18 }}>{sum.total_items || 0}</strong>
                  <span style={{ fontSize: 11, color: "var(--sr-muted)" }}>items</span>
                </div>
              </div>
            </div>

            <div style={{ flex: 1, display: "grid", gap: 9 }}>
              {allCodes.length === 0 ? (
                <p className="muted" style={{ fontSize: 13 }}>No category data yet.</p>
              ) : (
                allCodes.map((code, idx) => (
                  <div
                    key={code}
                    style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 12.5 }}
                  >
                    <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span
                        style={{
                          width: 9,
                          height: 9,
                          borderRadius: "50%",
                          background: DONUT_COLORS[idx % DONUT_COLORS.length],
                        }}
                      />
                      <span>[{code}]</span>
                    </span>
                    <strong>
                      {rep.sum_after > 0 ? (((afterMap[code] || 0) / totalAfter) * 100).toFixed(1) : "0.0"}%
                    </strong>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Bảng đối chiếu chi tiết + Callout card bên phải */}
      <section className="sr-two-col-chart">
        <div className="sr-card">
          <div className="sr-card__head">
            <h2>Category breakdown</h2>
            <span style={{ fontSize: 12, color: "var(--sr-muted)" }}>{sum.total_items || 0} items</span>
          </div>

          <table className="sr-table">
            <thead>
              <tr>
                <th>COICOP Category</th>
                <th>Items</th>
                <th>Before</th>
                <th>After</th>
                <th>Share</th>
              </tr>
            </thead>
            <tbody>
              {allCodes.length === 0 ? (
                <tr>
                  <td colSpan="5" className="muted" style={{ textAlign: "center", padding: 18 }}>
                    No category breakdown data yet.
                  </td>
                </tr>
              ) : (
                allCodes.map((code) => {
                  const b = beforeMap[code] || 0;
                  const a = afterMap[code] || 0;
                  const pct = rep.sum_after > 0 ? ((a / totalAfter) * 100).toFixed(1) : "0.0";
                  return (
                    <tr key={code}>
                      <td>
                        <strong>[{code}]</strong> {coicop[code] || "Other – Chưa xác định"}
                      </td>
                      <td>{itemCounts[code] || 0}</td>
                      <td>{formatRM(b)}</td>
                      <td><strong>{formatRM(a)}</strong></td>
                      <td>{pct}%</td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <div
          className="sr-card"
          style={{ background: "var(--sr-primary-soft)", borderColor: "#dfd4ff", display: "grid", gap: 14 }}
        >
          <h2 style={{ fontSize: 16 }}>A little progress, worth noticing.</h2>
          <div>
            <div style={{ fontSize: 30, fontWeight: 700, color: "var(--sr-primary)" }}>
              {((sum.overall_other_ratio || 0) * 100).toFixed(1)}% Other
            </div>
            <p style={{ fontSize: 13, color: "#554c7a", marginTop: 4 }}>
              Tổng tiền bảo toàn 100% sau khi gán nhãn lại các mặt hàng chưa phân loại.
            </p>
          </div>
          {biggestCode && (
            <div style={{ paddingTop: 12, borderTop: "1px solid #dcd0ff" }}>
              <small style={{ color: "var(--sr-muted)" }}>Your biggest category</small>
              <div style={{ fontWeight: 700, marginTop: 4 }}>
                [{biggestCode}] {coicop[biggestCode] || biggestCode} • {formatRM(afterMap[biggestCode] || 0)}
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
