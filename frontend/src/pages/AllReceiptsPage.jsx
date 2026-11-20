import { useEffect, useState } from "react";
import { correctItem, getWorkspace } from "../api/receipts.js";

const fmtRM = (cents) =>
  cents === null || cents === undefined ? "—" : `RM ${(cents / 100).toFixed(2)}`;

export default function AllReceiptsPage({ onAddReceipt }) {
  const [workspace, setWorkspace] = useState(null);
  const [active, setActive] = useState(null);
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [error, setError] = useState("");

  async function load(selectId = null) {
    try {
      const ws = await getWorkspace();
      setWorkspace(ws);
      const list = ws.receipts || [];
      if (selectId) {
        setActive(list.find((r) => r.record.receipt_id === selectId) || list[0] || null);
      } else if (!active && list.length > 0) {
        setActive(list[0]);
      }
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleCategoryChange(itemIndex, newCategory) {
    if (!active?.record) return;
    try {
      await correctItem({
        receipt_id: active.record.receipt_id,
        item_index: itemIndex,
        new_category: newCategory,
        learn: true,
      });
      await load(active.record.receipt_id);
    } catch (e) {
      setError(e.message);
    }
  }

  const list = workspace?.receipts || [];
  const coicopNames = workspace?.coicop_names || {};
  const q = query.trim().toLowerCase();
  const filtered = list.filter((st) => {
    const r = st.record;
    const matchQ =
      !q ||
      (r.receipt_id || "").toLowerCase().includes(q) ||
      (r.store || "").toLowerCase().includes(q) ||
      (r.items || []).some((it) => (it.name || "").toLowerCase().includes(q));
    if (!matchQ) return false;
    if (statusFilter === "OK") return r.validation?.status === "OK";
    if (statusFilter === "NEEDS_REVIEW") return r.validation?.status === "NEEDS_REVIEW";
    if (statusFilter === "HAS_OTHER") return st.other_ratio > 0;
    return true;
  });

  return (
    <div className="shell__main">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1>All receipts ({list.length})</h1>
          <p className="muted">Danh sách toàn bộ hóa đơn trong Workspace. Bấm vào 1 hóa đơn để xem chi tiết &amp; sửa nhãn Other.</p>
        </div>
        {onAddReceipt && (
          <button className="btn btn--primary btn--small" onClick={onAddReceipt}>
            + Add new receipt
          </button>
        )}
      </div>

      {error && <p className="error">{error}</p>}

      <section className="card-panel">
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 14 }}>
          <input
            className="select-input"
            style={{ flex: 1, minWidth: 220 }}
            placeholder="Tìm theo mã đơn, cửa hàng, tên món..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <select
            className="select-input"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="ALL">Tất cả trạng thái ({list.length})</option>
            <option value="OK">Status: OK</option>
            <option value="NEEDS_REVIEW">Status: NEEDS_REVIEW</option>
            <option value="HAS_OTHER">Có món Other cần gán nhãn</option>
          </select>
        </div>

        <table className="items-table">
          <thead>
            <tr>
              <th>Mã hóa đơn</th>
              <th>Cửa hàng</th>
              <th>Ngày</th>
              <th>Số món</th>
              <th>Tỷ lệ Other</th>
              <th>Đã sửa</th>
              <th>Tổng tiền</th>
              <th>Validation</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((st) => {
              const r = st.record;
              return (
                <tr key={r.receipt_id}>
                  <td><strong>{r.receipt_id}</strong></td>
                  <td>{r.store || "—"}</td>
                  <td>{r.date || "—"} {r.date_ambiguous ? "⚠️" : ""}</td>
                  <td>{(r.items || []).length}</td>
                  <td>{(st.other_ratio * 100).toFixed(0)}%</td>
                  <td>{st.correction_count} lần</td>
                  <td><strong>{fmtRM(r.totals?.extracted_total ?? r.totals?.calculated_total)}</strong></td>
                  <td>{r.validation?.status}</td>
                  <td>
                    <button className="btn btn--ghost btn--small" onClick={() => setActive(st)}>
                      Xem &amp; Sửa nhãn
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>

      {active?.record && (
        <section className="card-panel">
          <h2 style={{ fontSize: 18, marginBottom: 12 }}>
            Chi tiết hóa đơn: {active.record.receipt_id} — {active.record.store}
          </h2>
          <table className="items-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Tên mặt hàng</th>
                <th>SL</th>
                <th>Thành tiền</th>
                <th>Confidence</th>
                <th>Nhóm COICOP (Sửa nhãn)</th>
              </tr>
            </thead>
            <tbody>
              {(active.record.items || []).map((it) => (
                <tr key={it.index} className={it.needs_review ? "row-review" : ""}>
                  <td>{it.index}</td>
                  <td>
                    <strong>{it.name}</strong>
                    {it.needs_review && <span className="badge-other">Cần gán nhãn (Other)</span>}
                  </td>
                  <td>{it.quantity}</td>
                  <td>{fmtRM(it.line_total)}</td>
                  <td>{Number(it.confidence).toFixed(2)}</td>
                  <td>
                    <select
                      className="select-input"
                      value={it.category}
                      onChange={(e) => handleCategoryChange(it.index, e.target.value)}
                    >
                      {Object.entries(coicopNames).map(([code, name]) => (
                        <option key={code} value={code}>
                          {code} – {name}
                        </option>
                      ))}
                      <option value="Other">Other – Chưa xác định</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}
