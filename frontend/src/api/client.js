const BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");
const TOKEN_KEY = "sr_token";

export const UNAUTHORIZED_EVENT = "sr:unauthorized";

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

export const tokenStore = {
  get: () => {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },
  set: (t) => {
    try {
      localStorage.setItem(TOKEN_KEY, t);
    } catch {
      // Ignore storage errors (e.g. private browsing restrictions)
    }
  },
  clear: () => {
    try {
      localStorage.removeItem(TOKEN_KEY);
    } catch {
      // Ignore storage errors
    }
  },
};

function extractErrorMessage(data, status) {
  if (typeof data?.detail === "string" && data.detail.trim()) {
    return data.detail;
  }
  if (Array.isArray(data?.detail) && data.detail.length > 0) {
    const first = data.detail[0];
    if (typeof first?.msg === "string" && first.msg.trim()) {
      const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : null;
      return field ? `${field}: ${first.msg}` : first.msg;
    }
  }
  if (typeof data?.message === "string" && data.message.trim()) {
    return data.message;
  }
  if (status === 401) return "Your session has expired. Please log in again.";
  if (status === 403) return "You do not have permission to perform this action.";
  if (status === 404) return "Requested resource was not found.";
  if (status === 422) return "Invalid input data. Please check your entries and try again.";
  if (status >= 500) return "Server error occurred. Please try again shortly.";
  return "Something went wrong. Please try again.";
}

/** Fetch wrapper: JSON or FormData in, JSON out, attaches bearer token, throws ApiError. */
export async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = {};
  const isFormData = typeof FormData !== "undefined" && body instanceof FormData;
  if (body !== undefined && !isFormData) {
    headers["Content-Type"] = "application/json";
  }

  const token = tokenStore.get();
  if (auth && token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const normalizedPath = path.startsWith("/") ? path : `/${path}`;

  let res;
  try {
    res = await fetch(`${BASE}${normalizedPath}`, {
      method,
      headers,
      body: body === undefined ? undefined : isFormData ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Can't reach the server. Please check your connection and try again.", 0);
  }

  const data = res.status === 204 ? null : await res.json().catch(() => null);

  if (!res.ok) {
    if (res.status === 401 && auth) {
      tokenStore.clear();
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent(UNAUTHORIZED_EVENT));
      }
    }
    throw new ApiError(extractErrorMessage(data, res.status), res.status, data);
  }

  return data;
}
