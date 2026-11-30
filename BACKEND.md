# Backend Design

Python 3.12, FastAPI, SQLAlchemy 2, Pydantic v2, SQLite. One process; it also serves the built frontend from `/`.

## 1. Module layout

```
backend/app/
├── main.py                # app factory, CORS, static files, startup tasks
├── config.py              # Settings (pydantic-settings), feature flags
├── db.py                  # engine, session dependency, create_all
├── models.py              # Case, Person, Utterance, Question, ChangeLog
├── schemas.py             # Pydantic API models and LLM output models
├── routes/
│   ├── health.py          # /api/health, /api/config, /api/metrics
│   ├── cases.py           # create, get, delete, confirm
│   ├── transcripts.py     # POST transcripts, POST audio
│   ├── corrections.py     # POST corrections, POST answers, POST undo
│   └── documents.py       # tree, heirs, checklist, affidavit, export
├── services/
│   ├── extraction.py      # orchestrates provider -> validate -> normalise
│   ├── providers/
│   │   ├── base.py        # LLMProvider protocol
│   │   ├── anthropic.py
│   │   ├── openai.py
│   │   └── none.py        # raises ProviderUnavailable
│   ├── fallback_parser.py # offline rules-based extractor
│   ├── glossary.py        # kinship terms and normalisation
│   ├── numbers_hi.py      # Hindi number words and fractions
│   ├── rules.py           # succession classification
│   ├── tree.py            # layout data for the frontend
│   ├── readback.py        # Hindi templates
│   ├── documents.py       # checklist and affidavit
│   ├── stt_server.py      # optional Whisper / Wispr Flow adapter
│   └── cleanup.py         # TTL deletion
├── prompts/
│   ├── extract.md
│   └── patch.md
└── tests/
```

## 2. Configuration

```python
class Settings(BaseSettings):
    app_env: str = "development"
    port: int = 3000
    database_url: str = "sqlite:///./data/waaris.db"
    retention_hours: int = 24
    llm_provider: Literal["none", "anthropic", "openai"] = "none"
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    llm_model: str = "claude-haiku-4-5"   # change via env
    llm_timeout_s: int = 15
    stt_provider: Literal["none", "whisper", "wispr"] = "none"
    stt_api_key: str | None = None
    pseudonymise_names: bool = False
    rate_limit_per_min: int = 30
```

Feature flags exposed at `GET /api/config`:

```json
{
  "llm_enabled": false,
  "stt_server_enabled": false,
  "demo_mode": true,
  "retention_hours": 24,
  "scope": {"religion": "hindu", "deceased_gender": "male", "will": false}
}
```

If a key is absent, the matching flag is `false` and nothing crashes.

## 3. Extraction pipeline

```
transcript + speaker_relation + deceased_name
   │
   ├─ preprocess: normalise Devanagari/Roman, numbers ("do" → 2), strip filler words
   ├─ choose provider: LLM if enabled, else fallback parser
   ├─ call provider with prompt + glossary hints + JSON schema
   ├─ parse JSON → validate with Pydantic
   │     └─ invalid → retry once with the validation error → else fallback parser
   ├─ post-process:
   │     ├─ normalise relation values to the enum
   │     ├─ apply self-correction rule (last statement wins)
   │     ├─ expand counts into separate persons
   │     ├─ detect unsupported flags
   │     └─ generate questions for ambiguity or missing data
   └─ merge into the case (new persons only; existing ones are kept)
```

### Merge rules for repeated narration

If the user speaks again after the first narration, new utterances are treated as **additions**, not replacements. Persons are matched by `(name, relation)`; a match updates, otherwise a new person is added. Contradictions create a question instead of overwriting silently.

## 4. Kinship glossary (`glossary.py`)

Maps spoken terms to a relation **from the speaker's point of view**, then converts to a relation to the deceased using the speaker relation.

