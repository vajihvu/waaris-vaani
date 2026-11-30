# Antigravity Build Prompts for Waaris Vaani

How to use this file:

1. Put the 13 docs (README.md, BACKEND.md, etc.) in the repo root and open that folder in Antigravity.
2. Paste the **Master Prompt** once at the start. If your version supports workspace rules, save it there too. If not, paste it at the start of every new chat, because the agent forgets between chats.
3. Then run the **phases in order**, one at a time. Do not paste the next phase until the checks for the current one pass.
4. Use the planning mode (if you have one) for Phases 0, 2, 3 and 4. Use the fast mode for UI polish in Phases 5 and 8.
5. After every phase: run the commands listed, commit, then move on.

---

## Order at a glance

| Phase | What | Why this order | Time |
|---|---|---|---|
| 0 | Read docs, write a plan, no code | Agent aligns with the docs before building | 15 min |
| 1 | Docker + FastAPI skeleton + React shell, no keys | Proves the hardest submission rule early | 2 h |
| 2 | Pure-Python core: glossary, numbers, rules + tests | The most valuable logic, no dependencies | 3 h |
| 3 | Fallback parser, read-back, tree builder + golden tests | Makes demo mode work with no keys | 3 h |
| 4 | Database + API routes | Connects the core to HTTP | 4 h |
| 5 | Frontend voice flow | The visible product | 6 h |
| 6 | Documents, escalation, safety, cleanup | Finishes the end-to-end story | 3 h |
| 7 | LLM adapter + server STT (optional, behind flags) | Upgrade, not a dependency | 3 h |
| 8 | Polish, accessibility, e2e tests, CI | Quality and the friend test | 3 h |
| 9 | Demo prep | Video and deck support | 2 h |

Phases 4 and 5 can run in parallel in two agents if you have the Agent Manager: the frontend builds against `API_SPEC.md` using mock responses while the backend is built. Merge and test together afterwards.

**Cut line if time runs short:** finish 1, 2, 3, 4, 5, 6 before touching 7. Phase 7 is a bonus.

---

# MASTER PROMPT (paste first)

```
You are a senior full-stack engineer helping me build "Waaris Vaani", a voice-first web app
for a hackathon (India Runs on Voice, Scaler x Wispr Flow, Track 01 Civic Services).

PRODUCT
A widow or elderly relative narrates her family in Hindi (with Bhojpuri/Awadhi kinship words
and some English). The app extracts people as structured data, applies a fixed rules table
(Hindu Succession Act, Class I heirs) to classify heirs, draws a family tree, reads it back
aloud in Hindi, lets her correct by voice, and produces a heir table, document checklist and
draft Hindi affidavit for a CSC operator to verify. Scope: Hindu, male deceased, no will.

SOURCE OF TRUTH
Read these files in the repo root before writing code, and follow them: README.md,
REQUIREMENTS_FUNCTIONAL.md, REQUIREMENTS_NON_FUNCTIONAL.md, SYSTEM_DESIGN.md, BACKEND.md,
FRONTEND.md, DATABASE.md, API_SPEC.md, AI_VOICE_DESIGN.md, SECURITY.md, DEPLOYMENT.md,
TESTING.md, SUBMISSION_GUIDE.md. If a doc is unclear or you want to deviate, tell me first.

HARD CONSTRAINTS (the build is rejected if any is broken)
1. `docker compose up --build` starts the app with NO .env file and NO secret keys.
2. docker-compose.yml exposes port 3000, and http://localhost:3000 shows the real app main
   screen (the React UI), not a default server page.
3. Features needing a key (LLM, server speech-to-text) must show a "key not set" message
   instead of crashing. Default mode = browser speech recognition + offline fallback parser
   + browser text-to-speech.
4. Provide .env.example with placeholder values only. Never commit real keys.
5. Write the code yourself, at least 300 lines of original code. No template with tiny edits.
6. The repo is public, so no secrets, no personal data and no generated junk in git.

DESIGN RULES
- The LLM may extract and patch people, but it never decides who inherits. Heir
  classification lives in deterministic, unit-tested Python (rules.py).
- Spoken read-back text is generated from templates, never from an LLM.
- Kinship words are relative to the speaker: pass speaker_relation into extraction.
- Do not collect Aadhaar or other ID numbers. Do not store audio. Do not log names or
  transcripts. Cases auto-delete after RETENTION_HOURS (default 24).
- Unsupported cases (adopted, second marriage, other religion, will, dispute, missing
  person, female deceased) escalate to "consult operator or lawyer".
- Every output carries a "draft, verify before use, not legal advice" notice.

STACK
Backend: Python 3.12, FastAPI, SQLAlchemy 2, Pydantic v2, SQLite, pytest, ruff.
Frontend: React 18, Vite, TypeScript (strict), TanStack Query, Zustand, vitest.
Packaging: one Dockerfile (multi-stage), one container serving the built frontend and /api.

HOW TO WORK
- Work ONE PHASE at a time. I will give you each phase prompt. Do not start later phases.
- At the start of a phase, state a short plan. At the end, list files created or changed,
  commands you ran, test results, and anything left undone.
- Run the tests and the app yourself and show real output. Do not claim something works
  without running it.
- Commit after each phase with a clear message.
- Keep functions small and typed. No dead code, no TODO placeholders presented as done.
- Do not add features beyond the docs. Ask me if something is ambiguous.
- Keep a short PROGRESS.md: phase, status, known issues.
```

