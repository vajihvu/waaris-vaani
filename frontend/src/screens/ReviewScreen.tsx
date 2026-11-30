/**
 * ReviewScreen — family tree + read-back player + correction + questions + confirm (FRONTEND.md §2).
 */

import { Suspense, lazy, useState } from "react";
import { useNavigate } from "react-router-dom";
import type { CaseState, TranscriptSource } from "../api/client";
import { ApiError } from "../api/client";
import { BannerNotice } from "../components/BannerNotice";
import { OperatorTypeBox } from "../components/OperatorTypeBox";

const FamilyTree = lazy(() =>
  import("../components/FamilyTree").then((m) => ({ default: m.FamilyTree }))
);
import { QuestionCard } from "../components/QuestionCard";
import { ReadbackPlayer } from "../components/ReadbackPlayer";
import {
  useConfirmCase,
  useDeleteCase,
  usePostAnswer,
  usePostCorrection,
  usePostUndo,
} from "../hooks/useCase";
import { hi } from "../i18n/hi";
import { stopSpeaking } from "../voice/tts";

interface Props {
  caseState: CaseState;
}

export function ReviewScreen({ caseState }: Props) {
  const navigate = useNavigate();
  const postCorrection = usePostCorrection(caseState.id);
  const postAnswer = usePostAnswer(caseState.id);
  const postUndo = usePostUndo(caseState.id);
  const confirmCase = useConfirmCase(caseState.id);
  const deleteCase = useDeleteCase();

  const [showCorrectBox, setShowCorrectBox] = useState(false);
  const [ackFlagged, setAckFlagged] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [clarificationText, setClarificationText] = useState<string | null>(null);

  const openQuestion = caseState.questions[0] ?? null;
  const hasUnackedFlagged = caseState.persons.some((p) => p.flagged && !p.operator_ack);

  async function handleCorrection(text: string, source: TranscriptSource = "typed") {
    setErrorMsg(null);
    setClarificationText(null);
    stopSpeaking();
    try {
      const res = await postCorrection.mutateAsync({
        text,
        source,
        expected_version: caseState.version,
      });
      if (res.clarification) {
        setClarificationText(res.clarification.text_hi);
      } else {
        setShowCorrectBox(false);
      }
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message_hi : hi.network_error);
    }
  }

  async function handleAnswer(answer: string) {
    if (!openQuestion) return;
    setErrorMsg(null);
    try {
      await postAnswer.mutateAsync({
        question_id: openQuestion.id,
        answer,
        source: "typed",
      });
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message_hi : hi.network_error);
    }
  }

  async function handleConfirm() {
    setErrorMsg(null);
    stopSpeaking();
    try {
      await confirmCase.mutateAsync({ operator_ack_flagged: ackFlagged || !hasUnackedFlagged });
      navigate(`/case/${caseState.id}/documents`);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message_hi : hi.network_error);
    }
  }

  async function handleUndo() {
    setErrorMsg(null);
    try {
      await postUndo.mutateAsync();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message_hi : hi.network_error);
    }
  }

  async function handleDelete() {
    stopSpeaking();
    await deleteCase.mutateAsync(caseState.id);
    navigate("/");
  }

  return (
    <main
      aria-label={hi.review_title}
      style={{
        maxWidth: "560px",
        margin: "0 auto",
        padding: "20px 16px 48px",
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      }}
    >
      <h1 style={{ fontSize: "1.55rem", color: "#1d4ed8" }}>{hi.review_title}</h1>

      <Suspense fallback={<p>{hi.mic_processing}</p>}>
        <FamilyTree
          nodes={caseState.tree.nodes}
          edges={caseState.tree.edges}
          persons={caseState.persons}
        />
      </Suspense>

      <ReadbackPlayer sentences={caseState.readback.sentences_hi} />

      {openQuestion && (
        <QuestionCard
          question={openQuestion}
          disabled={postAnswer.isPending}
          onAnswer={(ans) => void handleAnswer(ans)}
        />
      )}

      {clarificationText && <BannerNotice kind="demo" text={clarificationText} />}
      {errorMsg && <BannerNotice kind="verify" text={errorMsg} />}

      {hasUnackedFlagged && (
        <label
          style={{
            display: "flex",
            alignItems: "center",
            gap: "10px",
            background: "#fef3c7",
            border: "1px solid #f59e0b",
            borderRadius: "8px",
            padding: "10px 12px",
            fontSize: "0.95rem",
            cursor: "pointer",
          }}
        >
          <input
            type="checkbox"
            checked={ackFlagged}
            onChange={(e) => setAckFlagged(e.target.checked)}
            style={{ width: "20px", height: "20px", flexShrink: 0 }}
          />
          <span>ऑपरेटर: मैंने चिह्नित व्यक्तियों की जाँच कर ली है।</span>
        </label>
      )}

      {/* Confirmation prompt + 2 big buttons */}
      <p style={{ fontSize: "1.1rem", fontWeight: 600, marginTop: "6px" }}>
        {hi.ask_correct}
      </p>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
        <button
          type="button"
          onClick={() => {
            stopSpeaking();
            setShowCorrectBox((v) => !v);
          }}
          style={{
            background: "#fef3c7",
            color: "#78350f",
            border: "2px solid #f59e0b",
            padding: "12px",
            fontWeight: 600,
          }}
        >
          {hi.btn_change}
        </button>
        <button
          type="button"
          disabled={
            confirmCase.isPending ||
            Boolean(openQuestion) ||
            (hasUnackedFlagged && !ackFlagged)
          }
          onClick={() => void handleConfirm()}
          style={{
            background: "#16a34a",
            color: "#ffffff",
            padding: "12px",
            fontWeight: 600,
          }}
        >
          {hi.btn_ok}
        </button>
      </div>

      {showCorrectBox && (
        <div style={{ marginTop: "6px" }}>
          <OperatorTypeBox
            initialOpen
            placeholder="जैसे: Nahi, Mahesh chhota hai"
            disabled={postCorrection.isPending}
            onSubmit={(t) => void handleCorrection(t, "typed")}
          />
        </div>
      )}

      <div style={{ display: "flex", gap: "10px", marginTop: "8px" }}>
        <button
          type="button"
          onClick={() => void handleUndo()}
          disabled={postUndo.isPending}
          style={{
            flex: 1,
            background: "#f3f4f6",
            color: "#1f2937",
            border: "1px solid #d1d5db",
            padding: "10px",
            fontSize: "0.95rem",
          }}
        >
          ↩ {hi.undo_btn}
        </button>
        <button
          type="button"
          onClick={() => void handleDelete()}
          disabled={deleteCase.isPending}
          style={{
            flex: 1,
            background: "#fef2f2",
            color: "#991b1b",
            border: "1px solid #fecaca",
            padding: "10px",
            fontSize: "0.95rem",
          }}
        >
          🗑 {hi.docs_delete}
        </button>
      </div>
    </main>
  );
}
