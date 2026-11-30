# System Design

## 1. Goals and constraints

- Prove one workflow end to end: **spoken family story → verified heir list → documents**.
- Start with one command and **no secret keys**.
- Keep the AI where it is strong (understanding messy speech) and keep the law in **deterministic code**.
- Degrade gracefully: every external dependency has a fallback.

## 2. High-level architecture

```mermaid
flowchart LR
    subgraph Browser["Browser (React + Vite, mobile-first)"]
        MIC[Mic button] --> STT[Web Speech API hi-IN]
        STT --> TR[Live transcript]
        TYPE[Typed / sample narration] --> TR
        TR --> API_CLIENT[API client]
        TTS[speechSynthesis hi-IN] 
        UI[Tree, questions, documents]
    end

    subgraph Server["FastAPI container (port 3000)"]
        R[Routes] --> EXT[Extraction service]
        EXT -->|key set| LLM[LLM provider adapter]
        EXT -->|no key / error| FB[Offline fallback parser]
        EXT --> GL[Kinship glossary]
        EXT --> VAL[Schema validation]
        VAL --> RULES[Rules engine - Hindu Succession Act]
        RULES --> TREE[Tree builder]
        TREE --> RB[Read-back generator - templates]
        RULES --> DOCS[Checklist and affidavit generator]
        R --> STTS[Optional server STT]
        STTS -->|key set| WH[Whisper / Wispr Flow]
        R --> DB[(SQLite)]
    end

    API_CLIENT <-->|JSON over HTTP| R
    RB --> UI
    UI --> TTS
    DOCS --> UI
```

A single container serves the built frontend as static files and the API under `/api`. That keeps the Docker setup to one service on one port.

## 3. Main flow

```mermaid
sequenceDiagram
    actor U as Widow
    participant F as Frontend
    participant B as Backend
    participant L as LLM / Fallback
    participant R as Rules engine

    U->>F: Taps mic, narrates family
    F->>F: Web Speech API transcript
    F->>B: POST /cases/{id}/transcripts (text, speaker relation)
    B->>L: Extract persons (speaker-relative)
    L-->>B: JSON persons + questions + flags
    B->>B: Validate schema, normalise relations
    B->>R: Classify heirs
    R-->>B: Class I / II / other
    B-->>F: Case state (persons, tree, readback_text, questions)
    F->>U: Shows tree, speaks read-back in Hindi
    U->>F: "Nahi, Mahesh chhota hai"
    F->>B: POST /cases/{id}/corrections
    B->>L: Patch (current persons + utterance)
    L-->>B: ops [update p2: age_order=younger]
    B->>B: Apply ops, re-run rules, log change
    B-->>F: Updated state
    U->>F: "Theek hai"
    F->>B: POST /cases/{id}/confirm
    B-->>F: Heir table, checklist, affidavit draft
```

## 4. Case state machine

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> NARRATING: consent given
    NARRATING --> EXTRACTED: transcript processed
    NARRATING --> NARRATING: audio unclear, retry
    EXTRACTED --> REVIEWING: read-back spoken
    REVIEWING --> REVIEWING: correction / answered question
    REVIEWING --> CONFIRMED: user says "Theek hai" and no open questions
    CONFIRMED --> DOCUMENTS_READY: outputs generated
    NARRATING --> ESCALATED: unsupported case detected
    EXTRACTED --> ESCALATED: unsupported case detected
    REVIEWING --> ESCALATED: unsupported case detected
    ESCALATED --> [*]
    DOCUMENTS_READY --> [*]
```

Rules:
- `CONFIRMED` is blocked while any question is open or any person is flagged without acknowledgement by the operator.
- `ESCALATED` shows a referral message and still lets the operator print what was captured.

## 5. Key design decisions

| # | Decision | Reason | Alternative considered |
|---|---|---|---|
| D1 | LLM extracts, **code decides inheritance** | Law must be auditable and testable; LLM errors in law are unacceptable | Ask the LLM to name the heirs |
| D2 | Pass the **speaker's relation** into extraction | Kinship terms are relative to the speaker; this is the core insight of the product | Ask the user to state each person's relation to the deceased |
| D3 | Read-back text from **templates**, not free LLM text | Predictable, safe, instantly testable, no hallucination in the spoken output | LLM-written summary |
| D4 | Browser STT/TTS by default | No key, no cost, works in demos | Always-server STT |
| D5 | Offline fallback parser | Satisfies "starts and works without keys"; also a resilience story | Hard dependency on an LLM |
| D6 | Patch operations for corrections | Keeps unrelated data stable; cheap | Re-extract the entire transcript each time |
| D7 | SQLite | Zero setup; one file; fine for a prototype | Postgres |
| D8 | One container serving frontend and API | One port, one command | Separate containers |
| D9 | No ID numbers collected | Minimises privacy risk | Collect Aadhaar for convenience |
| D10 | Escalate unsupported cases | Honest scope beats wrong output | Attempt everything |

## 6. Degradation matrix

| Dependency missing or failing | Behaviour |
|---|---|
| No LLM key | Offline fallback parser extracts known patterns; banner "AI key not set - demo parser active" |
| LLM timeout or invalid JSON | One retry, then fallback parser; a yellow "please verify" badge on everything |
| No Web Speech API (Firefox, Safari) | Typed input and sample narrations; server STT if a key is set |
| No server STT key | Upload button hidden; clear message if called |
| No TTS voice for Hindi | Read-back shown as large text; button to retry TTS |
| No microphone permission | Explain in Hindi how to enable it; offer typed input |
| Database file missing | Created automatically on start |
| Network offline after load | Fallback parser and local TTS still work; the app is served by the same host |

## 7. Data flow and privacy boundaries

- Audio never leaves the browser in default mode (Web Speech API in Chrome sends audio to the browser vendor's service; documented in `SECURITY.md`).
- With server STT enabled, audio is streamed to the provider and **not stored** by the app.
- Transcripts go to the backend and, in LLM mode, to the configured LLM provider. Names are included because extraction needs them; an optional pseudonymisation mode (names replaced by P1, P2, ...) is documented in `SECURITY.md`.
- Cases are deleted after the retention window.

## 8. Component responsibilities

| Component | Responsibility | Never does |
|---|---|---|
| Frontend voice layer | Capture, show interim text, speak read-back | Decide anything about law |
| Extraction service | Turn text into validated persons JSON | Decide who inherits |
| Rules engine | Classify heirs, compute indicative shares | Call external services |
| Tree builder | Arrange persons into layout data | Mutate data |
| Read-back generator | Produce Hindi sentences from structured data | Use an LLM |
| Documents generator | Fill checklist and affidavit templates | Invent facts not in the data |
| Persistence | Store cases, persons, utterances, change log | Store audio |

## 9. Scalability notes (beyond the prototype)

- Stateless API; move SQLite to Postgres and add a job queue for server STT.
- Cache glossary and prompts in memory.
- Rate limit per IP and per operator account.
- Add a per-state rules and template package.

## 10. Open questions

- Which states accept which document formats for the heir certificate? (Needs operator interviews.)
- How should the affidavit differ by state? (Needs a lawyer.)
- What is the best way to verify identity of the speaker at a CSC? (Out of scope; operator's job today.)
