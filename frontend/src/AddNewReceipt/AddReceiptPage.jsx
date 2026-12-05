import { useRef, useState } from "react";
import { CartoonLayout } from "../components/CartoonLayout.jsx";
import { parseReceipts } from "../api/receiptUpload";
import "./AddReceiptForm.css";

const CATEGORIES = ["Groceries", "Dining", "Transport", "Health", "Shopping", "Bills"];
const ACCEPT = [".txt", ".csv"];
const MAX_SIZE = 10 * 1024 * 1024; // 10 MB, khớp backend

export default function AddReceiptPage() {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [form, setForm] = useState({
    merchant: "",
    date: "",
    total: "",
    category: "Groceries",
  });

  const setField = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const handleFile = async (file) => {
    if (!file) return;
    const ext = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    if (!ACCEPT.includes(ext)) {
      setMessage("Only .txt or .csv files are supported.");
      return;
    }
    if (file.size > MAX_SIZE) {
      setMessage("File is larger than 10 MB.");
      return;
    }
    setLoading(true);
    setMessage("");
    try {
      const data = await parseReceipts([file]);
      const r = data.receipts?.[0];
      if (!r) {
        setMessage(data.errors?.[0]?.message || "We could not read this file.");
        return;
      }
      setForm((cur) => ({
        merchant: r.merchant ?? "",
        date: r.date ?? "",
        total: r.total != null ? String(r.total) : "",
        category: CATEGORIES.includes(r.category) ? r.category : cur.category,
      }));
      setMessage("Receipt read! Check the details, then save.");
    } catch (err) {
      setMessage(err.message || "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files?.[0]);
  };

  const onSave = () => {
    if (!form.merchant || !form.date || !form.total) {
      setMessage("Please fill in merchant, date and total.");
      return;
    }
    // TODO: nối API lưu receipt vào workspace (xem ../api/receipts.js)
    setMessage("Saved (demo): chưa nối API lưu.");
  };

  return (
    <CartoonLayout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Add new receipt</h1>
          <p className="page-subtitle">Upload a photo and we will read it for you.</p>
        </div>
      </div>

      <div className="add-grid">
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
            <h2>Drag and drop your receipt here</h2>
            <p>TXT or CSV</p>
            <button
              type="button"
              className="btn"
              disabled={loading}
              onClick={() => inputRef.current?.click()}
            >
              {loading ? "Reading..." : "Browse files"}
            </button>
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
          {message && <p className="add-message">{message}</p>}
        </section>

        <section className="card panel add-right">
          <h2 className="add-details-title">Details</h2>

          <label className="add-label">Merchant</label>
          <input className="add-input" value={form.merchant} onChange={setField("merchant")} />

          <label className="add-label">Date</label>
          <input className="add-input" value={form.date} onChange={setField("date")} placeholder="YYYY-MM-DD" />

          <label className="add-label">Total</label>
          <input className="add-input" value={form.total} onChange={setField("total")} />

          <label className="add-label">Category</label>
          <select className="add-input" value={form.category} onChange={setField("category")}>
            {CATEGORIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>

          <button type="button" className="btn add-save" onClick={onSave}>
            Save receipt
          </button>
        </section>
      </div>
    </CartoonLayout>
  );
}
