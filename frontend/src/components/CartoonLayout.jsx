import React, { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { getCategories } from "../api/receipts.js";
import { useAuth } from "../auth/AuthContext.jsx";
import "../styles/cartoon-theme.css";

const NAV_ITEMS = [
  { label: "Overview", path: "/" },
  { label: "All receipts", path: "/receipts" },
  { label: "Add receipt", path: "/receipts/new" },
  { label: "Reports", path: "/reports" },
  { label: "Budgets", path: "/budgets" },
];

export const DEFAULT_DATE_FILTER = { preset: "all", from: "", to: "" };

const MONTH_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const WEEKDAYS_MON = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];

const FALLBACK_CATEGORIES = [
  { code: "11", short_name: "Dining", name: "Restaurants and accommodation services" },
  { code: "01", short_name: "Groceries", name: "Food and non-alcoholic beverages" },
  { code: "07", short_name: "Transport", name: "Transport" },
  { code: "06", short_name: "Health", name: "Health" },
  { code: "05", short_name: "Household & DIY", name: "Furnishings, household equipment and routine household maintenance" },
  { code: "09", short_name: "Recreation & Books", name: "Recreation, sport and culture" },
  { code: "03", short_name: "Clothing", name: "Clothing and footwear" },
  { code: "13", short_name: "Personal Care", name: "Personal care and miscellaneous goods and services" },
  { code: "02", short_name: "Alcohol & Tobacco", name: "Alcoholic beverages, tobacco and narcotics" },
  { code: "Other", short_name: "Other", name: "Uncategorized / Needs review" },
];

export function toIsoDate(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export function normalizeDateIso(dateStr) {
  if (!dateStr || typeof dateStr !== "string") return null;
  const s = dateStr.trim();
  if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
  const dmy = s.match(/^(\d{1,2})[/\\-](\d{1,2})[/\\-](\d{4})$/);
  if (dmy) {
    const [, dd, mm, yyyy] = dmy;
    return `${yyyy}-${mm.padStart(2, "0")}-${dd.padStart(2, "0")}`;
  }
  return null;
}

export function resolveDateBounds(dateFilter) {
  const f = dateFilter || DEFAULT_DATE_FILTER;
  if (!f.preset || f.preset === "all") return { from: null, to: null };
  if (f.preset === "custom") {
    return { from: f.from || null, to: f.to || null };
  }
  const now = new Date();
  const today = toIsoDate(now);
  if (f.preset === "today") return { from: today, to: today };
  if (f.preset === "7d") {
    const start = new Date(now);
    start.setDate(start.getDate() - 6);
    return { from: toIsoDate(start), to: today };
  }
  if (f.preset === "30d") {
    const start = new Date(now);
    start.setDate(start.getDate() - 29);
    return { from: toIsoDate(start), to: today };
  }
  if (f.preset === "this_month") {
    const start = new Date(now.getFullYear(), now.getMonth(), 1);
    return { from: toIsoDate(start), to: today };
  }
  return { from: null, to: null };
}

export function matchesDateFilter(dateStr, dateFilter) {
  const { from, to } = resolveDateBounds(dateFilter);
  if (!from && !to) return true;
  const iso = normalizeDateIso(dateStr);
  if (!iso) return false;
  if (from && iso < from) return false;
  if (to && iso > to) return false;
  return true;
}

let _cachedDbCategories = null;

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

function CalendarIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="3" y="5" width="18" height="16" rx="3" fill="#fffef7" stroke="#111111" strokeWidth="2.2" />
      <path d="M3 10H21" stroke="#111111" strokeWidth="2.2" />
      <path d="M8 3V7M16 3V7" stroke="#111111" strokeWidth="2.2" strokeLinecap="round" />
      <rect x="7" y="13" width="3" height="3" rx="0.7" fill="#111111" />
      <rect x="14" y="13" width="3" height="3" rx="0.7" fill="#111111" />
    </svg>
  );
}

function TagIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M3.5 11.2V5.5C3.5 4.4 4.4 3.5 5.5 3.5H11.2C11.8 3.5 12.3 3.7 12.7 4.1L20.1 11.5C20.9 12.3 20.9 13.6 20.1 14.4L14.4 20.1C13.6 20.9 12.3 20.9 11.5 20.1L4.1 12.7C3.7 12.3 3.5 11.8 3.5 11.2Z"
        fill="#fffef7"
        stroke="#111111"
        strokeWidth="2.2"
        strokeLinejoin="round"
      />
      <circle cx="8.2" cy="8.2" r="1.5" fill="#111111" />
    </svg>
  );
}

function ResetIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M4.5 12A7.5 7.5 0 1 0 7.2 6.2L4.8 8.3"
        stroke="#111111"
        strokeWidth="2.3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M4.5 4.3V8.5H8.7"
        stroke="#111111"
        strokeWidth="2.3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ChevronDownIcon({ rotated = false }) {
  return (
    <svg
      width="15"
      height="15"
      viewBox="0 0 20 20"
      fill="none"
      aria-hidden="true"
      className={`sr-filter-chevron ${rotated ? "is-rotated" : ""}`}
    >
      <path
        d="M5 7.5L10 12.5L15 7.5"
        stroke="#111111"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function CheckIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path
        d="M3.2 8.4L6.4 11.6L12.8 4.6"
        stroke="#111111"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function buildMonthWeeks(year, month) {
  const firstDay = new Date(year, month, 1);
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const leadingEmpty = (firstDay.getDay() + 6) % 7; // Monday = 0
  const cells = [];
  for (let i = 0; i < leadingEmpty; i += 1) {
    cells.push(null);
  }
  for (let day = 1; day <= daysInMonth; day += 1) {
    cells.push({
      day,
      iso: `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`,
    });
  }
  while (cells.length % 7 !== 0) {
    cells.push(null);
  }
  const weeks = [];
  for (let i = 0; i < cells.length; i += 7) {
    weeks.push(cells.slice(i, i + 7));
  }
  return weeks;
}

function DateRangePopover({ dateFilter, onApply, onClose }) {
  const initialBounds = resolveDateBounds(dateFilter);
  const initialRefDate = initialBounds.from
    ? new Date(`${initialBounds.from}T00:00:00`)
    : new Date();
  const safeRefDate = Number.isNaN(initialRefDate.getTime()) ? new Date() : initialRefDate;

  const [viewYear, setViewYear] = useState(safeRefDate.getFullYear());
  const [viewMonth, setViewMonth] = useState(safeRefDate.getMonth());
  const [showMonthPicker, setShowMonthPicker] = useState(false);
  const [draftFrom, setDraftFrom] = useState(initialBounds.from || "");
  const [draftTo, setDraftTo] = useState(initialBounds.to || "");

  const weeks = buildMonthWeeks(viewYear, viewMonth);

  const rangeStart = draftFrom && draftTo ? (draftFrom <= draftTo ? draftFrom : draftTo) : draftFrom;
  const rangeEnd = draftFrom && draftTo ? (draftFrom <= draftTo ? draftTo : draftFrom) : draftFrom;

  const stepMonth = (delta) => {
    const next = new Date(viewYear, viewMonth + delta, 1);
    setViewYear(next.getFullYear());
    setViewMonth(next.getMonth());
  };

  const handleDayClick = (iso) => {
    if (!draftFrom || (draftFrom && draftTo)) {
      if (draftFrom === iso && !draftTo) {
        setDraftFrom("");
        setDraftTo("");
      } else {
        setDraftFrom(iso);
        setDraftTo("");
      }
      return;
    }
    if (draftFrom === iso) {
      setDraftFrom("");
      setDraftTo("");
      return;
    }
    if (iso < draftFrom) {
      setDraftTo(draftFrom);
      setDraftFrom(iso);
    } else {
      setDraftTo(iso);
    }
  };

  const handleApply = () => {
    if (!draftFrom) {
      onApply(DEFAULT_DATE_FILTER);
    } else {
      const from = rangeStart;
      const to = rangeEnd || rangeStart;
      onApply({ preset: "custom", from, to });
    }
    onClose();
  };

  return (
    <div className="sr-popover sr-popover--date" role="dialog" aria-label="Select date range">
      <div className="sr-cal-head">
        <button
          type="button"
          className="sr-cal-nav"
          aria-label="Previous month"
          onClick={() => (showMonthPicker ? setViewYear((y) => y - 1) : stepMonth(-1))}
        >
          ‹
        </button>
        <button
          type="button"
          className="sr-cal-title"
          onClick={() => setShowMonthPicker((prev) => !prev)}
          title="Jump to month or year"
        >
          {showMonthPicker ? viewYear : `${MONTH_SHORT[viewMonth]} ${viewYear}`}
        </button>
        <button
          type="button"
          className="sr-cal-nav"
          aria-label="Next month"
          onClick={() => (showMonthPicker ? setViewYear((y) => y + 1) : stepMonth(1))}
        >
          ›
        </button>
      </div>

      {showMonthPicker ? (
        <div className="sr-cal-months">
          {MONTH_SHORT.map((mLabel, idx) => (
            <button
              key={mLabel}
              type="button"
              className={`sr-cal-month-btn ${idx === viewMonth ? "is-active" : ""}`}
              onClick={() => {
                setViewMonth(idx);
                setShowMonthPicker(false);
              }}
            >
              {mLabel}
            </button>
          ))}
        </div>
      ) : (
        <>
          <div className="sr-cal-weekdays">
            {WEEKDAYS_MON.map((wd) => (
              <span key={wd}>{wd}</span>
            ))}
          </div>
          <div className="sr-cal-grid" role="grid">
            {weeks.map((week, wIdx) =>
              week.map((cell, cIdx) => {
                if (!cell) {
                  return <div key={`empty-${wIdx}-${cIdx}`} className="sr-cal-cell is-empty" />;
                }
                const inRange = Boolean(rangeStart && cell.iso >= rangeStart && cell.iso <= rangeEnd);
                const prevCell = cIdx > 0 ? week[cIdx - 1] : null;
                const nextCell = cIdx < 6 ? week[cIdx + 1] : null;
                const prevInRange = Boolean(
                  prevCell && rangeStart && prevCell.iso >= rangeStart && prevCell.iso <= rangeEnd
                );
                const nextInRange = Boolean(
                  nextCell && rangeStart && nextCell.iso >= rangeStart && nextCell.iso <= rangeEnd
                );
                const isSegStart = inRange && !prevInRange;
                const isSegEnd = inRange && !nextInRange;

                return (
                  <button
                    key={cell.iso}
                    type="button"
                    className={[
                      "sr-cal-cell",
                      inRange ? "is-in-range" : "",
                      isSegStart ? "is-seg-start" : "",
                      isSegEnd ? "is-seg-end" : "",
                    ]
                      .filter(Boolean)
                      .join(" ")}
                    onClick={() => handleDayClick(cell.iso)}
                    aria-pressed={inRange}
                    aria-label={cell.iso}
                  >
                    <span className="sr-cal-day">{cell.day}</span>
                  </button>
                );
              })
            )}
          </div>
        </>
      )}

      <div className="sr-popover-foot sr-popover-foot--end">
        {rangeStart && (
          <button
            type="button"
            className="sr-popover-clear"
            onClick={() => {
              setDraftFrom("");
              setDraftTo("");
            }}
          >
            Clear
          </button>
        )}
        <button type="button" className="sr-popover-apply" onClick={handleApply}>
          Apply
        </button>
      </div>
    </div>
  );
}

function CategoryChecklistPopover({ categories, selectedCodes, onApply, onClose }) {
  const [draftCodes, setDraftCodes] = useState(() => selectedCodes);
  const items = categories.length > 0 ? categories : FALLBACK_CATEGORIES;

  const toggleCode = (code) => {
    setDraftCodes((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]
    );
  };

  return (
    <div className="sr-popover sr-popover--category" role="dialog" aria-label="Category checklist">
      <h3 className="sr-checklist-title">Checklist</h3>
      <div className="sr-checklist-list">
        {items.map((c) => {
          const checked = draftCodes.includes(c.code);
          return (
            <button
              key={c.code}
              type="button"
              role="checkbox"
              aria-checked={checked}
              className="sr-checklist-item"
              onClick={() => toggleCode(c.code)}
            >
              <span className={`sr-checkbox ${checked ? "is-checked" : ""}`}>
                {checked && <CheckIcon />}
              </span>
              <span className="sr-checklist-label">{c.short_name}</span>
            </button>
          );
        })}
      </div>
      <div className="sr-popover-foot">
        <button
          type="button"
          className="sr-popover-clear"
          onClick={() => setDraftCodes([])}
        >
          Clear
        </button>
        <button
          type="button"
          className="sr-popover-apply"
          onClick={() => {
            onApply(draftCodes.length > 0 ? draftCodes : null);
            onClose();
          }}
        >
          Apply
        </button>
      </div>
    </div>
  );
}

export function CartoonLayout({
  selectedCategory,
  onSelectCategory,
  dateFilter,
  onDateFilterChange,
  children,
}) {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [activeInfo, setActiveInfo] = useState(null); // "account" | "security" | null
  const [openFilter, setOpenFilter] = useState(null); // "date" | "category" | null
  const [categories, setCategories] = useState(() => _cachedDbCategories || []);
  const menuRef = useRef(null);
  const filterRef = useRef(null);

  const selectedCodes = Array.isArray(selectedCategory)
    ? selectedCategory
    : selectedCategory
      ? [selectedCategory]
      : [];

  useEffect(() => {
    if (_cachedDbCategories) return;
    let cancelled = false;
    getCategories()
      .then((res) => {
        if (!cancelled && Array.isArray(res?.categories) && res.categories.length > 0) {
          _cachedDbCategories = res.categories;
          setCategories(res.categories);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    setMenuOpen(false);
    setActiveInfo(null);
    setOpenFilter(null);
  }, [location.pathname]);

  useEffect(() => {
    if (!menuOpen && !openFilter) return undefined;
    const handlePointerDown = (event) => {
      if (menuOpen && menuRef.current && !menuRef.current.contains(event.target)) {
        setMenuOpen(false);
        setActiveInfo(null);
      }
      if (openFilter && filterRef.current && !filterRef.current.contains(event.target)) {
        setOpenFilter(null);
      }
    };
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        setActiveInfo(null);
        setOpenFilter(null);
      }
    };
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [menuOpen, openFilter]);

  const handleLogout = () => {
    setMenuOpen(false);
    logout();
    navigate("/login");
  };

  const displayName = user?.name || "Smart Receipt";
  const displayEmail = user?.email || "";
  const hasDateFilter = Boolean(dateFilter?.preset && dateFilter.preset !== "all");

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

        {(onSelectCategory || onDateFilterChange) && (
          <div className="sr-filter-toolbar" ref={filterRef} role="region" aria-label="Filters">
            {onDateFilterChange && (
              <div className="sr-filter-anchor">
                <button
                  type="button"
                  className={`sr-filter-pill ${openFilter === "date" ? "is-open" : ""} ${hasDateFilter ? "is-active" : ""}`}
                  aria-expanded={openFilter === "date"}
                  onClick={() => setOpenFilter((prev) => (prev === "date" ? null : "date"))}
                >
                  <CalendarIcon />
                  <span>Date</span>
                  <ChevronDownIcon rotated={openFilter === "date"} />
                </button>
                {openFilter === "date" && (
                  <DateRangePopover
                    dateFilter={dateFilter}
                    onApply={(next) => onDateFilterChange(next)}
                    onClose={() => setOpenFilter(null)}
                  />
                )}
              </div>
            )}

            {onSelectCategory && (
              <div className="sr-filter-anchor">
                <button
                  type="button"
                  className={`sr-filter-pill ${openFilter === "category" ? "is-open" : ""} ${selectedCodes.length > 0 ? "is-active" : ""}`}
                  aria-expanded={openFilter === "category"}
                  onClick={() => setOpenFilter((prev) => (prev === "category" ? null : "category"))}
                >
                  <TagIcon />
                  <span>
                    Category{selectedCodes.length > 0 ? ` (${selectedCodes.length})` : ""}
                  </span>
                  <ChevronDownIcon rotated={openFilter === "category"} />
                </button>
                {openFilter === "category" && (
                  <CategoryChecklistPopover
                    categories={categories}
                    selectedCodes={selectedCodes}
                    onApply={(next) => onSelectCategory(next)}
                    onClose={() => setOpenFilter(null)}
                  />
                )}
              </div>
            )}

            <button
              type="button"
              className="sr-filter-pill sr-filter-pill--default"
              onClick={() => {
                onSelectCategory?.(null);
                onDateFilterChange?.(DEFAULT_DATE_FILTER);
                setOpenFilter(null);
              }}
            >
              <ResetIcon />
              <span>Default</span>
            </button>
          </div>
        )}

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
