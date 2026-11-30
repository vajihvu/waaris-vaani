/**
 * EscalationScreen — shown for unsupported or disputed cases (FR-026, FRONTEND.md §2).
 * Includes "print what was captured" and "Meri jaankari hata do" delete button.
 */

import { useNavigate } from "react-router-dom";
import type { CaseState } from "../api/client";
import { BannerNotice } from "../components/BannerNotice";
import { useDeleteCase } from "../hooks/useCase";
import { hi } from "../i18n/hi";

interface Props {
  caseState: CaseState;
}

export function EscalationScreen({ caseState }: Props) {
  const navigate = useNavigate();
  const deleteCase = useDeleteCase();

  return (
    <main
      aria-label={hi.escalation_title}
      style={{
        maxWidth: "520px",
        margin: "24px auto",
        padding: "16px 16px 48px",
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      }}
    >
      <h1 style={{ fontSize: "1.55rem", color: "#dc2626" }}>{hi.escalation_title}</h1>

      <BannerNotice kind="verify" text={hi.escalation_body} />

      <p style={{ fontSize: "0.95rem", color: "#374151" }}>
        <strong>कारण:</strong> {caseState.flags.join(", ")}
      </p>

      {caseState.persons.length > 0 && (
        <section
          aria-label="दर्ज की गई जानकारी"
          style={{
            background: "#f9fafb",
            border: "1px solid #e5e7eb",
            borderRadius: "8px",
            padding: "12px",
          }}
        >
          <h2 style={{ fontSize: "1.05rem", marginBottom: "8px" }}>
            जो जानकारी मिली (ऑपरेटर को दिखाएँ):
          </h2>
          <ul style={{ paddingLeft: "18px", fontSize: "0.95rem" }}>
            {caseState.persons.map((p) => (
              <li key={p.local_id}>
                {p.name ?? "नाम अज्ञात"} — {p.relation_label_hi}
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="no-print" style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
        <button
          type="button"
          onClick={() => window.print()}
          style={{ background: "#1d4ed8", color: "#ffffff", padding: "12px", fontWeight: 600 }}
        >
          🖨 {hi.escalation_print}
        </button>
        <button
          type="button"
          disabled={deleteCase.isPending}
          onClick={async () => {
            await deleteCase.mutateAsync(caseState.id);
            navigate("/");
          }}
          style={{
            background: "#fef2f2",
            color: "#991b1b",
            border: "1px solid #fecaca",
            padding: "12px",
          }}
        >
          🗑 {hi.docs_delete}
        </button>
      </div>

      <p className="print-only" style={{ display: "none", marginTop: "24px", fontSize: "0.85rem" }}>
        Draft prepared with Waaris Vaani. Verify before use.
      </p>
    </main>
  );
}
