/**
 * Typed API client for all Waaris Vaani backend endpoints.
 *
 * Rules:
 * - Base URL: /api  (same origin; Vite proxies to :8000 in dev)
 * - 20 s timeout; one automatic retry on network failure
 * - All errors are mapped to ApiError with Hindi message
 * - Keys never appear here — only the backend exposes feature flags
 */

const BASE = "/api";
const TIMEOUT_MS = 20_000;

// ---- Shared types (mirror of API_SPEC.md §7) -------------------------

export type SpeakerRelation = "patni" | "beta_beti" | "anya";
export type CaseStatus =
  | "CREATED"
  | "NARRATING"
  | "EXTRACTED"
  | "REVIEWING"
  | "CONFIRMED"
  | "DOCUMENTS_READY"
  | "ESCALATED";
export type HeirClass = "I" | "II" | "OTHER" | "NOT_APPLICABLE" | "UNKNOWN";
export type TranscriptSource =
  | "browser_stt"
  | "server_stt"
  | "typed"
  | "sample";

export interface Config {
  llm_enabled: boolean;
  stt_server_enabled: boolean;
  demo_mode: boolean;
  retention_hours: number;
  scope: { religion: string; deceased_gender: string; will: boolean };
  samples: SampleItem[];
}

export interface SampleItem {
  id: string;
  speaker: SpeakerRelation;
  deceased: string;
  text: string;
}

export interface Person {
  local_id: string;
  name: string | null;
  relation_to_deceased: string;
  relation_label_hi: string;
  via: string | null;
  alive: boolean | null;
  marital_status: "married" | "unmarried" | "widowed" | "unknown";
  residence: string | null;
  age_order: "elder" | "younger" | null;
  confidence: number;
  flagged: boolean;
  operator_ack: boolean;
  heir_class: HeirClass;
  heir_reason_hi: string;
}

export interface Question {
  id: string;
  type: "disambiguate" | "missing" | "confirm" | "relation";
  text_hi: string;
  target: string | null;
  options: Array<{ value: string; label_hi: string }>;
  status: "open" | "answered" | "dismissed";
}

export interface TreeNode {
  id: string;
  label: string;
  kind: string;
  alive?: boolean;
  x: number;
  y: number;
}

export interface TreeEdge {
  from: string;
  to: string;
  type: string;
}

export interface CaseState {
  id: string;
  status: CaseStatus;
  deceased_name: string | null;
  speaker_relation: SpeakerRelation;
  flags: string[];
  persons: Person[];
  questions: Question[];
  tree: { nodes: TreeNode[]; edges: TreeEdge[] };
  readback: { sentences_hi: string[]; sentences_roman: string[] };
  provider: string;
  version: number;
  expires_at: string;
}

export interface ExtractionMeta {
  provider: string;
  retried: boolean;
  latency_ms: number;
}

export interface TranscriptResponse extends CaseState {
  extraction: ExtractionMeta;
  notice?: string;
  referral_hi?: string;
}

export interface CorrectionResponse extends CaseState {
  applied_ops: Array<{ op: string; target: string; fields: Record<string, unknown> }>;
  clarification: null | { text_hi: string; options: Array<{ value: string; label_hi: string }> };
}

export interface ChecklistItem {
  id: string;
  text_hi: string;
  required: boolean;
  category?: string;
}

export interface HeirResponse {
  class_i: Person[];
  class_ii: { applicable: boolean; note_hi: string };
  other: Person[];
  unknown: Person[];
  indicative_shares: { enabled: boolean; reason: string; shares?: Record<string, string> };
}

// ---- Error type -------------------------------------------------------

export class ApiError extends Error {
  constructor(
    public readonly code: string,
    public readonly message_hi: string,
    message_en: string,
    public readonly status: number
  ) {
    super(message_en);
    this.name = "ApiError";
  }
}

// ---- Core fetch wrapper -----------------------------------------------

