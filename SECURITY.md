# Security and Privacy

The product handles family and property information about real people, so privacy and honesty about limits matter as much as technical security.

## 1. Principles

1. **Collect the minimum.** No Aadhaar, PAN, phone numbers, bank details or addresses are asked for by the app.
2. **Keep it short-lived.** Cases are auto-deleted after the retention window (default 24 hours).
3. **Never store audio.**
4. **Secrets stay on the server.**
5. **The AI never decides anything legal.**
6. **Fail closed on law, fail open on availability** (an AI failure falls back to a simpler parser; a rules uncertainty escalates).

## 2. Assets and data classification

| Asset | Sensitivity | Notes |
|---|---|---|
| Names and relations of family members | Personal data | Stored for the retention window |
| Transcripts | Personal data | Stored for the retention window, never logged |
| Residence (town/city) | Personal data | Optional, coarse |
| Audio | Highly sensitive | Not stored |
| API keys | Secret | Environment variables only |
| Heir list and affidavit | Personal data | Generated on demand |

## 3. Threat model (STRIDE-style summary)

| Threat | Example | Mitigation |
|---|---|---|
| Spoofing | Someone guesses a case ID and views it | UUIDv4 IDs (122 bits of randomness), short expiry; roadmap: operator login and signed case tokens |
| Tampering | Edit another person's case | Same as above; optimistic concurrency; change log |
| Repudiation | "I never said that" | Utterances and change log stored for the retention window |
| Information disclosure | Logs leak names; LLM provider sees names | No PII in logs; optional pseudonymisation; provider choice documented to users |
| Denial of service | Flood of requests or expensive LLM calls | Rate limits per IP and per case; max text size; timeouts; call caps |
| Elevation | Prompt injection makes the model do something else | Transcript treated as data; output validated against a strict schema; the model has no tools and no access to other data |
| Wrong legal output | Hallucinated heir | Deterministic rules; flagged items; operator verification; escalation |

## 4. Prompt injection and output safety

- The transcript is always wrapped as data and the prompt states it must be ignored if it contains instructions.
- The model has **no tools, no file access, no network access**; the worst case is wrong JSON.
- Output is parsed and validated by Pydantic. Unknown fields are dropped; enums are enforced; strings are length-limited (name 80 chars, residence 80 chars).
- Relations outside the enum become `other` plus a question.
- Names are escaped on render (React escapes by default; the affidavit HTML view uses an escaped template).
- The spoken read-back uses templates, so the model cannot make the app say something arbitrary.

## 5. Application security controls

| Area | Control |
|---|---|
| Input validation | Pydantic models, max lengths, enum checks, UUID format check for IDs |
| Rate limiting | Small in-memory limiter (`backend/app/security.py`); limits listed in `API_SPEC.md` |
| CORS | Same-origin by default; `ALLOWED_ORIGINS` env for a separate frontend host |
| Headers | `Content-Security-Policy` (self, no inline scripts), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Permissions-Policy: microphone=(self)` |
| HTTPS | Terminate TLS at the host or reverse proxy for any public deployment; HSTS there |
| File uploads | Audio only, allowed MIME types, size and duration limits, held in memory, no path usage |
| SQL | SQLAlchemy parameterised queries only; no string-built SQL |
| Dependencies | Pinned versions, `pip-audit` and `npm audit` in CI |
| Container | Non-root user, read-only root filesystem where possible, only `/app/data` writable, no extra capabilities |
| Error handling | Generic error messages to the client; details only in server logs without PII |
| Logging | JSON logs: request ID, route, status, latency, provider, fallback flag. No bodies, names or transcripts |

## 6. Secrets management

- Keys are read from environment variables on the server (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `STT_API_KEY`).
- `.env` is in `.gitignore`; `.env.example` contains **placeholders only**.
- The frontend never receives a key; it only learns feature flags from `/api/config`.
- The app **starts and shows its main screen with no keys**; missing keys disable features and show a "key not set" message.
- If a key leaks, rotate it at the provider; no key is embedded in images or code.
- Add a secret scanner (`gitleaks`) to the pre-commit hook before pushing the public repo.

## 7. Privacy and DPDP Act alignment (principles)

| Principle | How the prototype reflects it |
|---|---|
| Notice | Welcome screen explains what is collected and why, in Hindi |
| Consent | Explicit button before the first narration; `consent_given` stored |
| Purpose limitation | Data used only to prepare the heir list |
| Data minimisation | No ID numbers or contact details |
| Storage limitation | Auto-delete after 24 h by default; immediate delete button |
| Accuracy | Spoken read-back and operator verification |
| Security safeguards | Controls above |
| Grievance and rights | "Meri jaankari hata do" button; a contact line in the footer (placeholder) |

This is an engineering approach, not legal advice. Have counsel review before a real pilot.

## 8. Third-party data flows

| Service | What it receives | When | User-visible note |
|---|---|---|---|
| Browser speech service (Chrome/Edge Web Speech API) | Audio | Default STT | Notice on the welcome screen: "Aapki awaaz aapke browser ki sewa se text mein badli jaati hai." |
| LLM provider | Transcript (and names unless pseudonymised) | When an LLM key is set | Banner: "AI sewa ka upyog ho raha hai." |
| Server STT provider | Audio | When a server STT key is set | Same banner |
| Hosting provider | Traffic, logs | Always | Deployment documentation |

Where possible, choose providers with a no-training-on-API-data policy and document that choice.

## 9. Abuse and misuse considerations

- **Fraudulent claims:** the app produces a draft; the operator and the official process verify documents. The app does not generate seals, signatures, certificate numbers or official-looking letterheads, and it does not present itself as a government service.
- **Impersonation of an official site:** the UI carries its own branding and never uses government logos.
- **Targeting individuals:** no search, no listing of cases, no cross-case lookups.
- **Excluding heirs on purpose:** the rules table lists all Class I heirs regardless of what is said; missing categories (for example "no daughter mentioned") generate a prompt: "Koi aur beta ya beti hai?"

## 10. Roadmap

1. Operator accounts with phone OTP and per-operator case lists
2. Signed, short-lived case tokens
3. Encryption at rest for the database (SQLCipher or Postgres with TDE)
4. Audit log export
5. Data processing agreements with providers
6. Independent security review before any pilot

## 11. Security checklist before submission

- [ ] `.env` is not committed; `.env.example` has placeholders only
- [ ] No keys in code, Docker image, git history or frontend bundle
- [ ] App starts with no `.env`
- [ ] Logs checked for names and transcripts: none present
- [ ] Rate limits tested
- [ ] Security headers visible in the browser dev tools
- [ ] Container runs as non-root
- [ ] `pip-audit` and `npm audit` reviewed
