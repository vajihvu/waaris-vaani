/**
 * CaseScreen — loads case by ID from URL, persists ID in localStorage,
 * and renders the screen matching case.status.
 */

import { useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { BannerNotice } from "../components/BannerNotice";
import { useCase } from "../hooks/useCase";
import { hi } from "../i18n/hi";
import { EscalationScreen } from "./EscalationScreen";
import { NarrateScreen } from "./NarrateScreen";
import { ReviewScreen } from "./ReviewScreen";

export function CaseScreen() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { data: caseState, isLoading, isError } = useCase(id);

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
    return <EscalationScreen caseState={caseState} />;
  }

  if (caseState.status === "CREATED" || caseState.status === "NARRATING") {
    return <NarrateScreen caseState={caseState} />;
  }

  return <ReviewScreen caseState={caseState} />;
}
