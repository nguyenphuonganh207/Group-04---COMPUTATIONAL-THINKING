import { request } from "./client.js";

export const getSamples = () => request("/receipts/samples", { auth: false });
export const getCategories = () => request("/receipts/categories", { auth: false });
export const getWorkspace = () => request("/receipts/workspace", { auth: false });
export const analyzeReceipt = (payload) =>
  request("/receipts/analyze", { method: "POST", body: payload, auth: false });
export const saveReceiptToWorkspace = (receipt_id) =>
  request("/receipts/save", { method: "POST", body: { receipt_id }, auth: false });
export const correctItem = (payload) =>
  request("/receipts/correct", { method: "POST", body: payload, auth: false });
export const setManualLabel = (payload) =>
  request("/receipts/manual-label", { method: "POST", body: payload, auth: false });
export const exportManualLabels = () =>
  request("/receipts/manual-labels/export", { auth: false });
export const updateBudget = (payload) =>
  request("/receipts/budgets", { method: "POST", body: payload, auth: false });
export const clearLearned = () =>
  request("/receipts/clear-learned", { method: "POST", auth: false });
