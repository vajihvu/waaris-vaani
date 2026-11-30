# Submission Guide (Round 1 prototype)

Deadline: **30 Nov, 11:59 pm**. You can submit **only once**, so use the checklists below. Submission has three parts: GitHub code, a YouTube demo video, and a PDF pitch deck. A live link is optional (small bonus).

## 1. Requirements checklist

### 1.1 GitHub code

- [ ] Repository is **public**
- [ ] `docker-compose.yml` at the repo root
- [ ] App is exposed on a port in compose (`ports: - "3000:3000"`)
- [ ] Opening that port shows **the app's main screen**, not a default server page
- [ ] App starts and shows the main screen with **no secret keys**
- [ ] Features that need a key show a **"key not set"** message
- [ ] `.env.example` with **placeholder** values; app starts **without** a `.env`
- [ ] **About 300+ lines of your own code**, written during the hackathon (not a lightly edited template)
- [ ] README explains how to run it in 3 commands
- [ ] No keys committed anywhere in the history (run `gitleaks detect`)
- [ ] Friend test passed on another machine

Rough own-code budget (so it clearly passes the 300-line bar):

| Area | Approx. lines |
|---|---|
| `fallback_parser.py`, `glossary.py`, `numbers_hi.py` | 250-350 |
| `rules.py`, `tree.py`, `readback.py`, `documents.py` | 250-350 |
| Routes, models, schemas, config | 250-350 |
| Frontend voice layer, state, components | 500-800 |
| Tests | 200-300 |

### 1.2 Demo video (YouTube)

- [ ] 3 minutes or less
- [ ] Public or unlisted
- [ ] Shows the product **working**, not slides
- [ ] Audio is clear (record the narration into a good mic, not the laptop fan)
- [ ] Link works in a private window

### 1.3 Pitch deck (PDF)

- [ ] **Words are real text**, not images of text (export from Slides/PowerPoint/Canva as text-based PDF; check you can select and copy the text)
- [ ] Covers all four required sections (below)
- [ ] Reasonable length (6-8 slides)

### 1.4 Live link (optional)

- [ ] HTTPS (needed for the microphone)
- [ ] Key set server-side or demo mode stated clearly
- [ ] Short retention (for example 2 hours) and the "not legal advice" banner visible

## 2. Demo video script (about 2 min 50 s)

| Time | Scene | What to show | What to say |
|---|---|---|---|
| 0:00-0:15 | Problem | A rejected-form image or a simple still, then the CSC counter | "After a death, a widow must list her legal heirs. She knows her family, but a form can't hear 'meri saas' or 'mere devar'. Forms get rejected and families make three or four trips." |
| 0:15-0:30 | Insight | One slide: the same word, two speakers | "Kinship words depend on who is speaking. 'Saas' from a widow means the deceased's mother. That is the core of Waaris Vaani." |
| 0:30-0:50 | Start | Welcome screen on a phone, consent, choose "Patni" | "She taps once, and she never types." |
| 0:50-1:30 | Narrate | Real voice: "Mere pati Ramlal ji guzar gaye. Do bete, Suresh aur Mahesh, ek beti Geeta, uski shaadi Kanpur mein hui. Saas abhi hain." Live transcript, then the tree | "She says it the way she would tell a neighbour. The app builds the tree and marks the mother correctly." |
| 1:30-1:50 | Read-back | App speaks the tree back in Hindi | "It reads the family back so she can check it herself." |
| 1:50-2:15 | Correction | Say: "Nahi, Mahesh chhota hai." Only Mahesh's card changes. Then a question card: "Maa ka naam kya hai?" answered by voice | "She corrects by voice. Only that person changes." |
| 2:15-2:40 | Outputs | Documents tab: heir table, checklist, affidavit with the verification banner | "The operator gets a heir list, a document checklist and a draft affidavit. The law part is a fixed rules table, not the AI." |
| 2:40-2:50 | Safety and close | Unsupported case ("godh liya hua beta") escalates, then the logo | "Unclear or disputed cases go to a lawyer. Waaris Vaani: speak your family, get your heirs." |

