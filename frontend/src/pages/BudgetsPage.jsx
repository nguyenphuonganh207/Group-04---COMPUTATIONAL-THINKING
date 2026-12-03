import { useEffect, useState } from "react";
import { getWorkspace, updateBudget } from "../api/receipts.js";
import { formatRM } from "../lib/format.js";

export default function BudgetsPage() {
  const [workspace, setWorkspace] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [monthlyInput, setMonthlyInput] = useState(1500);
  const [editingMonthly, setEditingMonthly] = useState(false);
  const [savingMonthly, setSavingMonthly] = useState(false);

  const [catInputs, setCatInputs] = useState({});
  const [editingCat, setEditingCat] = useState({});
  const [savingCat, setSavingCat] = useState({});

  useEffect(() => {
    let active = true;
    setLoading(true);
    getWorkspace()
      .then((ws) => {
        if (!active) return;
        setWorkspace(ws);
        setMonthlyInput(Math.round((ws.budgets?.monthly_total_cents || 150000) / 100));
        const byCat = ws.budgets?.by_category_cents || {};
        const init = {};
        Object.keys(ws.coicop_names || {}).forEach((k) => {
          init[k] = Math.round((byCat[k] || 15000) / 100);
        });
        setCatInputs(init);
      })
      .catch((err) => {
        if (active) setError(err?.message || "Could not load budget data.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function saveMonthly() {
    if (savingMonthly) return;
    const numericVal = Number(monthlyInput);
    if (Number.isNaN(numericVal) || numericVal < 0) {
      setError("Monthly budget must be a non-negative number.");
      return;
    }
    setSavingMonthly(true);
    setError("");
    setFeedback("");
    try {
      const ws = await updateBudget({ monthly_total_cents: Math.round(numericVal * 100) });
      setWorkspace(ws);
      setEditingMonthly(false);
      setFeedback("Updated monthly budget.");
    } catch (err) {
      setError(err?.message || "Could not update monthly budget.");
    } finally {
      setSavingMonthly(false);
    }
  }

  async function saveCategory(code) {
    if (savingCat[code]) return;
    const numericVal = Number(catInputs[code]);
    if (Number.isNaN(numericVal) || numericVal < 0) {
      setError(`Budget for [${code}] must be a non-negative number.`);
      return;
    }
    setSavingCat((prev) => ({ ...prev, [code]: true }));
    setError("");
    setFeedback("");
    try {
      const ws = await updateBudget({
        category_code: code,
        amount_cents: Math.round(numericVal * 100),
      });
      setWorkspace(ws);
      setEditingCat((prev) => ({ ...prev, [code]: false }));
      setFeedback(`Updated budget for category [${code}].`);
    } catch (err) {
      setError(err?.message || `Could not update budget for [${code}].`);
    } finally {
      setSavingCat((prev) => ({ ...prev, [code]: false }));
    }
  }

  const sum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const coicop = workspace?.coicop_names || {};
  const spentMap = rep.category_totals_after || {};
  const budgetsMap = workspace?.budgets?.by_category_cents || {};
  const monthlyBudget = workspace?.budgets?.monthly_total_cents || 150000;
  const totalSpent = sum.total_spent_cents || 0;
  const stillAvailable = monthlyBudget - totalSpent;
  const overallPct = Math.min(100, Math.round((totalSpent / Math.max(1, monthlyBudget)) * 100));

  const coicopEntries = Object.entries(coicop);
  const nearingCount = coicopEntries.filter(([code]) => {
    const limit = budgetsMap[code] || 15000;
    const spent = spentMap[code] || 0;
    return spent / Math.max(1, limit) >= 0.8;
  }).length;

  return (
    <div>
      <div className="sr-breadcrumb">Workspace / Budgets</div>
      <div className="sr-page-head">
        <div>
          <h1>Budgets</h1>
          <p>Make room for what matters. Keep the little things in check (COICOP 2018).</p>
        </div>
        <div className="sr-head-actions">
          <span className="sr-pill-btn" style={{ cursor: "default" }}>
            📅 {sum.month || "November 2026"}
          </span>
        </div>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {feedback && (
        <p role="status" style={{ fontSize: 13, color: "#1f6b3b", marginBottom: 12 }}>
          {feedback}
        </p>
      )}

      {/* Thẻ Your monthly budget 3 cột chuẩn thiết kế */}
      <section className="sr-card" style={{ marginBottom: 22 }}>
        <div className="sr-card__head">
          <h2>Your monthly budget</h2>
          {!editingMonthly ? (
            <button
              type="button"
              className="sr-pill-btn"
              style={{ height: 32, fontSize: 12 }}
              disabled={loading}
              onClick={() => setEditingMonthly(true)}
            >
              ✎ Edit budget
            </button>
          ) : (
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <input
                type="number"
                min="0"
                step="10"
                value={monthlyInput}
                disabled={savingMonthly}
                onChange={(e) => setMonthlyInput(e.target.value)}
                style={{
                  width: 105,
                  height: 32,
                  padding: "0 10px",
                  borderRadius: 8,
                  border: "1px solid var(--sr-border)",
                }}
              />
              <button
                type="button"
                className="sr-pill-btn sr-pill-btn--primary"
                style={{ height: 32 }}
                disabled={savingMonthly}
                onClick={saveMonthly}
              >
                {savingMonthly ? "Saving…" : "Lưu RM"}
              </button>
              <button
                type="button"
                className="sr-pill-btn"
                style={{ height: 32, fontSize: 12 }}
                disabled={savingMonthly}
                onClick={() => setEditingMonthly(false)}
              >
                Cancel
              </button>
            </div>
          )}
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
            gap: 16,
            marginBottom: 14,
          }}
        >
          <div>
            <small style={{ color: "var(--sr-muted)" }}>Monthly limit</small>
            <div style={{ fontSize: 28, fontWeight: 700, marginTop: 4 }}>
              {loading ? "…" : formatRM(monthlyBudget)}
            </div>
          </div>
          <div>
            <small style={{ color: "var(--sr-muted)" }}>Spent so far</small>
            <div style={{ fontSize: 28, fontWeight: 700, marginTop: 4 }}>
              {loading ? "…" : formatRM(totalSpent)}
            </div>
          </div>
          <div>
            <small style={{ color: "var(--sr-muted)" }}>Still available</small>
            <div
              style={{
                fontSize: 28,
                fontWeight: 700,
                marginTop: 4,
                color: stillAvailable < 0 ? "var(--sr-danger)" : "var(--sr-primary)",
              }}
            >
              {loading ? "…" : formatRM(stillAvailable)}
            </div>
          </div>
        </div>

        <div className="sr-bar" style={{ height: 10 }}>
          <div
            className="sr-bar__fill"
            style={{
              width: `${overallPct}%`,
              background: totalSpent > monthlyBudget ? "var(--sr-danger)" : "var(--sr-primary)",
            }}
          />
        </div>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            fontSize: 12,
            color: "var(--sr-muted)",
            marginTop: 10,
          }}
        >
          <span>{overallPct}% of your monthly budget used</span>
          <span>Resets on December 1</span>
        </div>
      </section>

      {/* Tiêu đề lưới 2 cột Category budgets */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 14,
        }}
      >
        <h2 style={{ fontSize: 17, fontWeight: 700 }}>Category budgets</h2>
        <span style={{ fontSize: 12.5, color: "var(--sr-muted)" }}>
          {coicopEntries.length} categories
        </span>
      </div>

      <section
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 360px), 1fr))",
          gap: 16,
          marginBottom: 20,
        }}
      >
        {coicopEntries.map(([code, name]) => {
          const limit = budgetsMap[code] || 15000;
          const spent = spentMap[code] || 0;
          const pct = Math.round((spent / Math.max(1, limit)) * 100);
          const isOver = spent > limit;
          const isNear = !isOver && pct >= 80;
          const isEditing = Boolean(editingCat[code]);
          const isSavingThis = Boolean(savingCat[code]);

          return (
            <div key={code} className="sr-card" style={{ display: "grid", gap: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <span
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: 10,
                      background: isNear || isOver ? "var(--sr-amber-bg)" : "var(--sr-primary-soft)",
                      color: isNear || isOver ? "var(--sr-amber)" : "var(--sr-primary)",
                      display: "grid",
                      placeItems: "center",
                      fontWeight: 700,
                      fontSize: 12,
                    }}
                  >
                    {code}
                  </span>
                  <strong style={{ fontSize: 14.5 }}>{name}</strong>
                </div>

                {!isEditing ? (
                  <button
                    type="button"
                    onClick={() => setEditingCat((prev) => ({ ...prev, [code]: true }))}
                    style={{
                      border: "none",
                      background: "transparent",
                      color: "var(--sr-text)",
                      fontWeight: 600,
                      fontSize: 12.5,
                      cursor: "pointer",
                    }}
                  >
                    ✎ Edit
                  </button>
                ) : (
                  <div style={{ display: "flex", gap: 6 }}>
                    <input
                      type="number"
                      min="0"
                      step="10"
                      disabled={isSavingThis}
                      value={catInputs[code] ?? Math.round(limit / 100)}
                      onChange={(e) => setCatInputs({ ...catInputs, [code]: e.target.value })}
                      style={{
                        width: 78,
                        height: 30,
                        padding: "0 8px",
                        borderRadius: 7,
                        border: "1px solid var(--sr-border)",
                      }}
                    />
                    <button
                      type="button"
                      className="sr-pill-btn sr-pill-btn--primary"
                      style={{ height: 30, padding: "0 10px", fontSize: 12 }}
                      disabled={isSavingThis}
                      onClick={() => saveCategory(code)}
                    >
                      {isSavingThis ? "…" : "Lưu"}
                    </button>
                    <button
                      type="button"
                      className="sr-pill-btn"
                      style={{ height: 30, padding: "0 8px", fontSize: 12 }}
                      disabled={isSavingThis}
                      onClick={() => setEditingCat((prev) => ({ ...prev, [code]: false }))}
                    >
                      ×
                    </button>
                  </div>
                )}
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                <strong style={{ fontSize: 22 }}>{formatRM(spent)}</strong>
                <span style={{ fontSize: 12.5, color: "var(--sr-muted)" }}>of {formatRM(limit)}</span>
              </div>

              <div className="sr-bar">
                <div
                  className="sr-bar__fill"
                  style={{
                    width: `${Math.min(100, pct)}%`,
                    background: isOver ? "var(--sr-danger)" : isNear ? "#c5842c" : "var(--sr-primary)",
                  }}
                />
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, color: "var(--sr-muted)" }}>
                <span>{formatRM(limit - spent)} left</span>
                <span>{pct}% used</span>
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <span className={`sr-badge ${isOver ? "sr-badge--danger" : isNear ? "sr-badge--warn" : "sr-badge--ok"}`}>
                  {isOver ? "Over limit" : isNear ? "Nearing limit" : "On track"}
                </span>
                <span style={{ fontSize: 12, color: "var(--sr-muted)" }}>
                  {isOver
                    ? "Đã vượt hạn mức nhóm này."
                    : isNear
                    ? "Keep an eye on this category."
                    : "A little breathing room."}
                </span>
              </div>
            </div>
          );
        })}
      </section>

      {/* Banner nhắc nhở màu tím nhạt chuẩn thiết kế */}
      <section
        className="sr-card"
        style={{
          background: "var(--sr-primary-soft)",
          borderColor: "#dfd4ff",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 16,
          flexWrap: "wrap",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <span
            style={{
              width: 38,
              height: 38,
              borderRadius: 10,
              background: "#fff",
              color: "var(--sr-primary)",
              display: "grid",
              placeItems: "center",
              fontSize: 18,
            }}
          >
            🔔
          </span>
          <div>
            <strong style={{ display: "block", fontSize: 14 }}>
              A gentle heads-up, before you reach your limit.
            </strong>
            <span style={{ fontSize: 12.5, color: "var(--sr-muted)" }}>
              {nearingCount > 0
                ? `${nearingCount} categories have used over 80% of their budget.`
                : "All COICOP categories are currently within a healthy spending range."}
            </span>
          </div>
        </div>
      </section>
    </div>
  );
}
