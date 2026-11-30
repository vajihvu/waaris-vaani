/**
 * Zustand UI store for voice interaction state (FRONTEND.md §4.3, §5).
 * Domain data lives in TanStack Query (server is source of truth).
 */

import { create } from "zustand";

export type VoiceState =
  | "Idle"
  | "Listening"
  | "Processing"
  | "Speaking"
  | "Error";

interface VoiceStore {
  voiceState: VoiceState;
  interimTranscript: string;
  finalTranscript: string;
  currentSentenceIndex: number;
  sttSupported: boolean;
  errorMessage: string | null;
  failedAttempts: number;

  setVoiceState: (state: VoiceState) => void;
  setInterimTranscript: (text: string) => void;
  setFinalTranscript: (text: string) => void;
  setCurrentSentenceIndex: (idx: number) => void;
  setSttSupported: (supported: boolean) => void;
  setError: (message: string | null) => void;
  incrementFailedAttempts: () => void;
  resetFailedAttempts: () => void;
  resetTranscript: () => void;
}

export const useVoiceStore = create<VoiceStore>((set) => ({
  voiceState: "Idle",
  interimTranscript: "",
  finalTranscript: "",
  currentSentenceIndex: -1,
  sttSupported: false,
  errorMessage: null,
  failedAttempts: 0,

  setVoiceState: (voiceState) => set({ voiceState }),
  setInterimTranscript: (interimTranscript) => set({ interimTranscript }),
  setFinalTranscript: (finalTranscript) => set({ finalTranscript }),
  setCurrentSentenceIndex: (currentSentenceIndex) => set({ currentSentenceIndex }),
  setSttSupported: (sttSupported) => set({ sttSupported }),
  setError: (errorMessage) =>
    set({ errorMessage, voiceState: errorMessage ? "Error" : "Idle" }),
  incrementFailedAttempts: () =>
    set((s) => ({ failedAttempts: s.failedAttempts + 1 })),
  resetFailedAttempts: () => set({ failedAttempts: 0 }),
  resetTranscript: () =>
    set({ interimTranscript: "", finalTranscript: "", errorMessage: null }),
}));
