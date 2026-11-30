/**
 * Offline keyword intent matcher for read-back responses (AI_VOICE_DESIGN.md §6).
 */

export type IntentType = "CONFIRM" | "CORRECT" | "REPLAY" | "STOP" | "UNKNOWN";

export interface IntentResult {
  intent: IntentType;
  payload?: string;
}

const CONFIRM_PHRASES = [
  "theek hai",
  "thik hai",
  "sahi hai",
  "haan sahi",
  "han sahi",
  "ok",
  "okay",
  "ठीक है",
  "सही है",
  "हाँ सही",
];

const REPLAY_PHRASES = [
  "dobara",
  "repeat",
  "phir se",
  "fir se",
  "दोबारा",
  "फिर से",
];

const STOP_PHRASES = ["ruko", "band karo", "stop", "रुको", "बंद करो"];

const CORRECT_STARTERS = [
  "nahi",
  "nahin",
  "galat",
  "badalna hai",
  "ek aur",
  "नहीं",
  "गलत",
  "बदलना है",
  "एक और",
];

export function classifyIntent(rawText: string): IntentResult {
  const text = rawText.trim();
  const lower = text.toLowerCase();
  if (!lower) return { intent: "UNKNOWN" };

  if (STOP_PHRASES.some((p) => lower.includes(p))) {
    return { intent: "STOP" };
  }

  if (REPLAY_PHRASES.some((p) => lower.includes(p))) {
    return { intent: "REPLAY" };
  }

  // Check negation / correction before confirm ("nahi, ... sahi hai" shouldn't confirm)
  const startsWithCorrection = CORRECT_STARTERS.some((p) => lower.startsWith(p));
  const hasCorrectionWord = CORRECT_STARTERS.some((p) => lower.includes(p));

  if (startsWithCorrection || hasCorrectionWord) {
    const stripped = text.replace(/^(nahi|nahin|galat|नहीं|गलत)[,.\s]*/i, "").trim();
    return {
      intent: "CORRECT",
      payload: stripped.length > 0 ? text : undefined,
    };
  }

  if (CONFIRM_PHRASES.some((p) => lower.includes(p))) {
    return { intent: "CONFIRM" };
  }

  return { intent: "UNKNOWN" };
}
