import hashlib
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from uuid import uuid4

from app.models.log import LogEntry
from app.schemas.log import LogCreate


def fingerprint_log(payload: LogCreate, timestamp: datetime) -> str:
    source = f"{payload.service}|{payload.level}|{payload.message}|{timestamp.isoformat()}"
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def ingest_log(db: Session, payload: LogCreate) -> LogEntry | None:
    timestamp = payload.timestamp or datetime.utcnow()
    level = payload.level.upper()
    fingerprint = fingerprint_log(payload, timestamp)
    existing = db.scalar(select(LogEntry).where(LogEntry.fingerprint == fingerprint))
    if existing:
        return None

    entry = LogEntry(
        id=str(uuid4()),
        timestamp=timestamp,
        service=payload.service,
        level=level,
        message=payload.message,
        metadata_=payload.metadata,
        fingerprint=fingerprint,
    )
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return None
    db.refresh(entry)
    return entry


def list_logs(
    db: Session,
    service: str | None = None,
    level: str | None = None,
    query: str | None = None,
    limit: int = 100,
) -> list[LogEntry]:
    statement = select(LogEntry).order_by(LogEntry.timestamp.desc()).limit(limit)
    if service:
        statement = statement.where(LogEntry.service.ilike(f"%{service}%"))
    if level:
        statement = statement.where(LogEntry.level == level.upper())
    if query:
        statement = statement.where(LogEntry.message.ilike(f"%{query}%"))
    return list(db.scalars(statement))
