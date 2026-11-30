# API Specification

Base URL: `/api` (same origin as the frontend). JSON in and out, UTF-8. No authentication in the prototype; see `SECURITY.md` for the roadmap.

All error responses use:

```json
{ "error": { "code": "VALIDATION_ERROR", "message_hi": "...", "message_en": "..." } }
```

Common headers: `Content-Type: application/json`, `X-Request-ID` (returned on every response).

## 1. System

### `GET /api/health`
```json
{ "status": "ok", "version": "0.1.0", "time": "2026-11-28T14:05:00Z" }
```

### `GET /api/config`
Feature flags for the frontend.
```json
{
  "llm_enabled": false,
  "stt_server_enabled": false,
  "demo_mode": true,
  "retention_hours": 24,
  "scope": {"religion": "hindu", "deceased_gender": "male", "will": false},
  "samples": [{"id":"s1","speaker":"patni","deceased":"Ramlal","text":"..."}]
}
```

### `GET /api/metrics`
```json
{ "cases": 12, "extractions": 20, "fallback_used": 20, "corrections": 31, "escalations": 1, "stt_failures": 2 }
```

## 2. Cases

### `POST /api/cases`
Request:
```json
{ "speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": true }
```
`speaker_relation`: `patni` | `beta_beti` | `anya`. `consent_given` must be `true`.

Response `201`:
```json
{ "id": "6f1c1c3e-...", "status": "CREATED", "expires_at": "2026-11-29T14:05:00Z" }
```
Errors: `400 VALIDATION_ERROR`, `400 CONSENT_REQUIRED`.

### `GET /api/cases/{id}`
Full state, the single source of truth for the frontend.
```json
{
  "id": "6f1c...",
  "status": "REVIEWING",
  "deceased_name": "Ramlal",
  "speaker_relation": "patni",
  "flags": [],
  "persons": [
    {
      "local_id": "p1", "name": "Suresh", "relation_to_deceased": "son",
      "relation_label_hi": "बेटा", "via": null, "alive": true,
      "marital_status": "unknown", "residence": null, "age_order": "elder",
      "confidence": 0.92, "flagged": false,
      "heir_class": "I", "heir_reason_hi": "बेटा - पहली श्रेणी का वारिस"
    }
  ],
  "questions": [
    {"id":"q1","type":"missing","text_hi":"माँ का नाम क्या है?","target":"p4","options":[],"status":"open"}
  ],
  "tree": { "nodes": [], "edges": [] },
  "readback": { "sentences_hi": ["..."], "sentences_roman": ["..."] },
  "provider": "fallback",
  "version": 4
}
```
Errors: `404 CASE_NOT_FOUND`.

### `DELETE /api/cases/{id}`
Deletes immediately. `204`.

## 3. Narration

### `POST /api/cases/{id}/transcripts`
Request:
```json
{
  "text": "Mere pati Ramlal ji guzar gaye. Do bete, Suresh aur Mahesh, ek beti Geeta, uski shaadi Kanpur mein hui. Saas abhi hain.",
  "source": "browser_stt",
  "stt_confidence": 0.86
}
```
`source`: `browser_stt` | `server_stt` | `typed` | `sample`. Maximum 4,000 characters.

Response `200`: the same shape as `GET /api/cases/{id}`, plus:
```json
{ "extraction": { "provider": "llm", "retried": false, "latency_ms": 2140 } }
```

Special responses:
- `200` with `"status": "NARRATING"` and `"notice": "AUDIO_UNCLEAR"` if the transcript is too short or low confidence (nothing is saved).
- `200` with `"status": "ESCALATED"` and `"flags": ["adopted"]` and a `referral_hi` message if an unsupported case is detected.

Errors: `400 VALIDATION_ERROR`, `404`, `413 TEXT_TOO_LONG`, `429 RATE_LIMITED`.

### `POST /api/cases/{id}/audio` (optional)
`multipart/form-data` with field `file` (`audio/webm`, `audio/wav`, `audio/mp4`; max 10 MB, max 60 s).
Runs server STT, then the same pipeline as `/transcripts`. If the key is not set:
```json
HTTP 501
{ "error": { "code": "STT_UNAVAILABLE", "message_hi": "सर्वर पर आवाज़ पहचान सेट नहीं है।", "message_en": "Server speech-to-text key not set." } }
```
Audio is held in memory only and discarded after transcription.

