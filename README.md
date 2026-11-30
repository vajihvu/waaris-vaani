# Waaris Vaani (वारिस वाणी)

> Speak your family. Get a legal-heir list.

Waaris Vaani is a voice-first web app that helps widows and elderly relatives prepare a **legal-heir list** after a death in the family. The user narrates her family in her own words (Hindi mixed with Bhojpuri/Awadhi kinship terms). The app extracts a structured family tree, applies a fixed rules table (Hindu Succession Act, Class I heirs), reads the tree back aloud in simple Hindi, lets her correct it by voice, and produces a heir table, a document checklist and a draft affidavit for the Common Service Centre (CSC) operator to verify.

Built for the **India Runs on Voice** hackathon (Scaler x Wispr Flow), Track 01: Civic Services.

> **Not legal advice.** This is a preparation tool. Every output is a draft for a human operator or lawyer to verify. The prototype covers **Hindu succession, deceased male, no will** only.

---

## Why this problem

After a death, families need a legal-heir certificate or family register extract to claim a bank balance, pension, insurance or land. The form needs a structured heir list. The widow knows the facts but tells them as a story from her own point of view ("meri saas", "mere devar"). Kinship words are **relative to the speaker**, so dropdowns fail, operators guess, forms get rejected and families make 3-4 trips.

## What it does

1. The user (or operator) picks who is speaking (widow / son-daughter / other) and says the deceased's name.
2. She holds the mic and narrates freely.
3. Speech-to-text produces a transcript, shown live.
4. An LLM, told who the speaker is, extracts persons as strict JSON (or an offline rule parser does, when no API key is set).
5. A deterministic rules engine, not the LLM, decides Class I heirs.
6. A family tree is drawn and **read back in Hindi**.
7. She corrects by voice ("Nahi, Mahesh chhota hai"); only the affected person is patched.
8. On "Theek hai", the app produces a heir table, document checklist and draft Hindi affidavit.

## Quick start

Requires only Docker. **No API keys are needed to start.**

```bash
git clone <your-repo-url> waaris-vaani
cd waaris-vaani
docker compose up --build
# open http://localhost:3000
```

Without any key the app runs in **demo mode**: browser speech recognition (Chrome/Edge), the offline rule-based parser, and browser text-to-speech. Features that need a key show a "key not set" message instead of failing.

To enable LLM extraction and server-side speech-to-text:

```bash
cp .env.example .env
# edit .env, then
docker compose up --build
```

## Documentation index

| File | What it covers |
|---|---|
| [REQUIREMENTS_FUNCTIONAL.md](REQUIREMENTS_FUNCTIONAL.md) | User stories, functional requirements, acceptance criteria |
| [REQUIREMENTS_NON_FUNCTIONAL.md](REQUIREMENTS_NON_FUNCTIONAL.md) | Performance, accessibility, privacy, reliability, cost |
| [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md) | Architecture, flows, state machine, degradation matrix |
| [BACKEND.md](BACKEND.md) | FastAPI services, rules engine, fallback parser, document generation |
| [FRONTEND.md](FRONTEND.md) | React app, screens, voice state machine, accessibility |
| [DATABASE.md](DATABASE.md) | SQLite schema, retention, seed data |
| [API_SPEC.md](API_SPEC.md) | REST endpoints with request/response examples |
| [AI_VOICE_DESIGN.md](AI_VOICE_DESIGN.md) | STT/TTS, prompts, JSON schema, noise and dialect handling |
| [SECURITY.md](SECURITY.md) | Threat model, privacy, DPDP alignment, prompt-injection defences |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Docker, compose, env vars, hosting a live link |
| [TESTING.md](TESTING.md) | Unit, golden-transcript and end-to-end tests, demo checklist |
| [SUBMISSION_GUIDE.md](SUBMISSION_GUIDE.md) | Hackathon checklist, 3-minute video script, pitch deck text, build plan |

## Tech stack

| Layer | Choice | Reason |
|---|---|---|
| Frontend | React + Vite + TypeScript | Fast build, large ecosystem |
| Speech-to-text | Browser Web Speech API (`hi-IN`) by default; optional Whisper / Wispr Flow via server | Works with no key |
| Text-to-speech | Browser `speechSynthesis` (`hi-IN`) | Works with no key |
| Backend | Python 3.12 + FastAPI | Typed, quick to build |
| Extraction | Pluggable LLM provider, offline rule parser fallback | Starts without keys |
| Rules | Deterministic Python module | Auditable, never delegated to the LLM |
| Database | SQLite via SQLAlchemy | Zero setup, one file |
| Packaging | Single Docker image, port 3000 | One-command start |

## Repository layout

```
waaris-vaani/
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── README.md  (+ the docs listed above)
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, static file serving
│   │   ├── config.py            # env settings, feature flags
│   │   ├── db.py                # engine, session, migrations
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── routes/              # cases, transcripts, corrections, documents
│   │   ├── services/
│   │   │   ├── extraction.py    # provider adapter + validation
│   │   │   ├── fallback_parser.py
│   │   │   ├── glossary.py
│   │   │   ├── rules.py         # Hindu Succession Act Class I
│   │   │   ├── tree.py
│   │   │   ├── readback.py
│   │   │   └── documents.py     # checklist + affidavit
│   │   └── prompts/             # extraction and patch prompts
│   └── tests/
└── frontend/
    └── src/
        ├── App.tsx
        ├── api/
        ├── voice/               # STT, TTS, state machine
        ├── components/          # MicButton, Tree, Transcript, QuestionCard...
        ├── screens/
        └── i18n/hi.ts
```

## Scope and honest limits

- Hindu succession only; deceased male; no will.
- Adopted children, second marriages, disputes, other religions and missing persons are detected and **referred to a lawyer**, not handled.
- State forms and procedures differ. This is a preparation aid, not a replacement for the official portal.
- Recognition of heavy dialects can be wrong, which is why every output goes through a spoken read-back and operator verification.
- No Aadhaar numbers or other identity numbers are collected by the app.

## Limitations

- **Browser STT support:** Default voice recognition uses the Web Speech API (`hi-IN`), which works in Chrome and Edge on `localhost` or HTTPS. Firefox and Safari fall back to typed input or optional server STT.
- **Offline fallback parser:** When no LLM API key is configured, the rule-based parser handles standard narration patterns and the 5 built-in samples, but can miss long, rambling, or heavily dialectal sentences.
- **Ephemeral storage:** SQLite data auto-deletes after `RETENTION_HOURS` (default 24 h) and is not intended for long-term archival or multi-operator accounts.
- **Legal review required:** The rules table and Hindi affidavit template are a hackathon prototype and must be reviewed by a lawyer before any real-world CSC pilot.

## License

MIT (placeholder, change as needed).
