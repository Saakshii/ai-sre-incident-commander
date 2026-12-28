from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.historical_incident import HistoricalIncident
from app.schemas.historical_incident import HistoricalIncidentCreate


def create_historical_incident(
    db: Session,
    payload: HistoricalIncidentCreate,
) -> HistoricalIncident:
    record = HistoricalIncident(
        id=str(uuid4()),
        title=payload.title,
        description=payload.description,
        symptoms=payload.symptoms,
        affected_services=payload.affected_services,
        related_logs=payload.related_logs,
        root_cause_findings=payload.root_cause_findings,
        resolution=payload.resolution,
        lessons_learned=payload.lessons_learned,
        resolved_at=payload.resolved_at or datetime.utcnow(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_historical_incidents(db: Session) -> list[HistoricalIncident]:
    statement = select(HistoricalIncident).order_by(HistoricalIncident.resolved_at.desc())
    return list(db.scalars(statement))
