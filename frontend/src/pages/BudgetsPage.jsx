import { useEffect, useState } from "react";
import { getWorkspace, updateBudget } from "../api/receipts.js";

const fmtRM = (cents) =>
  cents === null || cents === undefined ? "—" : `RM ${(cents / 100).toFixed(2)}`;

export default function BudgetsPage() {
  const [workspace, setWorkspace] = useState(null);
  const [monthlyInput, setMonthlyInput] = useState(1500);
  const [catInputs, setCatInputs] = useState({});

  useEffect(() => {
    getWorkspace()
      .then((ws) => {
        setWorkspace(ws);
        setMonthlyInput(Math.round((ws.budgets?.monthly_total_cents || 150000) / 100));
        const byCat = ws.budgets?.by_category_cents || {};
        const init = {};
        Object.keys(ws.coicop_names || {}).forEach((k) => {
          init[k] = Math.round((byCat[k] || 15000) / 100);
        });
        setCatInputs(init);
      })
      .catch(() => {});
  }, []);

  async function saveMonthly() {
    const ws = await updateBudget({ monthly_total_cents: Math.round(Number(monthlyInput || 0) * 100) });
    setWorkspace(ws);
  }

  async function saveCategory(code) {
    const ws = await updateBudget({
      category_code: code,
      amount_cents: Math.round(Number(catInputs[code] || 0) * 100),
    });
    setWorkspace(ws);
  }

  const sum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const coicop = workspace?.coicop_names || {};
  const spentMap = rep.category_totals_after || {};
  const budgetsMap = workspace?.budgets?.by_category_cents || {};
  const monthlyBudget = workspace?.budgets?.monthly_total_cents || 150000;
  const totalSpent = sum.total_spent_cents || 0;
  const overallPct = Math.min(100, Math.round((totalSpent / Math.max(1, monthlyBudget)) * 100));

  return (
    <div className="shell__main">
      <div>
        <h1>Budgets — Quản lý ngân sách theo nhóm COICOP 2018</h1>
        <p className="muted">
          Theo dõi hạn mức chi tiêu từng nhóm COICOP. Khi sửa nhãn Other sang nhóm nào, chi tiêu nhóm đó tự động cập nhật vào ngân sách.
        </p>
      </div>

      <section className="card-panel">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 10 }}>
          <div>
            <h2 style={{ fontSize: 17 }}>Tổng ngân sách tháng: {fmtRM(monthlyBudget)}</h2>
            <span className="muted">
              Đã chi: <b>{fmtRM(totalSpent)}</b> ({overallPct}%) • Còn lại: <b>{fmtRM(monthlyBudget - totalSpent)}</b>
            </span>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <span>Đặt tổng ngân sách (RM):</span>
            <input
              type="number"
              className="select-input"
              style={{ width: 110 }}
              value={monthlyInput}
              onChange={(e) => setMonthlyInput(e.target.value)}
            />
            <button className="btn btn--primary btn--small" onClick={saveMonthly}>
              Cập nhật
            </button>
          </div>
        </div>
        <div className="bar-track" style={{ height: 14 }}>
          <div className="bar-fill" style={{ width: `${overallPct}%`, background: "var(--primary)" }} />
        </div>
      </section>

      <section className="grid-cards">
        {Object.entries(coicop).map(([code, name]) => {
          const limit = budgetsMap[code] || 15000;
          const spent = spentMap[code] || 0;
          const pct = Math.round((spent / Math.max(1, limit)) * 100);
          return (
            <div key={code} className="card-panel" style={{ display: "grid", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                <strong>[{code}] {name}</strong>
                <span>{pct}%</span>
              </div>
              <div className="muted" style={{ fontSize: 13 }}>
                Đã chi: <b>{fmtRM(spent)}</b> / Hạn mức: <b>{fmtRM(limit)}</b>
              </div>
              <div className="bar-track">
                <div
                  className="bar-fill"
                  style={{
                    width: `${Math.min(100, pct)}%`,
                    background: spent > limit ? "var(--danger)" : "var(--primary)",
                  }}
                />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <span className="muted" style={{ fontSize: 12 }}>Còn lại: {fmtRM(limit - spent)}</span>
                <div style={{ display: "flex", gap: 6 }}>
                  <input
                    type="number"
                    className="select-input"
                    style={{ width: 82, height: 30 }}
                    value={catInputs[code] ?? Math.round(limit / 100)}
                    onChange={(e) => setCatInputs({ ...catInputs, [code]: e.target.value })}
                  />
                  <button className="btn btn--ghost btn--small" onClick={() => saveCategory(code)}>
                    Lưu RM
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </section>
    </div>
  );
}
