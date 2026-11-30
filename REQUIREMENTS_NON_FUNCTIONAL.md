# Non-Functional Requirements

## 1. Performance

| ID | Requirement | Target |
|---|---|---|
| NFR-P1 | Time from end of speech to extracted tree (LLM mode) | p95 under 5 s |
| NFR-P2 | Same, offline fallback parser | p95 under 300 ms |
| NFR-P3 | Correction patch round trip | p95 under 3 s (LLM), under 300 ms (fallback) |
| NFR-P4 | First load of the app on 3G | Under 5 s; JS bundle under 300 KB gzipped |
| NFR-P5 | Tree render for up to 25 persons | Under 100 ms |
| NFR-P6 | Cold start of the container | Under 30 s to healthy |

## 2. Accessibility and usability

| ID | Requirement |
|---|---|
| NFR-A1 | Minimum body font 18 px, headings 24 px or larger; Devanagari font stack with Noto Sans Devanagari |
| NFR-A2 | Touch targets at least 48 x 48 px; the mic button at least 96 px |
| NFR-A3 | Contrast ratio at least 4.5:1 (WCAG AA); status is never shown by colour alone (icons and text too) |
| NFR-A4 | Every instruction is available as both text and speech |
| NFR-A5 | One primary action per screen; no more than 2 choices at a decision point |
| NFR-A6 | Screen-reader labels in Hindi for all controls |
| NFR-A7 | Plain Hindi: sentences under 12 words, no legal jargon in the spoken UI (jargon allowed only in the operator documents) |
| NFR-A8 | Works in portrait on a 360 px wide Android phone and on a desktop at a CSC |

## 3. Reliability and availability

| ID | Requirement |
|---|---|
| NFR-R1 | The app must start and show its main screen with no external keys, no `.env` and no internet after the image is built |
| NFR-R2 | Every external dependency has a fallback (see degradation matrix in `SYSTEM_DESIGN.md`) |
| NFR-R3 | LLM output is validated against a schema; invalid output triggers one retry and then the fallback parser |
| NFR-R4 | No data loss on refresh: case state persists in SQLite and the case ID is kept in the URL |
| NFR-R5 | Health endpoint `/api/health` returns within 100 ms |
| NFR-R6 | Timeouts: LLM 15 s, STT upload 20 s; clear Hindi error messages on timeout |

## 4. Accuracy and safety of output

| ID | Requirement |
|---|---|
| NFR-S1 | Inheritance classification is deterministic and unit-tested; the LLM has no role in it |
| NFR-S2 | The app never invents facts: unknown stays `null` and generates a question |
| NFR-S3 | Every output carries a "draft, verify before use, not legal advice" banner |
| NFR-S4 | Extraction quality target on the golden test set: at least 90% of persons with correct relation, at least 95% with correct alive status |
| NFR-S5 | Unsupported cases are escalated, never forced through the pipeline |

## 5. Security and privacy (summary; see `SECURITY.md`)

| ID | Requirement |
|---|---|
| NFR-X1 | API keys live only on the server, never in the frontend bundle |
| NFR-X2 | Raw audio is not stored; transcripts and case data auto-delete after a configurable TTL (default 24 h) |
| NFR-X3 | No Aadhaar or other ID numbers are collected |
| NFR-X4 | Logs contain no names or transcripts |
| NFR-X5 | Rate limiting on all write endpoints |
| NFR-X6 | Consent line shown and recorded before the first narration |

## 6. Maintainability

| ID | Requirement |
|---|---|
| NFR-M1 | Backend type hints everywhere; Pydantic models for all I/O |
| NFR-M2 | Frontend in strict TypeScript |
| NFR-M3 | Rules, glossary and templates are data or isolated modules, not scattered in route code |
| NFR-M4 | LLM provider behind an interface so Anthropic, OpenAI or a local model can be swapped |
| NFR-M5 | Unit test coverage at least 80% for `rules`, `fallback_parser`, `glossary`, `tree` |
| NFR-M6 | Linting: ruff + mypy (backend), eslint + tsc (frontend) |

## 7. Portability and compatibility

| ID | Requirement |
|---|---|
| NFR-C1 | One `docker compose up` on Linux, macOS and Windows (Docker Desktop) |
| NFR-C2 | Primary browsers: Chrome and Edge (Web Speech API); Firefox and Safari use typed input and server STT |
| NFR-C3 | Android Chrome is the primary mobile target |
| NFR-C4 | Image under 500 MB; runs in 512 MB RAM |

## 8. Cost

| ID | Requirement |
|---|---|
| NFR-$1 | Default mode costs nothing (browser STT/TTS, offline parser) |
| NFR-$2 | With an LLM: at most 3 LLM calls per case on average (extract, one or two patches); prompts under 1,500 tokens |
| NFR-$3 | Use a small, fast model by default; a larger one is optional via env |
| NFR-$4 | Per-IP and per-case call caps to avoid runaway spend |

## 9. Observability

| ID | Requirement |
|---|---|
| NFR-O1 | Structured JSON logs with request ID, route, latency, provider used, fallback used (no PII) |
| NFR-O2 | Counters: extractions, corrections, fallbacks, escalations, STT failures |
| NFR-O3 | `/api/metrics` (simple JSON) for demo dashboards |

## 10. Localisation

| ID | Requirement |
|---|---|
| NFR-L1 | All UI strings in `frontend/src/i18n/hi.ts`; adding a language means adding a file and a glossary |
| NFR-L2 | Numbers and dates normalised from spoken forms ("do", "saadhe teen", "pandrah March") |
| NFR-L3 | Devanagari and Roman (Hinglish) transcripts both accepted |

## 11. Legal and compliance notes

- Personal data about living and deceased persons is handled under the principles of the Digital Personal Data Protection Act, 2023: notice, purpose limitation, minimisation, retention limits, deletion on request.
- The product is not a legal service. It prepares information for verification by an operator or a lawyer.
- A lawyer should review the rules table and affidavit template before any real-world pilot.
