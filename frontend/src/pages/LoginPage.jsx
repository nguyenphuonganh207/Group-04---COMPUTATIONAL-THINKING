import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import BrandMark from "../components/BrandMark.jsx";
import PreviewCard from "../components/PreviewCard.jsx";

// Prefilled to match the demo experience; real accounts just overwrite them.
const DEMO_EMAIL = "alex.morgan@example.com";
const DEMO_PASSWORD = "demopassword";

export default function LoginPage() {
  const { user, loading, login, register, loginDemo } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from?.pathname || "/";

  const [mode, setMode] = useState("login"); // "login" | "register"
  const [name, setName] = useState("");
  const [email, setEmail] = useState(DEMO_EMAIL);
  const [password, setPassword] = useState(DEMO_PASSWORD);
  const [confirmPassword, setConfirmPassword] = useState("");
  const [pending, setPending] = useState(null); // "login" | "register" | "demo" | null
  const [error, setError] = useState("");

  if (!loading && user) return <Navigate to={redirectTo} replace />;

  function switchMode(nextMode) {
    if (pending !== null || nextMode === mode) return;
    setError("");
    setMode(nextMode);
    if (nextMode === "register") {
      setName("");
      setEmail("");
      setPassword("");
      setConfirmPassword("");
    } else {
      setEmail(DEMO_EMAIL);
      setPassword(DEMO_PASSWORD);
      setConfirmPassword("");
    }
  }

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
    const cleanEmail = email.trim();

    if (mode === "register") {
      const cleanName = name.trim();
      if (!cleanName) {
        setError("Please enter your full name.");
        return;
      }
      if (!cleanEmail) {
        setError("Please enter your email address.");
        return;
      }
      if (password.length < 6) {
        setError("Password must be at least 6 characters.");
        return;
      }
      if (password !== confirmPassword) {
        setError("Passwords do not match.");
        return;
      }
      run("register", () => register(cleanName, cleanEmail, password));
      return;
    }

    run("login", () => login(cleanEmail, password));
  };

  const isRegister = mode === "register";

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
        <form key={mode} className="form form--animated" onSubmit={onSubmit} noValidate>
          <h2 className="form__title">
            {isRegister ? "Create your account." : "Welcome back."}
          </h2>
          <p className="form__sub">
            {isRegister
              ? "Start organizing your receipts in seconds."
              : "A little more clarity starts here."}
          </p>

          {isRegister && (
            <>
              <label className="field" htmlFor="name">Full name</label>
              <input
                id="name"
                name="name"
                type="text"
                autoComplete="name"
                placeholder="Alex Morgan"
                value={name}
                onChange={(e) => setName(e.target.value)}
                aria-invalid={Boolean(error)}
                required
              />
            </>
          )}

          <label className="field" htmlFor="email">Email address</label>
          <input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            inputMode="email"
            placeholder={isRegister ? "you@example.com" : undefined}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            aria-invalid={Boolean(error)}
            required
          />

          <label className="field" htmlFor="password">Password</label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete={isRegister ? "new-password" : "current-password"}
            placeholder={isRegister ? "At least 6 characters" : undefined}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            aria-invalid={Boolean(error)}
            required={isRegister}
          />

          {isRegister ? (
            <>
              <label className="field" htmlFor="confirmPassword">Confirm password</label>
              <input
                id="confirmPassword"
                name="confirmPassword"
                type="password"
                autoComplete="new-password"
                placeholder="Re-enter your password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                aria-invalid={Boolean(error)}
                required
              />
            </>
          ) : (
            <div className="notice" role="note">
              <strong>You’re viewing a demo</strong>
              <span>Use either button below to explore. No password needed.</span>
            </div>
          )}

          <p className="error" role="alert" aria-live="polite">{error}</p>

          <button className="btn btn--primary" type="submit" disabled={pending !== null}>
            {isRegister
              ? pending === "register" ? "Creating account…" : "Create account"
              : pending === "login" ? "Logging in…" : "Log in"}
          </button>

          {!isRegister && (
            <button
              className="btn btn--ghost"
              type="button"
              disabled={pending !== null}
              onClick={() => run("demo", loginDemo)}
            >
              {pending === "demo" ? "Opening demo…" : "Explore demo"}
            </button>
          )}

          <p className="form__switch">
            {isRegister ? "Already have an account?" : "Don't have an account?"}{" "}
            <button
              type="button"
              className="form__link"
              disabled={pending !== null}
              onClick={() => switchMode(isRegister ? "login" : "register")}
            >
              {isRegister ? "Log in" : "Create one"}
            </button>
          </p>

          <p className="form__foot">Your receipts. Your space. One simple overview.</p>
        </form>
      </section>
    </main>
  );
}
