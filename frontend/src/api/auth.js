import { request } from "./client.js";

export const getAuthProviders = () => request("/auth/providers", { auth: false });

export const login = (email, password) =>
  request("/auth/login", { method: "POST", body: { email, password }, auth: false });

export const register = (name, email, password) =>
  request("/auth/register", { method: "POST", body: { name, email, password }, auth: false });

export const loginWithGoogle = (credential) =>
  request("/auth/google", { method: "POST", body: { credential }, auth: false });

export const loginDemo = () => request("/auth/demo", { method: "POST", auth: false });

export const getMe = () => request("/auth/me");
