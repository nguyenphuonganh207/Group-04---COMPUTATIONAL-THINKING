import { useEffect, useMemo, useState } from "react";
import {
  reportWrongLabel,
  saveReceiptToWorkspace,
  setManualLabel,
  updateReceipt,
} from "../api/receipts.js";
import "./ReceiptReviewEditor.css";

const OTHER_CODE = "Other";

const centsToInput = (cents) =>
  cents === null || cents === undefined ? "" : (cents / 100).toFixed(2);

const inputToCents = (raw) => {
  const s = String(raw ?? "").trim();
  if (!s) return null;
  const num = Number(s);
  if (!Number.isFinite(num) || num < 0) return Number.NaN;
  return Math.round(num * 100);
};

const fmtMoney = (cents) =>
  cents === null || cents === undefined
    ? "—"
    : `$${(cents / 100).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })}`;

function methodBadge(item) {
  const m = item.method;
  const conf = Number(item.confidence || 0);
  if (m === "reported") {
    return { text: "Reported & Fixed", cls: "rv-src--reported" };
  }
  if (m === "manual") {
    return { text: "Saved to learned_rules.json", cls: "rv-src--learned" };
  }
  if (m === "learned") {
    return { text: "Learned (learned_rules.json · 0.85)", cls: "rv-src--learned" };
  }
  if (m === "learned_token") {
    return { text: "Learned OOV token (0.70)", cls: "rv-src--learned" };
  }
  if (m === "other") {
    return { text: "Other · Needs category", cls: "rv-src--other" };
  }
  if (m === "llm" || m === "llm_or_context") {
    return {
      text: `AI · Gemini (${conf.toFixed(2)}) · Check`,
      cls: "rv-src--ai",
    };
  }
  if (m === "fuzzy_or_context") {
    return {
      text: `Rule · Weak (${conf.toFixed(2)}) · Check`,
      cls: "rv-src--weak",
    };
  }
  return {
    text: `Rule (${conf.toFixed(2)})`,
    cls: "rv-src--rule",
  };
}

function rowHighlightClass(it, isOtherEditable) {
  if (isOtherEditable && !it.manual_label) return "rv-row--other";
  if (it.method === "reported") return "rv-row--reported";
  if (it.method === "llm" || it.method === "llm_or_context") return "rv-row--ai";
  if (it.method === "learned" || it.method === "learned_token") return "rv-row--learned";
  return "";
}

