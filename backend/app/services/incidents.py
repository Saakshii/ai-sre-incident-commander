from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.timeline import IncidentTimelineEntry
from app.services.timeline import add_timeline_entry
from app.schemas.incident import IncidentCreate, IncidentUpdate


def list_incidents(db: Session) -> list[Incident]:
    return list(db.scalars(select(Incident).order_by(Incident.created_at.desc())))


def get_incident(db: Session, incident_id: str) -> Incident | None:
    return db.get(Incident, incident_id)


def create_incident(db: Session, payload: IncidentCreate) -> Incident:
    incident = Incident(
        id=str(uuid4()),
        title=payload.title,
        description=payload.description,
        severity=payload.severity.value,
        affected_services=payload.affected_services,
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    add_timeline_entry(db, incident.id, "created", "Incident created.")
    return incident


def update_incident(
    db: Session, incident: Incident, payload: IncidentUpdate
) -> Incident:
    allowed = {
        "New": {"Investigating", "Identified", "Mitigating", "Resolved", "Closed"},
        "Investigating": {"Identified", "Mitigating", "Resolved", "Closed"},
        "Identified": {"Mitigating", "Resolved", "Closed"},
        "Mitigating": {"Resolved", "Closed"},
        "Resolved": {"Closed", "Investigating"},
        "Closed": set(),
    }
    if payload.status is not None:
        if payload.status.value not in allowed.get(incident.status, set()):
            raise ValueError(
                f"Invalid lifecycle transition from {incident.status} to {payload.status.value}"
            )
        incident.status = payload.status.value
        add_timeline_entry(
            db,
            incident.id,
            "status_change",
            f"Incident status changed to {payload.status.value}.",
        )
    if payload.resolution_notes is not None:
        incident.resolution_notes = payload.resolution_notes
        add_timeline_entry(
            db,
            incident.id,
            "resolution_note",
            "Resolution details were updated.",
        )
    db.commit()
    db.refresh(incident)
    return incident
