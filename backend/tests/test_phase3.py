from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.alert import Alert


def phase3_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_db():
        db = session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    return TestClient(app), session


def test_correlation_creates_incident_and_timeline() -> None:
    client, session = phase3_client()
    db = session()
    db.add_all(
        [
            Alert(
                id="alert-1",
                title="Database failures",
                description="Database errors",
                severity="Critical",
                status="Open",
                service="Payment Service",
                evidence=["database connection refused"],
                timestamp=datetime.utcnow(),
            ),
            Alert(
                id="alert-2",
                title="HTTP 500 failures",
                description="HTTP errors",
                severity="High",
                status="Open",
                service="Payment Service",
                evidence=["HTTP 500"],
                timestamp=datetime.utcnow(),
            ),
        ]
    )
    db.commit()
    db.close()

    result = client.post("/api/incidents/correlate")
    assert result.status_code == 200
    correlations = result.json()
    assert len(correlations) == 1
    assert set(correlations[0]["alert_ids"]) == {"alert-1", "alert-2"}
    assert "not a confirmed common root cause" in correlations[0]["reason"]

    incident_id = correlations[0]["incident_id"]
    timeline = client.get(f"/api/incidents/{incident_id}/timeline")
    assert timeline.status_code == 200
    assert any(entry["event_type"] == "correlation" for entry in timeline.json())

    repeated = client.post("/api/incidents/correlate")
    assert repeated.status_code == 200
    assert len(repeated.json()) == 1
    app.dependency_overrides.clear()


def test_lifecycle_transition_and_invalid_transition() -> None:
    client, _ = phase3_client()
    created = client.post(
        "/api/incidents",
        json={
            "title": "Lifecycle test",
            "description": "Synthetic lifecycle test",
            "severity": "Medium",
            "affected_services": ["Test Service"],
        },
    )
    assert created.status_code == 201
    incident_id = created.json()["id"]

    investigating = client.patch(
        f"/api/incidents/{incident_id}",
        json={"status": "Investigating"},
    )
    assert investigating.status_code == 200
    assert investigating.json()["status"] == "Investigating"

    closed = client.patch(
        f"/api/incidents/{incident_id}",
        json={"status": "Closed"},
    )
    assert closed.status_code == 200

    reopened = client.patch(
        f"/api/incidents/{incident_id}",
        json={"status": "Investigating"},
    )
    assert reopened.status_code == 409

    timeline = client.get(f"/api/incidents/{incident_id}/timeline")
    assert timeline.status_code == 200
    event_types = [entry["event_type"] for entry in timeline.json()]
    assert "created" in event_types
    assert "status_change" in event_types
    app.dependency_overrides.clear()
