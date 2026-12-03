import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import { ReceiptIcon } from "./BrandMark.jsx";
import "../styles/app-shell.css";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: "⊞", end: true },
  { to: "/receipts", label: "Receipts", icon: "🧾" },
  { to: "/reports", label: "Reports", icon: "📊" },
  { to: "/budgets", label: "Budgets", icon: "👛" },
];

export default function AppShell() {
  const { user, logout } = useAuth();
  const initials = (user?.name || "AM")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="sr-layout">
      <aside className="sr-sidebar">
        <div className="sr-brand">
          <div className="sr-brand__logo">
            <ReceiptIcon size={18} />
          </div>
          <div className="sr-brand__text">
            Smart<br />Receipt
          </div>
        </div>

        <div className="sr-workspace-pill">
          <span>Personal workspace</span>
          <span>⌄</span>
        </div>

        <nav className="sr-nav">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `sr-nav__item ${isActive ? "is-active" : ""}`}
            >
              <span>{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sr-sidebar__tip">
          <ReceiptIcon size={16} />
          <strong>Small receipts.<br />Big clarity.</strong>
          <p>Keep every expense in one happy place.</p>
        </div>

        <div className="sr-sidebar__user">
          <div className="sr-user-info">
            <div className="sr-user-avatar">{initials}</div>
            <div>
              <strong>{user?.name || "Alex Morgan"}</strong>
              <small>Personal account</small>
            </div>
          </div>
          <button className="sr-logout-btn" onClick={logout} title="Log out">
            Out
          </button>
        </div>
      </aside>

      <main className="sr-main">
        <Outlet />
      </main>
    </div>
  );
}