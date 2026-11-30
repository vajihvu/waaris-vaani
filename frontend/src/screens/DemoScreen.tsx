/**
 * DemoScreen (/demo) — presenter helper for smooth hackathon video recording.
 * Provides one-click launchers for:
 *  1. Sample 1 (Ramlal — widow, sons, married daughter, mother)
 *  2. Speaker-aware son narration (Shivnath — beta_beti)
 *  3. Predeceased son & grandchildren (Harprasad)
 *  4. Escalation safety ("god liya hua beta")
 */

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, type SpeakerRelation } from "../api/client";
import { BannerNotice } from "../components/BannerNotice";

export function DemoScreen() {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function launch(
    speaker: SpeakerRelation,
    deceased: string,
    text: string
  ) {
    setBusy(true);
    setError(null);
    try {
      const created = await api.createCase({
        speaker_relation: speaker,
        deceased_name: deceased,
        consent_given: true,
      });
      localStorage.setItem("waaris_case_id", created.id);
      await api.postTranscript(created.id, {
        text,
        source: "sample",
        stt_confidence: 1.0,
      });
      navigate(`/case/${created.id}`);
    } catch {
      setError("डेमो केस शुरू नहीं हो सका। सर्वर जाँचें।");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main
      aria-label="डेमो कंट्रोल पैनल"
      style={{
        maxWidth: "480px",
        margin: "24px auto",
        padding: "16px 16px 48px",
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      }}
    >
      <h1 style={{ fontSize: "1.6rem", color: "#1d4ed8" }}>🎬 डेमो मोड (/demo)</h1>
      <BannerNotice kind="demo" />
      {error && <BannerNotice kind="verify" text={error} />}

      <button
        type="button"
        disabled={busy}
        onClick={() =>
          void launch(
            "patni",
            "Ramlal",
            "Mere pati Ramlal ji guzar gaye. Do bete, Suresh aur Mahesh, ek beti Geeta, uski shaadi Kanpur mein hui. Saas abhi hain."
          )
        }
        style={{ background: "#1d4ed8", color: "#ffffff", padding: "14px", fontWeight: 600 }}
      >
        1. मुख्य डेमो (Sample 1 — पत्नी / रामलाल)
      </button>

      <button
        type="button"
        disabled={busy}
        onClick={() =>
          void launch(
            "beta_beti",
            "Shivnath",
            "Pitaji Shivnath guzar gaye. Maa hain, Kamla. Hum teen bhai-behen hain, main Anil, chhota Sunil, aur behen Rekha jiski shaadi Lucknow mein hui."
          )
        }
        style={{ background: "#f9fafb", color: "#111827", border: "1px solid #d1d5db", padding: "14px" }}
      >
        2. बेटे की ओर से (Speaker-aware — शिवनाथ)
      </button>

      <button
        type="button"
        disabled={busy}
        onClick={() =>
          void launch(
            "patni",
            "Harprasad",
            "Pati Harprasad nahi rahe. Bada beta Dinesh pehle hi guzar gaya, uske do bachche hain, ek pota ek poti. Chhota beta Rakesh hai. Sasur nahi hain, saas hain."
          )
        }
        style={{ background: "#f9fafb", color: "#111827", border: "1px solid #d1d5db", padding: "14px" }}
      >
        3. पूर्व-मृत बेटा व पोता-पोती (हरप्रसाद)
      </button>

      <button
        type="button"
        disabled={busy}
        onClick={() =>
          void launch(
            "patni",
            "Shyam",
            "Mere pati Shyam guzar gaye. Ek beta Raju hai jo god liya hua hai."
          )
        }
        style={{ background: "#fef2f2", color: "#991b1b", border: "1px solid #fecaca", padding: "14px", fontWeight: 600 }}
      >
        4. जटिल मामला / एस्केलेशन (गोद लिया बेटा)
      </button>

      <button
        type="button"
        onClick={() => navigate("/")}
        style={{ background: "#e5e7eb", color: "#111827", padding: "12px", marginTop: "8px" }}
      >
        मुख्य पृष्ठ पर वापस जाएँ
      </button>
    </main>
  );
}
