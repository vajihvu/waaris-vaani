/**
 * WelcomeScreen — first screen shown to the user.
 *
 * Shows:
 * - App name and tagline
 * - Scope notice (Hindu, male deceased, no will)
 * - Consent text and button
 * - Banners derived from /api/config (demo mode, key not set)
 * - Retention notice
 *
 * Per FRONTEND.md: 18px body, 360px mobile-first, touch targets ≥48px.
 * Per REQUIREMENTS_FUNCTIONAL.md FR-003, FR-070.
 */

import { useEffect, useState } from "react";
import { hi } from "../i18n/hi";
import { BannerNotice } from "../components/BannerNotice";
import { api, type Config } from "../api/client";

interface Props {
  /** Called when the user gives consent so the parent can navigate forward. */
  onConsent: () => void;
}

export function WelcomeScreen({ onConsent }: Props) {
  const [config, setConfig] = useState<Config | null>(null);
  const [configLoading, setConfigLoading] = useState(true);
  const [consented, setConsented] = useState(false);

  useEffect(() => {
    api
      .getConfig()
      .then(setConfig)
      .catch(() => {
        // Network error on /api/config — treat as demo mode
        setConfig({
          llm_enabled: false,
          stt_server_enabled: false,
          demo_mode: true,
          retention_hours: 24,
          scope: { religion: "hindu", deceased_gender: "male", will: false },
          samples: [],
        });
      })
      .finally(() => setConfigLoading(false));
  }, []);

  function handleConsent() {
    setConsented(true);
    onConsent();
  }

  return (
    <main
      aria-label={hi.app_name}
      style={{
        maxWidth: "420px",
        margin: "0 auto",
        padding: "28px 16px 48px",
        display: "flex",
        flexDirection: "column",
        gap: "0",
      }}
    >
      {/* ---- App identity ---- */}
      <header style={{ marginBottom: "24px", textAlign: "center" }}>
        <h1
          style={{
            fontSize: "2.4rem",
            fontWeight: "700",
            color: "#1d4ed8",
            letterSpacing: "-0.5px",
            marginBottom: "6px",
          }}
        >
          {hi.welcome_title}
        </h1>
        <p
          style={{
            fontSize: "1.1rem",
            color: "#374151",
            lineHeight: "1.5",
          }}
        >
          {hi.welcome_subtitle}
        </p>
      </header>

      {/* ---- Banners from /api/config ---- */}
      {!configLoading && config?.demo_mode && <BannerNotice kind="demo" />}
      {!configLoading && config && !config.demo_mode && !config.llm_enabled && (
        <BannerNotice kind="key_not_set" />
      )}
      {!configLoading && config?.llm_enabled && (
        <BannerNotice kind="llm_active" />
      )}

      {/* ---- Scope notice ---- */}
      <BannerNotice kind="scope" />

      {/* ---- Consent card ---- */}
      <section
        aria-labelledby="consent-heading"
        style={{
          background: "#f9fafb",
          border: "1px solid #e5e7eb",
          borderRadius: "10px",
          padding: "20px",
          marginBottom: "20px",
        }}
      >
        <h2
          id="consent-heading"
          style={{
            fontSize: "1.2rem",
            fontWeight: "600",
            marginBottom: "12px",
            color: "#111827",
          }}
        >
          {hi.consent_title}
        </h2>
        <p
          style={{
            fontSize: "1rem",
            lineHeight: "1.65",
            color: "#374151",
            marginBottom: "18px",
          }}
        >
          {hi.consent_body}
        </p>
        <button
          onClick={handleConsent}
          disabled={consented}
          aria-label={consented ? hi.consent_given : hi.consent_btn}
          style={{
            width: "100%",
            padding: "14px 20px",
            background: consented ? "#6b7280" : "#1d4ed8",
            color: "#ffffff",
            border: "none",
            borderRadius: "8px",
            fontSize: "1.1rem",
            fontWeight: "600",
            cursor: consented ? "default" : "pointer",
            minHeight: "52px",
            transition: "background 0.15s ease",
          }}
        >
          {consented ? hi.consent_given : hi.consent_btn}
        </button>
      </section>

      {/* ---- Retention notice ---- */}
      <BannerNotice kind="retention" />

      {/* ---- Welcome body ---- */}
      <p
        style={{
          fontSize: "1rem",
          color: "#374151",
          lineHeight: "1.65",
          marginBottom: "24px",
        }}
      >
        {hi.welcome_body}
      </p>

      {/* ---- Legal footer ---- */}
      <footer
        style={{
          borderTop: "1px solid #e5e7eb",
          paddingTop: "16px",
          textAlign: "center",
        }}
      >
        <p style={{ fontSize: "0.85rem", color: "#6b7280" }}>
          {hi.not_legal_advice}
        </p>
      </footer>
    </main>
  );
}
