import { useEffect, useState } from "react";
import { getPreview } from "../api/dashboard.js";
import { formatCents } from "../lib/format.js";

// Shown until (or if) the API responds, so the card never looks empty.
const FALLBACK = {
  month: "November",
  total_spent_cents: 245860,
  receipts_count: 48,
  budget_left_cents: 74140,
};

export default function PreviewCard() {
  const [data, setData] = useState(FALLBACK);

  useEffect(() => {
    let cancelled = false;
    getPreview()
      .then((d) => !cancelled && setData(d))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <section className="preview" aria-label="Spending preview">
      <header className="preview__head">
        <h2>A clearer picture</h2>
        <span>{data.month}</span>
      </header>
      <p className="preview__total">{formatCents(data.total_spent_cents)}</p>
      <div className="preview__tiles">
        <div className="tile tile--mint">
          <strong>{data.receipts_count}</strong>
          <span>Receipts collected</span>
        </div>
        <div className="tile tile--peach">
          <strong>{formatCents(data.budget_left_cents)}</strong>
          <span>Budget left</span>
        </div>
      </div>
    </section>
  );
}
