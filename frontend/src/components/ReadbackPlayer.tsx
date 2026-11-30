/**
 * ReadbackPlayer — shows template-generated Hindi sentences, highlights the
 * currently spoken sentence, and provides Replay / Stop controls (FRONTEND.md §6).
 */

import { useEffect } from "react";
import { hi } from "../i18n/hi";
import { useVoiceStore } from "../store/voiceStore";
import { hasHindiVoice, isTtsSupported, speak, stopSpeaking } from "../voice/tts";

interface Props {
  sentences: string[];
  autoSpeak?: boolean;
}

export function ReadbackPlayer({ sentences, autoSpeak = true }: Props) {
  const { currentSentenceIndex, setCurrentSentenceIndex, setVoiceState } =
    useVoiceStore();

  const ttsAvailable = isTtsSupported() && hasHindiVoice();

  function playAll() {
    if (sentences.length === 0) return;
    setVoiceState("Speaking");
    void speak(sentences, {
      rate: 0.85,
      onSentenceStart: (idx) => setCurrentSentenceIndex(idx),
      onDone: () => {
        setCurrentSentenceIndex(-1);
        setVoiceState("Idle");
      },
    });
  }

  useEffect(() => {
    if (autoSpeak && sentences.length > 0 && isTtsSupported()) {
      playAll();
    }
    return () => {
      stopSpeaking();
    };
    // Re-speak only when the sentence list content changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sentences.join("|")]);

  return (
    <section
      aria-label={hi.review_readback_label}
      style={{
        background: "#eff6ff",
        border: "1px solid #bfdbfe",
        borderRadius: "10px",
        padding: "14px",
        marginTop: "14px",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "10px",
          gap: "8px",
        }}
      >
        <strong style={{ fontSize: "1rem", color: "#1e3a8a" }}>
          🔊 {hi.review_readback_label}
        </strong>
        <div style={{ display: "flex", gap: "8px" }}>
          <button
            type="button"
            onClick={playAll}
            style={{
              background: "#1d4ed8",
              color: "#ffffff",
              padding: "6px 12px",
              fontSize: "0.9rem",
              minHeight: "48px",
            }}
          >
            {hi.replay_btn}
          </button>
          <button
            type="button"
            onClick={() => {
              stopSpeaking();
              setCurrentSentenceIndex(-1);
              setVoiceState("Idle");
            }}
            style={{
              background: "#e5e7eb",
              color: "#111827",
              padding: "6px 12px",
              fontSize: "0.9rem",
              minHeight: "48px",
            }}
          >
            रुकें
          </button>
        </div>
      </div>

      {!ttsAvailable && (
        <p style={{ fontSize: "0.85rem", color: "#92400e", marginBottom: "8px" }}>
          आवाज़ उपलब्ध नहीं है — नीचे पढ़कर जाँचें।
        </p>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
        {sentences.map((s, idx) => {
          const active = idx === currentSentenceIndex;
          return (
            <p
              key={idx}
              style={{
                padding: "6px 8px",
                borderRadius: "6px",
                background: active ? "#fde68a" : "transparent",
                fontWeight: active ? 700 : 400,
                fontSize: "1.05rem",
                color: "#111827",
              }}
            >
              {s}
            </p>
          );
        })}
      </div>
    </section>
  );
}
