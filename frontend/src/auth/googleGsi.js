const GSI_SCRIPT_SRC = "https://accounts.google.com/gsi/client";
let gsiLoadPromise = null;

/** Return trimmed Google OAuth Client ID from Vite env, or empty string if unset. */
export function getGoogleClientId() {
  return (import.meta.env.VITE_GOOGLE_CLIENT_ID || "").trim();
}

/** Lazily load the official Google Identity Services (GSI) SDK without Firebase. */
export function loadGoogleGsiScript() {
  if (typeof window === "undefined") {
    return Promise.reject(new Error("Google Sign-In is only available in the browser."));
  }
  if (window.google?.accounts?.id) {
    return Promise.resolve(window.google.accounts.id);
  }
  if (gsiLoadPromise) {
    return gsiLoadPromise;
  }

  gsiLoadPromise = new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[src="${GSI_SCRIPT_SRC}"]`);
    if (existing) {
      existing.addEventListener("load", () => {
        if (window.google?.accounts?.id) resolve(window.google.accounts.id);
        else reject(new Error("Google Identity Services failed to initialize."));
      });
      existing.addEventListener("error", () => {
        gsiLoadPromise = null;
        reject(new Error("Could not load Google Sign-In script."));
      });
      return;
    }

    const script = document.createElement("script");
    script.src = GSI_SCRIPT_SRC;
    script.async = true;
    script.defer = true;
    script.onload = () => {
      if (window.google?.accounts?.id) {
        resolve(window.google.accounts.id);
      } else {
        gsiLoadPromise = null;
        reject(new Error("Google Identity Services did not become available."));
      }
    };
    script.onerror = () => {
      gsiLoadPromise = null;
      reject(new Error("Could not load Google Sign-In. Check your network connection."));
    };
    document.head.appendChild(script);
  });

  return gsiLoadPromise;
}
