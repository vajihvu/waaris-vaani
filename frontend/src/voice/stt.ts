/**
 * Browser Web Speech API (hi-IN) STT engine (FRONTEND.md §4.1).
 *
 * Features:
 * - hi-IN, interimResults = true, continuous = true, maxAlternatives = 1
 * - Auto-stop after 4 s of silence
 * - Auto-restart if browser ends recognition early while user is still listening
 * - Feature detection: supported = false in Firefox / Safari
 */

export interface SttCallbacks {
  onInterim: (text: string) => void;
  onFinal: (text: string, confidence: number) => void;
  onError: (code: "not-allowed" | "no-speech" | "unsupported" | "error") => void;
  onEnd: () => void;
}

export interface SttEngine {
  supported: boolean;
  start(callbacks: SttCallbacks): void;
  stop(): void;
}

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  maxAlternatives: number;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
}

interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: ArrayLike<{
    isFinal: boolean;
    0: { transcript: string; confidence: number };
  }>;
}

function getSpeechRecognitionCtor(): (new () => SpeechRecognitionLike) | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as Record<string, unknown>;
  return (
    (w.SpeechRecognition as (new () => SpeechRecognitionLike) | undefined) ??
    (w.webkitSpeechRecognition as (new () => SpeechRecognitionLike) | undefined) ??
    null
  );
}

export function isSttSupported(): boolean {
  return getSpeechRecognitionCtor() !== null;
}

export class WebSpeechSttEngine implements SttEngine {
  public readonly supported: boolean;
  private recognition: SpeechRecognitionLike | null = null;
  private listening = false;
  private silenceTimer: ReturnType<typeof setTimeout> | null = null;
  private combinedFinal = "";
  private lastConfidence = 0.85;
  private callbacks: SttCallbacks | null = null;

  constructor() {
    this.supported = isSttSupported();
  }

  private clearSilenceTimer(): void {
    if (this.silenceTimer !== null) {
      clearTimeout(this.silenceTimer);
      this.silenceTimer = null;
    }
  }

  private resetSilenceTimer(ms = 4000): void {
    this.clearSilenceTimer();
    this.silenceTimer = setTimeout(() => {
      if (this.listening) {
        this.stop();
      }
    }, ms);
  }

  public start(callbacks: SttCallbacks): void {
    const Ctor = getSpeechRecognitionCtor();
    if (!Ctor) {
      callbacks.onError("unsupported");
      return;
    }

    this.callbacks = callbacks;
    this.combinedFinal = "";
    this.lastConfidence = 0.85;
    this.listening = true;

    const rec = new Ctor();
    rec.lang = "hi-IN";
    rec.interimResults = true;
    rec.continuous = true;
    rec.maxAlternatives = 1;

    rec.onresult = (event) => {
      this.resetSilenceTimer(4000);
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const res = event.results[i];
        const text = res[0].transcript;
        if (res.isFinal) {
          this.combinedFinal = `${this.combinedFinal} ${text}`.trim();
          if (typeof res[0].confidence === "number" && res[0].confidence > 0) {
            this.lastConfidence = res[0].confidence;
          }
        } else {
          interim = `${interim} ${text}`.trim();
        }
      }
      const display = `${this.combinedFinal} ${interim}`.trim();
      this.callbacks?.onInterim(display);
    };

    rec.onerror = (event) => {
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        this.listening = false;
        this.clearSilenceTimer();
        this.callbacks?.onError("not-allowed");
      } else if (event.error === "no-speech") {
        // Allow silence timer / restart to handle
      } else {
        this.listening = false;
        this.clearSilenceTimer();
        this.callbacks?.onError("error");
      }
    };

    rec.onend = () => {
      if (this.listening) {
        // Restart if browser ended early while user is still listening
        try {
          rec.start();
        } catch {
          this.listening = false;
          this.clearSilenceTimer();
          this.emitFinalOrEnd();
        }
      } else {
        this.clearSilenceTimer();
        this.emitFinalOrEnd();
      }
    };

    this.recognition = rec;
    this.resetSilenceTimer(8000); // 8s initial no-speech timeout
    try {
      rec.start();
    } catch {
      this.listening = false;
      this.clearSilenceTimer();
      callbacks.onError("error");
    }
  }

  private emitFinalOrEnd(): void {
    if (this.combinedFinal) {
      this.callbacks?.onFinal(this.combinedFinal, this.lastConfidence);
    } else {
      this.callbacks?.onEnd();
    }
  }

  public stop(): void {
    this.listening = false;
    this.clearSilenceTimer();
    try {
      this.recognition?.stop();
    } catch {
      this.emitFinalOrEnd();
    }
  }
}