---

# PHASE 0: Read and plan (no code)

```
PHASE 0. Do not write code yet.
1. Read all docs listed in the master prompt.
2. Produce an implementation plan: the final file tree, the list of modules with one line each,
   the order of work for Phases 1 to 9, and the 5 riskiest points (for example Docker serving
   static files, Web Speech API support, kinship resolution, correction patches, startup with
   no keys).
3. List any contradictions or gaps you found between the docs, with your proposed fix.
4. Create PROGRESS.md with the phase list.
Stop and wait for my approval.
```

Check: the plan matches the docs. Reply "approved" or fix anything wrong.

---

# PHASE 1: Skeleton that starts with no keys

```
PHASE 1: Project skeleton and Docker.

Build:
- backend/app/main.py: FastAPI app. Routes /api/health and /api/config (flags: llm_enabled,
  stt_server_enabled, demo_mode, retention_hours, scope, samples from data/samples.json).
  Mount the built frontend from /app/static at "/" AFTER the /api routes, with html=True.
- backend/app/config.py: pydantic-settings Settings; every key optional; empty string = not set.
- backend/app/data/samples.json with the 3 sample narrations from DATABASE.md.
- backend/requirements.txt (pinned).
- frontend: Vite + React + TypeScript strict. A Hindi welcome screen with the scope note,
  consent button, and a banner that reads /api/config and shows demo mode or "key not set".
  Strings in src/i18n/hi.ts. Large type, 360px-wide mobile first.
- Dockerfile (multi-stage, non-root user) and docker-compose.yml exactly per DEPLOYMENT.md
  (port 3000, volume for /app/data, healthcheck, optional env via ${VAR:-} substitutions,
  no required env_file).
- .env.example, .gitignore, .dockerignore.
- scripts/startup_check.sh from TESTING.md.

Verify (run these and show output):
  rm -f .env && docker compose up --build -d
  curl -s localhost:3000/api/health
  curl -s localhost:3000/api/config
  curl -s localhost:3000/ | head   # must be the React index.html, not a default page
  bash scripts/startup_check.sh
```

Check: the browser at `localhost:3000` shows the Hindi welcome screen with a demo-mode banner. Commit.

---

# PHASE 2: Domain core (pure Python, no web, no DB)

```
PHASE 2: Domain core. Pure functions and dataclasses, fully unit tested.

Build in backend/app/services/:
- glossary.py: kinship terms and the (speaker_relation, term) -> relation_to_deceased mapping
  from BACKEND.md. Unknown pairs return "other". Support Devanagari and Roman variants.
- numbers_hi.py: Hindi number words and fractions (ek, do, teen, saadhe teen, dedh, dhai, sava,
  paune), digits, Devanagari digits.
- rules.py: classify(persons) -> Class I / II / OTHER / NOT_APPLICABLE / UNKNOWN with
  reason_hi and reason_en, per the table in BACKEND.md. class_ii_applicable(). Optional
  indicative_shares() using fractions.Fraction (widow(s) together one share; each son, daughter
  and mother one share; each predeceased child's descendants together one share).
- A Person dataclass (or Pydantic model) matching DATABASE.md fields.

Tests in backend/tests/: test_rules.py, test_glossary.py, test_numbers_hi.py covering every
row in TESTING.md sections 2.1 to 2.3.

Verify: `cd backend && pytest -q` all green; `ruff check .` clean. Show the output.
```

Check: tests are green and the share examples (1/5 each, and 1/3, 1/3, 1/6, 1/6) pass. Commit.

---

# PHASE 3: Fallback parser, read-back, tree (still no DB)

