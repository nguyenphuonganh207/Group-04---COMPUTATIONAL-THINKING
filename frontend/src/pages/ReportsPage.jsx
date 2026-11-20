import { useEffect, useState } from "react";
import { getWorkspace } from "../api/receipts.js";

const fmtRM = (cents) =>
  cents === null || cents === undefined ? "—" : `RM ${(cents / 100).toFixed(2)}`;

export default function ReportsPage() {
  const [workspace, setWorkspace] = useState(null);

  useEffect(() => {
    getWorkspace().then(setWorkspace).catch(() => {});
  }, []);

  const sum = workspace?.summary || {};
  const rep = workspace?.reports || {};
  const coicop = workspace?.coicop_names || {};
  const beforeMap = rep.category_totals_before || {};
  const afterMap = rep.category_totals_after || {};
  const itemCounts = rep.category_item_counts || {};
  const totalAfter = Math.max(1, rep.sum_after || 1);
  const allCodes = Array.from(new Set([...Object.keys(beforeMap), ...Object.keys(afterMap)])).sort();
  const isTargetMet = (sum.overall_other_ratio || 0) < 0.15;

  return (
    <div className="shell__main">
      <div>
        <h1>Reports — Báo cáo chi tiêu COICOP 2018 &amp; Đánh giá sửa nhãn</h1>
        <p className="muted">
          Tổng hợp chi tiêu theo nhóm COICOP trước &amp; sau khi người dùng sửa nhãn Other (W2-04, W2-08, W3-03, W3-07).
        </p>
      </div>

      <section className="grid-cards">
        <div className={`tile ${isTargetMet ? "tile--mint" : "tile--peach"}`}>
          <span>Tỷ lệ Fallback Other toàn Workspace</span>
          <strong>
            {((sum.overall_other_ratio || 0) * 100).toFixed(1)}% ({sum.other_items_count || 0}/{sum.total_items || 0} món)
          </strong>
          <span>Mục tiêu &lt; 15%: {isTargetMet ? "✓ ĐẠT MỤC TIÊU" : "⚠️ CẦN SỬA THÊM NHÃN OTHER"}</span>
        </div>
        <div className="tile" style={{ background: "var(--lavender)" }}>
          <span>Thống kê User-assisted Correction</span>
          <strong>
            {sum.total_corrections || 0} lần sửa ({sum.avg_corrections_per_receipt || 0} lần/đơn)
          </strong>
          <span>Bộ nhớ tự học đang lưu: {Object.keys(workspace?.learned_rules || {}).length} quy tắc</span>
        </div>
        <div className="tile" style={{ border: "1px solid var(--line)" }}>
          <span>Kiểm chứng bảo toàn tổng tiền</span>
          <strong>
            {fmtRM(rep.sum_before || 0)} = {fmtRM(rep.sum_after || 0)}
          </strong>
          <span>Tổng trước sửa == Tổng sau sửa: {rep.sum_before === rep.sum_after ? "✓ KHỚP 100%" : "LỆCH"}</span>
        </div>
      </section>

      <section className="card-panel">
        <h2 style={{ fontSize: 16, marginBottom: 12 }}>
          Bảng đối chiếu chi tiêu theo nhóm COICOP (Trước vs Sau khi người dùng sửa nhãn)
        </h2>
        <table className="items-table">
          <thead>
            <tr>
              <th>Mã COICOP</th>
              <th>Tên nhóm chi tiêu (COICOP 2018 Level 1)</th>
              <th>Số món</th>
              <th>Trước khi sửa nhãn</th>
              <th>Sau khi sửa nhãn</th>
              <th>Chênh lệch</th>
              <th>Tỷ trọng (%)</th>
            </tr>
          </thead>
          <tbody>
            {allCodes.map((code) => {
              const b = beforeMap[code] || 0;
              const a = afterMap[code] || 0;
              const diff = a - b;
              const pct = ((a / totalAfter) * 100).toFixed(1);
              return (
                <tr key={code} className={code === "Other" && a > 0 ? "row-review" : ""}>
                  <td><strong>{code}</strong></td>
                  <td>{coicop[code] || "Other – Chưa xác định"}</td>
                  <td>{itemCounts[code] || 0}</td>
                  <td>{fmtRM(b)}</td>
                  <td><strong>{fmtRM(a)}</strong></td>
                  <td>{diff === 0 ? "—" : `${diff > 0 ? "+" : ""}${fmtRM(diff)}`}</td>
                  <td>{pct}%</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
    </div>
  );
}