Recording tips:
- Record the screen at 1080p; use a phone for the voice scene so the mic is real.
- Use the sample narration as a fallback take, but show a real voice take at least once.
- Add Hindi captions or English subtitles for judges.
- Keep text on screen large; no scrolling.

## 3. Pitch deck: text for each slide

Write all key points as **text on the slides**.

### Slide 1: Title
**Waaris Vaani. Speak your family. Get a legal-heir list.**
Voice-first heir preparation for widows and CSC operators in Hindi-speaking India. Team: {names}. Track 01 Civic Services.

### Slide 2: Problem and solution (required section 1)
**Problem.** After a death, a family must prove who the legal heirs are to claim a bank account, pension, insurance or land. The form needs a structured heir list. The widow knows her family but tells it as a story from her own viewpoint ("meri saas", "mere devar"). Operators guess, applications are rejected over small mistakes, and families make 3-4 trips, each costing a day's wage.
**Solution.** The widow narrates her family in her own words. Waaris Vaani extracts a structured family tree, reads it back in Hindi, lets her correct it by voice, and gives the operator a heir table, a document checklist and a draft affidavit.
**How it is safe.** AI understands speech; a fixed rules table (Hindu Succession Act, Class I) decides heirs; every output is a draft for verification; unsupported cases go to a lawyer.

### Slide 3: How it works
1. Speak: Hindi with Bhojpuri/Awadhi words, no typing
2. Understand: speaker-aware extraction ("saas" from a widow means mother of the deceased)
3. Classify: deterministic rules, not AI
4. Read back and correct by voice
5. Output: heir table, checklist, draft affidavit
Mention the offline demo parser and the typed fallback.

### Slide 4: Who it is for (required section 2)
**Primary users.** Widows and elderly relatives with low literacy, mainly in rural and semi-urban UP, Bihar and MP.
**Secondary users.** Common Service Centre operators (VLEs) who prepare these applications repeatedly.
**Size (rough estimates, labelled as such).** India records roughly 8-10 million deaths a year. If even one in ten leads to a succession or heir-certificate claim, that is about 1 million families a year. CSCs number in the hundreds of thousands across the country. Verify these against the latest Civil Registration System and CSC figures before presenting.

### Slide 5: What it depends on (required section 3)
| Dependency | Used for | If it becomes costly or stops |
|---|---|---|
| Browser Web Speech API | Default speech-to-text and text-to-speech | Switch to server STT (Whisper or Wispr Flow) or typed input; sample narrations still work |
| Wispr Flow / Whisper | Higher-accuracy speech recognition for dialects | Provider interface allows a swap; browser STT remains the free fallback |
| LLM (small, fast model; pluggable) | Understanding the narration and corrections | Offline rule-based parser takes over automatically; costs capped at about 3 short calls per case; a self-hosted open model can replace the API |
| Rules table (own code) | Deciding Class I heirs | No external dependency; reviewed by a lawyer |
| SQLite and Docker | Storage and packaging | No cloud dependency; data auto-deletes after 24 hours |
**Cost note.** Default mode costs nothing. With an LLM, each case uses a few short calls, so cost per case is a small fraction of the fee a family pays for a single wasted trip.
**Privacy.** No ID numbers collected; audio not stored; optional name pseudonymisation before the LLM.

### Slide 6: Launch plan (required section 4)
1. **Weeks 1-4, learn:** shadow 5-10 CSC operators in one district (for example around Kanpur or Lucknow); collect real narrations and rejected-form reasons; get a lawyer to review the rules table and affidavit.
2. **Weeks 5-8, pilot:** put the tool on 5 CSCs. Measure first-attempt acceptance, visits per case and operator minutes per case against their current numbers.
3. **Months 3-6, grow:** use the pilot numbers to approach CSC district managers and CSC SPV partners; add a per-operator dashboard; extend glossaries to Bhojpuri, Marathi, Tamil, Telugu and Bengali.
4. **Business model:** free for families; a small per-case or monthly fee for operators; CSC and NGO partnerships; later, a state-specific edition for legal-aid bodies.
5. **Trust:** a clear "draft, not legal advice" stance, transparent data deletion, lawyer review of the rules.

