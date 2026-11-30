/**
 * BannerNotice — coloured information strip.
 *
 * Uses distinct colours AND icons so colour is never the only signal (NFR-A3).
 * Always has role="status" and aria-live for screen readers (FRONTEND.md §9).
 */

import { hi } from "../i18n/hi";

export type BannerKind =
  | "demo"
  | "key_not_set"
  | "scope"
  | "verify"
  | "retention"
  | "llm_active"
  | "browser_stt";

interface Props {
  kind: BannerKind;
  /** Override the default text for this kind. */
  text?: string;
}

interface Style {
  bg: string;
  border: string;
  color: string;
  icon: string;
}

const STYLES: Record<BannerKind, Style> = {
  demo: {
    bg: "#fef3c7",
    border: "#f59e0b",
    color: "#78350f",
    icon: "⚠️",
  },
  key_not_set: {
    bg: "#fef3c7",
    border: "#f59e0b",
    color: "#78350f",
    icon: "🔑",
  },
  scope: {
    bg: "#eff6ff",
    border: "#3b82f6",
    color: "#1e3a8a",
    icon: "ℹ️",
  },
  verify: {
    bg: "#fff7ed",
    border: "#ef4444",
    color: "#7f1d1d",
    icon: "⚠️",
  },
  retention: {
    bg: "#f0fdf4",
    border: "#22c55e",
    color: "#14532d",
    icon: "🕐",
  },
  llm_active: {
    bg: "#f0f9ff",
    border: "#0ea5e9",
    color: "#0c4a6e",
    icon: "🤖",
  },
  browser_stt: {
    bg: "#fafafa",
    border: "#a3a3a3",
    color: "#404040",
    icon: "🎤",
  },
};

const DEFAULTS: Record<BannerKind, string> = {
  demo: hi.demo_mode_banner,
  key_not_set: hi.key_not_set,
  scope: hi.scope_note,
  verify: hi.verify_banner,
  retention: hi.retention_notice,
  llm_active: hi.llm_active_banner,
  browser_stt: hi.browser_stt_notice,
};

export function BannerNotice({ kind, text }: Props) {
  const s = STYLES[kind];
  const message = text ?? DEFAULTS[kind];

  return (
    <div
      role="status"
      aria-live="polite"
      style={{
        display: "flex",
        gap: "10px",
        alignItems: "flex-start",
        background: s.bg,
        borderLeft: `4px solid ${s.border}`,
        borderRadius: "0 6px 6px 0",
        padding: "10px 14px",
        marginBottom: "12px",
        fontSize: "0.9rem",
        lineHeight: "1.55",
        color: s.color,
      }}
    >
      <span aria-hidden="true" style={{ flexShrink: 0, fontSize: "1rem" }}>
        {s.icon}
      </span>
      <span>{message}</span>
    </div>
  );
}
