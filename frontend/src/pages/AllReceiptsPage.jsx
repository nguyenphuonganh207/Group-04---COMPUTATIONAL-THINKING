import { useEffect, useMemo, useState } from "react";
import { CartoonLayout, StatCard } from "../components/CartoonLayout.jsx";
import { getWorkspace } from "../api/receipts.js";
import "./AllReceiptsPage.css";

const fmtRM = (cents) =>
  cents === null || cents === undefined
    ? "—"
    : `$${(cents / 100).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })}`;

const shortDate = (s) => {
  const d = new Date(`${s}T00:00:00`);
  return Number.isNaN(d.getTime())
    ? s
    : d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
};

// Lấy mã COICOP của một mặt hàng. Nếu backend đặt tên trường khác, sửa ở đây.
const itemCode = (item) => item.display_label ?? item.category ?? null;

// Mã COICOP -> tên chip trên navbar
const CHIP_NAMES = {
  "01": "Groceries",
  "11": "Dining",
  "07": "Transport",
  "06": "Health",
  "03": "Shopping",
  "05": "Bills",
};

const shortName = (name) => (name ? name.split(" ")[0].replace(/,$/, "") : "Other");

export default function AllReceiptsPage() {
  const [workspace, setWorkspace] = useState(null);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [chipCode, setChipCode] = useState(null);

  useEffect(() => {
    getWorkspace()
      .then(setWorkspace)
      .catch((e) => setError(e.message || "Could not load receipts."));
  }, []);

  const rows = useMemo(() => {
    const coicop = workspace?.coicop_names || {};
    return (workspace?.receipts || []).map((st) => {
      const r = st.record;
      const items = r.items || [];

      // Nhóm COICOP có tổng tiền lớn nhất = danh mục của hóa đơn
      const byCode = {};
      items.forEach((it) => {
        const code = itemCode(it);
        if (code) byCode[code] = (byCode[code] || 0) + (it.line_total || 0);
      });
      const known = Object.entries(byCode).filter(([c]) => c !== "Other");
      const main = known.sort((a, b) => b[1] - a[1])[0]?.[0];

      return {
        id: r.receipt_id,
        merchant: r.store || r.receipt_id,
        date: r.date || "—",
        codes: Object.keys(byCode),
        category: main ? CHIP_NAMES[main] ?? shortName(coicop[main]) : "Other",
        cents: r.totals?.extracted_total ?? r.totals?.calculated_total,
        needsReview: (r.validation?.status || "OK") !== "OK",
      };
    });
  }, [workspace]);

  const shown = useMemo(() => {
    const q = search.trim().toLowerCase();
    return rows.filter(
      (r) =>
        (!chipCode || r.codes.includes(chipCode)) &&
        (!q || `${r.merchant} ${r.category}`.toLowerCase().includes(q))
    );
  }, [rows, search, chipCode]);

  const totalSpent = workspace?.summary?.total_spent_cents || 0;
  const needsReview = rows.filter((r) => r.needsReview).length;

  return (
    <CartoonLayout selectedCategory={chipCode} onSelectCategory={setChipCode}>
      <div className="page-header">
        <div>
          <h1 className="page-title">All receipts</h1>
          <p className="page-subtitle">Everything you have scanned, newest first.</p>
        </div>
      </div>

      {error && <p className="rc-error" role="alert">{error}</p>}

      <div className="stats">
        <StatCard color="pink" label="This month" value={fmtRM(totalSpent)} />
        <StatCard color="blue" label="Receipts" value={rows.length} />
        <StatCard color="yellow" label="Needs review" value={needsReview} />
      </div>

      <section className="card panel">
        <input
          className="rc-search"
          type="search"
          placeholder="Search merchant or category..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        <div className="receipts">
          {shown.map((r) => (
            <div className="receipt rc-row" key={r.id}>
              <span>
                {r.merchant}
                {r.needsReview && <span className="tag-pill rc-flag">Review</span>}
              </span>
              <span className="rc-mid">
                {shortDate(r.date)} · {r.category}
              </span>
              <b>{fmtRM(r.cents)}</b>
            </div>
          ))}
          {!error && shown.length === 0 && (
            <p className="rc-empty">{workspace ? "No receipts found." : "Loading..."}</p>
          )}
        </div>
      </section>
    </CartoonLayout>
  );
}
