from datetime import datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.incident import Incident
from app.models.log import LogEntry
from app.services.timeline import add_timeline_entry


SCENARIOS = {
    "database_connection_failure": {
        "title": "Database connection failure",
        "severity": "Critical",
        "services": ["Payment Service", "Order Service"],
        "message": "Synthetic database connection pool exhausted; payment transactions unavailable",
    },
    "payment_service_errors": {
        "title": "Payment service error cascade",
        "severity": "High",
        "services": ["Payment Service", "API Gateway"],
        "message": "Synthetic HTTP 500 responses from Payment Service checkout endpoint",
    },
    "high_api_latency": {
        "title": "High API latency",
        "severity": "Medium",
        "services": ["API Gateway", "Payment Service"],
        "message": "Synthetic response latency exceeded baseline at 2400ms",
    },
    "failed_deployment": {
        "title": "Failed notification deployment",
        "severity": "High",
        "services": ["Notification Service"],
        "message": "Synthetic deployment introduced notification consumer configuration mismatch",
    },
    "service_unavailable": {
        "title": "Service unavailable",
        "severity": "Critical",
        "services": ["Inventory Service", "Order Service"],
        "message": "Synthetic inventory service unavailable; connection refused",
    },
    "cascading_microservice_failure": {
        "title": "Cascading microservice failure",
        "severity": "Critical",
        "services": ["API Gateway", "Payment Service", "Order Service", "Inventory Service"],
        "message": "Synthetic cascading failures across checkout and inventory dependencies",
    },
}


def run_scenario(db: Session, scenario_name: str) -> tuple[Incident, Alert, LogEntry] | None:
    scenario = SCENARIOS.get(scenario_name)
    if scenario is None:
        return None

    now = datetime.utcnow()
    incident = Incident(
        id=str(uuid4()),
        title=f"Demo: {scenario['title']}",
        description=f"Synthetic demo scenario '{scenario_name}'. No real infrastructure was contacted.",
        severity=scenario["severity"],
        status="New",
        affected_services=scenario["services"],
    )
    db.add(incident)

    log = LogEntry(
        id=str(uuid4()),
        timestamp=now,
        service=scenario["services"][0],
        level="ERROR",
        message=scenario["message"],
        metadata_={"simulated": True, "scenario": scenario_name},
        fingerprint=str(uuid4()),
    )
    db.add(log)

    alert = Alert(
        id=str(uuid4()),
        title=f"Demo alert: {scenario['title']}",
        description="Synthetic alert generated from the controlled Demo Centre scenario.",
        severity=scenario["severity"],
        status="Open",
        service=scenario["services"][0],
        evidence=[
            f"{now.isoformat()}Z {scenario['services'][0]} - {scenario['message']}",
        ],
        timestamp=now,
    )
    db.add(alert)
    db.commit()
    db.refresh(incident)
    db.refresh(alert)
    db.refresh(log)
    incident.related_alert_ids = [alert.id]
    db.commit()
    add_timeline_entry(db, incident.id, "created", "Synthetic demo incident created.")
    add_timeline_entry(db, incident.id, "demo", f"Demo scenario '{scenario_name}' triggered.")
    return incident, alert, log
