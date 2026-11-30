# Functional Requirements

Priority uses MoSCoW: **M**ust (needed for the demo), **S**hould, **C**ould, **W**on't (this round).

## 1. Personas

| Persona | Description | Needs |
|---|---|---|
| **Savitri (widow)** | 55-70, low literacy, speaks Hindi with Awadhi/Bhojpuri words, uses a basic Android phone or sits at a CSC | Tell her family story once, hear it back, correct it, never type |
| **Operator (CSC VLE)** | Runs a Common Service Centre, handles many such cases, types forms daily | Fast structured output, flagged uncertainties, a checklist, a draft affidavit |
| **Son/daughter helper** | Younger relative who accompanies her | Same as Savitri, can also speak for the family |

## 2. User stories

- US-1: As a widow, I want to describe my family by speaking, so I do not have to read or type forms.
- US-2: As a widow, I want the app to understand words like *saas*, *devar* and *nanad* correctly from my point of view.
- US-3: As a widow, I want to hear the family tree read back, so I can check it.
- US-4: As a widow, I want to correct a mistake by speaking, so I do not have to start over.
- US-5: As an operator, I want a structured heir list, a document checklist and a draft affidavit, so I can submit a correct application the first time.
- US-6: As an operator, I want uncertain items highlighted, so I know exactly what to verify.
- US-7: As an operator, I want unsupported or disputed situations flagged, so I refer them correctly.
- US-8: As an operator, I want to type or fix something when speech fails, without losing progress.

## 3. Functional requirements

### 3.1 Case setup

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-001 | Create a case with deceased name and speaker relation (patni / beta-beti / anya) | M | Case is created with a UUID; speaker relation is stored and later passed to extraction |
| FR-002 | Deceased name can be given by voice or typed | M | Either path fills the same field; the user sees what was heard |
| FR-003 | Scope notice shown at start | M | Screen states "Hindu succession, no will" and "tayyari ke liye, kanooni salah nahi" |
| FR-004 | Resume a case after refresh | S | Reloading the page restores the case from its ID |

### 3.2 Voice capture

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-010 | Push-to-talk mic button with clear listening state | M | Button changes colour and shows an animated level indicator while listening |
| FR-011 | Live transcript shown while speaking | M | Interim text appears within 1 s of speech in supported browsers |
| FR-012 | Speech-to-text for Hindi (`hi-IN`) with code-mixed English words | M | Sample narrations in `AI_VOICE_DESIGN.md` are transcribed well enough to extract correctly |
| FR-013 | Optional server STT (Whisper / Wispr Flow) when a key is configured | S | `/api/config` reports `stt_server_enabled`; audio upload route works when enabled, otherwise returns a clear "key not set" message |
| FR-014 | Typed fallback input | M | An operator can type or paste a transcript; it follows the same pipeline |
| FR-015 | Sample narrations (one-tap demo) | M | At least 3 built-in narrations can be played into the pipeline for demos when no mic is available |
| FR-016 | Low-quality audio handling | M | Transcript under 5 words or very low confidence leads to "Awaaz saaf nahi aayi, kripya dobara boliye"; nothing is guessed |

### 3.3 Extraction

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-020 | Extract each person: name, relation to deceased, alive status, marital status, residence, birth order | M | Output validates against the JSON schema in `AI_VOICE_DESIGN.md` |
| FR-021 | Resolve speaker-relative kinship terms using the speaker relation | M | "saas" from a widow becomes `mother` of the deceased; from a daughter-in-law it becomes something else |
| FR-022 | Resolve counts ("do bete", "teen beti") into separate person entries | M | "Do bete, Suresh aur Mahesh" yields two sons with those names; "do bete" with no names yields two unnamed sons and a question |
| FR-023 | Offline rule-based fallback parser when no LLM key | M | App extracts the 3 sample narrations correctly with no network |
| FR-024 | Handle mid-sentence self-correction (last statement wins) | M | "Mahesh chhota hai, nahi, Suresh chhota hai" results in Suresh as the younger son |
| FR-025 | Confidence score per person; below 0.6 is flagged | S | Flagged persons show a yellow badge |
| FR-026 | Detect unsupported situations (adopted, second marriage, other religion, dispute, will mentioned) | M | Case moves to ESCALATED state with a referral message |