async function _fetchWithTimeout(
  url: string,
  options: RequestInit
): Promise<Response> {
  const ctrl = new AbortController();
  const tid = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    return await fetch(url, { ...options, signal: ctrl.signal });
  } finally {
    clearTimeout(tid);
  }
}

async function _request<T>(
  path: string,
  options: RequestInit = {},
  _retry = true
): Promise<T> {
  const url = `${BASE}${path}`;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };

  let res: Response;
  try {
    res = await _fetchWithTimeout(url, { ...options, headers });
  } catch (err) {
    if (
      _retry &&
      !(err instanceof DOMException && err.name === "AbortError")
    ) {
      return _request<T>(path, options, false);
    }
    throw new ApiError(
      "NETWORK_ERROR",
      "नेटवर्क की समस्या है।",
      "Network error",
      0
    );
  }

  if (res.status === 204) return undefined as T;

  let body: unknown;
  try {
    body = await res.json();
  } catch {
    body = {};
  }

  if (!res.ok) {
    const e = (body as { error?: { code?: string; message_hi?: string; message_en?: string } })
      ?.error ?? {};
    throw new ApiError(
      e.code ?? "UNKNOWN_ERROR",
      e.message_hi ?? "कुछ गलत हुआ।",
      e.message_en ?? "An error occurred.",
      res.status
    );
  }

  return body as T;
}

// ---- Public API surface -----------------------------------------------

export const api = {
  // System
  getConfig: () => _request<Config>("/config"),
  getHealth: () => _request<{ status: string; version: string; time: string }>("/health"),
  getMetrics: () => _request<Record<string, number>>("/metrics"),

  // Cases
  createCase: (body: {
    speaker_relation: SpeakerRelation;
    deceased_name: string;
    consent_given: true;
  }) => _request<{ id: string; status: CaseStatus; expires_at: string }>("/cases", { method: "POST", body: JSON.stringify(body) }),

  getCase: (id: string) => _request<CaseState>(`/cases/${id}`),

  deleteCase: (id: string) =>
    _request<void>(`/cases/${id}`, { method: "DELETE" }),

  confirmCase: (id: string, body: { operator_ack_flagged: boolean }) =>
    _request<CaseState>(`/cases/${id}/confirm`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  // Narration
  postTranscript: (
    id: string,
    body: { text: string; source: TranscriptSource; stt_confidence?: number }
  ) =>
    _request<TranscriptResponse>(`/cases/${id}/transcripts`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  postAudio: (id: string, file: Blob) => {
    const form = new FormData();
    form.append("file", file);
    return _request<TranscriptResponse>(`/cases/${id}/audio`, {
      method: "POST",
      headers: {}, // let browser set multipart boundary
      body: form,
    });
  },

  // Corrections
  postCorrection: (
    id: string,
    body: { text: string; source: TranscriptSource; expected_version: number }
  ) =>
    _request<CorrectionResponse>(`/cases/${id}/corrections`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  postAnswer: (
    id: string,
    body: { question_id: string; answer: string; source: TranscriptSource }
  ) =>
    _request<CaseState>(`/cases/${id}/answers`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  postUndo: (id: string) =>
    _request<CaseState>(`/cases/${id}/undo`, { method: "POST" }),

  // Documents
  getTree: (id: string) =>
    _request<{ nodes: TreeNode[]; edges: TreeEdge[] }>(`/cases/${id}/tree`),

  getHeirs: (id: string) => _request<HeirResponse>(`/cases/${id}/heirs`),

  getChecklist: (id: string) =>
    _request<{ items: ChecklistItem[] }>(`/cases/${id}/checklist`),

  getAffidavit: (id: string, format: "json" | "html" | "text" = "text") =>
    _request<{ text: string } | string>(`/cases/${id}/affidavit?format=${format}`),

  getExport: (id: string) => _request<unknown>(`/cases/${id}/export`),
};