```python
# relation_to_speaker, as the speaker says it
GLOSSARY = {
  "pati": "husband", "husband": "husband", "malik": "husband",
  "patni": "wife", "biwi": "wife",
  "beta": "son", "bete": "son", "ladka": "son", "lalla": "son",
  "beti": "daughter", "ladki": "daughter",
  "saas": "mother_in_law", "sasur": "father_in_law",
  "devar": "husband_younger_brother", "jeth": "husband_elder_brother",
  "jethani": "jeth_wife", "devrani": "devar_wife",
  "nanad": "husband_sister", "nandoi": "nanad_husband",
  "bahu": "daughter_in_law", "damad": "son_in_law",
  "pota": "grandson_via_son", "poti": "granddaughter_via_son",
  "nati": "grandson_via_daughter", "natin": "granddaughter_via_daughter",
  "bhatija": "brother_son", "bhatiji": "brother_daughter",
  "maa": "mother", "amma": "mother", "mata ji": "mother",
  "pita": "father", "babuji": "father", "bapu": "father",
  "bhai": "brother", "behen": "sister", "didi": "sister",
}
```

A second table maps `(speaker_relation, term)` to a relation to the deceased:

| Speaker | Says | Relation to deceased |
|---|---|---|
| Widow (patni) | pati | the deceased himself |
| Widow | saas | mother |
| Widow | sasur | father |
| Widow | devar / jeth | brother |
| Widow | nanad | sister |
| Widow | beta / beti | son / daughter |
| Widow | bahu | daughter-in-law (widow of predeceased son if son is dead) |
| Widow | pota / nati | grandchildren (needs `via` person) |
| Son/daughter | pita | deceased himself |
| Son/daughter | maa | mother of the speaker = wife of deceased (if the deceased is the father) |
| Son/daughter | dada / dadi | father / mother of deceased |
| Son/daughter | bhai / behen | son / daughter of deceased |

For any `(speaker, term)` not in the table, the result is `other` plus a question, never a guess.

## 5. Offline fallback parser (`fallback_parser.py`)

Purpose: keep the app functional with no key and give a resilience story. It is not a general NLP system; it handles the common narration pattern.

Approach:
1. Normalise text (Devanagari to a Roman transliteration map for the glossary words, lowercase, strip punctuation).
2. Split into clauses on `.`, `,`, "aur", "tatha", "aur ek".
3. For each clause, find a **count** (`do`, `teen`, `ek`, digits), a **relation term** from the glossary, **names** (capitalised tokens or tokens after "naam"), and **status words** (`guzar gaye`, `nahi rahe`, `swargwasi` = deceased; `hain`, `abhi` = alive).
4. Build person entries; if the count is 2 and two names follow, pair them.
5. Look for **residence** with "mein" ("Kanpur mein") and **marriage** with "shaadi hui".
6. Handle "chhota/bada" (younger/elder) markers.
7. Mark all fallback output with `confidence = 0.6` so it is shown with a "verify" badge.

Known limits (documented in the UI): fails on long, rambling or heavily dialectal narration. It exists so the app always starts and demos.

## 6. Rules engine (`rules.py`)

Scope: **Hindu male intestate**. The engine receives a list of persons with `relation_to_deceased`, `alive`, and `via_person_id`, and returns a class and a reason for each.

### Classification table

| Relation | Condition | Class |
|---|---|---|
| wife (widow) | alive | I |
| son | alive | I |
| daughter | alive | I |
| mother | alive | I |
| son of predeceased son | parent (via) dead, child alive | I |
| daughter of predeceased son | same | I |
| son of predeceased daughter | same | I |
| daughter of predeceased daughter | same | I |
| widow of predeceased son | son dead, she is alive | I |
| father | alive | II (only if no Class I) |
| brother / sister | alive | II (only if no Class I) |
| anyone else | | OTHER, "check with operator" |
| any relation | `alive = false` and no living descendants in the table | NOT_APPLICABLE ("deceased") |
| any relation | `alive = null` | UNKNOWN, a question is generated |

```python
@dataclass
class Classification:
    person_id: str
    heir_class: Literal["I", "II", "OTHER", "NOT_APPLICABLE", "UNKNOWN"]
    reason_hi: str
    reason_en: str

def classify(persons: list[Person]) -> list[Classification]: ...
def class_ii_applicable(classifications) -> bool: ...   # true only if no Class I heir
```

### Indicative shares (optional, behind a flag)

