import { request } from "./client.js";

export const getSamples = () => request("/receipts/samples", { auth: false });
export const getCategories = () => request("/receipts/categories", { auth: false });
export const getWorkspace = () => request("/receipts/workspace", { auth: false });
export const getReceipt = (receiptId) =>
  request(`/receipts/${encodeURIComponent(receiptId)}`, { auth: false });
export const analyzeReceipt = (payload) =>
  request("/receipts/analyze", { method: "POST", body: payload, auth: false });
export const updateReceipt = (receiptId, payload) =>
  request(`/receipts/${encodeURIComponent(receiptId)}`, {
    method: "PATCH",
    body: payload,
    auth: false,
  });
export const saveReceiptToWorkspace = (payloadOrId) => {
  const body =
    typeof payloadOrId === "string" ? { receipt_id: payloadOrId } : payloadOrId;
  return request("/receipts/save", { method: "POST", body, auth: false });
};
export const deleteReceiptFromWorkspace = (receiptId) =>
  request(`/receipts/workspace/${encodeURIComponent(receiptId)}`, {
    method: "DELETE",
    auth: false,
  });
export const correctItem = (payload) =>
  request("/receipts/correct", { method: "POST", body: payload, auth: false });
export const setManualLabel = (payload) =>
  request("/receipts/manual-label", {
    method: "POST",
    body: { learn: true, ...payload },
    auth: false,
  });
export const exportManualLabels = () =>
  request("/receipts/manual-labels/export", { auth: false });
export const updateBudget = (payload) =>
  request("/receipts/budgets", { method: "POST", body: payload, auth: false });
export const clearLearned = () =>
  request("/receipts/clear-learned", { method: "POST", auth: false });