export default function ReceiptReviewEditor({
  receiptState,
  onStateChange,
  onSaved,
  onClose,
  onLoadSample,
  saveButtonLabel,
  variant = "default",
  formId,
  hideInlineOcr = false,
  hideFooterActions = false,
  onSavingChange,
}) {
  const isModal = variant === "modal";
  const rec = receiptState?.record;
  const coicop = receiptState?.coicop_names || {};
  const otherCode = OTHER_CODE;
  const categoriesList = useMemo(
    () => Object.entries(coicop).filter(([code]) => code !== otherCode),
    [coicop]
  );

  const [store, setStore] = useState("");
  const [date, setDate] = useState("");
  const [totalText, setTotalText] = useState("");
  const [itemDrafts, setItemDrafts] = useState([]);
  const [saving, setSaving] = useState(false);
  const [labelingIdx, setLabelingIdx] = useState(null);
  const [reportingIdx, setReportingIdx] = useState(null);
  const [reportCategory, setReportCategory] = useState("");
  const [reportReason, setReportReason] = useState("");
  const [reportLearn, setReportLearn] = useState(false);
  const [reportSubmitting, setReportSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [showLines, setShowLines] = useState(false);

  // Đồng bộ form mỗi khi nạp hóa đơn mới hoặc nhận kết quả cập nhật từ backend
  useEffect(() => {
    if (!rec) return;
    setStore(rec.store || "");
    setDate(rec.date || "");
    setTotalText(centsToInput(rec.totals?.extracted_total));
    setItemDrafts(
      (rec.items || []).map((it) => ({
        index: it.index,
        name: it.name || "",
        quantity: String(it.quantity ?? 1),
        lineTotalText: centsToInput(it.line_total),
      }))
    );
    setReportingIdx(null);
    setReportCategory("");
    setReportReason("");
    setError("");
  }, [rec?.receipt_id, rec?.store, rec?.date, rec?.totals?.extracted_total, rec?.items?.length]);

  const calculatedCents = useMemo(() => {
    const sum = itemDrafts.reduce((acc, d) => {
      const c = inputToCents(d.lineTotalText);
      return Number.isFinite(c) && c !== null ? acc + c : acc;
    }, 0);
    const tax = Number(rec?.totals?.tax || 0);
    const discount = Number(rec?.totals?.discount || 0);
    const rounding = Number(rec?.totals?.rounding || 0);
    if (itemDrafts.length === 0) {
      return rec?.totals?.calculated_total ?? 0;
    }
    const taxExcl = sum + tax - discount + rounding;
    const taxIncl = sum - discount + rounding;
    const target = inputToCents(totalText) ?? rec?.totals?.extracted_total ?? null;
    if (target !== null && Number.isFinite(target) && Math.abs(target - taxIncl) <= Math.abs(target - taxExcl)) {
      return taxIncl;
    }
    return taxExcl;
  }, [itemDrafts, rec?.totals, totalText]);

  if (!rec) return null;

  const isRejected =
    (rec.validation?.status || "") === "REJECTED" ||
    rec.guardrail?.is_receipt === false;
  const isSaved = Boolean(receiptState?.saved);
  const status = rec.validation?.status || "OK";
  const warnings = rec.validation?.warnings || [];
  const items = rec.items || [];
  const otherItems = items.filter((it) => it.predicted_label === otherCode);
  const remainingOther = items.filter(
    (it) => (it.display_label ?? it.category) === otherCode
  ).length;
  const aiItemsCount = items.filter(
    (it) => it.method === "llm" || it.method === "llm_or_context"
  ).length;
  const reportedCount = items.filter((it) => it.method === "reported").length;
  const learnedCount =
    receiptState?.learned_rules_count ??
    Object.keys(receiptState?.learned_rules || {}).length;

  const parsedTotalCents = inputToCents(totalText);
  const totalDiff =
    parsedTotalCents !== null && Number.isFinite(parsedTotalCents) && itemDrafts.length > 0
      ? parsedTotalCents - calculatedCents
      : null;

  const updateDraftItem = (index, key, value) => {
    setItemDrafts((prev) =>
      prev.map((d) => (d.index === index ? { ...d, [key]: value } : d))
    );
    setNotice("");
  };

  async function handleLabelChange(itemIndex, value) {
    const nextLabel = value || null;
    setLabelingIdx(itemIndex);
    setError("");
    setNotice("");
    try {
      const updated = await setManualLabel({
        receipt_id: rec.receipt_id,
        item_index: itemIndex,
        manual_label: nextLabel,
        learn: true,
      });
      onStateChange?.(updated);
      if (nextLabel) {
        const catTitle = coicop[nextLabel] || nextLabel;
        setNotice(
          `Assigned [${nextLabel}] ${catTitle} & saved to learned_rules.json!`
        );
      } else {
        setNotice("Restored item back to Other and updated learned_rules.json.");
      }
    } catch (err) {
      setError(err.message || "Could not update item category.");
    } finally {
      setLabelingIdx(null);
    }
  }

  function openReportForm(it) {
    if (reportingIdx === it.index) {
      setReportingIdx(null);
      setReportCategory("");
      setReportReason("");
      return;
    }
    const isAiOrWeak =
      it.method === "llm" ||
      it.method === "llm_or_context" ||
      it.method === "fuzzy_or_context";
    setReportingIdx(it.index);
    setReportCategory("");
    setReportReason(it.report_reason || "");
    setReportLearn(isAiOrWeak);
    setError("");
    setNotice("");
  }

  async function handleSubmitReport(itemIndex) {
    if (!reportCategory) {
      setError("Please select the correct COICOP category before confirming.");
      return;
    }
    setReportSubmitting(true);
    setError("");
    setNotice("");
    try {
      const updated = await reportWrongLabel({
        receipt_id: rec.receipt_id,
        item_index: itemIndex,
        new_category: reportCategory,
        reason: reportReason.trim() || null,
        learn: reportLearn,
      });
      onStateChange?.(updated);
      const catTitle = coicop[reportCategory] || reportCategory;
      setNotice(
        reportLearn
          ? `Reported wrong label → Fixed to [${reportCategory}] ${catTitle} & saved to learned_rules.json!`
          : `Reported wrong label → Fixed to [${reportCategory}] ${catTitle}!`
      );
      setReportingIdx(null);
      setReportCategory("");
      setReportReason("");
    } catch (err) {
      setError(err.message || "Could not submit wrong-label report.");
    } finally {
      setReportSubmitting(false);
    }
  }

  function renderReportBox(it, shownCode, shownName) {
    if (reportingIdx !== it.index) return null;
    return (
      <div className="rv-report-box" role="region" aria-label={`Report wrong label for ${it.name}`}>
        <div className="rv-report-head">
          <strong>⚑ Report wrong label &amp; fix</strong>
          <span className="rv-report-cur">
            Current: [{shownCode}] {shownName}
          </span>
        </div>
        <div className="rv-report-controls">
          <select
            className="rv-cat-select rv-report-select"
            aria-label={`Correct category for ${it.name}`}
            value={reportCategory}
            disabled={reportSubmitting}
            onChange={(e) => setReportCategory(e.target.value)}
          >
            <option value="">Select correct COICOP category...</option>
            {categoriesList.map(([code, name]) => (
              <option key={code} value={code} disabled={code === shownCode}>
                {`[${code}] ${name}${code === shownCode ? " (current)" : ""}`}
              </option>
            ))}
          </select>
          <input
            type="text"
            className="rv-cell-input rv-report-input"
            aria-label={`Reason for reporting ${it.name}`}
            placeholder="Reason (optional, e.g. hardware item)"
            maxLength={300}
            value={reportReason}
            disabled={reportSubmitting}
            onChange={(e) => setReportReason(e.target.value)}
          />
        </div>
        <label className="rv-report-check">
          <input
            type="checkbox"
            checked={reportLearn}
            disabled={reportSubmitting}
            onChange={(e) => setReportLearn(e.target.checked)}
          />
          <span>Also save to learned_rules.json for future receipts</span>
        </label>
        <div className="rv-report-actions">
          <button
            type="button"
            className="btn rv-report-confirm"
            disabled={reportSubmitting || !reportCategory}
            onClick={() => handleSubmitReport(it.index)}
          >
            {reportSubmitting ? "Saving fix..." : "Confirm & Fix"}
          </button>
          <button
            type="button"
            className="btn btn--cream rv-report-cancel"
            disabled={reportSubmitting}
            onClick={() => setReportingIdx(null)}
          >
            Cancel
          </button>
        </div>
      </div>
    );
  }

  function buildEditPayload() {
    const cleanedStore = store.trim();
    const cleanedDate = date.trim();
    if (cleanedDate && !/^\d{4}-\d{2}-\d{2}$/.test(cleanedDate)) {
      throw new Error("Date must use YYYY-MM-DD format (e.g. 2026-12-04).");
    }
    const extCents = inputToCents(totalText);
    if (Number.isNaN(extCents)) {
      throw new Error("Total amount must be a valid non-negative number.");
    }

    const editedItems = itemDrafts.map((d) => {
      const qty = Number(d.quantity);
      if (!Number.isFinite(qty) || qty <= 0) {
        throw new Error(`Invalid quantity on item "${d.name || d.index + 1}".`);
      }
      const lineCents = inputToCents(d.lineTotalText);
      if (lineCents === null || Number.isNaN(lineCents)) {
        throw new Error(`Invalid price on item "${d.name || d.index + 1}".`);
      }
      const trimmedName = d.name.trim();
      if (!trimmedName) {
        throw new Error(`Item #${d.index + 1} name cannot be empty.`);
      }
      return {
        index: d.index,
        name: trimmedName,
        quantity: qty,
        unit_price: Math.round(lineCents / qty),
        line_total: lineCents,
      };
    });

    return {
      store: cleanedStore,
      date: cleanedDate,
      extracted_total_cents: extCents,
      items: editedItems,
    };
  }

  async function handleSave() {
    setError("");
    setNotice("");
    let payload;
    try {
      payload = buildEditPayload();
    } catch (validationErr) {
      setError(validationErr.message);
      return;
    }

    setSaving(true);
    onSavingChange?.(true);
    try {
      if (isSaved) {
        const updated = await updateReceipt(rec.receipt_id, payload);
        onStateChange?.(updated);
        onSaved?.({ saved_receipt: updated });
        setNotice("Saved receipt changes!");
      } else {
        const res = await saveReceiptToWorkspace({
          receipt_id: rec.receipt_id,
          ...payload,
        });
        if (res.saved_receipt) {
          onStateChange?.(res.saved_receipt);
        }
        onSaved?.(res);
        setNotice("Receipt saved to workspace!");
      }
    } catch (err) {
      setError(err.message || "Could not save receipt.");
    } finally {
      setSaving(false);
      onSavingChange?.(false);
    }
  }

  const isDemoFirst =
    rec.receipt_id === "X51005757346" || rec.external_ref === "X51005757346";

  return (
    <form
      id={formId}
      className={`rv-wrap ${isModal ? "rv-wrap--modal" : ""}`}
      onSubmit={(e) => {
        e.preventDefault();
        handleSave();
      }}
    >
      {/* Header & Badges */}
      <div className="rv-head">
        <div className="rv-head-main">
          <h2 className="rv-title">Review &amp; Edit Receipt</h2>
          {isModal && <p className="rv-id-caption">{rec.receipt_id}</p>}
          <div className="rv-badges">
            {!isModal && <span className="tag-pill">{rec.receipt_id}</span>}
            <span
              className={`tag-pill ${
                isRejected ? "rv-pill--danger" : "tag-pill--green"
              }`}
            >
              Guardrail: {isRejected ? "REJECTED" : "ACCEPTED"} (
              {rec.guardrail?.score ?? 0}/8)
            </span>
            {!isRejected && (
              <span
                className={`tag-pill ${
                  status === "OK" ? "tag-pill--green" : ""
                }`}
              >
                {status === "OK" ? "Ready (OK)" : "Needs review"}
              </span>
            )}
            <span className={`tag-pill ${isSaved ? "rv-pill--blue" : "rv-pill--cream"}`}>
              {isSaved ? "Saved" : "Draft"}
            </span>
            {receiptState?.ai_mode && (
              <span
                className={`tag-pill ${
                  receiptState.ai_mode === "hybrid" ? "rv-pill--ai" : "rv-pill--cream"
                }`}
              >
                {receiptState.ai_mode === "hybrid" ? "✨ AI Hybrid" : "⚡ Offline Rule"}
              </span>
            )}
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            className="btn btn--cream rv-close-btn"
            onClick={onClose}
          >
            Close
          </button>
        )}
      </div>

      {/* Guardrail rejected callout */}
      {isRejected && (
        <div className="rv-alert rv-alert--danger" role="alert">
          <strong>Guardrail rejected this file — not a valid receipt.</strong>
          {rec.guardrail?.reasons?.length > 0 && (
            <ul className="rv-list">
              {rec.guardrail.reasons.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Warnings */}
      {!isRejected && warnings.length > 0 && (
        <div className="rv-alert rv-alert--warn">
          <strong>Please review before saving:</strong>
          <ul className="rv-list">
            {warnings.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {error && (
        <p className="rv-alert rv-alert--danger" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="rv-alert rv-alert--ok" role="status">
          {notice}
        </p>
      )}

      {/* Editable Receipt Information */}
      {!isRejected && (
        <>
          <div className="rv-fields">
            <div className="rv-field">
              <label className="add-label" htmlFor={`rv-store-${rec.receipt_id}`}>
                Merchant / Store {!store.trim() && <span className="rv-missing">Missing</span>}
              </label>
              <input
                id={`rv-store-${rec.receipt_id}`}
                className={`add-input ${!store.trim() ? "rv-input--missing" : ""}`}
                value={store}
                onChange={(e) => {
                  setStore(e.target.value);
                  setNotice("");
                }}
                placeholder="Enter store name"
              />
            </div>

            <div className="rv-field">
              <label className="add-label" htmlFor={`rv-date-${rec.receipt_id}`}>
                Date (YYYY-MM-DD){" "}
                {!date.trim() && <span className="rv-missing">Missing</span>}
                {rec.date_ambiguous && date.trim() && (
                  <span className="rv-missing">Check DD/MM</span>
                )}
              </label>
              <input
                id={`rv-date-${rec.receipt_id}`}
                className={`add-input ${!date.trim() ? "rv-input--missing" : ""}`}
                value={date}
                onChange={(e) => {
                  setDate(e.target.value);
                  setNotice("");
                }}
                placeholder="YYYY-MM-DD"
              />
            </div>

            <div className="rv-field">
              <label className="add-label" htmlFor={`rv-total-${rec.receipt_id}`}>
                Receipt Total{" "}
                {!totalText.trim() && <span className="rv-missing">Missing</span>}
              </label>
              <div className="rv-total-row">
                <input
                  id={`rv-total-${rec.receipt_id}`}
                  className={`add-input ${!totalText.trim() ? "rv-input--missing" : ""}`}
                  type="number"
                  step="0.01"
                  min="0"
                  value={totalText}
                  onChange={(e) => {
                    setTotalText(e.target.value);
                    setNotice("");
                  }}
                  placeholder="0.00"
                />
                {itemDrafts.length > 0 && (totalDiff === null || Math.abs(totalDiff) > 1) && (
                  <button
                    type="button"
                    className="btn btn--cream rv-sync-btn"
                    title="Fill total from sum of items"
                    onClick={() => setTotalText(centsToInput(calculatedCents))}
                  >
                    Use {fmtMoney(calculatedCents)}
                  </button>
                )}
              </div>
              {itemDrafts.length > 0 && (
                <small className="rv-total-hint">
                  Items total: <b>{fmtMoney(calculatedCents)}</b>
                  {totalDiff !== null && Math.abs(totalDiff) <= 1 && (
                    <span className="rv-match-ok"> · Matches!</span>
                  )}
                  {totalDiff !== null && Math.abs(totalDiff) > 1 && (
                    <span className="rv-match-diff">
                      {" "}
                      · Diff {fmtMoney(Math.abs(totalDiff))}
                    </span>
                  )}
                </small>
              )}
            </div>
          </div>

          {/* Items & Other-only Category Learning Section */}
          <div className="rv-items-head">
            <div>
              <h3 className="rv-subtitle">
                {isModal ? `Items (${items.length})` : `Items & COICOP Categorization (${items.length})`}
              </h3>
              {!isModal && (
                <p className="rv-hint">
                  Items predicted as <b>Other</b> open directly to label &amp; save to{" "}
                  <code>learned_rules.json</code>. For Rule/AI labels, click{" "}
                  <b>⚑ Report wrong</b> to flag and fix.
                </p>
              )}
            </div>
            <div className="rv-badges">
              <span
                className={`tag-pill ${
                  remainingOther === 0 ? "tag-pill--green" : ""
                }`}
              >
                {remainingOther === 0
                  ? "0 Other left"
                  : `${remainingOther} Other to label`}
              </span>
              {aiItemsCount > 0 && (
                <span className="tag-pill rv-pill--ai">
                  {aiItemsCount} AI-assigned · Review
                </span>
              )}
              {reportedCount > 0 && (
                <span className="tag-pill rv-pill--reported">
                  {reportedCount} Reported &amp; fixed
                </span>
              )}
              {!isModal && (
                <span className="tag-pill rv-pill--purple">
                  learned_rules.json: {learnedCount}{" "}
                  {learnedCount === 1 ? "rule" : "rules"}
                </span>
              )}
            </div>
          </div>

          {items.length === 0 ? (
            <p className="rv-empty">
              No line items extracted for this receipt. You can still edit store,
              date &amp; total above and save.
            </p>
          ) : isModal ? (
            <div className="rv-modal-items">
              {items.map((it) => {
                const draft =
                  itemDrafts.find((d) => d.index === it.index) || {
                    name: it.name,
                    quantity: String(it.quantity ?? 1),
                    lineTotalText: centsToInput(it.line_total),
                  };
                const isOtherEditable = it.predicted_label === otherCode;
                const shownCode = it.display_label ?? it.category;
                const shownName = coicop[shownCode] || shownCode || "Other";
                const src = methodBadge(it);

                return (
                  <div
                    key={it.index}
                    className={`rv-modal-item ${rowHighlightClass(it, isOtherEditable)}`}
                  >
                    <div className="rv-modal-item-top">
                      <input
                        className="rv-cell-input rv-modal-name"
                        aria-label={`Item ${it.index + 1} name`}
                        value={draft.name}
                        onChange={(e) =>
                          updateDraftItem(it.index, "name", e.target.value)
                        }
                      />
                      <input
                        className="rv-cell-input rv-cell-num rv-modal-qty"
                        aria-label={`Item ${it.index + 1} quantity`}
                        type="number"
                        min="0.01"
                        step="any"
                        title="Quantity"
                        value={draft.quantity}
                        onChange={(e) =>
                          updateDraftItem(it.index, "quantity", e.target.value)
                        }
                      />
                      <input
                        className="rv-cell-input rv-cell-num rv-modal-amt"
                        aria-label={`Item ${it.index + 1} amount`}
                        type="number"
                        min="0"
                        step="0.01"
                        title="Amount"
                        value={draft.lineTotalText}
                        onChange={(e) =>
                          updateDraftItem(
                            it.index,
                            "lineTotalText",
                            e.target.value
                          )
                        }
                      />
                    </div>
                    <div className="rv-modal-item-cat">
                      {isOtherEditable ? (
                        <select
                          className={`rv-cat-select ${
                            it.manual_label
                              ? "rv-cat-select--done"
                              : "rv-cat-select--other"
                          }`}
                          aria-label={`Category for ${it.name}`}
                          value={it.manual_label ?? ""}
                          disabled={labelingIdx === it.index}
                          onChange={(e) =>
                            handleLabelChange(it.index, e.target.value)
                          }
                        >
                          <option value="">
                            {it.manual_label
                              ? "↩ Restore Other"
                              : "⚠ Other — Choose COICOP..."}
                          </option>
                          {categoriesList.map(([code, name]) => (
                            <option key={code} value={code}>
                              {`[${code}] ${name}`}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <span className="rv-cat-pill">
                          [{shownCode}] {shownName}
                        </span>
                      )}
                      <div className="rv-src-row">
                        <span className={`rv-src ${src.cls}`}>{src.text}</span>
                        {!isOtherEditable && (
                          <button
                            type="button"
                            className={`rv-report-btn ${
                              reportingIdx === it.index ? "rv-report-btn--active" : ""
                            }`}
                            onClick={() => openReportForm(it)}
                          >
                            {reportingIdx === it.index
                              ? "Close"
                              : it.method === "reported"
                                ? "✎ Edit fix"
                                : "⚑ Report wrong"}
                          </button>
                        )}
                      </div>
                    </div>
                    {!isOtherEditable && renderReportBox(it, shownCode, shownName)}
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="table-wrap rv-table-wrap">
              <table className="cartoon-table rv-table">
                <thead>
                  <tr>
                    <th>Item name</th>
                    <th className="rv-col-qty">Qty</th>
                    <th className="rv-col-amt">Amount</th>
                    <th className="rv-col-cat">Category &amp; Source</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((it) => {
                    const draft =
                      itemDrafts.find((d) => d.index === it.index) || {
                        name: it.name,
                        quantity: String(it.quantity ?? 1),
                        lineTotalText: centsToInput(it.line_total),
                      };
                    const isOtherEditable = it.predicted_label === otherCode;
                    const shownCode = it.display_label ?? it.category;
                    const shownName = coicop[shownCode] || shownCode || "Other";
                    const src = methodBadge(it);

                    return (
                      <tr
                        key={it.index}
                        className={rowHighlightClass(it, isOtherEditable)}
                      >
                        <td>
                          <input
                            className="rv-cell-input"
                            aria-label={`Item ${it.index + 1} name`}
                            value={draft.name}
                            onChange={(e) =>
                              updateDraftItem(it.index, "name", e.target.value)
                            }
                          />
                        </td>
                        <td>
                          <input
                            className="rv-cell-input rv-cell-num"
                            aria-label={`Item ${it.index + 1} quantity`}
                            type="number"
                            min="0.01"
                            step="any"
                            value={draft.quantity}
                            onChange={(e) =>
                              updateDraftItem(it.index, "quantity", e.target.value)
                            }
                          />
                        </td>
                        <td>
                          <input
                            className="rv-cell-input rv-cell-num"
                            aria-label={`Item ${it.index + 1} amount`}
                            type="number"
                            min="0"
                            step="0.01"
                            value={draft.lineTotalText}
                            onChange={(e) =>
                              updateDraftItem(
                                it.index,
                                "lineTotalText",
                                e.target.value
                              )
                            }
                          />
                        </td>
                        <td>
                          {isOtherEditable ? (
                            <div className="rv-cat-edit">
                              <select
                                className={`rv-cat-select ${
                                  it.manual_label
                                    ? "rv-cat-select--done"
                                    : "rv-cat-select--other"
                                }`}
                                aria-label={`Category for ${it.name}`}
                                value={it.manual_label ?? ""}
                                disabled={labelingIdx === it.index}
                                onChange={(e) =>
                                  handleLabelChange(it.index, e.target.value)
                                }
                              >
                                <option value="">
                                  {it.manual_label
                                    ? "↩ Restore Other"
                                    : "⚠ Other — Choose COICOP..."}
                                </option>
                                {categoriesList.map(([code, name]) => (
                                  <option key={code} value={code}>
                                    {`[${code}] ${name}`}
                                  </option>
                                ))}
                              </select>
                              <span className={`rv-src ${src.cls}`}>{src.text}</span>
                            </div>
                          ) : (
                            <div className="rv-cat-locked">
                              <span className="rv-cat-pill">
                                [{shownCode}] {shownName}
                              </span>
                              <div className="rv-src-row">
                                <span className={`rv-src ${src.cls}`}>{src.text}</span>
                                <button
                                  type="button"
                                  className={`rv-report-btn ${
                                    reportingIdx === it.index ? "rv-report-btn--active" : ""
                                  }`}
                                  onClick={() => openReportForm(it)}
                                >
                                  {reportingIdx === it.index
                                    ? "Close"
                                    : it.method === "reported"
                                      ? "✎ Edit fix"
                                      : "⚑ Report wrong"}
                                </button>
                              </div>
                              {renderReportBox(it, shownCode, shownName)}
                            </div>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {/* Optional OCR Lines Preview */}
          {!hideInlineOcr && receiptState?.semantic_lines?.length > 0 && (
            <div className="rv-ocr-toggle">
              <button
                type="button"
                className="btn btn--cream rv-mini-btn"
                onClick={() => setShowLines((v) => !v)}
              >
                {showLines
                  ? "Hide raw OCR lines"
                  : `View raw OCR lines (${receiptState.semantic_lines.length})`}
              </button>
              {showLines && (
                <div className="rv-ocr-box">
                  {receiptState.semantic_lines.map((ln, idx) => (
                    <div key={idx} className="rv-ocr-line">
                      <span className={`rv-reg rv-reg--${(ln.region || "BODY").toLowerCase()}`}>
                        {ln.region}
                      </span>
                      <span>{ln.text}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Save & Cross-receipt Demo Actions */}
          {!hideFooterActions && (
            <div className="rv-actions">
              <button
                type="submit"
                className="btn"
                disabled={saving}
              >
                {saving
                  ? "Saving..."
                  : saveButtonLabel || (isSaved ? "Save changes" : "Save receipt")}
              </button>

              {isDemoFirst &&
                onLoadSample &&
                items.some((it) => Boolean(it.manual_label || it.reported_label)) && (
                  <button
                    type="button"
                    className="btn btn--cream rv-next-demo"
                    onClick={() => onLoadSample("X51007103641")}
                  >
                    → Test Receipt #2 (X51007103641) to verify learned_rules.json
                  </button>
                )}
            </div>
          )}
        </>
      )}
    </form>
  );
}
