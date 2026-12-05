import { useEffect, useState } from "react";
import { getWorkspace, updateBudget } from "../api/receipts.js";
import { CartoonLayout } from "../components/CartoonLayout.jsx";
import piggyImg from "../assets/piggy.svg";
import "./BudgetsPage.css";

const FEATURED_CATEGORIES = [
  { code: "01", name: "Groceries", color: "green", fallbackSpentCents: 86000, fallbackLimitCents: 100000 },
  { code: "11", name: "Dining", color: "pink", fallbackSpentCents: 42000, fallbackLimitCents: 50000 },
  { code: "07", name: "Transport", color: "blue", fallbackSpentCents: 26000, fallbackLimitCents: 40000 },
  { code: "06", name: "Health", color: "purple", fallbackSpentCents: 13000, fallbackLimitCents: 30000 },
  { code: "03", name: "Shopping", color: "yellow", fallbackSpentCents: 51000, fallbackLimitCents: 60000 },
  { code: "05", name: "Bills", color: "green", fallbackSpentCents: 27800, fallbackLimitCents: 40000 },
];

const SAVINGS_STORAGE_KEY = "sr_cartoon_savings_coins";
const SAVINGS_GOAL = 500;

function formatDollars(cents, { decimals = 2 } = {}) {
  const value = (cents || 0) / 100;
  const isWhole = Math.abs(value - Math.round(value)) < 0.005;
  const fractionDigits = decimals === "auto" ? (isWhole ? 0 : 2) : decimals;
  return `$${value.toLocaleString("en-US", {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  })}`;
}

