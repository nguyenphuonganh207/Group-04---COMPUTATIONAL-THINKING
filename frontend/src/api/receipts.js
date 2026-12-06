import { request } from "./client.js";

export const getSamples = () => request("/receipts/samples", { auth: false });
export const getLlmStatus = () => request("/receipts/llm-status", { auth: false });
export const getCategories = () => request("/receipts/categories");
export const getLearnedRules = () => request("/receipts/learned-rules");
export const getWorkspace = (params = {}) => {
  const qs = new URLSearchParams();
  if (params.category) qs.set("category", params.category);
  if (params.date_from) qs.set("date_from", params.date_from);
  if (params.date_to) qs.set("date_to", params.date_to);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return request(`/receipts/workspace${suffix}`);
};
export const getReceipt = (receiptId) =>
  request(`/receipts/${encodeURIComponent(receiptId)}`);
export const getReceiptPayload = (receiptId) =>
  request(`/receipts/${encodeURIComponent(receiptId)}/payload`);
export const getReceiptSnapshots = (receiptId) =>
  request(`/receipts/${encodeURIComponent(receiptId)}/snapshots`);
export const getReceiptCorrections = (receiptId) =>
  request(`/receipts/${encodeURIComponent(receiptId)}/corrections`);
export const analyzeReceipt = (payload) =>
  request("/receipts/analyze", { method: "POST", body: payload });
export const updateReceipt = (receiptId, payload) =>
  request(`/receipts/${encodeURIComponent(receiptId)}`, {
    method: "PATCH",
    body: payload,
  });
export const saveReceiptToWorkspace = (payloadOrId) => {
  const body =
    typeof payloadOrId === "string" ? { receipt_id: payloadOrId } : payloadOrId;
  return request("/receipts/save", { method: "POST", body });
};
export const deleteWorkspaceReceipt = (receiptId) =>
  request(`/receipts/workspace/${encodeURIComponent(receiptId)}`, {
    method: "DELETE",
  });
export const deleteReceiptFromWorkspace = deleteWorkspaceReceipt;
export const correctItem = (payload) =>
  request("/receipts/correct", { method: "POST", body: payload });
export const setManualLabel = (payload) =>
  request("/receipts/manual-label", {
    method: "POST",
    body: { learn: true, ...payload },
  });
export const reportWrongLabel = (payload) =>
  request("/receipts/report-label", {
    method: "POST",
    body: payload,
  });
export const getLabelReports = () => request("/receipts/label-reports");
export const exportManualLabels = () =>
  request("/receipts/manual-labels/export");
export const updateBudget = (payload) =>
  request("/receipts/budgets", { method: "POST", body: payload });
export const clearLearned = () =>
  request("/receipts/clear-learned", { method: "POST" });

function buildFallbackReceiptText(receipt) {
  const lines = [
    receipt.merchant || "Unknown Merchant",
    receipt.date ? `DATE: ${receipt.date}` : "",
    ...(Array.isArray(receipt.items) && receipt.items.length > 0
      ? receipt.items
      : [receipt.category ? `${receipt.category} ${receipt.total ?? ""}` : ""]),
    receipt.total !== undefined && receipt.total !== null
      ? `TOTAL ${receipt.currency || "RM"} ${receipt.total}`
      : "",
  ].filter(Boolean);
  return lines.join("\n");
}

/**
 * Persist a single parsed receipt from the Upload -> Review flow into Workspace.
 * Uses /receipts/save when the backend already assigned a receipt_id, otherwise
 * submits raw text via /receipts/analyze with auto_save=true.
 */
export async function saveParsedReceiptToWorkspace(receipt, rawText = "", index = 0) {
  if (receipt?.receipt_id) {
    return saveReceiptToWorkspace(receipt.receipt_id);
  }

  const isTxt = (receipt?.source_file || "").toLowerCase().endsWith(".txt");
  const textToAnalyze = isTxt && rawText?.trim() ? rawText : buildFallbackReceiptText(receipt);
  const safeBase = (receipt?.source_file || receipt?.merchant || `receipt_${index + 1}`)
    .replace(/\.[^.]+$/, "")
    .replace(/[^a-zA-Z0-9_-]+/g, "_")
    .slice(0, 48);
  const filename = isTxt && receipt?.source_file ? receipt.source_file : `${safeBase}_${index + 1}.txt`;

  return analyzeReceipt({
    filename,
    raw_text: textToAnalyze,
    auto_save: true,
  });
}

/**
 * Batch-save valid reviewed receipts into Workspace.
 * Returns { saved, failed } so callers can update per-item badges cleanly.
 */
export async function saveParsedReceiptsToWorkspace(entries) {
  const saved = [];
  const failed = [];

  for (const entry of entries) {
    try {
      const result = await saveParsedReceiptToWorkspace(
        entry.receipt,
        entry.rawText,
        entry.index
      );
      saved.push({ key: entry.key, result });
    } catch (err) {
      failed.push({
        key: entry.key,
        merchant: entry.receipt?.merchant || entry.receipt?.source_file || "Receipt",
        message: err?.message || "Failed to save receipt.",
      });
    }
  }

  return { saved, failed };
}