```
PHASE 3: Offline extraction and presentation logic.

Build in backend/app/services/:
- fallback_parser.py: rules-based extractor per BACKEND.md section 5. Input: transcript,
  speaker_relation, deceased_name. Output: the same structure as the LLM schema in
  AI_VOICE_DESIGN.md (persons, questions, flags). Handle: counts ("do bete"), names after
  counts, alive/deceased words (guzar gaye, nahi rahe, hain, abhi), residence with "mein",
  marriage ("shaadi hui"), chhota/bada, self-correction (last wins), unsupported-case keywords,
  too-short input (raise AudioUnclear). Confidence 0.6 for all fallback output.
- readback.py: Hindi and Roman-Hindi sentences from templates in BACKEND.md section 8. Must
  end with the confirmation question. Correct singular and plural forms.
- tree.py: returns nodes (id, label, kind, alive, x, y) and edges per API_SPEC.md.
- A patch applier (apply_ops) supporting update, add, remove, relink on a list of persons,
  with a before-snapshot for undo.
- A rule-based correction parser for the fallback path: handles "Nahi, X chhota hai",
  "X ki shaadi Y mein hui", "ek aur beti hai, Z", "saas ka naam Z hai", "X guzar gaya".

Golden tests: create backend/tests/golden/ with the 14 cases in TESTING.md section 3 and a
harness that reports relation accuracy, alive accuracy, name match and escalation recall.
Also test_fallback_parser.py, test_readback.py, test_tree.py.

Verify: `pytest -q` green; print the golden-test accuracy summary. Target at least 90 percent
relation accuracy on g01 to g08 with the fallback parser.
```

Check: all three sample narrations produce the expected persons. Commit.

---

# PHASE 4: Database and API

```
PHASE 4: Persistence and HTTP API, exactly per DATABASE.md and API_SPEC.md.

Build:
- db.py, models.py (cases, persons, utterances, questions, change_log), schemas.py.
  Foreign keys on, WAL mode, create_all at startup, data dir auto-created.
- routes: POST /api/cases (consent required), GET /api/cases/{id}, DELETE,
  POST /transcripts, POST /corrections, POST /answers, POST /undo, POST /confirm,
  GET /tree, /heirs, /checklist, /affidavit?format=json|html|text, /export,
  POST /audio (returns 501 STT_UNAVAILABLE when no key), GET /api/metrics.
- services/extraction.py: orchestrates provider -> validate -> normalise -> merge. For now the
  only provider is the fallback parser; define the LLMProvider interface and a "none" provider.
- Case state machine and optimistic concurrency (version, 409 CONFLICT).
- Question generation (one at a time) per AI_VOICE_DESIGN.md section 5.
- Error format with code, message_hi, message_en. Request ID header.
- documents.py: checklist and Hindi affidavit template from BACKEND.md section 9.
- cleanup.py: background task that deletes expired cases every 30 minutes.

Tests: API tests per TESTING.md section 4 using FastAPI TestClient.

Verify: `pytest -q` green. Then run the container and execute a full flow with curl: create case,
post sample 1, post a correction, answer a question, confirm, fetch affidavit. Show outputs.
```

Check: the curl flow works end to end. Commit.

---

# PHASE 5: Frontend voice flow

```
PHASE 5: Frontend flow, per FRONTEND.md.

Build:
- src/api: typed client for API_SPEC.md endpoints, error mapping, 20s timeout, one retry.
- src/voice/stt.ts: Web Speech API (hi-IN, interim results, continuous), tap-to-toggle, 4s
  silence auto-stop, restart if it ends early, feature detection. src/voice/tts.ts:
  speechSynthesis hi-IN, rate 0.85, sentence-by-sentence with per-sentence events, barge-in
  cancel. src/voice/intents.ts: keyword intents (CONFIRM, CORRECT, REPLAY, STOP) per
  AI_VOICE_DESIGN.md section 6, with vitest tests.
- Zustand store for voice state (Idle, Listening, Processing, Speaking, Error).
- Screens: Welcome/consent, Setup (3 big speaker buttons: Patni / Beta-Beti / Anya, deceased
  name by voice or typing), Narrate (giant mic button, live transcript, hint chips), Review
  (family tree SVG, ReadbackPlayer with highlighted sentence, "Haan, badalna hai" and
  "Theek hai" buttons), QuestionCard (spoken question with 2 to 3 answer buttons).
- Always-visible fallbacks: "Type karein" box and a Sample picker (loads samples from
  /api/config). Show clear Hindi messages for mic permission denied, unsupported browser,
  unclear audio, and three failed attempts.
- Case ID in the URL and localStorage so a refresh resumes.

Rules: 18px body text, 96px mic button, 48px touch targets, colour never the only signal,
aria labels in Hindi, prefers-reduced-motion respected.

Verify: `npm run lint && npm test && npm run build`, then docker compose up and walk through:
Sample 1 -> tree -> read-back -> typed correction "Nahi, Mahesh chhota hai" -> question
answered. Take screenshots at 360px width.
```

Check: do the flow on Chrome with a real mic. Commit.

---

# PHASE 6: Documents, escalation and safety

