/**
 * NarrateScreen — free voice narration + typed fallback + sample picker (FRONTEND.md §2).
 */

import { useEffect, useMemo, useRef, useState } from "react";
import { api, ApiError, type CaseState, type SampleItem, type TranscriptSource } from "../api/client";
import { BannerNotice } from "../components/BannerNotice";
import { LiveTranscript } from "../components/LiveTranscript";
import { MicButton } from "../components/MicButton";
import { OperatorTypeBox } from "../components/OperatorTypeBox";
import { SamplePicker } from "../components/SamplePicker";
import { useConfig, usePostTranscript } from "../hooks/useCase";
import { hi } from "../i18n/hi";
import { useVoiceStore } from "../store/voiceStore";
import { isSttSupported, WebSpeechSttEngine } from "../voice/stt";
import { stopSpeaking } from "../voice/tts";

interface Props {
  caseState: CaseState;
}

const HINT_CHIPS = [
  "बेटों के नाम",
  "बेटी की शादी कहाँ हुई",
  "माँ अभी हैं?",
];

export function NarrateScreen({ caseState }: Props) {
  const { data: config } = useConfig();
  const postTranscript = usePostTranscript(caseState.id);
  const {
    voiceState,
    interimTranscript,
    finalTranscript,
    errorMessage,
    failedAttempts,
    setVoiceState,
    setInterimTranscript,
    setFinalTranscript,
    setSttSupported,
    setError,
    incrementFailedAttempts,
    resetFailedAttempts,
    resetTranscript,
  } = useVoiceStore();

  const sttRef = useRef<WebSpeechSttEngine | null>(null);
  const [sttSupported] = useState(() => isSttSupported());

  useEffect(() => {
    setSttSupported(sttSupported);
    resetTranscript();
    return () => {
      sttRef.current?.stop();
    };
  }, [setSttSupported, resetTranscript, sttSupported]);

  const samples = useMemo(() => config?.samples ?? [], [config]);

  async function submitText(
    text: string,
    source: TranscriptSource,
    confidence?: number
  ) {
    setVoiceState("Processing");
    setError(null);
    try {
      const res = await postTranscript.mutateAsync({
        text,
        source,
        stt_confidence: confidence,
      });
      if (res.notice === "AUDIO_UNCLEAR") {
        incrementFailedAttempts();
        setError(hi.unclear);
      } else {
        resetFailedAttempts();
        setVoiceState("Idle");
      }
    } catch (err) {
      incrementFailedAttempts();
      if (err instanceof ApiError) {
        setError(err.message_hi);
      } else {
        setError(hi.network_error);
      }
    }
  }

  function handleMicToggle() {
    if (voiceState === "Listening") {
      sttRef.current?.stop();
      setVoiceState("Processing");
      return;
    }
    stopSpeaking();
    const engine = new WebSpeechSttEngine();
    sttRef.current = engine;
    setError(null);
    setInterimTranscript("");
    setVoiceState("Listening");

    engine.start({
      onInterim: (t) => setInterimTranscript(t),
      onFinal: (t, conf) => {
        setFinalTranscript(t);
        setInterimTranscript("");
        void submitText(t, "browser_stt", conf);
      },
      onError: (code) => {
        incrementFailedAttempts();
        if (code === "not-allowed") {
          setError(hi.mic_permission_denied);
        } else if (code === "unsupported") {
          setError(hi.browser_no_stt);
        } else {
          setError(hi.unclear);
        }
      },
      onEnd: () => {
        setVoiceState("Idle");
      },
    });
  }

  function handleSample(sample: SampleItem) {
    setFinalTranscript(sample.text);
    setInterimTranscript("");
    void submitText(sample.text, "sample", 1.0);
  }

  return (
    <main
      aria-label={hi.narrate_title}
      style={{
        maxWidth: "440px",
        margin: "0 auto",
        padding: "20px 16px 48px",
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      }}
    >
      {config?.demo_mode && <BannerNotice kind="demo" />}
      {config?.llm_enabled && <BannerNotice kind="llm_active" />}

      <h1 style={{ fontSize: "1.55rem", color: "#1d4ed8" }}>{hi.narrate_title}</h1>
      <p style={{ fontSize: "1rem", color: "#374151" }}>{hi.narrate_hint}</p>

      {/* Hint chips */}
      <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
        {HINT_CHIPS.map((chip) => (
          <span
            key={chip}
            style={{
              background: "#eff6ff",
              color: "#1e3a8a",
              border: "1px solid #bfdbfe",
              borderRadius: "999px",
              padding: "4px 10px",
              fontSize: "0.85rem",
            }}
          >
            {chip}
          </span>
        ))}
      </div>

      {/* Browser unsupported warning */}
      {!sttSupported && <BannerNotice kind="demo" text={hi.browser_no_stt} />}

      {/* Three failed attempts escalation */}
      {failedAttempts >= 3 && (
        <BannerNotice kind="verify" text={hi.three_failed_attempts} />
      )}

      {/* Error notice */}
      {errorMessage && <BannerNotice kind="verify" text={errorMessage} />}

      {/* Giant Mic */}
      {sttSupported && (
        <div style={{ display: "flex", justifyContent: "center", padding: "12px 0" }}>
          <MicButton
            state={voiceState}
            disabled={postTranscript.isPending}
            onToggle={handleMicToggle}
          />
        </div>
      )}

      <LiveTranscript interim={interimTranscript} finalText={finalTranscript} />

      {/* Always-visible typed fallback */}
      <OperatorTypeBox
        initialOpen={!sttSupported || failedAttempts >= 3}
        initialText={finalTranscript}
        disabled={postTranscript.isPending}
        onSubmit={(t) => void submitText(t, "typed")}
      />

      {/* Server STT audio upload (shown ONLY when /api/config says stt_server_enabled) */}
      {config?.stt_server_enabled && (
        <label
          style={{
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "8px",
            padding: "10px 14px",
            minHeight: "48px",
            background: "#f0f9ff",
            color: "#0c4a6e",
            border: "1px solid #bae6fd",
            borderRadius: "8px",
            cursor: "pointer",
            fontWeight: 600,
            fontSize: "0.95rem",
          }}
        >
          <span>📁 ऑडियो फ़ाइल अपलोड करें (सर्वर STT)</span>
          <input
            type="file"
            accept="audio/webm,audio/wav,audio/mp4"
            style={{ display: "none" }}
            onChange={async (e) => {
              const f = e.target.files?.[0];
              if (!f) return;
              setVoiceState("Processing");
              setError(null);
              try {
                await api.postAudio(caseState.id, f);
                window.location.reload();
              } catch (err) {
                setError(err instanceof ApiError ? err.message_hi : hi.server_error);
              }
            }}
          />
        </label>
      )}

      {/* One-tap sample picker */}
      <SamplePicker
        samples={samples}
        disabled={postTranscript.isPending}
        onSelect={handleSample}
      />
    </main>
  );
}
