from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.workflow import run_langgraph_workflow
from app.models.alert import Alert
from app.models.incident import Incident
from app.models.investigation import Investigation
from app.models.log import LogEntry
from app.rag.local_retrieval import retrieve_similar_incidents


def run_investigation(db: Session, incident_id: str) -> Investigation | None:
    incident = db.get(Incident, incident_id)
    if incident is None:
        return None

    alert_ids = incident.related_alert_ids or []
    alerts = list(db.scalars(select(Alert).where(Alert.id.in_(alert_ids)))) if alert_ids else []
    if not alerts:
        alerts = list(db.query(Alert).order_by(Alert.timestamp.desc()).limit(8).all())
    logs = list(db.query(LogEntry).order_by(LogEntry.timestamp.desc()).limit(50).all())

    initial = {
        "incident_id": incident.id,
        "incident": {
            "title": incident.title,
            "description": incident.description,
            "severity": incident.severity,
            "affected_services": incident.affected_services,
        },
        "alerts": [
            {
                "id": alert.id,
                "title": alert.title,
                "severity": alert.severity,
                "status": alert.status,
                "service": alert.service,
                "timestamp": alert.timestamp.isoformat(),
            }
            for alert in alerts
        ],
        "logs": [
            {
                "timestamp": log.timestamp.isoformat(),
                "service": log.service,
                "level": log.level,
                "message": log.message,
            }
            for log in logs
        ],
        "agent_results": [],
        "evidence": [],
        "hypotheses": [],
        "recommendations": [],
    }
    result = run_langgraph_workflow(initial)
    symptoms = [
        alert["title"]
        for alert in initial["alerts"]
    ]
    historical_matches = retrieve_similar_incidents(
        db,
        title=incident.title,
        description=incident.description,
        symptoms=symptoms,
        affected_services=incident.affected_services,
        limit=3,
    )
    investigation = Investigation(
        id=str(uuid4()),
        incident_id=incident.id,
        status="completed",
        mode=result["provider_mode"],
        summary=result["summary"],
        agent_results=result["agent_results"],
        evidence=result["evidence"],
        hypotheses=result["hypotheses"],
        recommendations=result["recommendations"],
        historical_matches=historical_matches,
    )
    db.add(investigation)
    db.commit()
    db.refresh(investigation)
    return investigation


def get_investigation(db: Session, incident_id: str) -> Investigation | None:
    statement = (
        select(Investigation)
        .where(Investigation.incident_id == incident_id)
        .order_by(Investigation.created_at.desc())
    )
    return db.scalars(statement).first()
