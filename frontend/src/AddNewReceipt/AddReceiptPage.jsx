import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CartoonLayout } from "../components/CartoonLayout.jsx";
import BatchReceiptModal from "../components/BatchReceiptModal.jsx";
import {
  analyzeReceipt,
  getLlmStatus,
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
  const [llmStatus, setLlmStatus] = useState({
    configured: false,
    default_enabled: false,
    model: "gemini-3.5-flash-lite",
  });
  const [useLlm, setUseLlm] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [loadingLabel, setLoadingLabel] = useState("Reading...");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  // Batch queue & popup modal state (supports 1 or multiple receipts)
  const [batchItems, setBatchItems] = useState([]);
  const [batchIndex, setBatchIndex] = useState(0);
  const [modalOpen, setModalOpen] = useState(false);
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
    getLlmStatus()
      .then((st) => {
        setLlmStatus(st);
        setUseLlm(Boolean(st?.default_enabled));
      })
      .catch(() => {});
  }, []);

  const setField = (key) => (e) => setForm((cur) => ({ ...cur, [key]: e.target.value }));

  const handleLoadSample = async (sampleId) => {
    setLoading(true);
    setLoadingLabel("Analyzing sample...");
    setError("");
    setMessage("");
    setJustSaved(false);
    setManualMode(false);
    try {
      const state = await analyzeReceipt({
        sample_id: sampleId,
        auto_save: false,
        use_llm: useLlm && llmStatus.configured,
      });
      setBatchItems([{ filename: `${sampleId}.txt`, state }]);
      setBatchIndex(0);
      setModalOpen(true);
      setMessage("Receipt analyzed! Review details & label any Other items, then click Save.");
    } catch (err) {
      setError(err.message || "Could not analyze sample receipt.");
    } finally {
      setLoading(false);
    }
  };

  const handleFiles = async (fileList) => {
    const files = Array.from(fileList || []);
    if (files.length === 0) return;

    const txtFiles = [];
    const csvFiles = [];
    const issues = [];

    for (const file of files) {
      const dot = file.name.lastIndexOf(".");
      const ext = dot >= 0 ? file.name.slice(dot).toLowerCase() : "";
      if (!ACCEPT.includes(ext)) {
        issues.push(`${file.name}: unsupported format (only .txt or .csv)`);
        continue;
      }
      if (file.size > MAX_SIZE) {
        issues.push(`${file.name}: larger than 10 MB`);
        continue;
      }
      if (ext === ".txt") txtFiles.push(file);
      else csvFiles.push(file);
    }

    if (txtFiles.length === 0 && csvFiles.length === 0) {
      setError(issues.join(" · ") || "Only .txt or .csv files are supported.");
      return;
    }

    setLoading(true);
    setError("");
    setMessage("");
    setJustSaved(false);

    try {
      if (txtFiles.length > 0) {
        const loaded = [];
        for (let i = 0; i < txtFiles.length; i += 1) {
          const file = txtFiles[i];
          setLoadingLabel(
            txtFiles.length > 1
              ? `Reading ${i + 1}/${txtFiles.length}...`
              : "Reading..."
          );
          const rawText = await file.text();
          if (!rawText.trim()) {
            issues.push(`${file.name}: file is empty`);
            continue;
          }
          try {
            const state = await analyzeReceipt({
              filename: file.name,
              raw_text: rawText,
              auto_save: false,
              use_llm: useLlm && llmStatus.configured,
            });
            loaded.push({ filename: file.name, state });
          } catch (err) {
            issues.push(`${file.name}: ${err.message || "could not analyze"}`);
          }
        }

        if (loaded.length > 0) {
          setManualMode(false);
          setBatchItems(loaded);
          setBatchIndex(0);
          setModalOpen(true);
          setMessage(
            loaded.length > 1
              ? `Loaded ${loaded.length} receipts! Review each receipt and click Save.`
              : "Receipt extracted! Review & edit fields, then save."
          );
        }
        if (issues.length > 0) {
          setError(issues.join(" · "));
        }
      } else if (csvFiles.length > 0) {
        setLoadingLabel("Reading CSV...");
        const data = await parseReceipts(csvFiles);
        const r = data.receipts?.[0];
        if (!r) {
          setError(data.errors?.[0]?.message || "We could not read this CSV file.");
          return;
        }
        setBatchItems([]);
        setModalOpen(false);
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
      setLoadingLabel("Reading...");
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFiles(e.dataTransfer.files);
  };

  const handleBatchStateChange = (idx, updatedState) => {
    setBatchItems((prev) =>
      prev.map((item, i) => (i === idx ? { ...item, state: updatedState } : item))
    );
  };

  const handleBatchSaved = (idx, res) => {
    setBatchItems((prev) =>
      prev.map((item, i) =>
        i === idx
          ? {
              ...item,
              state: res?.saved_receipt
                ? { ...res.saved_receipt, saved: true }
                : { ...item.state, saved: true },
            }
          : item
      )
    );
    setJustSaved(true);
    setMessage("Receipt saved to workspace!");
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
        setBatchItems([{ filename: cleanedStore, state: res.saved_receipt }]);
        setBatchIndex(0);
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

  const savedBatchCount = batchItems.filter((it) => it.state?.saved).length;
  const activeBatchState = batchItems[batchIndex]?.state || null;
  const activeStep = justSaved ? 3 : batchItems.length > 0 || manualMode ? 2 : 1;

  return (
    <CartoonLayout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Add new receipt</h1>
          <p className="page-subtitle">
            Upload one or multiple OCR receipts, review &amp; edit extracted info, then save.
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

      <div className="add-layout">
        {/* Upload & Quick Samples Card */}
        <section className="card panel add-left">
          {/* AI Hybrid <-> Offline Rule Mode Switch */}
          <div className="add-engine-bar" role="group" aria-label="Categorization and parsing engine mode">
            <div className="add-engine-info">
              <strong className="add-engine-title">
                {useLlm && llmStatus.configured
                  ? "✨ AI Hybrid Mode (ON)"
                  : "⚡ Offline Rule Mode"}
              </strong>
              <span className="add-engine-desc">
                {useLlm && llmStatus.configured
                  ? `Rule v8 + Gemini (${llmStatus.model}) for item parser & categorizer.`
                  : llmStatus.configured
                    ? "100% local Rule v8 + learned_rules.json (Graceful Degradation · opens Other dropdowns)."
                    : "No GEMINI_API_KEY configured — running 100% local Rule v8 + learned_rules.json."}
              </span>
            </div>
            <div className="add-engine-switch">
              <button
                type="button"
                className={`add-engine-btn ${
                  useLlm && llmStatus.configured ? "is-active-ai" : ""
                }`}
                disabled={!llmStatus.configured || loading}
                title={
                  llmStatus.configured
                    ? "Use Hybrid Mode (Rule v8 + Gemini AI for Item Parser & Categorizer)"
                    : "Set GEMINI_API_KEY on server to enable Gemini AI Hybrid"
                }
                onClick={() => setUseLlm(true)}
              >
                ✨ AI Hybrid
              </button>
              <button
                type="button"
                className={`add-engine-btn ${
                  !useLlm || !llmStatus.configured ? "is-active-offline" : ""
                }`}
                disabled={loading}
                title="Use 100% offline Rule v8 + learned_rules.json (test Other labeling & Graceful Degradation)"
                onClick={() => setUseLlm(false)}
              >
                ⚡ Offline Rule
              </button>
            </div>
          </div>

          <div
            className={`add-dropzone ${dragging ? "is-dragging" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <h2>Drag and drop your receipts</h2>
            <p>Drop one or multiple OCR .txt or .csv files · Nothing is saved until you confirm</p>
            <div className="add-drop-actions">
              <button
                type="button"
                className="btn"
                disabled={loading}
                onClick={() => inputRef.current?.click()}
              >
                {loading ? loadingLabel : "Browse files"}
              </button>
              <button
                type="button"
                className="btn btn--cream"
                disabled={loading}
                onClick={() => {
                  setModalOpen(false);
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
              multiple
              hidden
              onChange={(e) => {
                handleFiles(e.target.files);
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
                      activeBatchState?.record?.receipt_id === s.id ? "is-selected" : ""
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

        {/* Right / Status or Manual Form Card */}
        <section className="card panel add-right">
          {manualMode ? (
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
          ) : batchItems.length > 0 ? (
            <div className="add-placeholder">
              <h2 className="add-details-title">
                Loaded batch ({batchItems.length}{" "}
                {batchItems.length === 1 ? "receipt" : "receipts"})
              </h2>
              <p>
                Saved <b>{savedBatchCount}</b> of <b>{batchItems.length}</b> receipts. Click below
                to continue reviewing or drop more files on the left.
              </p>
              <div className="add-drop-actions" style={{ justifyContent: "flex-start", marginTop: 14 }}>
                <button
                  type="button"
                  className="btn"
                  onClick={() => setModalOpen(true)}
                >
                  Open review popup ({batchIndex + 1}/{batchItems.length})
                </button>
                <button
                  type="button"
                  className="btn btn--cream"
                  onClick={() => navigate("/receipts")}
                >
                  Open All receipts →
                </button>
              </div>
            </div>
          ) : (
            <div className="add-placeholder">
              <h2 className="add-details-title">Review panel</h2>
              <p>
                Drag &amp; drop one or multiple <b>.txt</b> receipts (or pick a quick sample on the
                left) to open the review popup:
              </p>
              <ul className="add-placeholder-list">
                <li>Step through multiple receipts with <b>Receipt 1/N</b> navigation</li>
                <li>Edit extracted <b>Store</b>, <b>Date</b>, <b>Total</b>, and line items</li>
                <li>
                  Slide out <b>View raw OCR</b> on the right to inspect tagged raw lines
                </li>
                <li>
                  Assign COICOP categories to <b>Other</b> items &amp; <b>Save</b> to your workspace
                </li>
              </ul>
            </div>
          )}
        </section>
      </div>

      {modalOpen && batchItems.length > 0 && (
        <BatchReceiptModal
          items={batchItems}
          activeIndex={batchIndex}
          onSelectIndex={setBatchIndex}
          onItemStateChange={handleBatchStateChange}
          onItemSaved={handleBatchSaved}
          onClose={() => setModalOpen(false)}
          onLoadSample={handleLoadSample}
        />
      )}
    </CartoonLayout>
  );
}
