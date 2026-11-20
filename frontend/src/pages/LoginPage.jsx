import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import BrandMark from "../components/BrandMark.jsx";
import PreviewCard from "../components/PreviewCard.jsx";

// Prefilled to match the demo experience; real accounts just overwrite them.
const DEMO_EMAIL = "alex.morgan@example.com";
const DEMO_PASSWORD = "demopassword";

export default function LoginPage() {
  const { user, loading, login, loginDemo } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from?.pathname || "/";

  const [email, setEmail] = useState(DEMO_EMAIL);
  const [password, setPassword] = useState(DEMO_PASSWORD);
  const [pending, setPending] = useState(null); // "login" | "demo" | null
  const [error, setError] = useState("");

  if (!loading && user) return <Navigate to={redirectTo} replace />;

  async function run(kind, action) {
    setError("");
    setPending(kind);
    try {
      await action();
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.message);
      setPending(null);
    }
  }

  const onSubmit = (e) => {
    e.preventDefault();
    run("login", () => login(email.trim(), password));
  };

  return (
    <main className="auth">
      <aside className="auth__hero">
        <BrandMark />

        <div className="hero">
          <p className="hero__eyebrow">Less paper. More peace of mind.</p>
          <h1 className="hero__title">
            Your money,
            <br />
            minus the mystery.
          </h1>
          <p className="hero__lead">
            Bring your receipts together. Understand your spending. Make room for what matters.
          </p>
          <PreviewCard />
        </div>

        <p className="hero__foot">Small receipts. Big clarity.</p>
      </aside>

      <section className="auth__form">
        <form className="form" onSubmit={onSubmit} noValidate>
          <h2 className="form__title">Welcome back.</h2>
          <p className="form__sub">A little more clarity starts here.</p>

          <label className="field" htmlFor="email">Email address</label>
          <input
            id="email" name="email" type="email" autoComplete="email" inputMode="email"
            value={email} onChange={(e) => setEmail(e.target.value)}
            aria-invalid={Boolean(error)} required
          />

          <label className="field" htmlFor="password">Password</label>
          <input
            id="password" name="password" type="password" autoComplete="current-password"
            value={password} onChange={(e) => setPassword(e.target.value)}
            aria-invalid={Boolean(error)}
          />

          <div className="notice" role="note">
            <strong>You’re viewing a demo</strong>
            <span>Use either button below to explore. No password needed.</span>
          </div>

          <p className="error" role="alert" aria-live="polite">{error}</p>

          <button className="btn btn--primary" type="submit" disabled={pending !== null}>
            {pending === "login" ? "Logging in…" : "Log in"}
          </button>
          <button
            className="btn btn--ghost" type="button" disabled={pending !== null}
            onClick={() => run("demo", loginDemo)}
          >
            {pending === "demo" ? "Opening demo…" : "Explore demo"}
          </button>

          <p className="form__foot">Your receipts. Your space. One simple overview.</p>
        </form>
      </section>
    </main>
  );
}
