"""
Waaris Vaani — FastAPI application entry point.

IMPORTANT: API routers are registered BEFORE the static-file mount so that
/api/* requests are handled by the router and do not fall through to the
React index.html.
"""

import asyncio
import pathlib
import time
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.db import init_db
from app.routes import cases as cases_router
from app.routes import corrections as corrections_router
from app.routes import documents as documents_router
from app.routes import health as health_router
from app.routes import transcripts as transcripts_router
from app.schemas import AppError
from app.security import log_request, rate_limiter
from app.services.cleanup import cleanup_loop
from app.spa import SPAStaticFiles

# Path resolution — works both in Docker (/app/static) and local dev (absent)
_HERE = pathlib.Path(__file__).parent          # /app/app  (or backend/app)
_STATIC_DIR = _HERE.parent / "static"          # /app/static (or backend/static)
_DATA_DIR = _HERE / "data"                     # /app/app/data (or backend/app/data)

_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'"
)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup: ensure data directory + SQLite schema exist, start TTL cleanup."""
    pathlib.Path("data").mkdir(exist_ok=True)
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    init_db()
    cleanup_task = asyncio.create_task(cleanup_loop())
    try:
        yield
    finally:
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass


def _rate_bucket(method: str, path: str) -> tuple[str, int] | None:
    """Return (bucket_name, limit_per_min) per API_SPEC.md §6, or None if exempt."""
    if not path.startswith("/api") or path == "/api/health":
        return None
    if method == "POST" and path == "/api/cases":
        return ("create_case", 10)
    if method == "POST":
        return ("write", settings.rate_limit_per_min)
    return ("read", 120)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Waaris Vaani API",
        version="0.1.0",
        description=(
            "Voice-first legal-heir preparation for Hindu succession (male deceased, no will)."
        ),
        lifespan=_lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    # ---- Request ID, rate limit, security headers, PII-free JSON log ----
    @app.middleware("http")
    async def _security_and_logging_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        start = time.perf_counter()

        client_ip = request.client.host if request.client else "unknown"
        bucket = _rate_bucket(request.method, request.url.path)
        if bucket is not None:
            b_name, b_limit = bucket
            allowed, retry_after = rate_limiter.allow(client_ip, b_name, b_limit)
            if not allowed:
                resp = JSONResponse(
                    status_code=429,
                    content={
                        "error": {
                            "code": "RATE_LIMITED",
                            "message_hi": "बहुत अधिक अनुरोध हो गए। थोड़ी देर बाद कोशिश करें।",
                            "message_en": "Too many requests. Please try again shortly.",
                        }
                    },
                    headers={"Retry-After": str(retry_after), "X-Request-ID": req_id},
                )
                return resp

        response = await call_next(request)
        latency_ms = int((time.perf_counter() - start) * 1000)

        response.headers["X-Request-ID"] = req_id
        response.headers["Content-Security-Policy"] = _CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Permissions-Policy"] = "microphone=(self)"

        log_request(
            request_id=req_id,
            method=request.method,
            route=request.url.path,
            status_code=response.status_code,
            latency_ms=latency_ms,
        )
        return response

    # ---- Structured error handler ----
    @app.exception_handler(AppError)
    async def _app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message_hi": exc.message_hi,
                    "message_en": exc.message_en,
                }
            },
        )

    # ---- CORS ----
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
    app.include_router(cases_router.router, prefix="/api")
    app.include_router(transcripts_router.router, prefix="/api")
    app.include_router(corrections_router.router, prefix="/api")
    app.include_router(documents_router.router, prefix="/api")

    # ---- Static files (React SPA) — mounted LAST as a catch-all ----
    # SPAStaticFiles serves index.html for client-side routes (/demo, /case/<id>)
    # so refreshes and direct links work; /api/* and missing files stay 404.
    if _STATIC_DIR.exists():
        app.mount(
            "/",
            SPAStaticFiles(directory=str(_STATIC_DIR), html=True),
            name="static",
        )

    return app


app = create_app()
