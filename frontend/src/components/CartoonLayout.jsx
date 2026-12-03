import React from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import "../styles/cartoon-theme.css";

const NAV_ITEMS = [
  { label: "Overview", path: "/" },
  { label: "All receipts", path: "/receipts" },
  { label: "Add receipt", path: "/receipts/new" },
  { label: "Reports", path: "/reports" },
  { label: "Budgets", path: "/budgets" },
];

const CATEGORIES = [
  { name: "Groceries", code: "01", color: "pink" },
  { name: "Dining", code: "11", color: "blue" },
  { name: "Transport", code: "07", color: "yellow" },
  { name: "Health", code: "06", color: "purple" },
  { name: "Shopping", code: "03", color: "pink" },
  { name: "Bills", code: "05", color: "blue" },
];

const DEFAULT_MONTHS = [
  { label: "Jul", height: 53, color: "pink" },
  { label: "Aug", height: 75, color: "blue" },
  { label: "Sep", height: 46, color: "yellow" },
  { label: "Oct", height: 100, color: "green" },
  { label: "Nov", height: 66, color: "purple" },
  { label: "Dec", height: 85, color: "pink" },
];

const DEFAULT_SPLIT = [
  { name: "Groceries", pct: 35, color: "var(--green)" },
  { name: "Dining", pct: 25, color: "var(--pink)" },
  { name: "Transport", pct: 20, color: "var(--blue)" },
  { name: "Other", pct: 20, color: "var(--yellow)" },
];

export function CartoonLayout({ selectedCategory, onSelectCategory, children }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { logout } = useAuth();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="sr-cartoon">
      <main className="container">
        <header className="navbar">
          <button type="button" className="brand" onClick={() => navigate("/")}>
            <span className="brand-ring" />
            Smart Receipt
          </button>
          <nav className="nav-links">
            {NAV_ITEMS.map((item) => (
              <button
                key={item.path}
                type="button"
                className={`nav-link ${location.pathname === item.path ? "active" : ""}`}
                onClick={() => navigate(item.path)}
              >
                {item.label}
              </button>
            ))}
            <button type="button" className="btn" onClick={handleLogout}>
              Log out
            </button>
          </nav>
        </header>

        <div className="chips">
          {CATEGORIES.map((c) => {
            const active = selectedCategory === c.code;
            return (
              <button
                key={c.name}
                type="button"
                className={`chip ${c.color} ${active ? "is-selected" : ""}`}
                onClick={() => onSelectCategory?.(active ? null : c.code)}
                title={`Lọc nhanh nhóm COICOP [${c.code}]`}
              >
                {c.name}
              </button>
            );
          })}
        </div>

        {children}
      </main>
      <footer className="footer-strip" />
    </div>
  );
}

export function StatCard({ color, label, value, note }) {
  return (
    <section className={`card stat ${color}`}>
      <h3 className="stat-label">{label}</h3>
      <p className="stat-value">{value}</p>
      {note && <p className="stat-note">{note}</p>}
    </section>
  );
}

export function BarChart({ title, months = DEFAULT_MONTHS }) {
  return (
    <section className="card panel">
      <div className="panel-head">
        <h2 className="panel-title">{title}</h2>
      </div>
      <div className="bars">
        {months.map((m) => (
          <div
            key={m.label}
            className={`bar ${m.color}`}
            style={{ height: `${Math.max(12, Math.min(100, m.height))}%` }}
            title={`${m.label}: ${m.amountLabel || m.height + "%"}`}
          />
        ))}
      </div>
      <div className="bar-labels">
        {months.map((m) => (
          <span key={m.label}>{m.label}</span>
        ))}
      </div>
    </section>
  );
}

export function DonutChart({ title, total, items = DEFAULT_SPLIT, stacked = false }) {
  let acc = 0;
  const stops = items.map((it) => {
    const start = acc;
    acc += it.pct;
    return `${it.color} ${start}% ${acc}%`;
  });
  const gradient = stops.length > 0 ? `conic-gradient(${stops.join(", ")})` : undefined;

  return (
    <section className={`card panel donut-panel ${stacked ? "stacked" : ""}`}>
      <div className="panel-head">
        <h2 className="panel-title">{title}</h2>
      </div>
      <div className="donut-body">
        <div className="donut" style={gradient ? { background: gradient } : undefined}>
          <div className="donut-hole">{total}</div>
        </div>
        <ul className="legend">
          {items.map((it) => (
            <li key={it.name}>
              {it.name} {it.pct}%
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}