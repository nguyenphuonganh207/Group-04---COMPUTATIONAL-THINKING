import { useCallback, useEffect, useRef, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import * as authApi from "../api/auth.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { getGoogleClientId, loadGoogleGsiScript } from "../auth/googleGsi.js";
import BrandMark from "../components/BrandMark.jsx";
import PreviewCard from "../components/PreviewCard.jsx";

// Prefilled to match the demo experience; real accounts just overwrite them.
const DEMO_EMAIL = "alex.morgan@example.com";
const DEMO_PASSWORD = "demopassword";

function GoogleLogo() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="#4285F4"
        d="M21.8 12.2c0-.7-.1-1.4-.2-2H12v3.8h5.5c-.2 1.2-.9 2.3-2 3v2.5h3.2c1.9-1.7 3.1-4.3 3.1-7.3z"
      />
      <path
        fill="#34A853"
        d="M12 22c2.8 0 5.1-.9 6.8-2.5l-3.2-2.5c-.9.6-2.1 1-3.6 1-2.8 0-5.1-1.9-6-4.4H2.7v2.6C4.4 19.6 7.9 22 12 22z"
      />
      <path
        fill="#FBBC05"
        d="M6 13.6c-.2-.6-.4-1.3-.4-2s.1-1.4.4-2V7H2.7C2 8.4 1.6 10 1.6 11.6s.4 3.2 1.1 4.6L6 13.6z"
      />
      <path
        fill="#EA4335"
        d="M12 5.2c1.5 0 2.9.5 3.9 1.5l2.9-2.9C17.1 2.2 14.8 1.2 12 1.2 7.9 1.2 4.4 3.6 2.7 7L6 9.6c.9-2.5 3.2-4.4 6-4.4z"
      />
    </svg>
  );
}

export default function LoginPage() {
  const { user, loading, login, register, loginWithGoogle, loginDemo } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from?.pathname || "/";
  const envGoogleClientId = getGoogleClientId();

  const [googleClientId, setGoogleClientId] = useState(envGoogleClientId);
  const [providersLoading, setProvidersLoading] = useState(!envGoogleClientId);
  const [mode, setMode] = useState("login"); // "login" | "register"
  const [name, setName] = useState("");
  const [email, setEmail] = useState(DEMO_EMAIL);
  const [password, setPassword] = useState(DEMO_PASSWORD);
  const [confirmPassword, setConfirmPassword] = useState("");
  const [pending, setPending] = useState(null); // "login" | "register" | "google" | "demo" | null
  const [error, setError] = useState("");
  const [gsiReady, setGsiReady] = useState(false);
  const [gsiError, setGsiError] = useState("");

  const googleBtnRef = useRef(null);
  const pendingRef = useRef(pending);
  pendingRef.current = pending;

  const run = useCallback(
    async (kind, action) => {
      setError("");
      setPending(kind);
      try {
        await action();
        navigate(redirectTo, { replace: true });
      } catch (err) {
        setError(err?.message || "Something went wrong. Please try again.");
        setPending(null);
      }
    },
    [navigate, redirectTo]
  );

  useEffect(() => {
    if (user) return undefined;
    let cancelled = false;

    authApi
      .getAuthProviders()
      .then((data) => {
        if (cancelled) return;
        const serverClientId = (data?.google_client_id || "").trim();
        if (serverClientId) {
          setGoogleClientId(serverClientId);
        } else if (!envGoogleClientId) {
          setGoogleClientId("");
        }
      })
      .catch(() => {
        // Keep env fallback if backend providers endpoint is unreachable.
      })
      .finally(() => {
        if (!cancelled) setProvidersLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [user, envGoogleClientId]);

  useEffect(() => {
    if (!googleClientId || user) return undefined;
    let cancelled = false;

    setGsiReady(false);
    setGsiError("");

    loadGoogleGsiScript()
      .then((googleId) => {
        if (cancelled || !googleBtnRef.current) return;

        googleId.initialize({
          client_id: googleClientId,
          callback: (response) => {
            if (pendingRef.current !== null) return;
            const credential = response?.credential;
            if (!credential) {
              setError("Google Sign-In did not return a credential. Please try again.");
              return;
            }
            run("google", () => loginWithGoogle(credential));
          },
        });

        googleBtnRef.current.innerHTML = "";
        const width = Math.min(330, googleBtnRef.current.offsetWidth || 330);
        googleId.renderButton(googleBtnRef.current, {
          type: "standard",
          theme: "outline",
          size: "large",
          shape: "rectangular",
          logo_alignment: "left",
          text: mode === "register" ? "signup_with" : "signin_with",
          width,
        });
        setGsiReady(true);
      })
      .catch((err) => {
        if (!cancelled) {
          setGsiError(err?.message || "Google Sign-In is currently unavailable.");
        }
      });

    return () => {
      cancelled = true;
    };
  }, [googleClientId, mode, user, loginWithGoogle, run]);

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

          <div className="auth-divider" role="separator">
            <span>or</span>
          </div>

          <div className="google-auth">
            {googleClientId ? (
              <>
                <div
                  ref={googleBtnRef}
                  className={`google-auth__slot ${pending !== null ? "is-disabled" : ""}`}
                  aria-busy={pending === "google"}
                />
                {pending === "google" && (
                  <p className="google-auth__hint">Signing in with Google…</p>
                )}
                {!gsiReady && !gsiError && pending !== "google" && (
                  <p className="google-auth__hint">Loading Google Sign-In…</p>
                )}
                {gsiError && (
                  <p className="google-auth__hint google-auth__hint--warn" role="status">
                    {gsiError}
                  </p>
                )}
              </>
            ) : providersLoading ? (
              <p className="google-auth__hint">Checking Google Sign-In configuration…</p>
            ) : (
              <>
                <button
                  type="button"
                  className="btn btn--google"
                  disabled
                  title="Set GOOGLE_CLIENT_ID in backend/.env to enable Google Sign-In."
                >
                  <GoogleLogo />
                  <span>{isRegister ? "Sign up with Google" : "Sign in with Google"}</span>
                </button>
                <p className="google-auth__hint">
                  Google Sign-In is not configured on the server (missing <code>GOOGLE_CLIENT_ID</code>).
                </p>
              </>
            )}
          </div>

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