Under Class I, the widow(s) together take one share; each surviving son, daughter and the mother take one share each; the children of each predeceased son or daughter together take one share (their parent's). The function returns fractions with `Fraction` and is only shown if no person is flagged or unknown. It is labelled **"indicative only"** and is hidden in `ESCALATED` cases.

> Have the rules table reviewed by a lawyer before any real use. State amendments and special cases (for example property type, joint family property, coparcenary) are out of scope.

## 7. Escalation detection

Triggers (from LLM flags or keywords in the transcript):

| Flag | Examples | Message |
|---|---|---|
| `adopted` | "god liya", "dattak" | "Is mamle mein vakil ya operator se salah lijiye." |
| `second_marriage` | "dusri shaadi", "pehli patni" | same |
| `other_religion` | "musalman", "isai" | "Yeh abhi sirf Hindu parivar ke liye hai." |
| `will` | "vasiyat", "will" | "Vasiyat ho to vakil se salah lijiye." |
| `dispute` | "jhagda", "case chal raha" | same |
| `missing_person` | "laapata", "pata nahi kahan" | same |
| `female_deceased` | deceased is a woman | "Abhi yeh sirf purush ke liye hai." |

## 8. Read-back templates (`readback.py`)

All sentences come from templates filled with data. No LLM text is spoken.

```python
TEMPLATES_HI = {
  "intro":   "{deceased} ji ke parivar mein ye log hain.",
  "wife":    "Patni, {name}.",
  "sons":    "{count} bete: {names}.",
  "daughters": "{count} beti: {names}.",
  "daughter_married": "{name} ki shaadi {place} mein hui hai.",
  "mother":  "Unki maa, {name}, abhi hain.",
  "deceased_member": "{name} ab nahi rahe.",
  "ask":     "Kya yeh sahi hai? Kuch badalna hai?"
}
```

Pluralisation, joining names with "aur", and gender forms are handled by small helper functions. Output is a list of short sentences so the frontend can speak and highlight them one by one.

## 9. Documents (`documents.py`)

### Checklist

Always: death certificate, Aadhaar (copy) of the applicant, ration card or family register extract, proof of relationship, bank passbook or policy, passport photo.
Per heir: Aadhaar copy. Per flagged item: "operator to verify". Per married daughter: "marriage address proof if required by the office".

### Affidavit (draft, Hindi)

```
शपथ पत्र (प्रारूप - केवल तैयारी हेतु)

मैं, {declarant_name}, निवासी {address}, शपथपूर्वक कथन करती/करता हूँ कि:

1. मेरे {declarant_relation_hi} स्वर्गीय {deceased_name} का देहांत {date_of_death} को हुआ।
2. उनके विधिक उत्तराधिकारी निम्नलिखित हैं:
   {heir_table_rows}
3. उपरोक्त के अतिरिक्त उनका कोई अन्य उत्तराधिकारी नहीं है।
4. उपरोक्त कथन मेरी जानकारी में सत्य हैं।

दिनांक: ______          हस्ताक्षर: ______

⚠ यह एक प्रारूप है। ऑपरेटर/अधिवक्ता द्वारा सत्यापन आवश्यक है। यह कानूनी सलाह नहीं है।
```

Fields not collected (address, date of death) are left as blank lines for the operator.

## 10. Concurrency and robustness

- Each request opens its own DB session (FastAPI dependency).
- A case-level lock (row version) prevents two simultaneous patches from corrupting state; the second gets `409` and the client refetches.
- Timeouts and retries are centralised in the provider adapter.
- A background task runs every 30 minutes to delete expired cases.

## 11. Error format

```json
{ "error": { "code": "LLM_UNAVAILABLE", "message_hi": "AI abhi uplabdh nahi hai. Demo parser chal raha hai.", "message_en": "AI is not available. Demo parser is active." } }
```

Codes: `VALIDATION_ERROR`, `CASE_NOT_FOUND`, `LLM_UNAVAILABLE`, `STT_UNAVAILABLE`, `AUDIO_UNCLEAR`, `UNSUPPORTED_CASE`, `RATE_LIMITED`, `CONFLICT`.

## 12. Backend tasks (suggested order)

1. `config.py`, `db.py`, `models.py`, health route.
2. `glossary.py`, `numbers_hi.py`, `fallback_parser.py` with the 3 sample narrations.
3. `rules.py` and tests.
4. Routes for cases, transcripts, corrections.
5. `readback.py`, `tree.py`, `documents.py`.
6. LLM provider adapter and prompts.
7. Cleanup job, rate limiting, logging.
