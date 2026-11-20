
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import "./AllReceiptsPage.css";

const initialReceipts = [
  { id: 1, merchant: "Whole Foods Market", category: "Food & Dining", date: "2026-11-18", amount: 88.42, status: "Reviewed" },
  { id: 2, merchant: "Nike", category: "Shopping", date: "2026-11-17", amount: 124.00, status: "Reviewed" },
  { id: 3, merchant: "Blue Bottle Coffee", category: "Food & Dining", date: "2026-11-16", amount: 12.50, status: "To review" },
  { id: 4, merchant: "Uber", category: "Transport", date: "2026-11-15", amount: 28.80, status: "Reviewed" },
  { id: 5, merchant: "Trader Joe's", category: "Groceries", date: "2026-11-14", amount: 64.25, status: "To review" },
  { id: 6, merchant: "Amazon", category: "Shopping", date: "2026-11-13", amount: 89.99, status: "Reviewed" },
  { id: 7, merchant: "Shell", category: "Transport", date: "2026-11-12", amount: 42.30, status: "To review" },
  { id: 8, merchant: "Muji", category: "Shopping", date: "2026-11-11", amount: 56.00, status: "Reviewed" },
  { id: 9, merchant: "Starbucks", category: "Food & Dining", date: "2026-11-10", amount: 9.50, status: "Reviewed" },
  { id: 10, merchant: "Target", category: "Shopping", date: "2026-11-09", amount: 73.20, status: "To review" },
  { id: 11, merchant: "Walmart", category: "Groceries", date: "2026-11-08", amount: 45.70, status: "Reviewed" },
  { id: 12, merchant: "Metro", category: "Transport", date: "2026-11-07", amount: 18.00, status: "Reviewed" },
];

const money = (value) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(value);

const dateFormat = (value) =>
  new Date(`${value}T00:00:00`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });

