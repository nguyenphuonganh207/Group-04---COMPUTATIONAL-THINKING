import { useEffect, useState } from "react";
import { getSummary } from "../api/dashboard.js";
import { useAuth } from "../auth/AuthContext.jsx";
import BrandMark from "../components/BrandMark.jsx";
import { formatCents } from "../lib/format.js";

/** Placeholder landing page so login has somewhere to go. Replace with the real design. */
export default function DashboardPage() {
  const { user, logout } = useAuth();
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getSummary().then(setSummary).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="shell">
      <header className="shell__bar">
        <BrandMark />
        <div className="shell__user">
          <span>{user.name}</span>
          <button className="btn btn--ghost btn--small" onClick={logout}>Log out</button>
        </div>
      </header>

      <main className="shell__main">
        <h1>Hi, {user.name.split(" ")[0]}.</h1>
        {error && <p className="error">{error}</p>}
        {summary && (
          <p>
            {summary.month}: {formatCents(summary.total_spent_cents)} spent across{" "}
            {summary.receipts_count} receipts, {formatCents(summary.budget_left_cents)} left in budget.
          </p>
        )}
        <p className="muted">The dashboard page is coming next.</p>
      </main>
    </div>
  );
}
