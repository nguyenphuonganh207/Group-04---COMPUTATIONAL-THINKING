import { request } from "./client.js";

export const login = (email, password) =>
  request("/auth/login", { method: "POST", body: { email, password }, auth: false });

export const loginDemo = () => request("/auth/demo", { method: "POST", auth: false });

export const getMe = () => request("/auth/me");
