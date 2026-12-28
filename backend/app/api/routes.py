from fastapi import APIRouter, Depends, HTTPException, Query, status
from uuid import uuid4
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.incident import IncidentCreate, IncidentResponse, IncidentUpdate
from app.services.incidents import (
    create_incident,
    get_incident,
    list_incidents,
    update_incident,
)
from app.correlation.engine import correlate_alerts
from app.models.incident import Incident
from app.schemas.correlation import CorrelationResponse
from app.schemas.timeline import TimelineResponse
from app.services.timeline import add_timeline_entry, list_timeline

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "mode": "local"}


@router.get("/incidents", response_model=list[IncidentResponse])
def incidents(
    db: Session = Depends(get_db),
    severity: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
) -> list[IncidentResponse]:
    incidents = list_incidents(db)
    if severity:
        incidents = [item for item in incidents if item.severity.lower() == severity.lower()]
    if status_filter:
        incidents = [item for item in incidents if item.status.lower() == status_filter.lower()]
    return [IncidentResponse.model_validate(item) for item in incidents]


@router.post(
    "/incidents",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create(payload: IncidentCreate, db: Session = Depends(get_db)) -> IncidentResponse:
    incident = create_incident(db, payload)
    return IncidentResponse.model_validate(incident)


@router.get("/incidents/{incident_id}", response_model=IncidentResponse)
def incident_detail(incident_id: str, db: Session = Depends(get_db)) -> IncidentResponse:
    incident = get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return IncidentResponse.model_validate(incident)


@router.patch("/incidents/{incident_id}", response_model=IncidentResponse)
def incident_update(
    incident_id: str,
    payload: IncidentUpdate,
    db: Session = Depends(get_db),
) -> IncidentResponse:
    incident = get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    try:
        updated = update_incident(db, incident, payload)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return IncidentResponse.model_validate(updated)


@router.post("/incidents/correlate", response_model=list[CorrelationResponse])
def correlate(db: Session = Depends(get_db)) -> list[CorrelationResponse]:
    correlations = correlate_alerts(db)
    responses = []
    for alerts, reason in correlations:
        alert_ids = [alert.id for alert in alerts]
        existing = next(
            (
                incident
                for incident in db.query(Incident).all()
                if set(incident.related_alert_ids or []) == set(alert_ids)
            ),
            None,
        )
        if existing:
            responses.append(
                CorrelationResponse(
                    incident_id=existing.id,
                    alert_ids=alert_ids,
                    reason=reason,
                )
            )
            continue
        highest = max(
            (alert.severity for alert in alerts),
            key=lambda severity: {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}[severity],
        )
        services = sorted({
            alert.service
            for alert in alerts
            if alert.service != "Multiple services"
        })

        incident = Incident(
            id=str(uuid4()),
            title=f"Correlated incident: {alerts[0].title}",
            description=reason,
            severity=highest,
            status="Investigating",
            affected_services=services,
            related_alert_ids=alert_ids,
            correlation_summary=reason,
        )
        db.add(incident)
        db.commit()
        db.refresh(incident)
        add_timeline_entry(db, incident.id, "created", "Incident created from correlated alerts.")
        add_timeline_entry(
            db,
            incident.id,
            "correlation",
            reason,
        )
        responses.append(
            CorrelationResponse(
                incident_id=incident.id,
                alert_ids=alert_ids,
                reason=reason,
            )
        )
    return responses


@router.get(
    "/incidents/{incident_id}/timeline",
    response_model=list[TimelineResponse],
)
def incident_timeline(
    incident_id: str,
    db: Session = Depends(get_db),
) -> list[TimelineResponse]:
    if get_incident(db, incident_id) is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return [
        TimelineResponse.model_validate(entry)
        for entry in list_timeline(db, incident_id)
    ]
