"""
SQLAlchemy 2 database engine, session dependency, and startup initialization.
Enables SQLite foreign keys and WAL mode on every connection.
"""

from __future__ import annotations

import pathlib
from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


def _ensure_sqlite_dir(url: str) -> None:
    """Create parent directory for file-based SQLite databases."""
    if url.startswith("sqlite:///") and not url.endswith(":memory:"):
        raw_path = url.removeprefix("sqlite:///")
        # Handle both relative (./data/waaris.db) and absolute (////app/data/waaris.db)
        if raw_path.startswith("/") and len(raw_path) > 2 and raw_path[2] == ":":
            raw_path = raw_path.lstrip("/")
        p = pathlib.Path(raw_path)
        if p.parent and str(p.parent) != ".":
            p.parent.mkdir(parents=True, exist_ok=True)


def make_engine(database_url: str | None = None) -> Any:
    url = database_url or settings.database_url
    _ensure_sqlite_dir(url)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    eng = create_engine(url, connect_args=connect_args, future=True)

    if url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragmas(dbapi_conn: Any, _conn_record: Any) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")
            if ":memory:" not in url:
                cursor.execute("PRAGMA journal_mode = WAL;")
            cursor.close()

    return eng


engine = make_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def init_db(target_engine: Any = None) -> None:
    """Create all tables if they do not exist."""
    import app.models  # noqa: F401 — ensure models are registered

    Base.metadata.create_all(bind=target_engine or engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a per-request SQLAlchemy Session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
