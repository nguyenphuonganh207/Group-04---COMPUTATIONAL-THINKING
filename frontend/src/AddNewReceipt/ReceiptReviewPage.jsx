import { useMemo, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  saveParsedReceiptsToWorkspace,
  saveParsedReceiptToWorkspace,
} from "../api/receipts.js";
import "./AddReceiptPage.css";
import "./ReceiptReviewPage.css";

const STATUS_LABELS = {
  ACCEPTED: "Accepted",
  REJECTED: "Rejected",
  NEEDS_REVIEW: "Needs review",
  NOT_RUN: "Not run",
};

export default function ReceiptReviewPage() {
  const navigate = useNavigate();
  const { state } = useLocation();
  const receipts = state?.receipts ?? [];
  const errors = state?.errors ?? [];
  const guardrailResults = state?.guardrail_results ?? [];
  const fileContents = state?.fileContents ?? {};

  const [savingAll, setSavingAll] = useState(false);
  const [savingKeys, setSavingKeys] = useState({});
  const [savedKeys, setSavedKeys] = useState({});
  const [saveError, setSaveError] = useState("");
  const [saveSuccess, setSaveSuccess] = useState("");

  const guardrailByFile = useMemo(() => {
    const map = {};
    guardrailResults.forEach((item) => {
      if (item?.file) map[item.file] = item;
    });
    return map;
  }, [guardrailResults]);

  const enrichedReceipts = useMemo(
    () =>
      receipts.map((receipt, index) => {
        const key = `${receipt.source_file || "receipt"}-${index}`;
        const decision = guardrailByFile[receipt.source_file];
        const status = decision?.status || "NOT_RUN";
        const isRejected = status === "REJECTED";
        return {
          key,
          index,
          receipt,
          status,
          isRejected,
          rawText: fileContents[receipt.source_file] || "",
        };
      }),
    [receipts, guardrailByFile, fileContents]
  );

  const validUnsaved = enrichedReceipts.filter(
    (entry) => !entry.isRejected && !savedKeys[entry.key]
  );
  const savedCount = Object.keys(savedKeys).length;
  const anySaving = savingAll || Object.values(savingKeys).some(Boolean);

  async function handleSaveSingle(entry) {
    if (entry.isRejected || savedKeys[entry.key] || anySaving) return;
    setSaveError("");
    setSaveSuccess("");
    setSavingKeys((prev) => ({ ...prev, [entry.key]: true }));
    try {
      await saveParsedReceiptToWorkspace(entry.receipt, entry.rawText, entry.index);
      setSavedKeys((prev) => ({ ...prev, [entry.key]: true }));
      setSaveSuccess(`Saved "${entry.receipt.merchant || entry.receipt.source_file}" to Workspace.`);
    } catch (err) {
      setSaveError(err?.message || "Could not save receipt to Workspace.");
    } finally {
      setSavingKeys((prev) => ({ ...prev, [entry.key]: false }));
    }
  }

  async function handleSaveAllValid() {
    if (validUnsaved.length === 0 || anySaving) return;
    setSaveError("");
    setSaveSuccess("");
    setSavingAll(true);
    try {
      const { saved, failed } = await saveParsedReceiptsToWorkspace(validUnsaved);
      if (saved.length > 0) {
        setSavedKeys((prev) => {
          const next = { ...prev };
          saved.forEach((item) => {
            next[item.key] = true;
          });
          return next;
        });
      }

      if (failed.length === 0 && saved.length > 0) {
        const totalSaved = savedCount + saved.length;
        navigate("/receipts", {
          replace: true,
          state: {
            notice: `Saved ${totalSaved} ${totalSaved === 1 ? "receipt" : "receipts"} to your workspace.`,
          },
        });
        return;
      }

      if (failed.length > 0) {
        const detail = failed.map((f) => `${f.merchant}: ${f.message}`).join(" • ");
        setSaveError(
          `Saved ${saved.length} receipt(s), but ${failed.length} failed (${detail}).`
        );
      }
    } finally {
      setSavingAll(false);
    }
  }

  return (
    <main className="ar-page ar-review-page">
      <nav className="ar-breadcrumb" aria-label="Breadcrumb">
        Workspace <span>/</span> Receipts <span>/</span> <b>Review results</b>
      </nav>

      <header className="ar-header">
        <div>
          <h1>Receipt review</h1>
          <p>Extraction and Guardrail results for the uploaded files.</p>
        </div>
        <button
          type="button"
          className="ar-btn ar-btn--outline"
          disabled={anySaving}
          onClick={() => navigate("/receipts/new")}
        >
          Upload more
        </button>
      </header>

      {/* Stepper */}
      <ol className="ar-stepper">
        {["Upload files", "Review receipts", "Save to workspace"].map((label, i) => {
          const isActive = (i === 1 && savedCount === 0) || (i === 2 && savedCount > 0);
          return (
            <li key={label} className={isActive ? "is-active" : ""}>
              <span className="ar-step-num">{i + 1}</span>
              <span className="ar-step-label">{label}</span>
              {i < 2 && <span className="ar-step-arrow" aria-hidden="true">→</span>}
            </li>
          );
        })}
      </ol>

      {!state && (
        <section className="ar-review-empty">
          <strong>No upload results are available.</strong>
          <p>
            This page shows results right after uploading files. Start by selecting one or more
            receipt files to review.
          </p>
          <div className="ar-review-empty-actions">
            <button
              type="button"
              className="ar-btn ar-btn--primary"
              onClick={() => navigate("/receipts/new")}
            >
              Upload receipt files
            </button>
            <button
              type="button"
              className="ar-btn ar-btn--outline"
              onClick={() => navigate("/receipts")}
            >
              Back to receipts
            </button>
          </div>
        </section>
      )}

      {saveError && (
        <p className="ar-alert" role="alert">
          {saveError}
        </p>
      )}
      {saveSuccess && (
        <p className="ar-review-success" role="status">
          {saveSuccess}
        </p>
      )}

      {guardrailResults.length > 0 && (
        <section className="ar-review-section" aria-labelledby="guardrail-title">
          <h2 id="guardrail-title">Guardrail decisions</h2>
          <ul className="ar-review-list">
            {guardrailResults.map((result, index) => (
              <li
                className={`ar-review-result ar-review-result--${(result.status || "not_run").toLowerCase()}`}
                key={`${result.file}-${index}`}
              >
                <div className="ar-review-result-head">
                  <strong>{result.file}</strong>
                  <span>{STATUS_LABELS[result.status] ?? result.status}</span>
                </div>
                <p>
                  {result.score === null || result.score === undefined
                    ? "Score unavailable"
                    : `Evidence score ${result.score}/8`}
                </p>
                {result.reasons?.length > 0 && (
                  <ul className="ar-review-reasons">
                    {result.reasons.map((reason, reasonIndex) => (
                      <li key={`${result.file}-reason-${reasonIndex}`}>{reason}</li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      {enrichedReceipts.length > 0 && (
        <section className="ar-review-section" aria-labelledby="extracted-title">
          <h2 id="extracted-title">Extracted receipt details</h2>
          <ul className="ar-review-list">
            {enrichedReceipts.map((entry) => {
              const { key, receipt, status, isRejected } = entry;
              const isSaved = Boolean(savedKeys[key]);
              const isSavingThis = Boolean(savingKeys[key]);

              return (
                <li
                  className={`ar-review-receipt ${isRejected ? "ar-review-receipt--blocked" : ""}`}
                  key={key}
                >
                  <div className="ar-review-result-head">
                    <div>
                      <strong>{receipt.merchant || "Unknown Merchant"}</strong>
                      <span className="ar-review-file-meta"> · {receipt.source_file}</span>
                    </div>
                    <div className="ar-review-item-actions">
                      <span
                        className={`ar-review-pill ar-review-pill--${status.toLowerCase()}`}
                      >
                        {STATUS_LABELS[status] ?? status}
                      </span>
                      {isRejected ? (
                        <span className="ar-review-blocked-tag">Cannot save (Rejected)</span>
                      ) : isSaved ? (
                        <span className="ar-review-saved-tag">✓ Saved</span>
                      ) : (
                        <button
                          type="button"
                          className="ar-btn ar-btn--outline ar-btn--compact"
                          disabled={anySaving}
                          onClick={() => handleSaveSingle(entry)}
                        >
                          {isSavingThis ? "Saving…" : "Save"}
                        </button>
                      )}
                    </div>
                  </div>
                  <p>
                    {receipt.date || "—"} · {receipt.total ?? "—"} {receipt.currency || ""}
                  </p>
                  {receipt.items?.length > 0 && (
                    <ul className="ar-review-reasons">
                      {receipt.items.map((item, itemIndex) => (
                        <li key={`${key}-item-${itemIndex}`}>{item}</li>
                      ))}
                    </ul>
                  )}
                  {receipt.warnings?.map((warning, warningIndex) => (
                    <p className="ar-review-warning" key={`${key}-warning-${warningIndex}`}>
                      {warning}
                    </p>
                  ))}
                </li>
              );
            })}
          </ul>
        </section>
      )}

      {errors.length > 0 && (
        <section className="ar-review-section" aria-labelledby="errors-title">
          <h2 id="errors-title">Processing issues</h2>
          <ul className="ar-review-list">
            {errors.map((error, index) => (
              <li className="ar-review-error" key={`${error.file}-${error.row ?? index}`}>
                <strong>
                  {error.file}
                  {error.row ? ` · row ${error.row}` : ""}
                </strong>
                <p>{error.message}</p>
              </li>
            ))}
          </ul>
        </section>
      )}

      {state && (
        <footer className="ar-review-footer">
          <button
            type="button"
            className="ar-btn ar-btn--outline"
            disabled={anySaving}
            onClick={() => navigate("/receipts")}
          >
            Back to receipts
          </button>

          <div className="ar-review-footer-right">
            {validUnsaved.length > 0 ? (
              <button
                type="button"
                className="ar-btn ar-btn--primary"
                disabled={anySaving}
                onClick={handleSaveAllValid}
              >
                {savingAll
                  ? "Saving to Workspace…"
                  : `Save valid receipts to Workspace (${validUnsaved.length})`}
              </button>
            ) : savedCount > 0 ? (
              <button
                type="button"
                className="ar-btn ar-btn--primary"
                onClick={() => navigate("/receipts")}
              >
                View saved receipts in Workspace →
              </button>
            ) : (
              <span>No valid receipts available to save.</span>
            )}
          </div>
        </footer>
      )}
    </main>
  );
}
