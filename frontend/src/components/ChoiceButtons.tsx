/**
 * ChoiceButtons — 3 large speaker-relation buttons (Patni / Beta-Beti / Anya).
 */

import type { SpeakerRelation } from "../api/client";
import { hi } from "../i18n/hi";

interface Props {
  value: SpeakerRelation | null;
  onChange: (val: SpeakerRelation) => void;
}

const OPTIONS: Array<{ value: SpeakerRelation; label: string; icon: string }> = [
  { value: "patni", label: hi.setup_speaker_patni, icon: "👩" },
  { value: "beta_beti", label: hi.setup_speaker_beta_beti, icon: "🧑" },
  { value: "anya", label: hi.setup_speaker_anya, icon: "👥" },
];

export function ChoiceButtons({ value, onChange }: Props) {
  return (
    <div
      role="radiogroup"
      aria-label={hi.setup_title}
      style={{ display: "flex", flexDirection: "column", gap: "10px" }}
    >
      {OPTIONS.map((opt) => {
        const selected = value === opt.value;
        return (
          <button
            key={opt.value}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(opt.value)}
            style={{
              display: "flex",
              alignItems: "center",
              gap: "12px",
              padding: "14px 18px",
              minHeight: "54px",
              background: selected ? "#1d4ed8" : "#f9fafb",
              color: selected ? "#ffffff" : "#111827",
              border: selected ? "2px solid #1e3a8a" : "1px solid #d1d5db",
              borderRadius: "10px",
              fontSize: "1.1rem",
              fontWeight: 600,
              textAlign: "left",
            }}
          >
            <span aria-hidden="true">{opt.icon}</span>
            <span>{opt.label}</span>
          </button>
        );
      })}
    </div>
  );
}
