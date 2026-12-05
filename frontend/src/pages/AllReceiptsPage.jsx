import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  CartoonLayout,
  DEFAULT_DATE_FILTER,
  StatCard,
  matchesDateFilter,
} from "../components/CartoonLayout.jsx";
import ReceiptReviewEditor from "../components/ReceiptReviewEditor.jsx";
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

const shortName = (name) => (name ? name.split(" ")[0].replace(/,$/, "") : "Other");

export default function AllReceiptsPage() {
  const navigate = useNavigate();
  const [workspace, setWorkspace] = useState(null);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [chipCode, setChipCode] = useState(null);
  const [dateFilter, setDateFilter] = useState(DEFAULT_DATE_FILTER);
  const [selectedId, setSelectedId] = useState(null);

  const reloadWorkspace = () =>
    getWorkspace()
      .then(setWorkspace)
      .catch((e) => setError(e.message || "Could not load receipts."));

  useEffect(() => {
    reloadWorkspace();
  }, []);

  const rows = useMemo(() => {
    const coicop = workspace?.coicop_names || {};
    const shortByCode = Object.fromEntries(
      (workspace?.categories || []).map((c) => [c.code, c.short_name])
    );
    return (workspace?.receipts || []).map((st) => {
      const r = st.record;
      const items = r.items || [];

      // Nhóm COICOP có tổng tiền lớn nhất = danh mục của hóa đơn
      const byCode = {};
      let otherCount = 0;
      items.forEach((it) => {
        const code = itemCode(it);
        if (code === "Other") otherCount += 1;
        if (code) byCode[code] = (byCode[code] || 0) + (it.line_total || 0);
      });
      const known = Object.entries(byCode).filter(([c]) => c !== "Other");
      const main = known.sort((a, b) => b[1] - a[1])[0]?.[0];

      return {
        id: r.receipt_id,
        state: st,
        merchant: r.store || r.receipt_id,
        date: r.date || "—",
        codes: Object.keys(byCode),
        category: main ? shortByCode[main] ?? shortName(coicop[main]) : "Other",
        cents: r.totals?.extracted_total ?? r.totals?.calculated_total,
        needsReview: (r.validation?.status || "OK") !== "OK",
        otherCount,
      };
    });
  }, [workspace]);

  const selectedCodes = useMemo(
    () => (Array.isArray(chipCode) ? chipCode : chipCode ? [chipCode] : []),
    [chipCode]
  );

  const shown = useMemo(() => {
    const q = search.trim().toLowerCase();
    return rows.filter(
      (r) =>
        (selectedCodes.length === 0 || selectedCodes.some((code) => r.codes.includes(code))) &&
        matchesDateFilter(r.date, dateFilter) &&
        (!q || `${r.merchant} ${r.category} ${r.id}`.toLowerCase().includes(q))
    );
  }, [rows, search, selectedCodes, dateFilter]);

  const selectedState = useMemo(
    () => (workspace?.receipts || []).find((st) => st.record.receipt_id === selectedId) || null,
    [workspace, selectedId]
  );

  const handleStateUpdate = (updatedReceipt) => {
    setWorkspace((cur) => {
      if (!cur) return cur;
      return {
        ...cur,
        learned_rules: updatedReceipt.learned_rules ?? cur.learned_rules,
        learned_rules_count: updatedReceipt.learned_rules_count ?? cur.learned_rules_count,
        receipts: (cur.receipts || []).map((st) =>
          st.record.receipt_id === updatedReceipt.record.receipt_id ? updatedReceipt : st
        ),
      };
    });
    reloadWorkspace();
  };

  const totalSpent = workspace?.summary?.total_spent_cents || 0;
  const needsReview = rows.filter((r) => r.needsReview || r.otherCount > 0).length;

  return (
    <CartoonLayout
      selectedCategory={chipCode}
      onSelectCategory={setChipCode}
      dateFilter={dateFilter}
      onDateFilterChange={setDateFilter}
    >
      <div className="page-header">
        <div>
          <h1 className="page-title">All receipts</h1>
          <p className="page-subtitle">
            Click any receipt to view, edit details, label Other items, and save.
          </p>
        </div>
        <button
          type="button"
          className="btn"
          onClick={() => navigate("/receipts/new")}
        >
          + Add receipt
        </button>
      </div>

      {error && (
        <p className="rc-error" role="alert">
          {error}
        </p>
      )}

      <div className="stats">
        <StatCard color="pink" label="This month" value={fmtRM(totalSpent)} />
        <StatCard color="blue" label="Receipts" value={rows.length} />
        <StatCard color="yellow" label="Needs review" value={needsReview} />
      </div>

      <section className="card panel">
        <input
          className="rc-search"
          type="search"
          placeholder="Search merchant, receipt ID, or category..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        <div className="receipts">
          {shown.map((r) => {
            const isOpen = selectedId === r.id;
            return (
              <div className="rc-item-block" key={r.id}>
                <div
                  className={`receipt rc-row rc-row--clickable ${
                    isOpen ? "rc-row--active" : ""
                  }`}
                  role="button"
                  tabIndex={0}
                  onClick={() => setSelectedId(isOpen ? null : r.id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      setSelectedId(isOpen ? null : r.id);
                    }
                  }}
                >
                  <span className="rc-merchant">
                    {r.merchant}
                    {r.needsReview && <span className="tag-pill rc-flag">Review</span>}
                    {r.otherCount > 0 && (
                      <span className="tag-pill rc-flag rc-flag--other">
                        {r.otherCount} Other
                      </span>
                    )}
                  </span>
                  <span className="rc-mid">
                    {shortDate(r.date)} · {r.category}
                  </span>
                  <span className="rc-right">
                    <b>{fmtRM(r.cents)}</b>
                    <span className="rc-edit-chip">
                      {isOpen ? "Hide" : "Review / Edit"}
                    </span>
                  </span>
                </div>

                {isOpen && selectedState && (
                  <div className="rc-drawer">
                    <ReceiptReviewEditor
                      receiptState={selectedState}
                      onStateChange={handleStateUpdate}
                      onSaved={() => reloadWorkspace()}
                      onClose={() => setSelectedId(null)}
                      saveButtonLabel="Save changes"
                    />
                  </div>
                )}
              </div>
            );
          })}
          {!error && shown.length === 0 && (
            <p className="rc-empty">{workspace ? "No receipts found." : "Loading..."}</p>
          )}
        </div>
      </section>
    </CartoonLayout>
  );
}