```
PHASE 6: Finish the end-to-end story and harden it.

Build:
- Documents view: tabs for Heir table, Checklist, Affidavit. Verification banner at the top.
  Print stylesheet per FRONTEND.md section 10. Operator acknowledgement for flagged people
  before confirm.
- Escalation screen for unsupported cases, with a "print what was captured" option.
- "Meri jaankari hata do" button that calls DELETE and returns to the welcome screen.
- Banners: demo mode, key not set, scope, retention notice.
- Security per SECURITY.md: security headers (CSP, nosniff, referrer policy, frame deny,
  permissions policy microphone=self), per-IP rate limiting, input size limits, JSON logs
  with request ID and no names or transcripts.
- Non-root container check and a log grep test proving no names appear in logs.

Verify: complete flow in the browser; trigger escalation with the narration "godh liya hua beta
hai"; confirm deletion works; show response headers with curl -I; run the log grep.
```

Check: the whole demo works with no keys. Commit and tag `v0.1-demo-ready`.

---

# PHASE 7: LLM and server STT (optional, behind flags)

```
PHASE 7: Optional upgrades. The app must still start and work with no keys.

Build:
- providers/anthropic.py and providers/openai.py implementing LLMProvider.complete_json with
  timeout and temperature 0. Select by LLM_PROVIDER env. No key means provider "none".
- prompts/extract.md and prompts/patch.md exactly as in AI_VOICE_DESIGN.md sections 3 and 4.
  Validate output with Pydantic. On invalid JSON retry once with the validation error, then
  fall back to the fallback parser and set provider = "fallback".
- Optional pseudonymisation (PSEUDONYMISE_NAMES) mapping names to P1, P2 and back.
- stt_server.py adapter for Whisper (and a Wispr Flow adapter if its API is available to us).
  Frontend: show an upload/record-to-server option only when /api/config says
  stt_server_enabled.
- Frontend banner "AI sewa ka upyog ho raha hai" when the LLM is active.

Tests: mock the provider; test valid, invalid, timeout and no-key paths; test the injection
golden case g13.

Verify: run once with no keys (everything unchanged) and once with a key in .env (provider
shown as "llm" in the extraction metadata). Show both outputs.
```

Check: no-keys path still passes `startup_check.sh`. Commit.

---

# PHASE 8: Polish, tests, CI

```
PHASE 8: Quality pass.

Do:
- Playwright e2e test per TESTING.md section 5 (with a stubbed SpeechRecognition).
- Accessibility: keyboard flow, focus order, aria-live announcements, 200% zoom, Lighthouse
  accessibility at least 90. Fix what it finds.
- Mobile pass at 360x640. Vertical list fallback for the tree on narrow screens.
- Error states for every API failure with Hindi messages.
- Performance: bundle under 300 KB gzipped, lazy-load tree and documents.
- GitHub Actions workflow per TESTING.md section 9.
- Rewrite README.md quick start so it is 3 commands. Update PROGRESS.md.
- Run ruff, mypy, eslint and tsc; fix everything.

Verify: all tests green; `bash scripts/startup_check.sh` passes from a fresh clone in a new
folder; report line counts of original code (backend and frontend) to confirm it is above 300.
```

Check: **do the friend test** on another machine.

---

# PHASE 9: Demo prep

```
PHASE 9: Demo support.

Do:
- Add a /demo route (or a hidden toggle) with a clean sequence: Sample 1, correction, question,
  documents, and an escalation example, so the video recording is smooth.
- Add 2 more sample narrations that show off the speaker-aware kinship (one spoken by a son,
  one with a predeceased son and grandchildren).
- Write scripts/seed_demo.sh to prepare the demo state.
- Produce a one-page DEMO_NOTES.md: exact phrases to say into the mic, in order, with expected
  on-screen results, plus a fallback if the mic fails.
- List any known issues honestly in README.md under "Limitations".
```

---

# Handy fix-it prompts

**When something breaks:**
```
The last change broke <thing>. Reproduce it, show me the failing command output, find the root
cause, fix it with the smallest change, add a test that would have caught it, and rerun the
full test suite. Do not refactor unrelated code.
```

**When the agent drifts or over-builds:**
```
Stop. Re-read PROGRESS.md and the master prompt. List what you changed that is outside the
current phase. Revert anything that is not required. Then continue only with the current phase.
```

**When the agent claims it works:**
```
Show me the real command output proving it, including the test summary and a curl or browser
check. If you did not run it, run it now.
```

**Before submission:**
```
Final audit. Check against SUBMISSION_GUIDE.md section 1: public-repo readiness, no secrets in
git history (scan with gitleaks if available), docker compose up with no .env, port 3000 serves
the React app, key-not-set messages, .env.example placeholders, and original line count.
Report a pass or fail for each item with evidence.
```
