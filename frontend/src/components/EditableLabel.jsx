import { useEffect, useRef, useState } from "react";
import { setManualLabel } from "../api/receipts.js";
import "./EditableLabel.css";

export default function EditableLabel({
  receiptId,
  item,
  categories = {},
  otherCode,
  onChanged,
}) {
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const selectRef = useRef(null);

  const shown = item.display_label ?? item.predicted_label ?? item.category;
  const shownName = categories[shown] ?? shown ?? "Unknown";
  const isOther = item.predicted_label === otherCode;
  const hasManual = Boolean(item.manual_label);
  const options = Object.entries(categories).filter(([code]) => code !== otherCode);

  useEffect(() => {
    if (!editing) return;
    selectRef.current?.focus();
    try {
      selectRef.current?.showPicker?.();
    } catch {
      // Some browsers require a fresh user gesture to open a native picker.
    }
  }, [editing]);

  if (!isOther) {
    return <span className="el-badge">{shownName}</span>;
  }

  async function save(value) {
    const nextLabel = value || null;
    setEditing(false);
    if (nextLabel === (item.manual_label ?? null)) return;

    setSaving(true);
    setError("");
    try {
      const updatedReceipt = await setManualLabel({
        receipt_id: receiptId,
        item_index: item.index,
        manual_label: nextLabel,
        learn: true,
      });
      onChanged?.(updatedReceipt);
    } catch (requestError) {
      setError(requestError?.message || "Could not save this label.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <span className="el-wrap">
      <button
        type="button"
        className={`el-badge el-badge--editable ${hasManual ? "el-badge--manual" : ""}`}
        style={editing ? { visibility: "hidden" } : undefined}
        disabled={saving}
        aria-haspopup="listbox"
        aria-label={`Category: ${shownName}. Edit manual label`}
        title={error || (hasManual ? "Manually labeled & saved to learned_rules.json. Click to change or restore." : "Assign a COICOP category (auto-saved to learned_rules.json)")}
        onClick={() => setEditing(true)}
      >
        {saving ? "Saving…" : shownName}
      </button>
      {editing && (
        <select
          ref={selectRef}
          className="el-select"
          value={item.manual_label ?? ""}
          aria-label={`Choose category for ${item.name}`}
          onChange={(event) => save(event.target.value)}
          onBlur={() => setEditing(false)}
          onKeyDown={(event) => {
            if (event.key === "Escape") setEditing(false);
          }}
        >
          <option value="">
            {hasManual ? "↩ Restore predicted label" : "Choose category…"}
          </option>
          {options.map(([code, name]) => (
            <option key={code} value={code}>{`[${code}] ${name}`}</option>
          ))}
        </select>
      )}
    </span>
  );
}
