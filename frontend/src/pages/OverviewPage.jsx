import { useEffect, useState } from "react";
import { getWorkspace } from "../api/receipts.js";

const fmtRM = (cents) =>
  cents === null || cents === undefined ? "—" : `RM ${(cents / 100).toFixed(2)}`;

export default function OverviewPage({ onNavigate }) {
  const [workspace, setWorkspace] = useState(null);

  useEffect(() => {
    getWorkspace().then(setWorkspace).catch(() => {});
  }, []);

  const sum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const coicop = workspace?.coicop_names || {};
  const catAfter = rep.category_totals_after || {};
  const maxCat = Math.max(1, ...Object.values(catAfter));
  const recent = (workspace?.receipts || []).slice(0, 4);

  return (
    <div className="shell__main">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1>Overview — {sum.month || "November 2026"}</h1>
          <p className="muted">Tổng quan chi tiêu, trạng thái kiểm tra số học và phân loại COICOP 2018 của toàn Workspace.</p>
        </div>
        {onNavigate && (
          <button className="btn btn--primary btn--small" onClick={() => onNavigate("add_receipt")}>
            + Add new receipt
          </button>
        )}
      </div>

      <section className="grid-cards">
        <div className="tile" style={{ background: "var(--lavender)" }}>
          <span>Tổng chi tiêu ({sum.accepted_count || 0} hóa đơn hợp lệ)</span>
          <strong>{fmtRM(sum.total_spent_cents || 0)}</strong>
          <span>Ngân sách tháng: {fmtRM(sum.monthly_budget_cents || 0)}</span>
        </div>
        <div className="tile tile--mint">
          <span>Ngân sách còn lại (Budget left)</span>
          <strong>{fmtRM(sum.budget_left_cents || 0)}</strong>
          <span>Tổng số mặt hàng đã tách: {sum.total_items || 0} items</span>
        </div>
        <div className="tile tile--peach">
          <span>Mặt hàng Other cần gán nhãn</span>
          <strong>
            {sum.other_items_count || 0} món ({((sum.overall_other_ratio || 0) * 100).toFixed(1)}%)
          </strong>
          <span>Mục tiêu nhóm: Other &lt; 15% • Đã sửa: {sum.total_corrections || 0} lần</span>
        </div>
      </section>

      <div className="two-col">
        <section className="card-panel">
          <h2 style={{ fontSize: 16, marginBottom: 12 }}>Hóa đơn gần đây (Recent receipts)</h2>
          <table className="items-table">
            <thead>
              <tr>
                <th>Mã đơn</th>
                <th>Cửa hàng</th>
                <th>Ngày</th>
                <th>Tổng tiền</th>
                <th>Other</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {recent.map((st) => {
                const r = st.record;
                return (
                  <tr key={r.receipt_id}>
                    <td><strong>{r.receipt_id}</strong></td>
                    <td>{r.store || "—"}</td>
                    <td>{r.date || "—"}</td>
                    <td><strong>{fmtRM(r.totals?.extracted_total ?? r.totals?.calculated_total)}</strong></td>
                    <td>{(st.other_ratio * 100).toFixed(0)}%</td>
                    <td>{r.validation?.status}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>

        <section className="card-panel">
          <h2 style={{ fontSize: 16, marginBottom: 12 }}>Tóm tắt chi tiêu theo nhóm COICOP</h2>
          <div style={{ display: "grid", gap: 10 }}>
            {Object.entries(catAfter).map(([code, cents]) => (
              <div key={code}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 4 }}>
                  <strong>[{code}] {coicop[code] || "Other (Chưa phân loại)"}</strong>
                  <span>{fmtRM(cents)}</span>
                </div>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${Math.round((cents / maxCat) * 100)}%`,
                      background: code === "Other" ? "var(--danger)" : "var(--primary)",
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