export default function AllReceiptsPage() {
  const navigate = useNavigate();
  const [receipts, setReceipts] = useState(initialReceipts);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All categories");
  const [status, setStatus] = useState("All statuses");
  const [month, setMonth] = useState("2026-11");
  const [page, setPage] = useState(1);
  const [selectedReceipt, setSelectedReceipt] = useState(null);

  const pageSize = 8;

  const filteredReceipts = useMemo(() => {
    return receipts.filter((receipt) => {
      const matchesSearch = receipt.merchant
        .toLowerCase()
        .includes(search.toLowerCase());

      const matchesCategory =
        category === "All categories" || receipt.category === category;

      const matchesStatus =
        status === "All statuses" || receipt.status === status;

      const matchesMonth =
        !month || receipt.date.startsWith(month);

      return (
        matchesSearch &&
        matchesCategory &&
        matchesStatus &&
        matchesMonth
      );
    });
  }, [receipts, search, category, status, month]);

  const totalAmount = filteredReceipts.reduce(
    (sum, receipt) => sum + receipt.amount,
    0
  );

  const reviewedCount = filteredReceipts.filter(
    (receipt) => receipt.status === "Reviewed"
  ).length;

  const toReviewCount = filteredReceipts.filter(
    (receipt) => receipt.status === "To review"
  ).length;

  const totalPages = Math.max(1, Math.ceil(filteredReceipts.length / pageSize));
  const currentPage = Math.min(page, totalPages);

  const displayedReceipts = filteredReceipts.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  );

  const updateFilter = (setter) => (event) => {
    setter(event.target.value);
    setPage(1);
  };

  const markReviewed = (id) => {
    setReceipts((current) =>
      current.map((receipt) =>
        receipt.id === id
          ? { ...receipt, status: "Reviewed" }
          : receipt
      )
    );

    setSelectedReceipt((current) =>
      current?.id === id
        ? { ...current, status: "Reviewed" }
        : current
    );
  };

  const resetFilters = () => {
    setSearch("");
    setCategory("All categories");
    setStatus("All statuses");
    setMonth("");
    setPage(1);
  };

  const exportCSV = () => {
    const header = ["Merchant", "Category", "Date", "Amount", "Status"];
    const rows = filteredReceipts.map((receipt) => [
      receipt.merchant,
      receipt.category,
      receipt.date,
      receipt.amount,
      receipt.status,
    ]);

    const csv = [header, ...rows]
      .map((row) =>
        row.map((value) => `"${String(value).replaceAll('"', '""')}"`).join(",")
      )
      .join("\n");

    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "all-receipts.csv";
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="receipts-app">
      <aside className="receipts-sidebar">
        <div className="receipts-brand">
          <span className="brand-symbol">▦</span>
          <span>Smart<br />Receipt</span>
        </div>

        <div className="workspace-label">PERSONAL WORKSPACE</div>

        <nav className="receipts-nav">
          <a href="/dashboard">▦ <span>Overview</span></a>
          <a href="/receipts" className="active">▤ <span>Receipts</span></a>
          <a href="/reports">▥ <span>Reports</span></a>
          <a href="/budgets">▧ <span>Budgets</span></a>
        </nav>

        <div className="sidebar-tip">
          <strong>Small receipts.<br />Big clarity.</strong>
          <p>Keep every expense in one happy place.</p>
        </div>

        <div className="sidebar-profile">
          <div className="profile-avatar">AM</div>
          <div>
            <strong>Alex Morgan</strong>
            <small>Personal account</small>
          </div>
        </div>
      </aside>

      <main className="receipts-main">
        <header className="receipts-header">
          <div>
            <div className="breadcrumb">Workspace / Receipts</div>
            <h1>All receipts</h1>
            <p>Every expense, neatly in one place.</p>
          </div>

          <div className="header-actions">
            <button className="export-button" onClick={exportCSV}>
              ↥ Export
            </button>
            <button
              className="add-receipt-button"
              onClick={() => navigate("/receipts/new")}
            >
              + Add new receipt
            </button>
          </div>
        </header>

        <section className="receipt-stats">
          <article className="stat-card stat-purple">
            <span>Total spent</span>
            <strong>{money(totalAmount)}</strong>
            <small>Based on current filters</small>
          </article>

          <article className="stat-card stat-green">
            <span>Receipts collected</span>
            <strong>{filteredReceipts.length}</strong>
            <small>All expenses, accounted for</small>
          </article>

          <article className="stat-card stat-orange">
            <span>To review</span>
            <strong>{toReviewCount}</strong>
            <small>{reviewedCount} receipts reviewed</small>
          </article>
        </section>

        <section className="receipts-content">
          <div className="receipt-filters">
            <label className="receipt-search">
              <span>⌕</span>
              <input
                type="search"
                placeholder="Search by merchant or filename..."
                value={search}
                onChange={updateFilter(setSearch)}
              />
            </label>

            <input
              className="filter-control month-filter"
              type="month"
              value={month}
              onChange={updateFilter(setMonth)}
              aria-label="Filter by month"
            />

            <select
              className="filter-control"
              value={category}
              onChange={updateFilter(setCategory)}
            >
              <option>All categories</option>
              <option>Food & Dining</option>
              <option>Shopping</option>
              <option>Transport</option>
              <option>Groceries</option>
            </select>

            <select
              className="filter-control"
              value={status}
              onChange={updateFilter(setStatus)}
            >
              <option>All statuses</option>
              <option>Reviewed</option>
              <option>To review</option>
            </select>

            <button className="reset-filters" onClick={resetFilters}>
              Reset
            </button>
          </div>

          <div className="receipt-table-wrap">
            <table className="receipt-table">
              <thead>
                <tr>
                  <th>Merchant / File</th>
                  <th>Category</th>
                  <th>Date</th>
                  <th>Amount</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>

              <tbody>
                {displayedReceipts.map((receipt) => (
                  <tr key={receipt.id}>
                    <td>
                      <div className="merchant-cell">
                        <span className="merchant-icon">
                          {receipt.merchant.charAt(0)}
                        </span>
                        <strong>{receipt.merchant}</strong>
                      </div>
                    </td>
                    <td>{receipt.category}</td>
                    <td>{dateFormat(receipt.date)}</td>
                    <td className="amount-cell">{money(receipt.amount)}</td>
                    <td>
                      <span
                        className={`status-pill ${
                          receipt.status === "Reviewed"
                            ? "status-reviewed"
                            : "status-pending"
                        }`}
                      >
                        {receipt.status}
                      </span>
                    </td>
                    <td>
                      <button
                        className="row-action"
                        onClick={() => setSelectedReceipt(receipt)}
                        aria-label={`View ${receipt.merchant}`}
                      >
                        ···
                      </button>
                    </td>
                  </tr>
                ))}

                {displayedReceipts.length === 0 && (
                  <tr>
                    <td colSpan="6" className="empty-state">
                      <div className="empty-icon">▤</div>
                      <strong>No receipts found</strong>
                      <p>Try changing your search or filters.</p>
                      <button onClick={resetFilters}>Clear filters</button>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <footer className="receipt-pagination">
            <span>
              Showing {filteredReceipts.length === 0 ? 0 : (currentPage - 1) * pageSize + 1}
              –{Math.min(currentPage * pageSize, filteredReceipts.length)}
              {" "}of {filteredReceipts.length} receipts
            </span>

            <div className="pagination-controls">
              <button
                disabled={currentPage === 1}
                onClick={() => setPage((value) => Math.max(1, value - 1))}
              >
                Previous
              </button>

              {Array.from({ length: totalPages }, (_, index) => index + 1).map(
                (number) => (
                  <button
                    key={number}
                    className={currentPage === number ? "current-page" : ""}
                    onClick={() => setPage(number)}
                  >
                    {number}
                  </button>
                )
              )}

              <button
                disabled={currentPage === totalPages}
                onClick={() =>
                  setPage((value) => Math.min(totalPages, value + 1))
                }
              >
                Next
              </button>
            </div>
          </footer>
        </section>
      </main>

      {selectedReceipt && (
        <div
          className="receipt-modal-backdrop"
          onClick={() => setSelectedReceipt(null)}
        >
          <section
            className="receipt-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="receipt-detail-title"
            onClick={(event) => event.stopPropagation()}
          >
            <button
              className="modal-close"
              onClick={() => setSelectedReceipt(null)}
            >
              ×
            </button>

            <div className="breadcrumb">RECEIPT DETAILS</div>
            <h2 id="receipt-detail-title">{selectedReceipt.merchant}</h2>

            <div className="detail-row">
              <span>Category</span>
              <strong>{selectedReceipt.category}</strong>
            </div>
            <div className="detail-row">
              <span>Date</span>
              <strong>{dateFormat(selectedReceipt.date)}</strong>
            </div>
            <div className="detail-row">
              <span>Amount</span>
              <strong>{money(selectedReceipt.amount)}</strong>
            </div>
            <div className="detail-row">
              <span>Status</span>
              <strong>{selectedReceipt.status}</strong>
            </div>

            {selectedReceipt.status !== "Reviewed" && (
              <button
                className="add-receipt-button modal-review"
                onClick={() => markReviewed(selectedReceipt.id)}
              >
                Mark as reviewed
              </button>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
