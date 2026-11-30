# Deployment and Operations

Goal: **one command starts the whole app**, on port 3000, with no keys.

## 1. Files to include in the repo root

```
docker-compose.yml
Dockerfile
.env.example
.dockerignore
.gitignore
```

## 2. `docker-compose.yml`

```yaml
services:
  app:
    build: .
    container_name: waaris-vaani
    ports:
      - "3000:3000"
    env_file:
      - path: .env
        required: false          # app must start without a .env file
    environment:
      PORT: "3000"
      DATABASE_URL: "sqlite:////app/data/waaris.db"
    volumes:
      - waaris_data:/app/data
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:3000/api/health')"]
      interval: 15s
      timeout: 3s
      retries: 5
      start_period: 10s
    restart: unless-stopped

volumes:
  waaris_data:
```

Notes:
- `env_file` with `required: false` needs Docker Compose v2.24 or newer. If a reviewer has an older version, remove the `env_file` block and rely on `environment:` with defaults, which also works. To be safest, **ship without `env_file`** and read optional variables via `environment: ${ANTHROPIC_API_KEY:-}` style substitutions:

```yaml
    environment:
      LLM_PROVIDER: "${LLM_PROVIDER:-none}"
      ANTHROPIC_API_KEY: "${ANTHROPIC_API_KEY:-}"
      OPENAI_API_KEY: "${OPENAI_API_KEY:-}"
      STT_PROVIDER: "${STT_PROVIDER:-none}"
      STT_API_KEY: "${STT_API_KEY:-}"
```

Unset variables become empty strings and the app treats them as "key not set".

## 3. `Dockerfile` (multi-stage)

```dockerfile
# ---- Stage 1: build the frontend ----
FROM node:20-alpine AS frontend
WORKDIR /fe
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build            # outputs /fe/dist

# ---- Stage 2: backend runtime ----
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY --from=frontend /fe/dist ./static

# non-root user, writable data dir
RUN useradd -m -u 10001 appuser && mkdir -p /app/data && chown -R appuser /app/data
USER appuser

EXPOSE 3000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
```

`main.py` mounts `/app/static` at `/` (with `html=True`) after registering `/api` routes, so the main screen shows the real app and not a default server page.

## 4. `.env.example`

```bash
# Copy to .env to enable optional features. The app starts fine without this file.

# --- LLM extraction (optional) ---
LLM_PROVIDER=none              # none | anthropic | openai
ANTHROPIC_API_KEY=your-key-here
OPENAI_API_KEY=your-key-here
LLM_MODEL=claude-haiku-4-5
LLM_TIMEOUT_S=15

# --- Server speech-to-text (optional) ---
STT_PROVIDER=none              # none | whisper | wispr
STT_API_KEY=your-key-here

# --- App behaviour ---
RETENTION_HOURS=24
PSEUDONYMISE_NAMES=false
RATE_LIMIT_PER_MIN=30
ALLOWED_ORIGINS=               # leave empty for same-origin
```

## 5. `.dockerignore` and `.gitignore`

```
# .dockerignore
.git
node_modules
**/__pycache__
.env
data/
*.md
```

```
# .gitignore
.env
data/
node_modules/
dist/
__pycache__/
.venv/
```

(Keep `README.md` out of the image but in git; adjust `.dockerignore` if the app serves docs.)

## 6. Running

```bash
docker compose up --build        # first run
docker compose up                # subsequent runs
docker compose down              # stop
docker compose down -v           # stop and delete data volume
```

Open `http://localhost:3000`.

## 7. Local development without Docker

```bash
# backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# frontend (separate terminal)
cd frontend && npm install && npm run dev      # Vite proxy: /api -> http://localhost:8000
```

## 8. Environment variables reference

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | 3000 | Server port |
| `DATABASE_URL` | `sqlite:////app/data/waaris.db` | DB location |
| `LLM_PROVIDER` | `none` | `none`, `anthropic`, `openai` |
| `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` | empty | LLM keys |
| `LLM_MODEL` | provider default | Model name |
| `LLM_TIMEOUT_S` | 15 | LLM timeout |
| `STT_PROVIDER` | `none` | Server STT |
| `STT_API_KEY` | empty | STT key |
| `RETENTION_HOURS` | 24 | Case retention |
| `PSEUDONYMISE_NAMES` | false | Mask names before the LLM |
| `RATE_LIMIT_PER_MIN` | 30 | Per-IP limit |
| `ALLOWED_ORIGINS` | empty | CORS list |

## 9. Live link (optional bonus)

Pick one and keep the key handling server-side:

| Host | Notes |
|---|---|
| Render (web service from Dockerfile) | Easy; free tier sleeps; set env vars in the dashboard |
| Railway | Docker deploy, simple env UI |
| Fly.io | Needs a volume for SQLite; `fly launch` detects the Dockerfile |
| A small VPS | Docker plus Caddy for automatic HTTPS |

Requirements for the live link:
- **HTTPS is mandatory**, because browsers only allow microphone access on secure origins (or `localhost`).
- Set the LLM key as an environment variable on the host, never in the repo.
- If you do not set a key, the demo parser still works; say so on the landing page.
- Set `RETENTION_HOURS` low (for example 2) on a public link and keep the "not legal advice" banner visible.

## 10. Operations

| Task | How |
|---|---|
| Health check | `GET /api/health` |
| Logs | `docker compose logs -f app` (JSON lines, no PII) |
| Metrics | `GET /api/metrics` |
| Wipe all data | `docker compose down -v` |
| Update | `git pull && docker compose up --build -d` |

## 11. The "friend test" before submission

1. Push to a **public** GitHub repo.
2. Ask a friend on another machine (or use a fresh folder or a new Codespace) to run:
   ```bash
   git clone <repo> && cd <repo> && docker compose up --build
   ```
3. They open `http://localhost:3000` and should see the Hindi welcome screen with a "demo mode" banner, **without creating a `.env`**.
4. They tap "Sample 1" and see the tree, hear or read the read-back, correct one detail and view the documents.
5. Fix anything that fails before the 30 Nov deadline.

## 12. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Port 3000 already in use | Another app | Change the host port: `"3001:3000"` and tell reviewers; keep 3000 by default |
| Blank page or a default server page | Static files not copied or mounted after routes | Check the `COPY --from=frontend` path and the static mount order |
| Mic button does nothing | Not HTTPS / permission denied / unsupported browser | Use `localhost` or HTTPS; try Chrome; use typed input |
| "key not set" shown | Expected in demo mode | Add keys to `.env` and restart |
| Container exits at start | Python import error or a missing dependency | `docker compose logs app` |
| Data disappears | Volume removed or retention window passed | Expected by design |
