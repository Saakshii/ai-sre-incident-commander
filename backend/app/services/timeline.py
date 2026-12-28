from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.timeline import IncidentTimelineEntry


def add_timeline_entry(
    db: Session,
    incident_id: str,
    event_type: str,
    message: str,
    timestamp: datetime | None = None,
) -> IncidentTimelineEntry:
    entry = IncidentTimelineEntry(
        id=str(uuid4()),
        incident_id=incident_id,
        event_type=event_type,
        message=message,
        timestamp=timestamp or datetime.utcnow(),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_timeline(db: Session, incident_id: str) -> list[IncidentTimelineEntry]:
    statement = (
        select(IncidentTimelineEntry)
        .where(IncidentTimelineEntry.incident_id == incident_id)
        .order_by(IncidentTimelineEntry.timestamp.asc())
    )
    return list(db.scalars(statement))
