/**
 * MicButton — 96x96px hero push-to-toggle mic button (NFR-A2, FRONTEND.md §6).
 */

import { hi } from "../i18n/hi";
import type { VoiceState } from "../store/voiceStore";

interface Props {
  state: VoiceState;
  disabled?: boolean;
  onToggle: () => void;
}

export function MicButton({ state, disabled = false, onToggle }: Props) {
  const isListening = state === "Listening";
  const isProcessing = state === "Processing";

  const label = isListening
    ? hi.mic_listening
    : isProcessing
      ? hi.mic_processing
      : state === "Speaking"
        ? hi.mic_speaking
        : hi.mic_idle;

  const bg = isListening
    ? "#dc2626"
    : isProcessing
      ? "#d97706"
      : "#1d4ed8";

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "10px" }}>
      <button
        type="button"
        onClick={onToggle}
        disabled={disabled || isProcessing}
        aria-label={isListening ? hi.mic_aria_stop : hi.mic_aria_start}
        aria-pressed={isListening}
        style={{
          width: "96px",
          height: "96px",
          minWidth: "96px",
          minHeight: "96px",
          borderRadius: "50%",
          background: bg,
          color: "#ffffff",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          fontSize: "2rem",
          boxShadow: isListening
            ? "0 0 0 8px rgba(220, 38, 38, 0.25)"
            : "0 4px 12px rgba(29, 78, 216, 0.25)",
        }}
      >
        <span aria-hidden="true">{isListening ? "⏹" : isProcessing ? "⏳" : "🎤"}</span>
      </button>
      <span
        aria-live="polite"
        style={{ fontSize: "1.05rem", fontWeight: 600, color: "#111827" }}
      >
        {label}
      </span>
      {isListening && (
        <span style={{ fontSize: "0.85rem", color: "#6b7280" }}>
          {hi.mic_tap_to_stop}
        </span>
      )}
    </div>
  );
}
