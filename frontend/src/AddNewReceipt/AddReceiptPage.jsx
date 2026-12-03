import { useCallback, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { parseReceipts } from "../api/receiptUpload";
import "./AddReceiptPage.css";

/* ---------- Cấu hình ---------- */
const MAX_FILES = 20;
const MAX_SIZE = 10 * 1024 * 1024; // 10 MB — phải khớp backend (receipts/router.py)
const ACCEPT = [".txt", ".csv"];

const CSV_TEMPLATE =
  "merchant,date,total,category,currency,notes\n" +
  "Whole Foods Market,2026-11-18,86.42,Groceries,USD,Weekly shopping\n";

/* ---------- Icons (inline SVG, không cần thư viện) ---------- */
const Icon = ({ children, size = 16, ...rest }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
    {...rest}
  >
    {children}
  </svg>
);
const UploadIcon = (p) => (
  <Icon {...p}>
    <path d="M12 16V4M7 9l5-5 5 5M4 20h16" />
  </Icon>
);
const ArrowLeft = (p) => (
  <Icon {...p}>
    <path d="M19 12H5M11 6l-6 6 6 6" />
  </Icon>
);
const ArrowRight = (p) => (
  <Icon {...p}>
    <path d="M5 12h14M13 6l6 6-6 6" />
  </Icon>
);
const CheckIcon = (p) => (
  <Icon {...p}>
    <path d="M5 12l5 5 9-10" />
  </Icon>
);
const CloseIcon = (p) => (
  <Icon {...p}>
    <path d="M6 6l12 12M18 6L6 18" />
  </Icon>
);
const FileIcon = (p) => (
  <Icon {...p}>
    <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" />
    <path d="M14 3v5h5M9 13h6M9 17h6" />
  </Icon>
);
const LockIcon = (p) => (
  <Icon {...p}>
    <rect x="5" y="11" width="14" height="9" rx="2" />
    <path d="M8 11V8a4 4 0 0 1 8 0v3" />
  </Icon>
);
const DownloadIcon = (p) => (
  <Icon {...p}>
    <path d="M12 4v12M7 11l5 5 5-5M4 20h16" />
  </Icon>
);

/* ---------- Helpers ---------- */
const formatSize = (bytes) =>
  bytes < 1024 * 1024
    ? `${(bytes / 1024).toFixed(1)} KB`
    : `${(bytes / 1024 / 1024).toFixed(1)} MB`;

const getExt = (name) => name.slice(name.lastIndexOf(".")).toLowerCase();

/** Đọc file ở client để đếm số hóa đơn + kiểm tra nhanh định dạng. */
async function inspectFile(file) {
  const ext = getExt(file.name);
  if (!ACCEPT.includes(ext)) {
    return { status: "error", error: "Only .txt or .csv files", receipts: 0 };
  }
  if (file.size > MAX_SIZE) {
    return { status: "error", error: "File is larger than 10 MB", receipts: 0 };
  }
  const text = await file.text();
  const lines = text.split(/\r?\n/).filter((l) => l.trim());
  if (lines.length === 0) {
    return { status: "error", error: "File is empty", receipts: 0 };
  }
  if (ext === ".csv") {
    const header = lines[0].toLowerCase().split(",").map((h) => h.trim());
    const missing = ["merchant", "date", "total"].filter((c) => !header.includes(c));
    if (missing.length) {
      return {
        status: "error",
        error: `Missing columns: ${missing.join(", ")}`,
        receipts: 0,
      };
    }
    return { status: "ready", receipts: lines.length - 1 };
  }
  return { status: "ready", receipts: 1 };
}

let idCounter = 0;

/* ---------- Page ---------- */
export default function AddReceiptPage() {
  const navigate = useNavigate();
  const onBack = () => navigate("/receipts");
  const onCancel = () => navigate("/receipts");
  // TODO: khi làm bước 2 (Review), thêm <Route path="/receipts/new/review" ...> trong App.jsx.
  // Dữ liệu đã parse được chuyển qua location.state.
  const onNext = (data) => navigate("/receipts/new/review", { state: data });

  const [files, setFiles] = useState([]);
  const [dragging, setDragging] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const inputRef = useRef(null);

  const addFiles = useCallback(
    async (fileList) => {
      const incoming = Array.from(fileList);
      const room = MAX_FILES - files.length;
      if (incoming.length > room) {
        setMessage(`You can upload up to ${MAX_FILES} files at a time.`);
      } else {
        setMessage("");
      }
      const accepted = incoming.slice(0, Math.max(room, 0));
      const entries = await Promise.all(
        accepted.map(async (file) => ({
          id: ++idCounter,
          file,
          name: file.name,
          size: file.size,
          ext: getExt(file.name),
          ...(await inspectFile(file)),
        }))
      );
      setFiles((prev) => [...prev, ...entries]);
    },
    [files.length]
  );

  const removeFile = (id) => setFiles((prev) => prev.filter((f) => f.id !== id));

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    if (e.dataTransfer.files?.length) addFiles(e.dataTransfer.files);
  };

  const onBrowse = (e) => {
    if (e.target.files?.length) addFiles(e.target.files);
    e.target.value = ""; // cho phép chọn lại cùng file
  };

  const readyFiles = useMemo(() => files.filter((f) => f.status === "ready"), [files]);
  const totalReceipts = readyFiles.reduce((sum, f) => sum + f.receipts, 0);

  const downloadTemplate = () => {
    const blob = new Blob([CSV_TEMPLATE], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "receipts-template.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleReview = async () => {
    if (!totalReceipts || submitting) return;
    setSubmitting(true);
    setMessage("");
    try {
      const fileEntries = await Promise.all(
        readyFiles.map(async (f) => [f.name, await f.file.text()])
      );
      const fileContents = Object.fromEntries(fileEntries);
      const data = await parseReceipts(readyFiles.map((f) => f.file));
      onNext({ ...data, fileContents }); // { receipts, errors, guardrail_results, fileContents }
    } catch (err) {
      setMessage(err.message || "Something went wrong. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="ar-page">
      {/* Breadcrumb */}
      <nav className="ar-breadcrumb" aria-label="Breadcrumb">
        Workspace <span>/</span> Receipts <span>/</span> <b>Add new receipt</b>
      </nav>

      {/* Header */}
      <header className="ar-header">
        <div>
          <h1>Add new receipt</h1>
          <p>Less typing, more clarity. Bring your receipts in as text or CSV files.</p>
        </div>
        <button className="ar-btn ar-btn--outline" onClick={onBack}>
          <ArrowLeft /> Back to receipts
        </button>
      </header>

      {/* Stepper */}
      <ol className="ar-stepper">
        {["Upload files", "Review receipts", "Save to workspace"].map((label, i) => (
          <li key={label} className={i === 0 ? "is-active" : ""}>
            <span className="ar-step-num">{i + 1}</span>
            <span className="ar-step-label">{label}</span>
            {i < 2 && <ArrowRight className="ar-step-arrow" size={14} />}
          </li>
        ))}
      </ol>

      <div className="ar-grid">
        {/* ---------- Cột trái: Upload ---------- */}
        <section className="ar-card">
          <div className="ar-card-head">
            <h2>Upload your files</h2>
            <span className="ar-muted">TXT &amp; CSV</span>
          </div>

          <div
            className={`ar-dropzone ${dragging ? "is-dragging" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <div className="ar-drop-icon">
              <UploadIcon size={20} />
            </div>
            <strong>Drag and drop your receipts here</strong>
            <small>.txt or .csv · Up to 10 MB per file · 20 files at a time</small>
            <button
              type="button"
              className="ar-btn ar-btn--primary"
              onClick={() => inputRef.current?.click()}
            >
              <UploadIcon size={14} /> Browse files
            </button>
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPT.join(",")}
              multiple
              hidden
              onChange={onBrowse}
            />
          </div>

          {message && <p className="ar-alert">{message}</p>}

          {files.length > 0 && (
            <>
              <div className="ar-card-head ar-selected-head">
                <h3>Selected files</h3>
                <span className="ar-muted">
                  {files.length} {files.length === 1 ? "file" : "files"} · {totalReceipts}{" "}
                  {totalReceipts === 1 ? "receipt" : "receipts"} detected
                </span>
              </div>

              <ul className="ar-files">
                {files.map((f) => (
                  <li key={f.id} className={`ar-file ${f.status === "error" ? "is-error" : ""}`}>
                    <div className={`ar-file-icon ar-file-icon--${f.ext.slice(1)}`}>
                      <FileIcon size={14} />
                      <span>{f.ext.slice(1).toUpperCase()}</span>
                    </div>
                    <div className="ar-file-info">
                      <b>{f.name}</b>
                      <small>
                        {formatSize(f.size)}
                        {f.status === "ready"
                          ? ` · ${f.receipts} ${f.receipts === 1 ? "receipt" : "receipts"}`
                          : ` · ${f.error}`}
                      </small>
                    </div>
                    {f.status === "ready" ? (
                      <span className="ar-ready">
                        <CheckIcon size={13} /> Ready
                      </span>
                    ) : (
                      <span className="ar-failed">Error</span>
                    )}
                    <button
                      className="ar-icon-btn"
                      onClick={() => removeFile(f.id)}
                      aria-label={`Remove ${f.name}`}
                    >
                      <CloseIcon size={14} />
                    </button>
                  </li>
                ))}
              </ul>
            </>
          )}

          <p className="ar-privacy">
            <LockIcon size={11} /> Your files stay private. Nothing is saved until you confirm.
          </p>
        </section>

        {/* ---------- Cột phải ---------- */}
        <aside className="ar-side">
          <section className="ar-card">
            <h2>A little help with your files</h2>
            <div className="ar-help">
              <span className="ar-tag ar-tag--txt">TXT</span>
              <div>
                <b>Text receipts</b>
                <p>One receipt per file. Include the merchant, date, items and total.</p>
              </div>
            </div>
            <div className="ar-help">
              <span className="ar-tag ar-tag--csv">CSV</span>
              <div>
                <b>Multiple receipts</b>
                <p>One receipt per row, with column headers on the first line.</p>
              </div>
            </div>
          </section>

          <section className="ar-card">
            <h2>Start with our CSV template</h2>
            <p className="ar-small">
              Required: merchant, date, total
              <br />
              Optional: category, currency, notes
            </p>
            <pre className="ar-code">
              <span>merchant,date,total</span>
              {"\n"}Whole Foods Market,2026-11-18,86.42
            </pre>
            <p className="ar-small ar-muted">
              Use YYYY-MM-DD dates and numbers without currency symbols.
            </p>
            <button className="ar-btn ar-btn--outline" onClick={downloadTemplate}>
              <DownloadIcon size={14} /> Download CSV template
            </button>
          </section>

          <section className="ar-control">
            <b>You're always in control.</b>
            <p>Review detected details, fix anything that looks off, then save your receipts.</p>
          </section>
        </aside>
      </div>

      {/* ---------- Footer actions ---------- */}
      <footer className="ar-footer">
        <div>
          <b>
            {totalReceipts} {totalReceipts === 1 ? "receipt" : "receipts"} ready to review
          </b>
          <small>
            From {readyFiles.length} {readyFiles.length === 1 ? "file" : "files"} · You can edit
            details in the next step.
          </small>
        </div>
        <div className="ar-footer-actions">
          <button className="ar-btn ar-btn--outline" onClick={onCancel}>
            Cancel
          </button>
          <button
            className="ar-btn ar-btn--primary"
            disabled={!totalReceipts || submitting}
            onClick={handleReview}
          >
            <ArrowRight size={14} />
            {submitting ? "Processing..." : `Review ${totalReceipts} receipts`}
          </button>
        </div>
      </footer>
    </div>
  );
}
