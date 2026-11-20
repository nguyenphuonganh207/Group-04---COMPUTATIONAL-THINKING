import "./AppLayout.css";

/**
 * Sidebar + khung nội dung dùng chung cho cả bộ web.
 * Nếu nhóm đã có layout riêng thì chỉ cần bỏ file này và đặt
 * <AddReceiptPage /> vào layout hiện có.
 */
const NAV = [
  { key: "overview", label: "Overview", d: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z" },
  { key: "receipts", label: "Receipts", d: "M7 3h10a1 1 0 0 1 1 1v17l-3-2-3 2-3-2-3 2V4a1 1 0 0 1 1-1zM9 8h6M9 12h6" },
  { key: "reports", label: "Reports", d: "M5 20V10M12 20V4M19 20v-7" },
  { key: "budgets", label: "Budgets", d: "M4 7h16v12H4zM4 7l2-3h12l2 3M16 13h2" },
];

export default function AppLayout({ active = "receipts", onNavigate = () => {}, children }) {
  return (
    <div className="al-shell">
      <aside className="al-sidebar">
        <div className="al-brand">
          <span className="al-logo">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M7 3h10a1 1 0 0 1 1 1v17l-3-2-3 2-3-2-3 2V4a1 1 0 0 1 1-1zM9 8h6M9 12h6" />
            </svg>
          </span>
          <b>
            Smart
            <br />
            Receipt
          </b>
        </div>

        <select className="al-workspace" defaultValue="personal" aria-label="Workspace">
          <option value="personal">Personal workspace</option>
        </select>

        <nav className="al-nav">
          {NAV.map((item) => (
            <button
              key={item.key}
              className={`al-nav-item ${active === item.key ? "is-active" : ""}`}
              onClick={() => onNavigate(item.key)}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d={item.d} />
              </svg>
              {item.label}
            </button>
          ))}
        </nav>

        <div className="al-spacer" />

        <div className="al-promo">
          <b>
            Small receipts.
            <br />
            Big clarity.
          </b>
          <p>Keep every expense in one happy place.</p>
        </div>

        <div className="al-user">
          <span className="al-avatar" />
          <div>
            <b>Alex Morgan</b>
            <small>Personal account</small>
          </div>
        </div>
      </aside>

      <main className="al-main">{children}</main>
    </div>
  );
}