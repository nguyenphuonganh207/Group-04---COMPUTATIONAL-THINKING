import { useEffect, useState } from "react";
import ReceiptReviewEditor from "./ReceiptReviewEditor.jsx";
import "./BatchReceiptModal.css";

function ChevronLeftIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path
        d="M12.5 4.5L7 10L12.5 15.5"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ChevronRightIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path
        d="M7.5 4.5L13 10L7.5 15.5"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ArrowLeftIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path
        d="M15.5 10H4.5M4.5 10L9 5.5M4.5 10L9 14.5"
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ArrowRightIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path
        d="M4.5 10H15.5M15.5 10L11 5.5M15.5 10L11 14.5"
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function CloseIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path
        d="M5 5L15 15M15 5L5 15"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
    </svg>
  );
}

export default function BatchReceiptModal({
  items,
  activeIndex,
  onSelectIndex,
  onItemStateChange,
  onItemSaved,
  onClose,
  onLoadSample,
}) {
  const [showRawOcr, setShowRawOcr] = useState(false);
  const [saving, setSaving] = useState(false);

  const total = items?.length || 0;
  const safeIdx = Math.min(Math.max(0, activeIndex), Math.max(0, total - 1));
  const currentItem = items?.[safeIdx] || null;
  const currentState = currentItem?.state || null;
  const rec = currentState?.record || null;
  const semanticLines = currentState?.semantic_lines || [];
  const isRejected =
    (rec?.validation?.status || "") === "REJECTED" ||
    rec?.guardrail?.is_receipt === false;
  const isSaved = Boolean(currentState?.saved);
  const savedCount = (items || []).filter((it) => it?.state?.saved).length;
  const isDemoFirst =
    rec?.receipt_id === "X51005757346" || rec?.external_ref === "X51005757346";
  const hasManualLabel = (rec?.items || []).some((it) =>
    Boolean(it.manual_label || it.reported_label)
  );

  useEffect(() => {
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKeyDown = (e) => {
      if (e.key === "Escape") {
        onClose?.();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [onClose]);

  if (!currentItem || !currentState) return null;

  const formId = `brm-receipt-form-${safeIdx}`;

  return (
    <div
      className="brm-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Review and edit receipts"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) {
          onClose?.();
        }
      }}
    >
      <div className={`brm-shell ${showRawOcr ? "is-ocr-open" : ""}`}>
        {/* Top Centered Pagination Pill */}
        <div className="brm-top-pill" role="navigation" aria-label="Receipt navigation">
          <button
            type="button"
            className="brm-nav-btn"
            aria-label="Previous receipt"
            disabled={safeIdx <= 0}
            onClick={() => onSelectIndex(safeIdx - 1)}
          >
            <ArrowLeftIcon />
          </button>
          <span className="brm-nav-count">
            Receipt {safeIdx + 1}/{total}
          </span>
          <button
            type="button"
            className="brm-nav-btn"
            aria-label="Next receipt"
            disabled={safeIdx >= total - 1}
            onClick={() => onSelectIndex(safeIdx + 1)}
          >
            <ArrowRightIcon />
          </button>
        </div>

        {/* Top-Right Close Button */}
        <button
          type="button"
          className="brm-close-btn"
          aria-label="Close modal"
          onClick={onClose}
        >
          <CloseIcon />
        </button>

        {/* Main Split Body */}
        <div className="brm-body">
          {/* Left Portrait Panel: Review & Edit Receipt */}
          <div className="brm-review-pane">
            <div className="brm-review-scroll">
              <ReceiptReviewEditor
                key={rec?.receipt_id || safeIdx}
                receiptState={currentState}
                variant="modal"
                formId={formId}
                hideInlineOcr
                hideFooterActions
                onSavingChange={setSaving}
                onStateChange={(updated) => onItemStateChange?.(safeIdx, updated)}
                onSaved={(res) => onItemSaved?.(safeIdx, res)}
                onLoadSample={onLoadSample}
              />
            </div>

            {/* Middle-Right Toggle Button for Raw OCR */}
            <button
              type="button"
              className={`brm-ocr-toggle ${showRawOcr ? "is-open" : ""}`}
              aria-expanded={showRawOcr}
              aria-label={showRawOcr ? "Hide raw OCR data" : "View raw OCR data"}
              onClick={() => setShowRawOcr((v) => !v)}
            >
              {showRawOcr ? (
                <ChevronLeftIcon />
              ) : (
                <>
                  <ChevronRightIcon />
                </>
              )}
            </button>
          </div>

          {/* Right Slide-Out Panel: Raw OCR Data */}
          <aside className="brm-ocr-pane" aria-hidden={!showRawOcr}>
            <div className="brm-ocr-inner">
              <div className="brm-ocr-head">
                <h3 className="brm-ocr-title">Raw OCR Data</h3>
                <span className="brm-ocr-badge">RAW DATA</span>
              </div>

              <div className="brm-ocr-scroll">
                {semanticLines.length > 0 ? (
                  semanticLines.map((ln, idx) => (
                    <div key={idx} className="brm-ocr-line">
                      <span
                        className={`brm-reg brm-reg--${(ln.region || "BODY").toLowerCase()}`}
                      >
                        {ln.region || "BODY"}
                      </span>
                      <span className="brm-ocr-text">{ln.text}</span>
                    </div>
                  ))
                ) : (
                  <p className="brm-ocr-empty">
                    No raw OCR lines available for this receipt.
                  </p>
                )}
              </div>
            </div>
          </aside>
        </div>

        {/* Bottom Footer: Far-Right Save Button */}
        <div className="brm-footer">
          <div className="brm-footer-meta">
            {currentItem.filename && (
              <span className="brm-filename" title={currentItem.filename}>
                {currentItem.filename}
              </span>
            )}
            {total > 1 && (
              <span className="brm-saved-progress">
                {savedCount}/{total} saved
              </span>
            )}
          </div>

          <div className="brm-footer-actions">
            {!isRejected && isDemoFirst && onLoadSample && hasManualLabel && (
              <button
                type="button"
                className="btn btn--cream rv-next-demo"
                onClick={() => onLoadSample("X51007103641")}
              >
                → Test Receipt #2 (X51007103641)
              </button>
            )}
            {!isRejected && (
              <button
                type="submit"
                form={formId}
                className="btn brm-save-btn"
                disabled={saving}
              >
                {saving ? "Saving..." : isSaved ? "Save changes" : "Save receipt"}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
