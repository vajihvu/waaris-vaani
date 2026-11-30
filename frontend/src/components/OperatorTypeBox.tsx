/**
 * OperatorTypeBox — always-reachable typed fallback (FR-014, FRONTEND.md §6).
 */

import { useState } from "react";
import { hi } from "../i18n/hi";

interface Props {
  initialOpen?: boolean;
  initialText?: string;
  placeholder?: string;
  submitLabel?: string;
  disabled?: boolean;
  onSubmit: (text: string) => void;
}

export function OperatorTypeBox({
  initialOpen = false,
  initialText = "",
  placeholder = hi.type_placeholder,
  submitLabel = hi.type_submit,
  disabled = false,
  onSubmit,
}: Props) {
  const [open, setOpen] = useState(initialOpen);
  const [text, setText] = useState(initialText);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed) return;
    onSubmit(trimmed);
  }

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        style={{
          background: "#f3f4f6",
          color: "#1f2937",
          border: "1px solid #d1d5db",
          padding: "10px 16px",
          width: "100%",
          fontSize: "1rem",
        }}
      >
        ⌨️ {hi.type_instead}
      </button>
    );
  }

  return (
    <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
      <label htmlFor="operator-type-input" className="sr-only">
        {hi.type_instead}
      </label>
      <textarea
        id="operator-type-input"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder={placeholder}
        rows={3}
        disabled={disabled}
        style={{
          width: "100%",
          padding: "12px",
          fontSize: "1rem",
          fontFamily: "inherit",
          borderRadius: "8px",
          border: "1px solid #9ca3af",
          resize: "vertical",
        }}
      />
      <button
        type="submit"
        disabled={disabled || !text.trim()}
        style={{
          background: "#1d4ed8",
          color: "#ffffff",
          padding: "12px 18px",
          fontWeight: 600,
        }}
      >
        {submitLabel}
      </button>
    </form>
  );
}
