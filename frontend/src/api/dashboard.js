import { request } from "./client.js";

export const getSummary = () => request("/dashboard/summary");

// Public sample numbers for the login page card.
export const getPreview = () => request("/public/preview", { auth: false });
