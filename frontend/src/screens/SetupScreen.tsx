/**
 * SetupScreen — step 2: choose speaker relation and enter deceased name.
 */

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import type { SpeakerRelation } from "../api/client";
import { BannerNotice } from "../components/BannerNotice";
import { ChoiceButtons } from "../components/ChoiceButtons";
import { useCreateCase } from "../hooks/useCase";
import { hi } from "../i18n/hi";
import { isSttSupported, WebSpeechSttEngine } from "../voice/stt";

export function SetupScreen() {
  const navigate = useNavigate();
  const createCase = useCreateCase();

  const [speaker, setSpeaker] = useState<SpeakerRelation | null>("patni");
  const [deceasedName, setDeceasedName] = useState("");
  const [listeningName, setListeningName] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const sttAvailable = isSttSupported();

  function handleVoiceName() {
    if (!sttAvailable || listeningName) return;
    const engine = new WebSpeechSttEngine();
    setListeningName(true);
    engine.start({
      onInterim: (t) => setDeceasedName(t),
      onFinal: (t) => {
        setDeceasedName(t.trim());
        setListeningName(false);
      },
      onError: () => setListeningName(false),
      onEnd: () => setListeningName(false),
    });
  }

  async function handleNext(e: React.FormEvent) {
    e.preventDefault();
    if (!speaker) return;
    setErrorMsg(null);
    try {
      const res = await createCase.mutateAsync({
        speaker_relation: speaker,
        deceased_name: deceasedName.trim() || "मृतक",
        consent_given: true,
      });
      localStorage.setItem("waaris_case_id", res.id);
      navigate(`/case/${res.id}`);
    } catch {
      setErrorMsg(hi.network_error);
    }
  }

  return (
    <main
      aria-label={hi.setup_title}
      style={{
        maxWidth: "420px",
        margin: "0 auto",
        padding: "24px 16px 48px",
        display: "flex",
        flexDirection: "column",
        gap: "18px",
      }}
    >
      <h1 style={{ fontSize: "1.6rem", color: "#1d4ed8" }}>{hi.setup_title}</h1>

      <ChoiceButtons value={speaker} onChange={setSpeaker} />

      <form onSubmit={handleNext} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        <label
          htmlFor="deceased-name-input"
          style={{ fontSize: "1rem", fontWeight: 600, color: "#111827" }}
        >
          {hi.setup_deceased_name}
        </label>
        <div style={{ display: "flex", gap: "8px" }}>
          <input
            id="deceased-name-input"
            type="text"
            value={deceasedName}
            onChange={(e) => setDeceasedName(e.target.value)}
            placeholder={hi.setup_deceased_placeholder}
            style={{
              flex: 1,
              padding: "12px",
              fontSize: "1rem",
              borderRadius: "8px",
              border: "1px solid #9ca3af",
            }}
          />
          {sttAvailable && (
            <button
              type="button"
              onClick={handleVoiceName}
              aria-label="मृतक का नाम बोलें"
              style={{
                background: listeningName ? "#dc2626" : "#eff6ff",
                color: listeningName ? "#ffffff" : "#1d4ed8",
                border: "1px solid #bfdbfe",
                padding: "0 14px",
              }}
            >
              🎤
            </button>
          )}
        </div>

        {errorMsg && <BannerNotice kind="verify" text={errorMsg} />}

        <button
          type="submit"
          disabled={!speaker || createCase.isPending}
          style={{
            marginTop: "6px",
            background: "#1d4ed8",
            color: "#ffffff",
            padding: "14px 20px",
            fontWeight: 600,
            width: "100%",
          }}
        >
          {createCase.isPending ? hi.mic_processing : hi.setup_next}
        </button>
      </form>
    </main>
  );
}
