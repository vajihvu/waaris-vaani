"""
Waaris Vaani — FastAPI application entry point.

IMPORTANT: API routers are registered BEFORE the static-file mount so that
/api/* requests are handled by the router and do not fall through to the
React index.html.
"""

import pathlib
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routes import health as health_router

# Path resolution — works both in Docker (/app/static) and local dev (absent)
_HERE = pathlib.Path(__file__).parent          # /app/app  (or backend/app)
_STATIC_DIR = _HERE.parent / "static"          # /app/static (or backend/static)
_DATA_DIR = _HERE / "data"                     # /app/app/data (or backend/app/data)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup: ensure the SQLite data directory exists."""
    pathlib.Path("data").mkdir(exist_ok=True)
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Waaris Vaani API",
        version="0.1.0",
        description=(
            "Voice-first legal-heir preparation for Hindu succession (male deceased, no will)."
        ),
        lifespan=_lifespan,
        # Keep API docs reachable under /api so they don't clash with the SPA
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    # ---- CORS ----
    # In production the same container serves both API and frontend, so CORS
    # is only needed for local dev (Vite on :5173 → FastAPI on :8000).
    dev_origins = ["http://localhost:5173", "http://localhost:3000"]
    extra_origins = [
        o.strip() for o in settings.allowed_origins.split(",") if o.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=dev_origins + extra_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---- API routers (registered BEFORE the static mount) ----
    app.include_router(health_router.router, prefix="/api")

    # ---- Static files (React SPA) — mounted LAST as a catch-all ----
    # html=True means any path that doesn't match a file is served index.html,
    # which is required for client-side routing.
    if _STATIC_DIR.exists():
        app.mount(
            "/",
            StaticFiles(directory=str(_STATIC_DIR), html=True),
            name="static",
        )

    return app


app = create_app()
