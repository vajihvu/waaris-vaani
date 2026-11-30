# Database Design

SQLite (single file at `./data/waaris.db`), accessed with SQLAlchemy 2. The `data/` directory is a Docker volume so cases survive container restarts, and it is created automatically on first start.

## 1. Entity overview

```mermaid
erDiagram
    CASE ||--o{ PERSON : has
    CASE ||--o{ UTTERANCE : has
    CASE ||--o{ QUESTION : has
    CASE ||--o{ CHANGE_LOG : has
    PERSON ||--o{ PERSON : "via (parent link)"
    UTTERANCE ||--o{ CHANGE_LOG : caused

    CASE {
        string id PK
        string deceased_name
        string speaker_relation
        string status
        string scope_religion
        string scope_gender
        json flags
        boolean consent_given
        int version
        datetime created_at
        datetime updated_at
        datetime expires_at
    }
    PERSON {
        string id PK
        string case_id FK
        string local_id
        string name
        string relation_to_deceased
        string via_person_id FK
        boolean alive
        string marital_status
        string residence
        string age_order
        float confidence
        string heir_class
        string heir_reason_hi
        boolean flagged
        boolean operator_ack
        datetime created_at
        datetime updated_at
    }
    UTTERANCE {
        string id PK
        string case_id FK
        string kind
        string text
        string source
        float stt_confidence
        datetime created_at
    }
    QUESTION {
        string id PK
        string case_id FK
        string type
        string text_hi
        string target_person_id
        json options
        string status
        string answer
        datetime created_at
        datetime answered_at
    }
    CHANGE_LOG {
        string id PK
        string case_id FK
        string utterance_id FK
        json ops
        json before_snapshot
        datetime created_at
    }
```

## 2. DDL (reference)

```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE cases (
  id TEXT PRIMARY KEY,                  -- uuid4
  deceased_name TEXT,
  speaker_relation TEXT NOT NULL CHECK (speaker_relation IN ('patni','beta_beti','anya')),
  status TEXT NOT NULL DEFAULT 'CREATED'
    CHECK (status IN ('CREATED','NARRATING','EXTRACTED','REVIEWING','CONFIRMED','DOCUMENTS_READY','ESCALATED')),
  scope_religion TEXT NOT NULL DEFAULT 'hindu',
  scope_gender TEXT NOT NULL DEFAULT 'male',
  flags TEXT NOT NULL DEFAULT '[]',     -- JSON list of unsupported flags
  consent_given INTEGER NOT NULL DEFAULT 0,
  version INTEGER NOT NULL DEFAULT 1,   -- optimistic concurrency
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  expires_at TEXT NOT NULL
);
CREATE INDEX idx_cases_expires ON cases(expires_at);

CREATE TABLE persons (
  id TEXT PRIMARY KEY,
  case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  local_id TEXT NOT NULL,               -- p1, p2 ... stable within the case
  name TEXT,                            -- may be null: "do bete" without names
  relation_to_deceased TEXT NOT NULL,
  via_person_id TEXT REFERENCES persons(id) ON DELETE SET NULL,
  alive INTEGER,                        -- 1, 0 or NULL (unknown)
  marital_status TEXT CHECK (marital_status IN ('married','unmarried','widowed','unknown')),
  residence TEXT,
  age_order TEXT CHECK (age_order IN ('elder','younger') OR age_order IS NULL),
  confidence REAL NOT NULL DEFAULT 1.0,
  heir_class TEXT CHECK (heir_class IN ('I','II','OTHER','NOT_APPLICABLE','UNKNOWN')),
  heir_reason_hi TEXT,
  flagged INTEGER NOT NULL DEFAULT 0,
  operator_ack INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE (case_id, local_id)
);
CREATE INDEX idx_persons_case ON persons(case_id);

CREATE TABLE utterances (
  id TEXT PRIMARY KEY,
  case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('narration','correction','answer','deceased_name')),
  text TEXT NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('browser_stt','server_stt','typed','sample')),
  stt_confidence REAL,
  created_at TEXT NOT NULL
);
CREATE INDEX idx_utterances_case ON utterances(case_id);

CREATE TABLE questions (
  id TEXT PRIMARY KEY,
  case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  type TEXT NOT NULL CHECK (type IN ('disambiguate','missing','confirm','relation')),
  text_hi TEXT NOT NULL,
  target_person_id TEXT REFERENCES persons(id) ON DELETE SET NULL,
  options TEXT NOT NULL DEFAULT '[]',   -- JSON list of {value,label_hi}
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','answered','dismissed')),
  answer TEXT,
  created_at TEXT NOT NULL,
  answered_at TEXT
);
CREATE INDEX idx_questions_case_status ON questions(case_id, status);

CREATE TABLE change_log (
  id TEXT PRIMARY KEY,
  case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  utterance_id TEXT REFERENCES utterances(id) ON DELETE SET NULL,
  ops TEXT NOT NULL,                    -- JSON list of patch ops
  before_snapshot TEXT NOT NULL,        -- JSON of persons before the change (for undo)
  created_at TEXT NOT NULL
);
CREATE INDEX idx_changelog_case ON change_log(case_id, created_at);
```