### 3.4 Rules engine

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-030 | Mark Class I heirs by a deterministic table; the LLM never decides inheritance | M | Unit tests cover every relation in the table |
| FR-031 | Class I: widow, son, daughter, mother, children of a predeceased son or daughter, widow of a predeceased son | M | Each is labelled "Class I" in the output |
| FR-032 | Class II (for example living father, brothers, sisters) listed as "only if no Class I heir" | S | Shown with an explanatory note |
| FR-033 | Everyone else labelled "not Class I, check with operator" | M | No silent omissions |
| FR-034 | Illustrative share calculation (per section 10 style rules) | C | Shown as "indicative only"; hidden if any person is flagged |

### 3.5 Tree and read-back

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-040 | Render a family tree: deceased in the centre, spouse, parents, children | M | Alive = green tag, deceased = grey tag; flagged = yellow badge |
| FR-041 | Generate Hindi read-back text from the structured data | M | Output follows templates in `BACKEND.md`; it is generated from data, not free LLM text |
| FR-042 | Speak the read-back with TTS at a slow rate | M | Rate about 0.85; user can replay or stop |
| FR-043 | Always end read-back with "Kya yeh sahi hai? Kuch badalna hai?" and two big buttons | M | Buttons "Haan, badalna hai" and "Theek hai" |

### 3.6 Corrections and questions

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-050 | Spoken correction produces a patch that touches only affected persons | M | After "Nahi, Mahesh chhota hai", other persons are unchanged |
| FR-051 | Ask one spoken question when ambiguous (duplicate names, missing alive status) | M | Question appears as a card and is spoken; answer by voice or tapping a choice |
| FR-052 | Corrections can add or remove a person | M | "Ek aur beti hai, Kavita" adds her; "Geeta galat bola, wo meri nanad hai" re-links her |
| FR-053 | Undo the last change | S | One-step undo per case |
| FR-054 | Change log stored | S | Every patch is stored with the original utterance |

### 3.7 Outputs

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-060 | Heir table with name, relation, status, class, flags | M | Printable view |
| FR-061 | Document checklist: death certificate, Aadhaar of all heirs, ration card, bank passbook, relationship proof, plus extras per flags | M | Checklist items are derived from the heirs found |
| FR-062 | Draft Hindi affidavit | M | Filled from data; has an "operator must verify" banner |
| FR-063 | Print / save as PDF from the browser | S | Print stylesheet is clean |
| FR-064 | Download JSON of the case | C | For operator systems integration |

### 3.8 Failure and fallback

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-070 | App starts and shows the main screen with no keys | M | `docker compose up` works with no `.env` |
| FR-071 | Missing-key features show a "key not set" message | M | No crash, no blank screen |
| FR-072 | After 3 misheard attempts, offer operator typing and keep the transcript | M | Existing transcript is preserved |
| FR-073 | Browser without speech support gets typed input and sample narrations | M | Detected at load time |

## 4. Out of scope (this round)

- Muslim, Christian, Parsi succession and state-specific amendments
- Female deceased (different succession rules)
- Wills, disputes, adoption, second marriages
- Authentication, multi-operator accounts, payments
- Direct submission to government portals
- Languages other than Hindi (architecture allows more; see roadmap)

## 5. Roadmap (post-hackathon, for the finale)

1. Tamil, Telugu, Marathi, Bengali kinship glossaries
2. Female-deceased and state-specific rules, reviewed by a lawyer
3. Operator dashboard with case history
4. Offline-first PWA for low connectivity
5. Pilot with a few CSCs and measure first-attempt acceptance
