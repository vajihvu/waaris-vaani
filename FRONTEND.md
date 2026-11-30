# Frontend Design

React 18 + Vite + TypeScript (strict). Mobile-first, Hindi UI, built to static files and served by the backend.

## 1. Design principles

1. **One primary action per screen.** The mic is the hero.
2. **Everything said is also shown, and everything shown can be heard.**
3. **Plain Hindi, large type, high contrast.**
4. **Never blame the user.** Errors say what the app will do next.
5. **The operator can always take over** by typing, without losing progress.

## 2. Screens

| # | Screen | Purpose | Main elements |
|---|---|---|---|
| 1 | Welcome / consent | Scope notice and consent | Hindi paragraph, "Shuru karein" button, language note |
| 2 | Setup | Speaker relation and deceased name | 3 big choice buttons (Patni / Beta-Beti / Anya), mic for the name |
| 3 | Narrate | Free narration | Giant mic button, live transcript, hint chips ("beton ke naam", "beti ki shaadi kahan hui") |
| 4 | Review | Tree and read-back | Family tree, sentence-by-sentence highlight, "Haan, badalna hai" / "Theek hai" |
| 5 | Question | Ask one clarifying question | Question card, 2 to 3 answer buttons, mic |
| 6 | Escalation | Unsupported case | Referral message, "Jo bataya hai wo print karein" |
| 7 | Documents | Operator view | Tabs: Heir table, Checklist, Affidavit; Print button; verification banner |

Screens 5 and 6 can be overlays on screen 4.

## 3. Routing

```
/                    welcome
/case/:id            resumes at the correct step based on case.status
/case/:id/documents  operator documents view
```

Case ID is stored in the URL and `localStorage`, so a refresh resumes.

## 4. Voice layer (`src/voice/`)

### 4.1 Speech-to-text

```ts
// stt.ts
export interface SttEngine {
  start(onInterim: (t: string) => void, onFinal: (t: string, confidence: number) => void): void;
  stop(): void;
  supported: boolean;
}
```

- **Default engine:** `window.SpeechRecognition || window.webkitSpeechRecognition`, `lang = "hi-IN"`, `interimResults = true`, `continuous = true`, `maxAlternatives = 1`.
- **Server engine (optional):** `MediaRecorder` records `audio/webm`, uploads to `POST /api/cases/{id}/audio` when `/api/config` says `stt_server_enabled`.
- **Fallback:** typed text area and sample narrations.

Behaviours:
- Hold-to-talk and tap-to-toggle both work; tap-to-toggle is the default for elderly users.
- Auto-stop after 4 s of silence, with a gentle sound.
- Browser restarts recognition if it ends early while the user is still in "listening".
- Combine consecutive finals into a single utterance before sending.

### 4.2 Text-to-speech

```ts
// tts.ts
speak(sentences: string[], opts?: {rate?: number}): Promise<void>
```

- `speechSynthesis`, voice with `lang` starting `hi`, rate 0.85, pitch 1.0.
- Speaks sentence by sentence and fires an event per sentence so the UI highlights it.
- If no Hindi voice exists, shows the text large and displays "Awaaz uplabdh nahi hai".
- A replay button always stays visible.

### 4.3 Voice state machine

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Listening: tap mic
    Listening --> Processing: silence or tap stop
    Listening --> Idle: no speech 8s
    Processing --> Speaking: backend returns read-back
    Processing --> Error: backend or STT error
    Speaking --> Idle: finished
    Speaking --> Listening: user taps mic (barge-in cancels speech)
    Error --> Idle: message shown, mic ready
