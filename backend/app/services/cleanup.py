"""
Background TTL cleanup task (DATABASE.md §5, BACKEND.md §10).
Deletes expired cases every 30 minutes.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Case


def delete_expired_cases(db: Session, now_iso: str | None = None) -> int:
    """Delete all cases whose expires_at is earlier than now_iso. Returns count deleted."""
    cutoff = now_iso or datetime.now(timezone.utc).isoformat()
    expired = db.query(Case).filter(Case.expires_at < cutoff).all()
    count = len(expired)
    for case in expired:
        db.delete(case)
    if count:
        db.commit()
    return count


async def cleanup_loop(interval_seconds: int = 1800) -> None:
    """Run delete_expired_cases periodically until cancelled."""
    while True:
        try:
            await asyncio.sleep(interval_seconds)
            db = SessionLocal()
            try:
                delete_expired_cases(db)
            finally:
                db.close()
        except asyncio.CancelledError:
            break
        except Exception:
            # Never crash the background loop; retry next interval
            continue
