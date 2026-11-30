/**
 * CaseScreen — loads case by ID from URL, persists ID in localStorage,
 * and renders the screen matching case.status.
 */

import { useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { BannerNotice } from "../components/BannerNotice";
import { useCase, useDeleteCase } from "../hooks/useCase";
import { hi } from "../i18n/hi";
import { NarrateScreen } from "./NarrateScreen";
import { ReviewScreen } from "./ReviewScreen";

export function CaseScreen() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { data: caseState, isLoading, isError } = useCase(id);
  const deleteCase = useDeleteCase();

  useEffect(() => {
    if (id) {
      localStorage.setItem("waaris_case_id", id);
    }
  }, [id]);

  useEffect(() => {
    if (caseState?.status === "DOCUMENTS_READY" && id) {
      navigate(`/case/${id}/documents`, { replace: true });
    }
  }, [caseState?.status, id, navigate]);

  if (isLoading) {
    return (
      <main style={{ maxWidth: "420px", margin: "40px auto", padding: "16px", textAlign: "center" }}>
        <p>{hi.mic_processing}</p>
      </main>
    );
  }

  if (isError || !caseState) {
    return (
      <main style={{ maxWidth: "420px", margin: "40px auto", padding: "16px" }}>
        <BannerNotice kind="verify" text={hi.case_not_found} />
        <button
          type="button"
          onClick={() => {
            localStorage.removeItem("waaris_case_id");
            navigate("/");
          }}
          style={{ width: "100%", background: "#1d4ed8", color: "#ffffff", padding: "12px" }}
        >
          शुरू से करें
        </button>
      </main>
    );
  }

  if (caseState.status === "ESCALATED") {
    return (
      <main style={{ maxWidth: "480px", margin: "28px auto", padding: "16px" }}>
        <BannerNotice kind="verify" text={`${hi.escalation_title}: ${hi.escalation_body}`} />
        <p style={{ marginBottom: "14px", color: "#374151" }}>
          कारण: {caseState.flags.join(", ")}
        </p>
        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
          <button
            type="button"
            onClick={() => window.print()}
            style={{ background: "#1d4ed8", color: "#ffffff", padding: "12px" }}
          >
            🖨 {hi.escalation_print}
          </button>
          <button
            type="button"
            onClick={async () => {
              await deleteCase.mutateAsync(caseState.id);
              navigate("/");
            }}
            style={{ background: "#fef2f2", color: "#991b1b", border: "1px solid #fecaca", padding: "12px" }}
          >
            🗑 {hi.docs_delete}
          </button>
        </div>
      </main>
    );
  }

  if (caseState.status === "CREATED" || caseState.status === "NARRATING") {
    return <NarrateScreen caseState={caseState} />;
  }

  return <ReviewScreen caseState={caseState} />;
}