```

Barge-in rule: tapping the mic during speech cancels TTS immediately so the user can correct mid-sentence.

## 5. State management

- Server state via **TanStack Query** (`useCase(id)`, mutations for transcripts, corrections, answers, confirm).
- UI state via a small **Zustand** store: `voiceState`, `interimTranscript`, `currentSentenceIndex`, `sttEngine`.
- No global state for domain data; the server is the source of truth.

## 6. Components

| Component | Props | Notes |
|---|---|---|
| `MicButton` | `state`, `onToggle` | 96 px, pulsing ring, icon plus label "Boliye" / "Sun raha hoon" / "Soch raha hoon" |
| `LiveTranscript` | `interim`, `final` | Large text; interim in grey |
| `FamilyTree` | `tree`, `highlightId` | SVG, auto layout, see below |
| `PersonCard` | `person` | Name, relation in Hindi, tag alive/deceased, badge if flagged |
| `ReadbackPlayer` | `sentences` | Highlights the current sentence, replay/stop |
| `QuestionCard` | `question` | Spoken question, 2-3 buttons, mic |
| `ChoiceButtons` | `options` | Large buttons for the speaker relation |
| `BannerNotice` | `kind`, `text` | Demo mode, key not set, scope, verification |
| `HeirTable` | `heirs` | Sortable, printable |
| `ChecklistView` | `items` | Checkboxes for the operator |
| `AffidavitView` | `text` | Print-ready, banner on top |
| `OperatorTypeBox` | | Typed fallback; always reachable via "Type karein" link |
| `SamplePicker` | | Loads sample narrations for demos |

### Family tree layout

A simple deterministic layout, no heavy library:

```
Row 0:   Father       Mother
              │          │
Row 1:   Deceased  ─── Wife
              │
Row 2:   Son A   Son B   Daughter C
              │
Row 3:   Grandchildren (under their parent)
```

- SVG with rounded cards, 140 x 64 px, connecting lines.
- Layout function in `tree.ts` from `tree.nodes` and `tree.edges` returned by the backend (layout is data, rendering is dumb).
- Colour plus icon: green check = alive, grey cross = deceased, yellow triangle = please verify.
- Horizontal scroll with pinch zoom for more than 8 siblings; below 400 px width the tree switches to a vertical list.

## 7. Hindi copy (`i18n/hi.ts`)

Keys, not inline text:

```ts
export const hi = {
  welcome_title: "वारिस वाणी",
  welcome_body: "अपने परिवार के बारे में बोलकर बताइए। हम वारिसों की सूची तैयार करेंगे।",
  scope_note: "अभी यह सिर्फ़ हिंदू परिवारों के लिए है। यह तैयारी के लिए है, क़ानूनी सलाह नहीं।",
  consent: "आपकी जानकारी कुछ समय बाद अपने-आप हट जाएगी। क्या आप सहमत हैं?",
  mic_idle: "बोलिए",
  mic_listening: "सुन रहे हैं",
  mic_processing: "समझ रहे हैं",
  unclear: "आवाज़ साफ़ नहीं आई, कृपया दोबारा बोलिए।",
  ask_correct: "क्या यह सही है? कुछ बदलना है?",
  btn_change: "हाँ, बदलना है",
  btn_ok: "ठीक है",
  type_instead: "टाइप करें",
  verify_banner: "यह प्रारूप है। ऑपरेटर या वकील से जाँच करवाएँ।",
  key_not_set: "AI कुंजी सेट नहीं है। डेमो मोड चालू है।",
};
```

(Roman-Hindi versions of the same keys can live in `hi_roman.ts` for operators who prefer them.)

## 8. API client

`src/api/client.ts` wraps `fetch` with:
- base URL `/api`
- JSON parsing and typed responses generated from `API_SPEC.md` types
- error mapping to `{code, message_hi}`
- a 20 s timeout and one retry on network failure

Endpoints used: see `API_SPEC.md`.

## 9. Accessibility

- All buttons have `aria-label` in Hindi; the live region (`aria-live="polite"`) announces transcript results and errors.
- Focus order follows the visual order; the primary action receives focus on screen load.
- `prefers-reduced-motion` disables pulsing animation.
- Colour is never the only signal.
- Fonts: Noto Sans Devanagari, system fallback. Body 18 px, buttons 20 px.
- Keyboard: Space toggles the mic; Enter confirms.

## 10. Print styles

`@media print` hides everything but the heir table, checklist and affidavit; adds the banner at the top and the page footer "Draft prepared with Waaris Vaani. Verify before use."

## 11. Performance

- Code splitting by route; the tree and documents are lazy loaded.
- No heavy UI library; plain CSS modules and a tiny design tokens file.
- Images are inline SVG icons.
- Service worker (stretch) caches the app shell for repeat visits.

## 12. Frontend tasks (suggested order)

1. Vite scaffold, tokens, Hindi strings, routes.
2. `MicButton`, `LiveTranscript`, Web Speech STT, typed fallback.
3. API client and `useCase` hooks.
4. `FamilyTree` and `ReadbackPlayer` with TTS.
5. Correction and question flows.
6. Documents tabs and print styles.
7. Banners for demo mode and missing keys, error states.
8. Polish for mobile and accessibility.
