import { useEffect, useState } from "react";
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

const STORAGE_KEY = "sr_sidebar_collapsed";
const NARROW_QUERY = "(max-width: 960px)";

function readSavedCollapsed() {
  try {
    return localStorage.getItem(STORAGE_KEY) === "1";
  } catch {
    return false;
  }
}

function ChevronIcon({ direction = "left", size = 14 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {direction === "left" ? (
        <path d="M15 18l-6-6 6-6" />
      ) : (
        <path d="M9 18l6-6-6-6" />
      )}
    </svg>
  );
}

function LogoutIcon({ size = 15 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
      <polyline points="16 17 21 12 16 7" />
      <line x1="21" y1="12" x2="9" y2="12" />
    </svg>
  );
}

export default function AppShell() {
  const [collapsed, setCollapsed] = useState(() => {
    if (typeof window !== "undefined" && window.matchMedia(NARROW_QUERY).matches) {
      return true;
    }
    return readSavedCollapsed();
  });

  useEffect(() => {
    if (typeof window === "undefined") return undefined;
    const mq = window.matchMedia(NARROW_QUERY);
    const onChange = (event) => {
      setCollapsed(event.matches ? true : readSavedCollapsed());
    };
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  const toggleSidebar = () => {
    setCollapsed((prev) => {
      const next = !prev;
      const isNarrow =
        typeof window !== "undefined" && window.matchMedia(NARROW_QUERY).matches;
      if (!isNarrow) {
        try {
          localStorage.setItem(STORAGE_KEY, next ? "1" : "0");
        } catch {
          // Ignore storage errors (e.g., private mode)
        }
      }
      return next;
    });
  };

  const { user, logout } = useAuth();
  const displayName = user?.name || "Alex Morgan";
  const initials = displayName
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className={`sr-layout ${collapsed ? "is-collapsed" : ""}`}>
      <aside className={`sr-sidebar ${collapsed ? "is-collapsed" : ""}`}>
        <button
          type="button"
          className="sr-sidebar-toggle"
          onClick={toggleSidebar}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-expanded={!collapsed}
          data-tooltip={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          <ChevronIcon direction={collapsed ? "right" : "left"} />
        </button>

        <div className="sr-brand" data-tooltip="Smart Receipt">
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

        <nav className="sr-nav" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              data-tooltip={item.label}
              aria-label={item.label}
              className={({ isActive }) => `sr-nav__item ${isActive ? "is-active" : ""}`}
            >
              <span className="sr-nav__icon" aria-hidden="true">{item.icon}</span>
              <span className="sr-nav__label">{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sr-sidebar__tip">
          <ReceiptIcon size={16} />
          <strong>Small receipts.<br />Big clarity.</strong>
          <p>Keep every expense in one happy place.</p>
        </div>

        <div className="sr-sidebar__user">
          <div className="sr-user-info" data-tooltip={displayName}>
            <div className="sr-user-avatar">{initials}</div>
            <div className="sr-user-meta">
              <strong>{displayName}</strong>
              <small>Personal account</small>
            </div>
          </div>
          <button
            type="button"
            className="sr-logout-btn"
            onClick={logout}
            data-tooltip="Log out"
            aria-label="Log out"
          >
            <span className="sr-logout-btn__text">Out</span>
            <span className="sr-logout-btn__icon" aria-hidden="true">
              <LogoutIcon />
            </span>
          </button>
        </div>
      </aside>

      <main className="sr-main">
        <Outlet />
      </main>
    </div>
  );
}