export default function BudgetsPage() {
  const [workspace, setWorkspace] = useState(null);
  const [selectedCat, setSelectedCat] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [monthlyInput, setMonthlyInput] = useState(3200);
  const [editingMonthly, setEditingMonthly] = useState(false);
  const [savingMonthly, setSavingMonthly] = useState(false);

  const [catInputs, setCatInputs] = useState({});
  const [editingCat, setEditingCat] = useState({});
  const [savingCat, setSavingCat] = useState({});

  const [savedCoins, setSavedCoins] = useState(() => {
    try {
      const raw = localStorage.getItem(SAVINGS_STORAGE_KEY);
      const parsed = Number(raw);
      return Number.isFinite(parsed) && parsed >= 0 ? parsed : 320;
    } catch {
      return 320;
    }
  });

  useEffect(() => {
    let active = true;
    setLoading(true);
    getWorkspace()
      .then((ws) => {
        if (!active) return;
        setWorkspace(ws);
        const monthlyCents = ws?.budgets?.monthly_total_cents;
        if (typeof monthlyCents === "number" && monthlyCents > 0) {
          setMonthlyInput(Math.round(monthlyCents / 100));
        }
        const byCat = ws?.budgets?.by_category_cents || {};
        const init = {};
        FEATURED_CATEGORIES.forEach((c) => {
          const limitCents = byCat[c.code] ?? c.fallbackLimitCents;
          init[c.code] = Math.round(limitCents / 100);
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

  function handleAddCoins() {
    setSavedCoins((prev) => {
      const next = prev >= SAVINGS_GOAL ? 0 : Math.min(SAVINGS_GOAL, prev + 20);
      try {
        localStorage.setItem(SAVINGS_STORAGE_KEY, String(next));
      } catch {
        // Ignore storage errors
      }
      return next;
    });
  }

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

  async function saveCategory(code, label) {
    if (savingCat[code]) return;
    const numericVal = Number(catInputs[code]);
    if (Number.isNaN(numericVal) || numericVal < 0) {
      setError(`Budget for ${label} must be a non-negative number.`);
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
      setFeedback(`Updated budget for ${label}.`);
    } catch (err) {
      setError(err?.message || `Could not update budget for ${label}.`);
    } finally {
      setSavingCat((prev) => ({ ...prev, [code]: false }));
    }
  }

  const wsSum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const spentMap = rep.category_totals_after || {};
  const budgetsMap = workspace?.budgets?.by_category_cents || {};

  const hasWorkspaceReceipts = (workspace?.receipts?.length || 0) > 0;
  const monthlyBudgetCents = workspace?.budgets?.monthly_total_cents ?? 320000;
  const totalSpentCents = hasWorkspaceReceipts
    ? (wsSum.total_spent_cents ?? 0)
    : 245860;
  const leftCents = monthlyBudgetCents - totalSpentCents;
  const overallPct = Math.min(100, Math.max(0, Math.round((totalSpentCents / Math.max(1, monthlyBudgetCents)) * 100)));
  const savingsPct = Math.min(100, Math.max(0, Math.round((savedCoins / SAVINGS_GOAL) * 100)));

  const selectedCodes = Array.isArray(selectedCat)
    ? selectedCat
    : selectedCat
      ? [selectedCat]
      : [];

  const visibleCategories =
    selectedCodes.length > 0
      ? FEATURED_CATEGORIES.filter((c) => selectedCodes.includes(c.code))
      : FEATURED_CATEGORIES;

  return (
    <CartoonLayout selectedCategory={selectedCat} onSelectCategory={setSelectedCat}>
      <div className="cartoon-budgets">
        <div className="cartoon-budgets__head">
          <div>
            <h1 className="cartoon-budgets__title">Budgets</h1>
            <p className="cartoon-budgets__subtitle">Set limits, stay ahead of them.</p>
          </div>
        </div>

        {error && (
          <p className="cartoon-budgets__status cartoon-budgets__status--err" role="alert">
            {error}
          </p>
        )}
        {feedback && (
          <p className="cartoon-budgets__status cartoon-budgets__status--ok" role="status">
            {feedback}
          </p>
        )}

        <section className="cartoon-budgets__top">
          <div className="cartoon-budgets__card cartoon-budgets__card--blue">
            <div className="cartoon-budgets__summary-row">
              <div>
                <div className="cartoon-budgets__metric-head">
                  <p className="cartoon-budgets__metric-label">MONTHLY BUDGET</p>
                  {!editingMonthly && (
                    <button
                      type="button"
                      className="cartoon-budgets__edit-trigger"
                      disabled={loading}
                      onClick={() => {
                        setMonthlyInput(Math.round(monthlyBudgetCents / 100));
                        setEditingMonthly(true);
                      }}
                    >
                      Edit
                    </button>
                  )}
                </div>
                {!editingMonthly ? (
                  <p className="cartoon-budgets__metric-value">
                    {formatDollars(monthlyBudgetCents)}
                  </p>
                ) : (
                  <div className="cartoon-budgets__inline-edit">
                    <input
                      type="number"
                      min="0"
                      step="10"
                      className="cartoon-budgets__input"
                      value={monthlyInput}
                      disabled={savingMonthly}
                      onChange={(e) => setMonthlyInput(e.target.value)}
                    />
                    <button
                      type="button"
                      className="cartoon-budgets__mini-btn cartoon-budgets__mini-btn--save"
                      disabled={savingMonthly}
                      onClick={saveMonthly}
                    >
                      {savingMonthly ? "…" : "Save"}
                    </button>
                    <button
                      type="button"
                      className="cartoon-budgets__mini-btn cartoon-budgets__mini-btn--cancel"
                      disabled={savingMonthly}
                      onClick={() => setEditingMonthly(false)}
                    >
                      Cancel
                    </button>
                  </div>
                )}
              </div>

              <div>
                <p className="cartoon-budgets__metric-label">SPENT</p>
                <p className="cartoon-budgets__metric-value">
                  {formatDollars(totalSpentCents)}
                </p>
              </div>

              <div>
                <p className="cartoon-budgets__metric-label">LEFT</p>
                <p
                  className={`cartoon-budgets__metric-value ${
                    leftCents < 0 ? "cartoon-budgets__metric-value--over" : ""
                  }`}
                >
                  {formatDollars(leftCents)}
                </p>
              </div>
            </div>

            <div className="cartoon-budgets__bar" aria-label={`Monthly budget ${overallPct}% used`}>
              <div
                className={`cartoon-budgets__bar-fill ${
                  leftCents < 0
                    ? "cartoon-budgets__bar-fill--danger"
                    : "cartoon-budgets__bar-fill--green"
                } ${overallPct > 0 && overallPct < 100 ? "cartoon-budgets__bar-fill--divider" : ""} ${
                  overallPct >= 100 ? "cartoon-budgets__bar-fill--full" : ""
                }`}
                style={{ width: `${overallPct}%` }}
              />
            </div>
          </div>

          <div className="cartoon-budgets__card cartoon-budgets__savings">
            <img
              src={piggyImg}
              alt="Savings piggy bank"
              className="cartoon-budgets__piggy"
            />
            <div className="cartoon-budgets__savings-body">
              <p className="cartoon-budgets__savings-label">SAVINGS GOAL</p>
              <p className="cartoon-budgets__savings-value">
                ${savedCoins} / ${SAVINGS_GOAL}
              </p>
              <div
                className="cartoon-budgets__bar cartoon-budgets__bar--sm"
                aria-label={`Savings goal ${savingsPct}%`}
              >
                <div
                  className={`cartoon-budgets__bar-fill cartoon-budgets__bar-fill--pink ${
                    savingsPct > 0 && savingsPct < 100 ? "cartoon-budgets__bar-fill--divider" : ""
                  } ${savingsPct >= 100 ? "cartoon-budgets__bar-fill--full" : ""}`}
                  style={{ width: `${savingsPct}%` }}
                />
              </div>
              <button
                type="button"
                className="cartoon-budgets__coins-btn"
                onClick={handleAddCoins}
              >
                {savedCoins >= SAVINGS_GOAL ? "Reset jar" : "Add coins"}
              </button>
            </div>
          </div>
        </section>

        <section className="cartoon-budgets__grid" aria-label="Category budgets">
          {visibleCategories.map((cat) => {
            const limitCents = budgetsMap[cat.code] ?? cat.fallbackLimitCents;
            const spentCents = hasWorkspaceReceipts
              ? (spentMap[cat.code] ?? 0)
              : cat.fallbackSpentCents;
            const pct = Math.min(100, Math.max(0, Math.round((spentCents / Math.max(1, limitCents)) * 100)));
            const isOver = spentCents > limitCents;
            const isEditing = Boolean(editingCat[cat.code]);
            const isSavingThis = Boolean(savingCat[cat.code]);

            return (
              <article
                key={cat.code}
                className={`cartoon-budgets__card cartoon-budgets__cat-card ${
                  selectedCodes.includes(cat.code) ? "cartoon-budgets__cat-card--highlighted" : ""
                }`}
              >
                <div className="cartoon-budgets__cat-head">
                  <h2 className="cartoon-budgets__cat-name">{cat.name}</h2>
                  {!isEditing && (
                    <button
                      type="button"
                      className="cartoon-budgets__edit-trigger"
                      onClick={() => {
                        setCatInputs((prev) => ({
                          ...prev,
                          [cat.code]: Math.round(limitCents / 100),
                        }));
                        setEditingCat((prev) => ({ ...prev, [cat.code]: true }));
                      }}
                    >
                      Edit
                    </button>
                  )}
                </div>

                {!isEditing ? (
                  <p className="cartoon-budgets__cat-amount">
                    {formatDollars(spentCents, { decimals: "auto" })} /{" "}
                    {formatDollars(limitCents, { decimals: "auto" })}
                  </p>
                ) : (
                  <div className="cartoon-budgets__inline-edit">
                    <input
                      type="number"
                      min="0"
                      step="10"
                      className="cartoon-budgets__input"
                      disabled={isSavingThis}
                      value={catInputs[cat.code] ?? Math.round(limitCents / 100)}
                      onChange={(e) =>
                        setCatInputs((prev) => ({ ...prev, [cat.code]: e.target.value }))
                      }
                    />
                    <button
                      type="button"
                      className="cartoon-budgets__mini-btn cartoon-budgets__mini-btn--save"
                      disabled={isSavingThis}
                      onClick={() => saveCategory(cat.code, cat.name)}
                    >
                      {isSavingThis ? "…" : "Save"}
                    </button>
                    <button
                      type="button"
                      className="cartoon-budgets__mini-btn cartoon-budgets__mini-btn--cancel"
                      disabled={isSavingThis}
                      onClick={() =>
                        setEditingCat((prev) => ({ ...prev, [cat.code]: false }))
                      }
                    >
                      ×
                    </button>
                  </div>
                )}

                <div
                  className="cartoon-budgets__bar cartoon-budgets__bar--sm"
                  aria-label={`${cat.name} ${pct}% used`}
                >
                  <div
                    className={`cartoon-budgets__bar-fill ${
                      isOver
                        ? "cartoon-budgets__bar-fill--danger"
                        : `cartoon-budgets__bar-fill--${cat.color}`
                    } ${pct > 0 && pct < 100 ? "cartoon-budgets__bar-fill--divider" : ""} ${
                      pct >= 100 ? "cartoon-budgets__bar-fill--full" : ""
                    }`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </article>
            );
          })}
        </section>
      </div>
    </CartoonLayout>
  );
}