## 4. Corrections and questions

### `POST /api/cases/{id}/corrections`
Request:
```json
{ "text": "Nahi, Mahesh chhota hai.", "source": "browser_stt", "expected_version": 4 }
```
Response `200`: full case state; additionally:
```json
{
  "applied_ops": [
    { "op": "update", "target": "p2", "fields": { "age_order": "younger" } },
    { "op": "update", "target": "p1", "fields": { "age_order": "elder" } }
  ],
  "clarification": null
}
```
If the utterance is ambiguous, no op is applied and the response contains `"clarification": {"text_hi": "Kaun sa Suresh? Bada ya chhota?", "options": [...]}`.

Patch op types: `update` (fields), `add` (person fields), `remove` (target), `relink` (target, `via`).
Errors: `409 CONFLICT` (stale `expected_version`), `404`.

### `POST /api/cases/{id}/answers`
Request:
```json
{ "question_id": "q1", "answer": "Kamla", "source": "typed" }
```
For choice questions `answer` is the option `value`. Response `200`: full case state.

### `POST /api/cases/{id}/undo`
Reverts the last change-log entry. Response `200`: full case state. `409` if nothing to undo.

## 5. Confirmation and outputs

### `POST /api/cases/{id}/confirm`
Request: `{ "operator_ack_flagged": true }` (operator acknowledges flagged people).
Response `200`: `status` becomes `DOCUMENTS_READY`. Errors:
- `409 OPEN_QUESTIONS` if questions remain open
- `409 FLAGGED_NOT_ACKNOWLEDGED`
- `409 ESCALATED`

### `GET /api/cases/{id}/tree`
```json
{
  "nodes": [
    {"id":"deceased","label":"Ramlal","kind":"deceased","x":0,"y":1},
    {"id":"p1","label":"Suresh","kind":"son","alive":true,"x":-1,"y":2}
  ],
  "edges": [ {"from":"deceased","to":"p1","type":"parent"} ]
}
```

### `GET /api/cases/{id}/heirs`
```json
{
  "class_i": [ {"local_id":"p1","name":"Suresh","relation_hi":"बेटा"} ],
  "class_ii": { "applicable": false, "note_hi": "पहली श्रेणी के वारिस होने पर लागू नहीं।" },
  "other": [],
  "unknown": [],
  "indicative_shares": { "enabled": false, "reason": "flagged persons present" }
}
```

### `GET /api/cases/{id}/checklist`
```json
{ "items": [
  {"id":"c1","text_hi":"मृत्यु प्रमाणपत्र","required":true},
  {"id":"c2","text_hi":"सभी वारिसों के आधार की प्रति","required":true}
] }
```

### `GET /api/cases/{id}/affidavit?format=json|html|text`
Returns the filled Hindi affidavit draft. `format=html` returns a print-ready page.

### `GET /api/cases/{id}/export`
Full JSON export (case, persons, questions, change log without utterance text if `?redact=true`).

## 6. Rate limits

| Route group | Limit |
|---|---|
| `POST /cases` | 10 per minute per IP |
| `POST /transcripts`, `/corrections`, `/answers`, `/audio` | 30 per minute per IP, 60 calls per case |
| GET routes | 120 per minute per IP |

Exceeded: `429 RATE_LIMITED` with `Retry-After`.

## 7. Types (shared with the frontend)

```ts
type SpeakerRelation = "patni" | "beta_beti" | "anya";
type CaseStatus = "CREATED"|"NARRATING"|"EXTRACTED"|"REVIEWING"|"CONFIRMED"|"DOCUMENTS_READY"|"ESCALATED";
type HeirClass = "I"|"II"|"OTHER"|"NOT_APPLICABLE"|"UNKNOWN";

interface Person {
  local_id: string;
  name: string | null;
  relation_to_deceased: string;
  relation_label_hi: string;
  via: string | null;
  alive: boolean | null;
  marital_status: "married"|"unmarried"|"widowed"|"unknown";
  residence: string | null;
  age_order: "elder"|"younger"|null;
  confidence: number;
  flagged: boolean;
  heir_class: HeirClass;
  heir_reason_hi: string;
}
```

Generate these from the Pydantic models (`datamodel-code-generator` or FastAPI's OpenAPI at `/api/openapi.json`) to avoid drift.
