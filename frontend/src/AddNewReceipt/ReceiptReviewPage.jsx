import { useMemo, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { CartoonLayout } from "../components/CartoonLayout.jsx";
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
    <CartoonLayout>
      <div className="ar-page ar-review-page">
        <header className="ar-header">
          <div>
            <h1>Receipt review</h1>
            <p>Extraction and Guardrail results for the uploaded files.</p>
          </div>
          <button
            className="ar-btn ar-btn--outline"
            onClick={() => navigate("/receipts/new")}
          >
            Upload more
          </button>
        </header>
        {!state && (
          <p className="ar-review-empty">
            No upload results are available. Start by selecting a receipt file.
          </p>
        )}

        {guardrailResults.length > 0 && (
          <section className="ar-review-section" aria-labelledby="guardrail-title">
            <h2 id="guardrail-title">Guardrail decisions</h2>
            <ul className="ar-review-list">
              {guardrailResults.map((result, index) => (
                <li
                  className={`ar-review-result ar-review-result--${result.status.toLowerCase()}`}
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

        {receipts.length > 0 && (
          <section className="ar-review-section" aria-labelledby="extracted-title">
            <h2 id="extracted-title">Extracted receipt details</h2>
            <ul className="ar-review-list">
              {receipts.map((receipt, index) => (
                <li className="ar-review-receipt" key={`${receipt.source_file}-${index}`}>
                  <div className="ar-review-result-head">
                    <strong>{receipt.merchant}</strong>
                    <span>{receipt.source_file}</span>
                  </div>
                  <p>
                    {receipt.date} · {receipt.total} {receipt.currency}
                  </p>
                  {receipt.items?.length > 0 && (
                    <ul className="ar-review-reasons">
                      {receipt.items.map((item, itemIndex) => (
                        <li key={`${receipt.source_file}-item-${itemIndex}`}>{item}</li>
                      ))}
                    </ul>
                  )}
                  {receipt.warnings?.map((warning, warningIndex) => (
                    <p
                      className="ar-review-warning"
                      key={`${receipt.source_file}-warning-${warningIndex}`}
                    >
                      {warning}
                    </p>
                  ))}
                </li>
              ))}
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

        <footer className="ar-review-footer">
          <button
            className="ar-btn ar-btn--outline"
            onClick={() => navigate("/receipts")}
          >
            Back to receipts
          </button>
          <span>Review results are not saved to the workspace.</span>
        </footer>
      </div>
    </CartoonLayout>
  );
}