### Slide 7: Impact and metrics
- First-attempt acceptance rate (target: from roughly half to over 80%; baseline to be measured in the pilot)
- Visits per case (target: 1-2)
- Operator preparation time (target: under 10 minutes)
- Read-back correction rate (where speech or kinship mapping fails)

### Slide 8: Risks and honesty
- A wrong heir list could cause a wrong or disputed claim: mitigated by rules, flags, read-back, operator verification and escalation
- Dialect recognition errors: glossary, confidence flags, typed fallback
- Succession law varies by religion and state: the prototype covers Hindu, male deceased, no will only
- Next steps: more languages, state rules, a lawyer-reviewed template, a pilot

## 4. Build plan (about 50 hours)

Today is 28 Nov evening, so you have until 30 Nov 11:59 pm. Suggested split for 3-4 people.

| Block | Backend | Frontend | Docs / video |
|---|---|---|---|
| **Sat night (4 h)** | Repo, Dockerfile, compose, FastAPI skeleton, `/health`, `/config`, SQLite models | Vite scaffold, Hindi strings, welcome and setup screens | Finalise name, outline, collect sample narrations |
| **Sun morning (5 h)** | Glossary, numbers, fallback parser, **rules engine + tests** | MicButton, Web Speech STT, live transcript, typed fallback | Draft deck text |
| **Sun afternoon (5 h)** | Transcripts route, extraction orchestrator, read-back, tree data | API client, tree rendering, read-back player (TTS) | Record rough video clips |
| **Sun night (4 h)** | Corrections, questions, confirm, documents | Correction and question flows, documents view, print | Review deck, add live-link notes |
| **Mon morning (4 h)** | LLM adapter + prompts (optional), escalation flags, cleanup job, rate limits | Error states, banners ("key not set", demo mode), accessibility pass | Golden tests, startup script |
| **Mon afternoon (4 h)** | Bug fixing, friend test on a clean machine | Mobile polish on a real phone | Record final video, export deck as a **text PDF** |
| **Mon evening (2 h)** | **Freeze.** Final `docker compose up` from a fresh clone | | Upload video, check links, **submit before 11:59 pm** (aim for 9 pm) |

Priority cut line if time runs short (build in this order, stop when out of time):
1. Docker starts with no keys and shows the app
2. Fallback parser + rules + tree + read-back (demo mode end to end)
3. Spoken correction
4. Documents (heir table, checklist, affidavit)
5. LLM extraction
6. Server STT, undo, indicative shares, live link

## 5. Final submission day checklist

- [ ] `git clone` into a new folder, `docker compose up --build`, no `.env`: works
- [ ] README top section shows the 3-command run
- [ ] Repo is public; no secrets in history
- [ ] Video uploaded, link opens in a private window, 3:00 or shorter
- [ ] Deck PDF: text is selectable, all 4 required sections present
- [ ] Optional live link tested on a phone over HTTPS
- [ ] Submission made by the team lead (check who can submit on the portal) before 30 Nov, 11:59 pm

## 6. Likely judge questions and short answers

| Question | Answer |
|---|---|
| Why voice and not a form? | The user cannot read or type the portal, and kinship terms depend on the speaker, so a story captures what a dropdown cannot. |
| Why not let the AI decide the heirs? | Law must be auditable and testable, so a fixed rules table decides and AI only understands speech. |
| What if the speech recognition is wrong? | Spoken read-back, confidence flags, a typed fallback and operator verification catch it. |
| What if the AI service is unavailable? | An offline parser takes over, and the app still starts and runs with no keys. |
| Is this legal advice? | No. It prepares a draft; the operator or a lawyer verifies it. |
| How is it different from a chatbot with a mic? | It is built around one task: speaker-aware kinship extraction, a rules engine and a correction loop. Voice is the input, the read-back is the quality check. |
| How would you scale it? | Add languages and state rules, move to Postgres, add operator accounts, and pilot with CSCs. |
