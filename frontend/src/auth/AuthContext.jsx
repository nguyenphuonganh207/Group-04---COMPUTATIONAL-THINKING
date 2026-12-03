import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import * as authApi from "../api/auth.js";
import { tokenStore, UNAUTHORIZED_EVENT } from "../api/client.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // True while we check a stored token on first load.
  const [loading, setLoading] = useState(() => Boolean(tokenStore.get()));

  useEffect(() => {
    const handleUnauthorized = () => {
      tokenStore.clear();
      setUser(null);
      setLoading(false);
    };
    window.addEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, handleUnauthorized);
  }, []);

  useEffect(() => {
    if (!tokenStore.get()) return;
    authApi
      .getMe()
      .then(setUser)
      .catch(() => {
        tokenStore.clear();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const accept = useCallback((res) => {
    tokenStore.set(res.access_token);
    setUser(res.user);
    return res.user;
  }, []);

  const login = useCallback((email, password) => authApi.login(email, password).then(accept), [accept]);
  const register = useCallback(
    (name, email, password) => authApi.register(name, email, password).then(accept),
    [accept]
  );
  const loginWithGoogle = useCallback(
    (credential) => authApi.loginWithGoogle(credential).then(accept),
    [accept]
  );
  const loginDemo = useCallback(() => authApi.loginDemo().then(accept), [accept]);
  const logout = useCallback(() => {
    tokenStore.clear();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, register, loginWithGoogle, loginDemo, logout }),
    [user, loading, login, register, loginWithGoogle, loginDemo, logout]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
