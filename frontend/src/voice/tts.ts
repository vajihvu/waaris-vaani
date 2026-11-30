/**
 * Browser speechSynthesis (hi-IN) text-to-speech wrapper (FRONTEND.md §4.2).
 *
 * Speaks sentence-by-sentence at rate 0.85, firing onSentenceStart(index)
 * so the ReadbackPlayer highlights the active sentence.
 * Supports immediate barge-in cancellation via stopSpeaking().
 */

export interface SpeakOptions {
  rate?: number;
  onSentenceStart?: (index: number) => void;
  onDone?: () => void;
}

let activeRunId = 0;

export function isTtsSupported(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function hasHindiVoice(): boolean {
  if (!isTtsSupported()) return false;
  const voices = window.speechSynthesis.getVoices();
  if (voices.length === 0) return true; // voices may load asynchronously
  return voices.some((v) => v.lang.toLowerCase().startsWith("hi"));
}

export function stopSpeaking(): void {
  activeRunId += 1;
  if (isTtsSupported()) {
    window.speechSynthesis.cancel();
  }
}

export async function speak(
  sentences: string[],
  opts: SpeakOptions = {}
): Promise<void> {
  if (!isTtsSupported() || sentences.length === 0) {
    opts.onDone?.();
    return;
  }

  stopSpeaking();
  const runId = activeRunId;
  const rate = opts.rate ?? 0.85;
  const voices = window.speechSynthesis.getVoices();
  const hiVoice = voices.find((v) => v.lang.toLowerCase().startsWith("hi")) ?? null;

  for (let i = 0; i < sentences.length; i++) {
    if (runId !== activeRunId) return;
    opts.onSentenceStart?.(i);

    await new Promise<void>((resolve) => {
      const utt = new SpeechSynthesisUtterance(sentences[i]);
      utt.lang = "hi-IN";
      utt.rate = rate;
      utt.pitch = 1.0;
      if (hiVoice) utt.voice = hiVoice;
      utt.onend = () => resolve();
      utt.onerror = () => resolve();
      window.speechSynthesis.speak(utt);
    });
  }

  if (runId === activeRunId) {
    opts.onSentenceStart?.(-1);
    opts.onDone?.();
  }
}