## 3. Enumerations

`relation_to_deceased`:

```
wife, husband, son, daughter, mother, father, brother, sister,
grandson_via_son, granddaughter_via_son, grandson_via_daughter, granddaughter_via_daughter,
daughter_in_law_widow, son_in_law, other
```

`speaker_relation`: `patni`, `beta_beti`, `anya`.

## 4. Seed data

The kinship glossary and the relation-mapping table are **code-level data** (`glossary.py`), not DB rows, so the app works from a fresh database and is trivially testable. A JSON copy ships in `backend/app/data/glossary.json` for reuse by the frontend hint chips.

Sample narrations (for demo) are stored in `backend/app/data/samples.json`:

```json
[
  {"id": "s1", "speaker": "patni", "deceased": "Ramlal",
   "text": "Mere pati Ramlal ji guzar gaye. Do bete, Suresh aur Mahesh, ek beti Geeta, uski shaadi Kanpur mein hui. Saas abhi hain."},
  {"id": "s2", "speaker": "patni", "deceased": "Harprasad",
   "text": "Pati Harprasad nahi rahe. Bada beta Dinesh pehle hi guzar gaya, uske do bachche hain, ek pota ek poti. Chhota beta Rakesh hai. Sasur nahi hain, saas hain."},
  {"id": "s3", "speaker": "beta_beti", "deceased": "Shivnath",
   "text": "Pitaji Shivnath guzar gaye. Maa hain, Kamla. Hum teen bhai-behen hain, main Anil, chhota Sunil, aur behen Rekha jiski shaadi Lucknow mein hui."}
]
```

## 5. Retention and deletion

- `expires_at = created_at + RETENTION_HOURS` (default 24 h), extended on activity up to a maximum of 72 h.
- A background task runs every 30 minutes: `DELETE FROM cases WHERE expires_at < now` (cascade removes children).
- `DELETE /api/cases/{id}` deletes immediately ("Meri jaankari hata do").
- Raw audio is never written to disk.
- SQLite `VACUUM` runs weekly (or on shutdown) to physically reclaim deleted data.

## 6. Concurrency and integrity

- `cases.version` is incremented on every write; updates use `WHERE id=? AND version=?`; mismatch returns `409 CONFLICT`.
- Foreign keys on, WAL mode for concurrent reads.
- `local_id` values (`p1`, `p2`...) are stable and are what the LLM and patches refer to; real IDs never leave the server.

## 7. Migrations

For the prototype: `Base.metadata.create_all()` at startup. If the schema changes, bump `SCHEMA_VERSION` in a `meta` table and recreate (acceptable because data is short-lived). Alembic is a roadmap item if the app moves to Postgres.

## 8. Backup

None for the prototype (data is intentionally ephemeral). Documented so no one assumes durability.

## 9. Example case snapshot (JSON)

```json
{
  "id": "6f1c...",
  "deceased_name": "Ramlal",
  "speaker_relation": "patni",
  "status": "REVIEWING",
  "persons": [
    {"local_id":"p1","name":"Suresh","relation_to_deceased":"son","alive":true,"age_order":"elder","heir_class":"I"},
    {"local_id":"p2","name":"Mahesh","relation_to_deceased":"son","alive":true,"age_order":"younger","heir_class":"I"},
    {"local_id":"p3","name":"Geeta","relation_to_deceased":"daughter","alive":true,"marital_status":"married","residence":"Kanpur","heir_class":"I"},
    {"local_id":"p4","name":null,"relation_to_deceased":"mother","alive":true,"heir_class":"I","flagged":true}
  ],
  "questions": [
    {"id":"q1","type":"missing","text_hi":"Maa ka naam kya hai?","target":"p4","status":"open"}
  ]
}
```
