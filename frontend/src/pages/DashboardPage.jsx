import React, { useEffect, useMemo, useState } from "react";
import { getSummary } from "../api/dashboard.js";
import { getWorkspace } from "../api/receipts.js";
import {
  BarChart,
  CartoonLayout,
  DEFAULT_DATE_FILTER,
  DonutChart,
  StatCard,
  matchesDateFilter,
} from "../components/CartoonLayout.jsx";
import piggyImg from "../assets/piggy.svg"; // Chỉnh lại đường dẫn tương đối cho đúng vị trí file của bạn

function Piggy() {
  return (
    <img
      src={piggyImg}
      alt="Savings piggy bank"
      className="piggy-svg"
      width="112"
      height="98"
    />
  );
}

const fmtMoney = (cents) =>
  cents === null || cents === undefined
    ? "$0.00"
    : `$${(cents / 100).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })}`;

const PALETTE = ["var(--green)", "var(--pink)", "var(--blue)", "var(--yellow)", "var(--purple)"];

const FALLBACK_RECEIPTS = [
  { id: "1", store: "Green Basket Market", meta: "Dec 1 · Groceries", amount: "$64.20", code: "01" },
  { id: "2", store: "Corner Noodle House", meta: "Nov 30 · Dining", amount: "$18.50", code: "11" },
];

export default function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [workspace, setWorkspace] = useState(null);
  const [selectedCat, setSelectedCat] = useState(null);
  const [dateFilter, setDateFilter] = useState(DEFAULT_DATE_FILTER);
  const [saved, setSaved] = useState(320);
  const goal = 500;

  useEffect(() => {
    getSummary().then(setSummary).catch(() => {});
    getWorkspace().then(setWorkspace).catch(() => {});
  }, []);

  const wsSum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const coicop = workspace?.coicop_names || {};

  const spentCents = wsSum.total_spent_cents ?? summary?.total_spent_cents ?? 245860;
  const receiptsCount = wsSum.accepted_count ?? summary?.receipts_count ?? 48;
  const budgetTotalCents = wsSum.monthly_budget_cents ?? 320000;
  const budgetLeftCents = wsSum.budget_left_cents ?? summary?.budget_left_cents ?? 74140;

  const donutItems = useMemo(() => {
    const catAfter = rep.category_totals_after || {};
    const entries = Object.entries(catAfter).filter(([, v]) => v > 0);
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
  }, [rep.category_totals_after, coicop]);

  const recentReceipts = useMemo(() => {
    const list = workspace?.receipts || [];
    if (list.length === 0) return FALLBACK_RECEIPTS;
    const shortByCode = Object.fromEntries(
      (workspace?.categories || []).map((c) => [c.code, c.short_name])
    );
    return list.map((st) => {
      const r = st.record || {};
      const itemCodes = Array.from(
        new Set((r.items || []).map((it) => it.display_label || it.category || "Other"))
      );
      const firstCat = r.primary_category || itemCodes[0] || "Other";
      const catLabel = shortByCode[firstCat] || (coicop[firstCat] || "Other").split(" ")[0];
      const totalCents = r.totals?.extracted_total ?? r.totals?.calculated_total ?? 0;
      return {
        id: r.receipt_id,
        store: r.store || r.receipt_id,
        date: r.date || "",
        meta: `${r.date || "Recent"} · ${catLabel}`,
        amount: fmtMoney(totalCents),
        code: firstCat,
        codes: itemCodes.length ? itemCodes : [firstCat],
      };
    });
  }, [workspace?.receipts, workspace?.categories, coicop]);

  const selectedCodes = useMemo(
    () => (Array.isArray(selectedCat) ? selectedCat : selectedCat ? [selectedCat] : []),
    [selectedCat]
  );

  const visibleReceipts = useMemo(() => {
    return recentReceipts
      .filter(
        (r) =>
          selectedCodes.length === 0 ||
          selectedCodes.includes(r.code) ||
          (r.codes || []).some((c) => selectedCodes.includes(c))
      )
      .filter((r) => matchesDateFilter(r.date, dateFilter))
      .slice(0, 6);
  }, [recentReceipts, selectedCodes, dateFilter]);

  return (
    <CartoonLayout
      selectedCategory={selectedCat}
      onSelectCategory={setSelectedCat}
      dateFilter={dateFilter}
      onDateFilterChange={setDateFilter}
    >
      <div className="page-header">
        <div>
          <h1 className="page-title hero">A little more financial clarity.</h1>
          <p className="page-subtitle">Your spending this month, at a glance.</p>
        </div>
      </div>

      <div className="stats">
        <StatCard
          color="pink"
          label="Spending (Dec)"
          value={fmtMoney(spentCents)}
          note="vs last month"
        />
        <StatCard
          color="purple"
          label="Receipts scanned"
          value={String(receiptsCount)}
          note="this month"
        />
        <StatCard
          color="yellow"
          label="Left to spend"
          value={fmtMoney(budgetLeftCents)}
          note={`of ${fmtMoney(budgetTotalCents)}`}
        />
      </div>

      <div className="grid">
        <BarChart title="Spending over time" />
        <DonutChart title="Where it went" total={receiptsCount} items={donutItems} />

        <section className="card panel">
          <div className="panel-head">
            <h2 className="panel-title">Recent receipts</h2>
            {selectedCodes.length > 0 && (
              <span className="tag-pill">Đang lọc nhóm [{selectedCodes.join(", ")}]</span>
            )}
          </div>
          <ul className="receipts">
            {visibleReceipts.length > 0 ? (
              visibleReceipts.map((r) => (
                <li key={r.id} className="receipt">
                  <span>{r.store}</span>
                  <span>{r.meta}</span>
                  <strong>{r.amount}</strong>
                </li>
              ))
            ) : (
              <li className="receipt">
                <span>Không có hóa đơn phù hợp bộ lọc hiện tại.</span>
              </li>
            )}
          </ul>
        </section>

        <section className="card panel savings">
          <Piggy />
          <div className="savings-info">
            <h3 className="stat-label">Savings piggy</h3>
            <p className="stat-value">
              ${saved} / ${goal}
            </p>
            <div className="progress">
              <div style={{ width: `${Math.min(100, (saved / goal) * 100)}%` }} />
            </div>
            <button
              type="button"
              className="btn"
              onClick={() => setSaved((s) => Math.min(goal, s + 20))}
            >
              Add coins
            </button>
          </div>
        </section>
      </div>
    </CartoonLayout>
  );
}