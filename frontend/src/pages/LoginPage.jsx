import { useCallback, useEffect, useRef, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import * as authApi from "../api/auth.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { getGoogleClientId, loadGoogleGsiScript } from "../auth/googleGsi.js";
import piggyImg from "../assets/piggy.svg";
import "./LoginPage.css";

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
        const width = Math.min(360, googleBtnRef.current.offsetWidth || 360);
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
    <main className="cartoon-auth">
      <div className="cartoon-auth__wrap">
        <div className="cartoon-auth__brand">
          <span className="cartoon-auth__brand-ring" aria-hidden="true" />
          <span>Smart Receipt</span>
        </div>

        <div className="cartoon-auth__grid">
          <section className="cartoon-auth__hero" aria-label="Smart Receipt introduction">
            <h1 className="cartoon-auth__title">
              Your money,
              <br />
              minus the mystery.
            </h1>
            <p className="cartoon-auth__lead">Snap a receipt, see where it all went.</p>

            <div className="cartoon-auth__stat">
              <p className="cartoon-auth__stat-label">LEFT TO SPEND</p>
              <p className="cartoon-auth__stat-value">$741.40</p>
            </div>

            <img
              className="cartoon-auth__piggy"
              src={piggyImg}
              alt="Piggy bank illustration"
            />
          </section>

          <section className="cartoon-auth__card">
            <form key={mode} onSubmit={onSubmit} noValidate>
              <h2 className="cartoon-auth__card-title">
                {isRegister ? "Create account." : "Welcome back."}
              </h2>
              <p className="cartoon-auth__card-sub">
                {isRegister
                  ? "Start tracking your receipts in seconds."
                  : "Log in to your Smart Receipt account."}
              </p>

              {isRegister && (
                <div className="cartoon-auth__field">
                  <label className="cartoon-auth__label" htmlFor="name">
                    Full name
                  </label>
                  <input
                    id="name"
                    name="name"
                    type="text"
                    className="cartoon-auth__input"
                    autoComplete="name"
                    placeholder="Alex Morgan"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    aria-invalid={Boolean(error)}
                    required
                  />
                </div>
              )}

              <div className="cartoon-auth__field">
                <label className="cartoon-auth__label" htmlFor="email">
                  Email
                </label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  className="cartoon-auth__input"
                  autoComplete="email"
                  inputMode="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  aria-invalid={Boolean(error)}
                  required
                />
              </div>

              <div className="cartoon-auth__field">
                <label className="cartoon-auth__label" htmlFor="password">
                  Password
                </label>
                <input
                  id="password"
                  name="password"
                  type="password"
                  className="cartoon-auth__input"
                  autoComplete={isRegister ? "new-password" : "current-password"}
                  placeholder={isRegister ? "At least 6 characters" : "••••••••"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  aria-invalid={Boolean(error)}
                  required={isRegister}
                />
              </div>

              {isRegister && (
                <div className="cartoon-auth__field">
                  <label className="cartoon-auth__label" htmlFor="confirmPassword">
                    Confirm password
                  </label>
                  <input
                    id="confirmPassword"
                    name="confirmPassword"
                    type="password"
                    className="cartoon-auth__input"
                    autoComplete="new-password"
                    placeholder="Re-enter your password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    aria-invalid={Boolean(error)}
                    required
                  />
                </div>
              )}

              {error && (
                <p className="cartoon-auth__error" role="alert" aria-live="polite">
                  {error}
                </p>
              )}

              <button
                className="cartoon-auth__submit"
                type="submit"
                disabled={pending !== null}
              >
                {isRegister
                  ? pending === "register"
                    ? "Creating account…"
                    : "Create account"
                  : pending === "login"
                    ? "Logging in…"
                    : "Log in"}
              </button>

              <p className="cartoon-auth__switch">
                {isRegister ? "Already have an account? " : "New here? "}
                <button
                  type="button"
                  className="cartoon-auth__switch-btn"
                  disabled={pending !== null}
                  onClick={() => switchMode(isRegister ? "login" : "register")}
                >
                  {isRegister ? "Log in" : "Create an account"}
                </button>
              </p>

              <div className="cartoon-auth__divider" role="separator">
                <span>or</span>
              </div>

              <div className="cartoon-auth__extras">
                {googleClientId ? (
                  <>
                    <div
                      ref={googleBtnRef}
                      className={`cartoon-auth__google-slot ${pending !== null ? "is-disabled" : ""}`}
                      aria-busy={pending === "google"}
                    />
                    {pending === "google" && (
                      <p className="cartoon-auth__hint">Signing in with Google…</p>
                    )}
                    {!gsiReady && !gsiError && pending !== "google" && (
                      <p className="cartoon-auth__hint">Loading Google Sign-In…</p>
                    )}
                    {gsiError && (
                      <p className="cartoon-auth__hint cartoon-auth__hint--warn" role="status">
                        {gsiError}
                      </p>
                    )}
                  </>
                ) : providersLoading ? (
                  <p className="cartoon-auth__hint">Checking Google Sign-In…</p>
                ) : (
                  <button
                    type="button"
                    className="cartoon-auth__google-fallback"
                    disabled
                    title="Set GOOGLE_CLIENT_ID in backend/.env to enable Google Sign-In."
                  >
                    <GoogleLogo />
                    <span>{isRegister ? "Sign up with Google" : "Sign in with Google"}</span>
                  </button>
                )}

                {!isRegister && (
                  <button
                    type="button"
                    className="cartoon-auth__demo-btn"
                    disabled={pending !== null}
                    onClick={() => run("demo", loginDemo)}
                  >
                    {pending === "demo" ? "Opening demo…" : "Explore demo"}
                  </button>
                )}
              </div>
            </form>
          </section>
        </div>
      </div>

      <div className="cartoon-auth__footer-strip" aria-hidden="true" />
    </main>
  );
}
