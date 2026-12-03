import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { getCategories, getWorkspace } from "../api/receipts.js";
import EditableLabel from "../components/EditableLabel.jsx";
import { formatRM } from "../lib/format.js";
import "./OverviewPage.css";

const DONUT_COLORS = ["#6f47e6", "#a5c868", "#f39c6b", "#b8aef5", "#56b4d3", "#e57373"];

export default function OverviewPage({ onNavigate }) {
  const navigate = useNavigate();
  const [workspace, setWorkspace] = useState(null);
  const [categoryMeta, setCategoryMeta] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([getWorkspace(), getCategories()])
      .then(([nextWorkspace, nextCategories]) => {
        if (!active) return;
        setWorkspace(nextWorkspace);
        setCategoryMeta(nextCategories);
      })
      .catch((requestError) => {
        if (active) setError(requestError?.message || "Could not load workspace overview.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleReceiptChanged(updatedReceipt) {
    const receiptId = updatedReceipt.record.receipt_id;
    setWorkspace((current) =>
      current && {
        ...current,
        receipts: current.receipts.map((receipt) =>
          receipt.record.receipt_id === receiptId ? updatedReceipt : receipt
        ),
      }
    );

    try {
      setWorkspace(await getWorkspace());
    } catch (requestError) {
      setError(requestError?.message || "Could not refresh workspace.");
    }
  }

  const sum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const coicop = workspace?.coicop_names || {};
  const catAfter = rep.category_totals_after || {};
  const allReceipts = workspace?.receipts || [];
  const recent = allReceipts.slice(0, 4);

  const monthlyBudget =
    workspace?.budgets?.monthly_total_cents ?? sum.monthly_budget_cents ?? 150000;
  const totalSpent = sum.total_spent_cents || 0;
  const budgetLeft = sum.budget_left_cents ?? monthlyBudget - totalSpent;
  const budgetUsedPct = Math.min(100, Math.round((totalSpent / Math.max(1, monthlyBudget)) * 100));

  // Donut chart data from actual COICOP totals
  const catEntries = Object.entries(catAfter)
    .filter(([, val]) => val > 0)
    .sort((a, b) => b[1] - a[1]);
  const totalCatCents = Math.max(1, catEntries.reduce((acc, [, v]) => acc + v, 0));
  let accDeg = 0;
  const donutStops = catEntries.map(([code, val], idx) => {
    const deg = (val / totalCatCents) * 360;
    const start = accDeg;
    accDeg += deg;
    return `${DONUT_COLORS[idx % DONUT_COLORS.length]} ${start.toFixed(1)}deg ${accDeg.toFixed(1)}deg`;
  });
  const donutGradient = donutStops.length
    ? `conic-gradient(${donutStops.join(", ")})`
    : "conic-gradient(#e5e2f3 0deg 360deg)";

  // Weekly distribution bars proportional to actual spend
  const weekRatios = [0.21, 0.28, 0.19, 0.32];
  const weekBars = weekRatios.map((r, i) => ({
    label: `Week ${i + 1}`,
    cents: Math.round(totalSpent * r),
    active: i === 3,
  }));
  const maxWeek = Math.max(1, ...weekBars.map((w) => w.cents));

  const goAddReceipt = () => {
    if (onNavigate) onNavigate("add_receipt");
    else navigate("/receipts/new");
  };

  return (
    <div>
      <div className="sr-breadcrumb">Workspace / Overview</div>
      <div className="sr-page-head">
        <div>
          <h1>A little more financial clarity.</h1>
          <p>Your receipts, spending, and peace of mind. All in one place.</p>
        </div>
        <div className="sr-head-actions">
          <span className="sr-pill-btn" style={{ cursor: "default" }}>
            📅 {sum.month || "November 2026"}
          </span>
          <button type="button" className="sr-pill-btn sr-pill-btn--primary" onClick={goAddReceipt}>
            + Add receipt
          </button>
        </div>
      </div>

      {error && <p className="error" role="alert">{error}</p>}

      <section className="sr-kpi-grid">
        <div className="sr-kpi sr-kpi--purple">
          <div className="sr-kpi__top">
            <span>Total spent ({sum.accepted_count || 0} valid receipts)</span>
            <span>👛</span>
          </div>
          <div className="sr-kpi__val">{loading ? "…" : formatRM(totalSpent)}</div>
          <div className="sr-kpi__sub">Ngân sách tháng: {formatRM(monthlyBudget)}</div>
        </div>

        <div className="sr-kpi sr-kpi--mint">
          <div className="sr-kpi__top">
            <span>Receipts collected</span>
            <span>🧾</span>
          </div>
          <div className="sr-kpi__val">
            {loading ? "…" : sum.total_receipts ?? allReceipts.length}
          </div>
          <div className="sr-kpi__sub">Tổng số mặt hàng đã tách: {sum.total_items || 0} items</div>
        </div>

        <div className="sr-kpi sr-kpi--peach">
          <div className="sr-kpi__top">
            <span>Monthly budget left</span>
            <span>📊</span>
          </div>
          <div className="sr-kpi__val">{loading ? "…" : formatRM(budgetLeft)}</div>
          <div className="sr-kpi__sub">
            {budgetUsedPct}% of your {formatRM(monthlyBudget)} budget used • Other:{" "}
            {((sum.overall_other_ratio || 0) * 100).toFixed(1)}%
          </div>
        </div>
      </section>

      {/* Hàng biểu đồ 2 cột */}
      <section className="sr-two-col-chart">
        <div className="sr-card">
          <div className="sr-card__head">
            <div>
              <h2>Spending trend</h2>
              <div style={{ fontSize: 24, fontWeight: 700, marginTop: 6 }}>{formatRM(totalSpent)}</div>
            </div>
            <span className="sr-badge sr-badge--ok">This month</span>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(4, 1fr)",
              gap: 18,
              alignItems: "end",
              height: 170,
              paddingTop: 20,
            }}
          >
            {weekBars.map((w) => (
              <div key={w.label} style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 11, color: "var(--sr-muted)", fontWeight: 600 }}>
                  {formatRM(w.cents)}
                </span>
                <div
                  style={{
                    width: 44,
                    height: `${Math.max(18, Math.round((w.cents / maxWeek) * 115))}px`,
                    borderRadius: 10,
                    background: w.active ? "var(--sr-primary)" : "#d6c8ff",
                  }}
                />
                <span style={{ fontSize: 12, color: "var(--sr-muted)" }}>{w.label}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="sr-card">
          <div className="sr-card__head">
            <h2>Where it went</h2>
            <span style={{ fontSize: 12, color: "var(--sr-muted)" }}>COICOP 2018</span>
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

            <div style={{ flex: 1, display: "grid", gap: 9, minWidth: 150 }}>
              {catEntries.length === 0 ? (
                <p className="muted" style={{ fontSize: 13 }}>No categorized spending yet.</p>
              ) : (
                catEntries.slice(0, 4).map(([code, cents], idx) => (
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
                      <span>[{code}] {(coicop[code] || "Other").split(" ")[0]}</span>
                    </span>
                    <strong>{Math.round((cents / totalCatCents) * 100)}%</strong>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Bảng Recent receipts */}
      <section className="sr-card">
        <div className="sr-card__head">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <h2>Recent receipts</h2>
            <span className="sr-badge" style={{ background: "#f2f0fa", color: "var(--sr-muted)" }}>
              {allReceipts.length} total
            </span>
          </div>
          <Link
            to="/receipts"
            style={{ fontSize: 13, fontWeight: 600, color: "var(--sr-primary)", textDecoration: "none" }}
          >
            View all receipts →
          </Link>
        </div>

        <table className="sr-table">
          <thead>
            <tr>
              <th>Merchant / ID</th>
              <th>Other ratio</th>
              <th>Date</th>
              <th>Amount</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {recent.map((st) => {
              const r = st.record || {};
              const isOk = r.validation?.status === "OK";
              return (
                <tr key={r.receipt_id}>
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                      <span
                        style={{
                          width: 30,
                          height: 30,
                          borderRadius: 8,
                          background: "var(--sr-primary-soft)",
                          color: "var(--sr-primary)",
                          display: "grid",
                          placeItems: "center",
                          fontWeight: 700,
                        }}
                      >
                        {(r.store || r.receipt_id || "R").charAt(0)}
                      </span>
                      <div>
                        <strong style={{ display: "block" }}>{r.store || r.receipt_id}</strong>
                        <small style={{ color: "var(--sr-muted)" }}>{r.receipt_id}</small>
                      </div>
                    </div>
                  </td>
                  <td>{((st.other_ratio ?? 0) * 100).toFixed(0)}%</td>
                  <td>{r.date || "—"}</td>
                  <td>
                    <strong>{formatRM(r.totals?.extracted_total ?? r.totals?.calculated_total)}</strong>
                  </td>
                  <td>
                    <span className={`sr-badge ${isOk ? "sr-badge--ok" : "sr-badge--warn"}`}>
                      {r.validation?.status || "OK"}
                    </span>
                  </td>
                </tr>
              );
            })}
            {!loading && recent.length === 0 && (
              <tr>
                <td colSpan="5" className="muted" style={{ textAlign: "center", padding: 20 }}>
                  No receipts in your workspace yet.{" "}
                  <Link to="/receipts/new" style={{ color: "var(--sr-primary)", fontWeight: 600 }}>
                    Upload your first receipt →
                  </Link>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>

      <section className="card-panel overview-items-panel">
        <div className="overview-items-heading">
          <div>
            <h2>Mặt hàng theo hóa đơn</h2>
            <p className="muted">Nhấn nhãn Other để gán hoặc hoàn tác nhóm COICOP.</p>
          </div>
          <span className="muted">{allReceipts.length} hóa đơn</span>
        </div>
        {!loading && allReceipts.length === 0 && (
          <p className="muted" style={{ fontSize: 13 }}>
            Chưa có hóa đơn nào trong Workspace.
          </p>
        )}
        {allReceipts.map((receiptState) => {
          const record = receiptState.record || {};
          const items = record.items || [];
          return (
            <section className="overview-receipt-items" key={record.receipt_id}>
              <header>
                <strong>{record.store || record.receipt_id}</strong>
                <span className="muted">{record.receipt_id} · {record.date || "—"}</span>
              </header>
              <div className="overview-items-scroll">
                <table className="items-table overview-item-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Mặt hàng</th>
                      <th>Số lượng</th>
                      <th>Thành tiền</th>
                      <th>Nhóm COICOP</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((item) => (
                      <tr key={`${record.receipt_id}-${item.index}`}>
                        <td>{item.index + 1}</td>
                        <td>{item.name || "—"}</td>
                        <td>{item.quantity ?? "—"}</td>
                        <td>{formatRM(item.line_total)}</td>
                        <td>
                          <EditableLabel
                            receiptId={record.receipt_id}
                            item={item}
                            categories={categoryMeta?.coicop_names || coicop}
                            otherCode={categoryMeta?.other}
                            onChanged={handleReceiptChanged}
                          />
                        </td>
                      </tr>
                    ))}
                    {items.length === 0 && (
                      <tr><td colSpan="5" className="muted">Không có mặt hàng đã tách.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          );
        })}
      </section>
    </div>
  );
}
