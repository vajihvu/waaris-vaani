# Antigravity Prompt — Waaris Vaani

## Project context

**Waaris Vaani** (वारिस वाणी) is a voice-first legal-heir preparation app for the
*India Runs on Voice* hackathon (Scaler × Wispr Flow, Track 01: Civic Services).

A CSC operator or widow narrates a family in Hindi/Hinglish. The app:
1. Transcribes speech → cleans → extracts persons via LLM or offline rule-parser
2. Applies deterministic Hindu Succession Act Class I rules
3. Reads the tree back in Hindi, accepts voice corrections
4. Produces a heir table, document checklist, and draft Hindi affidavit

## Repository layout (target spec)

```
waaris-vaani/
├── docker-compose.yml  Dockerfile  .env.example  .gitignore  .dockerignore
├── README.md  + 12 supporting .md docs at root
├── ANTIGRAVITY_PROMPT.md   ← this file
├── PROGRESS.md             ← phase tracking
├── scripts/
│   ├── startup_check.sh
│   └── seed_demo.sh
├── backend/
│   ├── requirements.txt  pyproject.toml  pytest.ini
│   ├── app/
│   │   ├── __init__.py  main.py  config.py  db.py  models.py  schemas.py  security.py
│   │   ├── data/        samples.json
│   │   ├── routes/      __init__.py health.py cases.py transcripts.py corrections.py
│   │   │                deps.py documents.py
│   │   ├── services/
│   │   │   ├── __init__.py domain.py glossary.py numbers_hi.py
│   │   │   ├── rules.py fallback_parser.py extraction.py patch.py cleanup.py
│   │   │   ├── readback.py tree.py documents.py pseudonymise.py stt_server.py
│   │   │   └── providers/ __init__.py base.py none.py anthropic.py openai.py
│   │   └── prompts/     extract.md patch.md
│   └── tests/
│       ├── __init__.py  conftest.py
│       ├── test_rules.py  test_fallback_parser.py  test_glossary.py
│       ├── test_numbers_hi.py  test_readback.py  test_tree.py
│       ├── test_api.py  test_golden.py  test_llm_and_stt.py  test_security.py
│       └── golden/      g01..g14 .json + run_golden.py
└── frontend/
    ├── package.json  vite.config.ts  vitest.config.ts  tsconfig*.json  index.html
    ├── eslint.config.js  playwright.config.ts
    ├── public/  favicon.svg
    ├── e2e/     waaris.spec.ts
    └── src/
        ├── main.tsx  App.tsx  App.test.tsx  index.css  vite-env.d.ts
        ├── api/      client.ts
        ├── voice/    stt.ts tts.ts intents.ts intents.test.ts
        ├── components/
        │   AffidavitView.tsx  BannerNotice.tsx  ChecklistView.tsx  ChoiceButtons.tsx
        │   FamilyTree.tsx  HeirTable.tsx  LiveTranscript.tsx  MicButton.tsx
        │   OperatorTypeBox.tsx  QuestionCard.tsx  ReadbackPlayer.tsx  SamplePicker.tsx
        ├── screens/
        │   WelcomeScreen.tsx  SetupScreen.tsx  NarrateScreen.tsx  ReviewScreen.tsx
        │   CaseScreen.tsx  DocumentsScreen.tsx  EscalationScreen.tsx  DemoScreen.tsx
        ├── hooks/     useCase.ts
        ├── store/     voiceStore.ts
        ├── i18n/      hi.ts
        └── test/      setup.ts
```

## Completed phases

| Phase | Title | Status |
|-------|-------|--------|
| 0 | Plan | ✅ |
| 1 | Skeleton + Docker | ✅ |
| 2 | Domain core | ✅ |
| 3 | Fallback parser + readback + tree | ✅ |
| 4 | Database + API | ✅ |
| 5 | Frontend voice flow | ✅ |
| 6 | Documents, escalation, security | ✅ |
| 7 | LLM + server STT | ✅ |
| 8 | Polish, tests, CI | ✅ |
| 9 | Demo prep | ✅ |

## Key design constraints

- **Offline-first**: zero API keys needed; LLM + server-STT degrade gracefully.
- **Deterministic rules**: `rules.py` decides heir class — never the LLM.
- **Privacy**: zero-PII logs, ephemeral SQLite (auto-deleted after `RETENTION_HOURS`),
  optional name pseudonymisation before LLM calls.
- **Scope**: Hindu succession only; deceased male; no will. Adopted, second marriage,
  other-religion, dispute, missing-person cases are **escalated to a lawyer**.
- **Language**: Hindi UI strings are in `i18n/hi.ts`; backend uses Hindi text in
  `readback.py`, `documents.py`, and question text from `rules.py`.

## How to continue development with Antigravity

```
cd "c:\Users\Bushra\projects\Waaris Vaani"
# backend tests
cd backend && python -m pytest -q
# frontend tests
cd frontend && npm test -- --run
# run app (no Docker needed)
cd backend && uvicorn app.main:app --reload --port 3000
```

Point the browser at http://localhost:3000.
