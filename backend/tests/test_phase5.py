from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.historical_incident import HistoricalIncident
from app.models.incident import Incident


def phase5_client():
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


def test_historical_incident_retrieval() -> None:
    client, session = phase5_client()
    db = session()
    db.add(
        HistoricalIncident(
            id="history-test",
            title="Payment database pool exhaustion",
            description="Checkout failures occurred after database connection exhaustion.",
            symptoms=["database connection refused", "HTTP 500"],
            affected_services=["Payment Service", "Order Service"],
            related_logs=["Database connection pool exhausted"],
            root_cause_findings=["Pool saturation"],
            resolution="Reduced retry amplification.",
            lessons_learned="Monitor pool utilization.",
            resolved_at=datetime.utcnow(),
        )
    )
    db.commit()
    db.close()

    response = client.get(
        "/api/historical-incidents/search",
        params={
            "q": "database payment HTTP 500",
            "limit": 3,
        },
    )
    assert response.status_code == 200
    matches = response.json()
    assert len(matches) == 1
    assert matches[0]["title"] == "Payment database pool exhaustion"
    assert "not proof" in matches[0]["disclaimer"]
    app.dependency_overrides.clear()


def test_investigation_includes_historical_matches() -> None:
    client, session = phase5_client()
    db = session()
    db.add(
        Incident(
            id="rag-investigation-test",
            title="Database connection saturation",
            description="Synthetic database connection failures",
            severity="Critical",
            status="Investigating",
            affected_services=["Payment Service"],
        )
    )
    db.add(
        HistoricalIncident(
            id="history-rag-test",
            title="Database connection pool incident",
            description="A previous database pool saturation incident.",
            symptoms=["database connection refused"],
            affected_services=["Payment Service"],
            related_logs=["Database connection pool exhausted"],
            root_cause_findings=["Pool saturation"],
            resolution="Reviewed pool capacity.",
            lessons_learned="Monitor database pool utilization.",
            resolved_at=datetime.utcnow(),
        )
    )
    db.commit()
    db.close()

    response = client.post("/api/incidents/rag-investigation-test/investigate")
    assert response.status_code == 200
    matches = response.json()["historical_matches"]
    assert len(matches) == 1
    assert matches[0]["title"] == "Database connection pool incident"
    app.dependency_overrides.clear()
