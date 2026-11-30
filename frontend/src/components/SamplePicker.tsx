/**
 * SamplePicker — one-tap demo narrations loaded from /api/config (FR-015).
 */

import type { SampleItem } from "../api/client";
import { hi } from "../i18n/hi";

interface Props {
  samples: SampleItem[];
  disabled?: boolean;
  onSelect: (sample: SampleItem) => void;
}

export function SamplePicker({ samples, disabled = false, onSelect }: Props) {
  if (samples.length === 0) return null;

  return (
    <section
      aria-label={hi.sample_picker_title}
      style={{
        marginTop: "16px",
        padding: "14px",
        background: "#f9fafb",
        border: "1px solid #e5e7eb",
        borderRadius: "10px",
      }}
    >
      <p style={{ fontSize: "0.95rem", fontWeight: 600, marginBottom: "10px", color: "#374151" }}>
        🎧 {hi.sample_picker_title}
      </p>
      <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
        {samples.map((s, idx) => (
          <button
            key={s.id}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(s)}
            style={{
              textAlign: "left",
              padding: "10px 14px",
              background: "#ffffff",
              border: "1px solid #d1d5db",
              color: "#111827",
              fontSize: "0.95rem",
              borderRadius: "8px",
            }}
          >
            <strong>नमूना {idx + 1}</strong> ({s.deceased}) —{" "}
            <span style={{ color: "#4b5563" }}>{s.text.slice(0, 52)}…</span>
          </button>
        ))}
      </div>
    </section>
  );
}
