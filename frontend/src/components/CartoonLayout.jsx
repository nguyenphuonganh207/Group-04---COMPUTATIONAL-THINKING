import React, { useEffect, useRef, useState } from "react";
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

function DefaultCartoonAvatar() {
  return (
    <svg viewBox="0 0 64 64" fill="none" aria-hidden="true" className="avatar-svg">
      <circle cx="32" cy="32" r="32" fill="#47d065" />
      {/* Hair back */}
      <path
        d="M17 31C17 20 23 14 32 14C41 14 47 20 47 31V44C47 47 44 49 41 49H23C20 49 17 47 17 44V31Z"
        fill="#2c3330"
        stroke="#111111"
        strokeWidth="2.5"
      />
      {/* Yellow shirt / shoulders */}
      <path
        d="M15 58C17 49 23 45 32 45C41 45 47 49 49 58H15Z"
        fill="#f3ee9c"
        stroke="#111111"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      {/* Neck */}
      <rect
        x="28"
        y="40"
        width="8"
        height="8"
        rx="3"
        fill="#f9c9b6"
        stroke="#111111"
        strokeWidth="2.2"
      />
      {/* Face */}
      <circle cx="32" cy="31" r="11.5" fill="#f9c9b6" stroke="#111111" strokeWidth="2.5" />
      {/* Beanie / Cap */}
      <path
        d="M19 25C20 15 25 11 32 11C39 11 44 15 45 25H19Z"
        fill="#39443f"
        stroke="#111111"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      <path
        d="M18 24.5C22 22 42 22 46 24.5"
        stroke="#111111"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
      {/* Glasses */}
      <circle cx="27.5" cy="31.5" r="4" fill="#ffffff" fillOpacity="0.45" stroke="#111111" strokeWidth="2" />
      <circle cx="36.5" cy="31.5" r="4" fill="#ffffff" fillOpacity="0.45" stroke="#111111" strokeWidth="2" />
      <path d="M31.5 31.5H32.5" stroke="#111111" strokeWidth="2" strokeLinecap="round" />
      {/* Eyes */}
      <circle cx="27.5" cy="31.5" r="1.4" fill="#111111" />
      <circle cx="36.5" cy="31.5" r="1.4" fill="#111111" />
      {/* Cheeks */}
      <circle cx="24" cy="35" r="2" fill="#f49bb2" opacity="0.8" />
      <circle cx="40" cy="35" r="2" fill="#f49bb2" opacity="0.8" />
      {/* Smile */}
      <path d="M29.5 36.5C31 38 33 38 34.5 36.5" stroke="#111111" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

function AvatarMedia({ user }) {
  const [imgFailed, setImgFailed] = useState(false);

  useEffect(() => {
    setImgFailed(false);
  }, [user?.avatar_url]);

  if (user?.avatar_url && !imgFailed) {
    return (
      <img
        src={user.avatar_url}
        alt={user?.name || "User avatar"}
        className="avatar-img"
        referrerPolicy="no-referrer"
        onError={() => setImgFailed(true)}
      />
    );
  }
  return <DefaultCartoonAvatar />;
}

function AccountGearIcon() {
  return (
    <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <circle cx="11.5" cy="8.5" r="4" fill="#f3ee9c" stroke="#111111" strokeWidth="1.8" />
      <path
        d="M4.5 21.5C4.5 17.5 7.5 15 11.5 15C15.5 15 18.5 17.5 18.5 21.5H4.5Z"
        fill="#47d065"
        stroke="#111111"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
      <circle cx="20.5" cy="19.5" r="3.8" fill="#bdeff0" stroke="#111111" strokeWidth="1.7" />
      <circle cx="20.5" cy="19.5" r="1.4" fill="#fffef7" stroke="#111111" strokeWidth="1.4" />
    </svg>
  );
}

function LockSecurityIcon() {
  return (
    <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <path
        d="M9.5 12V8.8C9.5 6.4 11.4 4.5 14 4.5C16.6 4.5 18.5 6.4 18.5 8.8V12"
        stroke="#111111"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <rect
        x="6.5"
        y="12"
        width="15"
        height="11.5"
        rx="3"
        fill="#f3ee9c"
        stroke="#111111"
        strokeWidth="1.8"
      />
      <circle cx="14" cy="17.2" r="1.7" fill="#111111" />
      <path d="M14 18.5V20.5" stroke="#111111" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function LogoutDoorIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 26 26" fill="none" aria-hidden="true">
      <rect
        x="3.5"
        y="4"
        width="11"
        height="18"
        rx="2"
        fill="#ff7b8a"
        stroke="#111111"
        strokeWidth="1.8"
      />
      <path
        d="M7 4V22"
        stroke="#111111"
        strokeWidth="1.5"
        strokeOpacity="0.4"
      />
      <path
        d="M12.5 13H22M22 13L18.5 9.5M22 13L18.5 16.5"
        stroke="#b71c1c"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function CartoonLayout({ selectedCategory, onSelectCategory, children }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [activeInfo, setActiveInfo] = useState(null); // "account" | "security" | null
  const menuRef = useRef(null);

  useEffect(() => {
    setMenuOpen(false);
    setActiveInfo(null);
  }, [location.pathname]);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const handlePointerDown = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setMenuOpen(false);
        setActiveInfo(null);
      }
    };
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        setActiveInfo(null);
      }
    };
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [menuOpen]);

  const handleLogout = () => {
    setMenuOpen(false);
    logout();
    navigate("/login");
  };

  const displayName = user?.name || "Smart Receipt";
  const displayEmail = user?.email || "";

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

            <div className="user-menu" ref={menuRef}>
              <button
                type="button"
                className={`avatar-btn ${menuOpen ? "is-open" : ""}`}
                aria-label="Mở menu tài khoản"
                aria-haspopup="menu"
                aria-expanded={menuOpen}
                title={displayName}
                onClick={() => {
                  setMenuOpen((prev) => !prev);
                  setActiveInfo(null);
                }}
              >
                <AvatarMedia user={user} />
              </button>

              {menuOpen && (
                <div className="user-dropdown" role="menu" aria-label="Menu tài khoản">
                  <div className="user-dropdown__header">
                    <div className="user-dropdown__avatar">
                      <AvatarMedia user={user} />
                    </div>
                    <div className="user-dropdown__meta">
                      <p className="user-dropdown__name">{displayName}</p>
                      {displayEmail && <p className="user-dropdown__email">{displayEmail}</p>}
                    </div>
                  </div>

                  <div className="user-dropdown__divider" />

                  <div className="user-dropdown__list">
                    <button
                      type="button"
                      className={`user-dropdown__item ${activeInfo === "account" ? "is-active" : ""}`}
                      role="menuitem"
                      onClick={() => setActiveInfo((prev) => (prev === "account" ? null : "account"))}
                    >
                      <AccountGearIcon />
                      <span>My account</span>
                    </button>

                    <button
                      type="button"
                      className={`user-dropdown__item ${activeInfo === "security" ? "is-active" : ""}`}
                      role="menuitem"
                      onClick={() => setActiveInfo((prev) => (prev === "security" ? null : "security"))}
                    >
                      <LockSecurityIcon />
                      <span>Settings &amp; Security</span>
                    </button>
                  </div>

                  <div className="user-dropdown__divider" />

                  <button
                    type="button"
                    className="user-dropdown__logout"
                    role="menuitem"
                    onClick={handleLogout}
                  >
                    <LogoutDoorIcon />
                    <span>Log out</span>
                  </button>
                </div>
              )}
            </div>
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
