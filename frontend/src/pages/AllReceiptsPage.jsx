import { useCallback, useEffect, useMemo, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  deleteWorkspaceReceipt,
  getCategories,
  getWorkspace,
} from "../api/receipts.js";
import EditableLabel from "../components/EditableLabel.jsx";
import { formatRM } from "../lib/format.js";
import "./AllReceiptsPage.css";

function formatReceiptDate(value) {
  if (!value) return "—";
  const isoMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value.trim());
  if (isoMatch) {
    const parsed = new Date(`${value}T00:00:00`);
    if (!Number.isNaN(parsed.getTime())) {
      return parsed.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
      });
    }
  }
  return value;
}

function deriveStatus(record) {
  const raw = (record?.validation?.status || "OK").toUpperCase();
  if (raw === "REJECTED" || record?.guardrail?.is_receipt === false) {
    return "Rejected";
  }
  if (raw === "NEEDS_REVIEW") {
    return "To review";
  }
  return "Reviewed";
}

function derivePrimaryCategory(receiptState, coicopNames) {
  const totals = receiptState?.category_totals || {};
  const entries = Object.entries(totals).sort((a, b) => b[1] - a[1]);
  if (entries.length === 0) {
    return { code: "Other", label: "Uncategorized" };
  }
  const [topCode] = entries[0];
  const fullName = coicopNames?.[topCode] || "Other";
  return { code: topCode, label: `[${topCode}] ${fullName}` };
}

