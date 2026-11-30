# Waaris Vaani — Progress

## Phase list

| Phase | Title | Status | Notes |
| --- | --- | --- | --- |
| 0 | Read and plan | ✅ Done | Plan produced, approved |
| 1 | Skeleton + Docker | ✅ Done | Built & verified locally (frontend + uvicorn on :3000); Docker daemon not running on host |
| 2 | Domain core (rules, glossary, numbers) | ✅ Done | 61 unit tests passing, ruff clean |
| 3 | Fallback parser, read-back, tree | ✅ Done | 73 tests passing, 100% golden accuracy on g01–g14, ruff clean |
| 4 | Database and API | ✅ Done | 80 tests passing, ruff clean, end-to-end HTTP flow verified |
| 5 | Frontend voice flow | ✅ Done | lint, vitest (8/8), tsc + vite build (76.29 kB gzip) passing |
| 6 | Documents, escalation, security | ✅ Done | 83 backend + 8 frontend tests passing, security headers, rate limiter, zero-PII logs; tagged v0.1-demo-ready |
| 7 | LLM + server STT (optional) | ✅ Done | Anthropic/OpenAI/Whisper/Wispr adapters, retry+fallback, pseudonymise; 91 backend tests |
| 8 | Polish, tests, CI | ✅ Done | Lazy-loaded tree & docs, mobile CSS, Playwright e2e, CI, ruff/mypy/eslint/tsc clean |
| 9 | Demo prep | ✅ Done | /demo route, 5 samples, seed_demo.sh, DEMO_NOTES.md, README Limitations |

## Known issues

- None yet.

## Decisions pending approval

- See Phase 0 plan in conversation for contradiction resolutions.
