import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CartoonLayout } from "../components/CartoonLayout.jsx";
import ReceiptReviewEditor from "../components/ReceiptReviewEditor.jsx";
import {
  analyzeReceipt,
  getSamples,
  saveReceiptToWorkspace,
} from "../api/receipts.js";
import { parseReceipts } from "../api/receiptUpload";
import "./AddReceiptForm.css";

const ACCEPT = [".txt", ".csv"];
const MAX_SIZE = 10 * 1024 * 1024; // 10 MB, khớp backend

export default function AddReceiptPage() {
  const navigate = useNavigate();
  const inputRef = useRef(null);

  const [samples, setSamples] = useState([]);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  // Chế độ Review đầy đủ từ Pipeline 7 bước (file .txt hoặc mẫu thử)
  const [reviewState, setReviewState] = useState(null);
  const [justSaved, setJustSaved] = useState(false);

  // Chế độ form đơn giản cho CSV hoặc nhập tay hoàn toàn
  const [manualMode, setManualMode] = useState(false);
  const [manualSaving, setManualSaving] = useState(false);
  const [form, setForm] = useState({
    store: "",
    date: "",
    total: "",
  });

  useEffect(() => {
    getSamples().then(setSamples).catch(() => {});
  }, []);

  const setField = (key) => (e) => setForm((cur) => ({ ...cur, [key]: e.target.value }));

  const handleLoadSample = async (sampleId) => {
    setLoading(true);
    setError("");
    setMessage("");
    setJustSaved(false);
    setManualMode(false);
    try {
      const state = await analyzeReceipt({ sample_id: sampleId, auto_save: false });
      setReviewState(state);
      setMessage("Receipt analyzed! Review details & label any Other items, then click Save.");
    } catch (err) {
      setError(err.message || "Could not analyze sample receipt.");
    } finally {
      setLoading(false);
    }
  };

  const handleFile = async (file) => {
    if (!file) return;
    const dot = file.name.lastIndexOf(".");
    const ext = dot >= 0 ? file.name.slice(dot).toLowerCase() : "";
    if (!ACCEPT.includes(ext)) {
      setError("Only .txt or .csv files are supported.");
      return;
    }
    if (file.size > MAX_SIZE) {
      setError("File is larger than 10 MB.");
      return;
    }

    setLoading(true);
    setError("");
    setMessage("");
    setJustSaved(false);

    try {
      if (ext === ".txt") {
        const rawText = await file.text();
        if (!rawText.trim()) {
          setError("File is empty.");
          return;
        }
        const state = await analyzeReceipt({
          filename: file.name,
          raw_text: rawText,
          auto_save: false,
        });
        setManualMode(false);
        setReviewState(state);
        setMessage(
          "Receipt extracted! Review & edit fields below, assign any Other items, then save."
        );
      } else {
        const data = await parseReceipts([file]);
        const r = data.receipts?.[0];
        if (!r) {
          setError(data.errors?.[0]?.message || "We could not read this CSV file.");
          return;
        }
        setReviewState(null);
        setManualMode(true);
        setForm({
          store: r.merchant ?? "",
          date: r.date ?? "",
          total: r.total != null ? String(r.total) : "",
        });
        setMessage("CSV row loaded! Review the details and click Save receipt.");
      }
    } catch (err) {
      setError(err.message || "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files?.[0]);
  };

  const onSaveManual = async () => {
    setError("");
    setMessage("");
    const cleanedStore = form.store.trim();
    const cleanedDate = form.date.trim();
    const totalNum = Number(form.total);
    if (!cleanedStore) {
      setError("Please enter a merchant / store name.");
      return;
    }
    if (cleanedDate && !/^\d{4}-\d{2}-\d{2}$/.test(cleanedDate)) {
      setError("Date must use YYYY-MM-DD format.");
      return;
    }
    if (!form.total.trim() || !Number.isFinite(totalNum) || totalNum < 0) {
      setError("Please enter a valid total amount.");
      return;
    }

    setManualSaving(true);
    try {
      const res = await saveReceiptToWorkspace({
        store: cleanedStore,
        date: cleanedDate,
        extracted_total_cents: Math.round(totalNum * 100),
      });
      if (res.saved_receipt) {
        setReviewState(res.saved_receipt);
        setManualMode(false);
      }
      setJustSaved(true);
      setMessage("Receipt saved to workspace!");
    } catch (err) {
      setError(err.message || "Could not save receipt.");
    } finally {
      setManualSaving(false);
    }
  };

  const activeStep = justSaved ? 3 : reviewState || manualMode ? 2 : 1;

  return (
    <CartoonLayout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Add new receipt</h1>
          <p className="page-subtitle">
            Upload OCR text, review &amp; edit extracted info, label Other items, then save.
          </p>
        </div>
        <button
          type="button"
          className="btn btn--cream"
          onClick={() => navigate("/receipts")}
        >
          View all receipts
        </button>
      </div>

      {/* 3-Step Progress Strip */}
      <ol className="add-steps" aria-label="Receipt upload progress">
        {[
          { num: 1, label: "1. Upload / Pick sample" },
          { num: 2, label: "2. Review, edit & label Other" },
          { num: 3, label: "3. Saved to workspace" },
        ].map((step) => (
          <li
            key={step.num}
            className={`add-step ${activeStep === step.num ? "is-active" : ""} ${
              activeStep > step.num ? "is-done" : ""
            }`}
          >
            {step.label}
          </li>
        ))}
      </ol>

      <div className={`add-layout ${reviewState ? "add-layout--reviewing" : ""}`}>
        {/* Upload & Quick Samples Card */}
        <section className="card panel add-left">
          <div
            className={`add-dropzone ${dragging ? "is-dragging" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <h2>Drag and drop your receipt</h2>
            <p>OCR .txt or .csv · Nothing is saved until you confirm</p>
            <div className="add-drop-actions">
              <button
                type="button"
                className="btn"
                disabled={loading}
                onClick={() => inputRef.current?.click()}
              >
                {loading ? "Reading..." : "Browse files"}
              </button>
              <button
                type="button"
                className="btn btn--cream"
                disabled={loading}
                onClick={() => {
                  setReviewState(null);
                  setManualMode(true);
                  setJustSaved(false);
                  setError("");
                  setMessage("");
                }}
              >
                Enter manually
              </button>
            </div>
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPT.join(",")}
              hidden
              onChange={(e) => {
                handleFile(e.target.files?.[0]);
                e.target.value = "";
              }}
            />
          </div>

          {samples.length > 0 && (
            <div className="add-samples">
              <p className="add-samples-title">Quick sample receipts:</p>
              <div className="add-samples-list">
                {samples.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    disabled={loading}
                    className={`add-sample-btn ${
                      reviewState?.record?.receipt_id === s.id ? "is-selected" : ""
                    }`}
                    onClick={() => handleLoadSample(s.id)}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            </div>
          )}

          {error && (
            <p className="add-alert add-alert--error" role="alert">
              {error}
            </p>
          )}
          {message && (
            <p className="add-alert add-alert--info" role="status">
              {message}
            </p>
          )}
        </section>

        {/* Right / Review Card */}
        <section className="card panel add-right">
          {reviewState ? (
            <>
              <ReceiptReviewEditor
                receiptState={reviewState}
                onStateChange={setReviewState}
                onLoadSample={handleLoadSample}
                onSaved={() => {
                  setJustSaved(true);
                  setMessage("Receipt saved to workspace!");
                }}
              />
              {justSaved && (
                <div className="add-saved-bar">
                  <span>Saved! Check it in All receipts or upload another one.</span>
                  <button
                    type="button"
                    className="btn btn--cream"
                    onClick={() => navigate("/receipts")}
                  >
                    Open All receipts →
                  </button>
                </div>
              )}
            </>
          ) : manualMode ? (
            <div>
              <h2 className="add-details-title">Manual / CSV Receipt Details</h2>
              <p className="add-hint">
                Fill in or edit the receipt details below, then save directly to your workspace.
              </p>

              <label className="add-label" htmlFor="manual-store">
                Merchant / Store
              </label>
              <input
                id="manual-store"
                className="add-input"
                value={form.store}
                onChange={setField("store")}
                placeholder="Whole Foods Market"
              />

              <label className="add-label" htmlFor="manual-date">
                Date (YYYY-MM-DD)
              </label>
              <input
                id="manual-date"
                className="add-input"
                value={form.date}
                onChange={setField("date")}
                placeholder="YYYY-MM-DD"
              />

              <label className="add-label" htmlFor="manual-total">
                Total Amount
              </label>
              <input
                id="manual-total"
                className="add-input"
                type="number"
                step="0.01"
                min="0"
                value={form.total}
                onChange={setField("total")}
                placeholder="0.00"
              />

              <button
                type="button"
                className="btn add-save"
                disabled={manualSaving}
                onClick={onSaveManual}
              >
                {manualSaving ? "Saving..." : "Save receipt"}
              </button>
            </div>
          ) : (
            <div className="add-placeholder">
              <h2 className="add-details-title">Review panel</h2>
              <p>
                Upload a <b>.txt</b> receipt or pick one of the quick samples on the left to:
              </p>
              <ul className="add-placeholder-list">
                <li>Inspect Guardrail decision &amp; warnings</li>
                <li>Edit extracted <b>Store</b>, <b>Date</b>, <b>Total</b>, and line items</li>
                <li>
                  Assign COICOP categories to <b>Other</b> items (auto-saved to{" "}
                  <code>learned_rules.json</code>)
                </li>
                <li>Confirm &amp; <b>Save</b> cleanly to your workspace</li>
              </ul>
            </div>
          )}
        </section>
      </div>
    </CartoonLayout>
  );
}