export default function AllReceiptsPage() {
  const navigate = useNavigate();
  const location = useLocation();

  const [workspace, setWorkspace] = useState(null);
  const [categoryMeta, setCategoryMeta] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(() => location.state?.notice || "");
  const [deletingId, setDeletingId] = useState(null);

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All categories");
  const [status, setStatus] = useState("All statuses");
  const [month, setMonth] = useState("");
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState(null);

  const pageSize = 8;

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [ws, cats] = await Promise.all([getWorkspace(), getCategories()]);
      setWorkspace(ws);
      setCategoryMeta(cats);
    } catch (err) {
      setError(err?.message || "Could not load workspace receipts.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const coicopNames = workspace?.coicop_names || categoryMeta?.coicop_names || {};

  const receipts = useMemo(() => {
    return (workspace?.receipts || []).map((st) => {
      const rec = st.record || {};
      const amountCents = rec.totals?.extracted_total ?? rec.totals?.calculated_total ?? 0;
      const primary = derivePrimaryCategory(st, coicopNames);
      return {
        id: rec.receipt_id,
        merchant: rec.store || rec.receipt_id || "Unknown Merchant",
        date: rec.date || "",
        amountCents,
        categoryCode: primary.code,
        categoryLabel: primary.label,
        status: deriveStatus(rec),
        otherRatio: st.other_ratio ?? 0,
        rawState: st,
      };
    });
  }, [workspace, coicopNames]);

  const categoryOptions = useMemo(() => {
    const map = new Map();
    receipts.forEach((r) => {
      if (!map.has(r.categoryCode)) map.set(r.categoryCode, r.categoryLabel);
    });
    return Array.from(map.entries()).sort((a, b) => a[0].localeCompare(b[0]));
  }, [receipts]);

  const filteredReceipts = useMemo(() => {
    const q = search.trim().toLowerCase();
    return receipts.filter((receipt) => {
      const matchesSearch =
        !q ||
        receipt.merchant.toLowerCase().includes(q) ||
        String(receipt.id || "").toLowerCase().includes(q);

      const matchesCategory =
        category === "All categories" || receipt.categoryCode === category;

      const matchesStatus = status === "All statuses" || receipt.status === status;

      const matchesMonth = !month || receipt.date.startsWith(month);

      return matchesSearch && matchesCategory && matchesStatus && matchesMonth;
    });
  }, [receipts, search, category, status, month]);

  const totalAmountCents = filteredReceipts.reduce(
    (sum, receipt) => sum + (receipt.status === "Rejected" ? 0 : receipt.amountCents),
    0
  );

  const reviewedCount = filteredReceipts.filter((r) => r.status === "Reviewed").length;
  const toReviewCount = filteredReceipts.filter((r) => r.status === "To review").length;

  const totalPages = Math.max(1, Math.ceil(filteredReceipts.length / pageSize));
  const currentPage = Math.min(page, totalPages);

  const displayedReceipts = filteredReceipts.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  );

  const selectedReceipt = useMemo(
    () => receipts.find((r) => r.id === selectedId) || null,
    [receipts, selectedId]
  );

  const updateFilter = (setter) => (event) => {
    setter(event.target.value);
    setPage(1);
  };

  const resetFilters = () => {
    setSearch("");
    setCategory("All categories");
    setStatus("All statuses");
    setMonth("");
    setPage(1);
  };

  async function handleDelete(receiptId) {
    if (deletingId) return;
    setDeletingId(receiptId);
    setError("");
    try {
      const nextWs = await deleteWorkspaceReceipt(receiptId);
      setWorkspace(nextWs);
      if (selectedId === receiptId) setSelectedId(null);
      setNotice(`Removed receipt ${receiptId} from workspace.`);
    } catch (err) {
      setError(err?.message || "Could not remove receipt.");
    } finally {
      setDeletingId(null);
    }
  }

  async function handleReceiptChanged() {
    try {
      setWorkspace(await getWorkspace());
    } catch (err) {
      setError(err?.message || "Could not refresh workspace.");
    }
  }

  const exportCSV = () => {
    const header = ["Receipt_ID", "Merchant", "Category", "Date", "Amount_RM", "Status"];
    const rows = filteredReceipts.map((receipt) => [
      receipt.id,
      receipt.merchant,
      receipt.categoryLabel,
      receipt.date || "",
      (receipt.amountCents / 100).toFixed(2),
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
      <div className="receipts-main" style={{ padding: 0 }}>
        <header className="receipts-header">
          <div>
            <div className="breadcrumb">Workspace / Receipts</div>
            <h1>All receipts</h1>
            <p>Every expense from your workspace, neatly in one place.</p>
          </div>

          <div className="header-actions">
            <button
              type="button"
              className="export-button"
              disabled={filteredReceipts.length === 0}
              onClick={exportCSV}
            >
              ↥ Export
            </button>
            <button
              type="button"
              className="add-receipt-button"
              onClick={() => navigate("/receipts/new")}
            >
              + Add new receipt
            </button>
          </div>
        </header>

        {notice && (
          <div
            role="status"
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 12,
              padding: "10px 14px",
              marginBottom: 14,
              borderRadius: 10,
              border: "1px solid #b9e4c9",
              background: "#effbf3",
              color: "#1f6b3b",
              fontSize: 13,
              fontWeight: 500,
            }}
          >
            <span>{notice}</span>
            <button
              type="button"
              onClick={() => setNotice("")}
              style={{
                border: "none",
                background: "transparent",
                color: "inherit",
                cursor: "pointer",
                fontWeight: 700,
              }}
              aria-label="Dismiss message"
            >
              ×
            </button>
          </div>
        )}

        {error && (
          <p className="error" role="alert" style={{ marginBottom: 12 }}>
            {error}
          </p>
        )}

        <section className="receipt-stats">
          <article className="stat-card stat-purple">
            <span>Total spent</span>
            <strong>{formatRM(totalAmountCents)}</strong>
            <small>Based on current filters</small>
          </article>

          <article className="stat-card stat-green">
            <span>Receipts collected</span>
            <strong>{filteredReceipts.length}</strong>
            <small>Synced with Workspace ({receipts.length} total)</small>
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
                placeholder="Search by merchant or receipt ID..."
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
              <option value="All categories">All categories</option>
              {categoryOptions.map(([code, label]) => (
                <option key={code} value={code}>
                  {label}
                </option>
              ))}
            </select>

            <select
              className="filter-control"
              value={status}
              onChange={updateFilter(setStatus)}
            >
              <option value="All statuses">All statuses</option>
              <option value="Reviewed">Reviewed</option>
              <option value="To review">To review</option>
              <option value="Rejected">Rejected</option>
            </select>

            <button type="button" className="reset-filters" onClick={resetFilters}>
              Reset
            </button>
          </div>

          <div className="receipt-table-wrap">
            <table className="receipt-table">
              <thead>
                <tr>
                  <th>Merchant / ID</th>
                  <th>Primary COICOP</th>
                  <th>Date</th>
                  <th>Amount</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>

              <tbody>
                {loading && (
                  <tr>
                    <td colSpan="6" className="empty-state">
                      Loading workspace receipts…
                    </td>
                  </tr>
                )}

                {!loading &&
                  displayedReceipts.map((receipt) => (
                    <tr key={receipt.id}>
                      <td>
                        <div className="merchant-cell">
                          <span className="merchant-icon">
                            {(receipt.merchant || "R").charAt(0).toUpperCase()}
                          </span>
                          <div>
                            <strong>{receipt.merchant}</strong>
                            <div style={{ fontSize: 11, color: "var(--sr-muted, #6e6b82)" }}>
                              {receipt.id}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td>{receipt.categoryLabel}</td>
                      <td>{formatReceiptDate(receipt.date)}</td>
                      <td className="amount-cell">{formatRM(receipt.amountCents)}</td>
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
                          type="button"
                          className="row-action"
                          onClick={() => setSelectedId(receipt.id)}
                          aria-label={`View ${receipt.merchant}`}
                        >
                          ···
                        </button>
                      </td>
                    </tr>
                  ))}

                {!loading && displayedReceipts.length === 0 && (
                  <tr>
                    <td colSpan="6" className="empty-state">
                      <div className="empty-icon">▤</div>
                      <strong>No receipts found</strong>
                      <p>
                        {receipts.length === 0
                          ? "Upload your first receipt to populate your workspace."
                          : "Try changing your search or filters."}
                      </p>
                      {receipts.length === 0 ? (
                        <button type="button" onClick={() => navigate("/receipts/new")}>
                          + Add new receipt
                        </button>
                      ) : (
                        <button type="button" onClick={resetFilters}>
                          Clear filters
                        </button>
                      )}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <footer className="receipt-pagination">
            <span>
              Showing{" "}
              {filteredReceipts.length === 0 ? 0 : (currentPage - 1) * pageSize + 1}–
              {Math.min(currentPage * pageSize, filteredReceipts.length)} of{" "}
              {filteredReceipts.length} receipts
            </span>

            <div className="pagination-controls">
              <button
                type="button"
                disabled={currentPage === 1}
                onClick={() => setPage((value) => Math.max(1, value - 1))}
              >
                Previous
              </button>

              {Array.from({ length: totalPages }, (_, index) => index + 1).map((number) => (
                <button
                  type="button"
                  key={number}
                  className={currentPage === number ? "current-page" : ""}
                  onClick={() => setPage(number)}
                >
                  {number}
                </button>
              ))}

              <button
                type="button"
                disabled={currentPage === totalPages}
                onClick={() => setPage((value) => Math.min(totalPages, value + 1))}
              >
                Next
              </button>
            </div>
          </footer>
        </section>
      </div>

      {selectedReceipt && (
        <div
          className="receipt-modal-backdrop"
          onClick={() => setSelectedId(null)}
        >
          <section
            className="receipt-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="receipt-detail-title"
            style={{ maxWidth: 620, width: "92vw", maxHeight: "85vh", overflowY: "auto" }}
            onClick={(event) => event.stopPropagation()}
          >
            <button
              type="button"
              className="modal-close"
              onClick={() => setSelectedId(null)}
              aria-label="Close modal"
            >
              ×
            </button>

            <div className="breadcrumb">RECEIPT DETAILS · {selectedReceipt.id}</div>
            <h2 id="receipt-detail-title">{selectedReceipt.merchant}</h2>

            <div className="detail-row">
              <span>Primary COICOP</span>
              <strong>{selectedReceipt.categoryLabel}</strong>
            </div>
            <div className="detail-row">
              <span>Date</span>
              <strong>{formatReceiptDate(selectedReceipt.date)}</strong>
            </div>
            <div className="detail-row">
              <span>Amount</span>
              <strong>{formatRM(selectedReceipt.amountCents)}</strong>
            </div>
            <div className="detail-row">
              <span>Status</span>
              <strong>{selectedReceipt.status}</strong>
            </div>

            {(selectedReceipt.rawState?.record?.items || []).length > 0 && (
              <div style={{ marginTop: 16 }}>
                <strong style={{ fontSize: 13, display: "block", marginBottom: 8 }}>
                  Line items ({selectedReceipt.rawState.record.items.length})
                </strong>
                <table className="items-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Item</th>
                      <th>Total</th>
                      <th>COICOP</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedReceipt.rawState.record.items.map((item) => (
                      <tr key={`${selectedReceipt.id}-${item.index}`}>
                        <td>{item.index + 1}</td>
                        <td>{item.name || "—"}</td>
                        <td>{formatRM(item.line_total)}</td>
                        <td>
                          <EditableLabel
                            receiptId={selectedReceipt.id}
                            item={item}
                            categories={coicopNames}
                            otherCode={categoryMeta?.other}
                            onChanged={handleReceiptChanged}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 18 }}>
              <button
                type="button"
                className="reset-filters"
                disabled={deletingId === selectedReceipt.id}
                onClick={() => handleDelete(selectedReceipt.id)}
                style={{ color: "#c2334d", borderColor: "#f0c2ca" }}
              >
                {deletingId === selectedReceipt.id ? "Removing…" : "Remove from workspace"}
              </button>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
