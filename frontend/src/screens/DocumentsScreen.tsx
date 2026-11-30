/**
 * DocumentsScreen — operator view with tabs: Heir table, Checklist, Affidavit.
 * Includes verification banner, print button, JSON export, and immediate delete.
 */

import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { AffidavitView } from "../components/AffidavitView";
import { BannerNotice } from "../components/BannerNotice";
import { ChecklistView } from "../components/ChecklistView";
import { HeirTable } from "../components/HeirTable";
import {
  useAffidavit,
  useCase,
  useChecklist,
  useConfig,
  useDeleteCase,
  useHeirs,
} from "../hooks/useCase";
import { hi } from "../i18n/hi";

type Tab = "heirs" | "checklist" | "affidavit";

export function DocumentsScreen() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [tab, setTab] = useState<Tab>("heirs");

  const { data: config } = useConfig();
  const { data: caseState, isLoading: caseLoading } = useCase(id);
  const { data: heirs } = useHeirs(id);
  const { data: checklist } = useChecklist(id);
  const { data: affidavit } = useAffidavit(id);
  const deleteCase = useDeleteCase();

  if (caseLoading) {
    return (
      <main style={{ maxWidth: "560px", margin: "40px auto", padding: "16px", textAlign: "center" }}>
        <p>{hi.mic_processing}</p>
      </main>
    );
  }

  if (!caseState || !id) {
    return (
      <main style={{ maxWidth: "460px", margin: "40px auto", padding: "16px" }}>
        <BannerNotice kind="verify" text={hi.case_not_found} />
        <button
          type="button"
          onClick={() => navigate("/")}
          style={{ width: "100%", background: "#1d4ed8", color: "#ffffff", padding: "12px" }}
        >
          शुरू से करें
        </button>
      </main>
    );
  }

  const affidavitText =
    typeof affidavit === "string"
      ? affidavit
      : (affidavit as { text?: string } | undefined)?.text ?? "";

  return (
    <main
      aria-label={hi.docs_title}
      style={{
        maxWidth: "720px",
        margin: "0 auto",
        padding: "20px 16px 48px",
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      }}
    >
      {/* Always visible on screen & print */}
      <BannerNotice kind="verify" />

      <div className="no-print">
        {config?.demo_mode && <BannerNotice kind="demo" />}
        <BannerNotice kind="retention" />
      </div>

      <h1 style={{ fontSize: "1.6rem", color: "#1d4ed8" }}>
        {hi.docs_title} — {caseState.deceased_name ?? "मृतक"}
      </h1>

      {/* Tabs */}
      <div
        role="tablist"
        aria-label={hi.docs_title}
        className="no-print"
        style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "8px" }}
      >
        {(
          [
            ["heirs", hi.docs_tab_heirs],
            ["checklist", hi.docs_tab_checklist],
            ["affidavit", hi.docs_tab_affidavit],
          ] as const
        ).map(([key, label]) => {
          const active = tab === key;
          return (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setTab(key)}
              style={{
                background: active ? "#1d4ed8" : "#f3f4f6",
                color: active ? "#ffffff" : "#111827",
                border: active ? "2px solid #1e3a8a" : "1px solid #d1d5db",
                padding: "10px 8px",
                fontSize: "0.95rem",
                fontWeight: 600,
              }}
            >
              {label}
            </button>
          );
        })}
      </div>

      {/* Screen view: active tab; Print view: show all sections */}
      {tab === "heirs" && heirs && <HeirTable heirs={heirs} />}
      {tab === "checklist" && checklist && <ChecklistView items={checklist.items} />}
      {tab === "affidavit" && <AffidavitView text={affidavitText} />}

      {/* Actions */}
      <div
        className="no-print"
        style={{ display: "flex", flexWrap: "wrap", gap: "10px", marginTop: "12px" }}
      >
        <button
          type="button"
          onClick={() => window.print()}
          style={{
            flex: 1,
            background: "#1d4ed8",
            color: "#ffffff",
            padding: "12px 16px",
            fontWeight: 600,
          }}
        >
          🖨 {hi.docs_print}
        </button>
        <a
          href={`/api/cases/${id}/export`}
          download={`waaris-${id.slice(0, 8)}.json`}
          style={{
            flex: 1,
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            minHeight: "48px",
            background: "#f3f4f6",
            color: "#111827",
            border: "1px solid #d1d5db",
            borderRadius: "8px",
            textDecoration: "none",
            fontWeight: 600,
            padding: "10px 14px",
          }}
        >
          ⬇ JSON डाउनलोड
        </a>
        <button
          type="button"
          disabled={deleteCase.isPending}
          onClick={async () => {
            await deleteCase.mutateAsync(id);
            navigate("/");
          }}
          style={{
            width: "100%",
            background: "#fef2f2",
            color: "#991b1b",
            border: "1px solid #fecaca",
            padding: "12px",
            fontWeight: 600,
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
