from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.incident import Incident


def phase4_client():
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


def test_rule_based_investigation_without_llm() -> None:
    client, session = phase4_client()
    db = session()
    incident = Incident(
        id="investigation-test",
        title="Database failures",
        description="Synthetic database connection failures",
        severity="Critical",
        status="Investigating",
        affected_services=["Payment Service"],
    )
    db.add(incident)
    db.commit()
    db.close()

    response = client.post("/api/incidents/investigation-test/investigate")
    assert response.status_code == 200
    investigation = response.json()
    assert investigation["mode"] == "rule-based"
    assert investigation["status"] == "completed"
    assert len(investigation["agent_results"]) == 6
    assert all(
        recommendation["approval_required"]
        for recommendation in investigation["recommendations"]
    )

    retrieved = client.get("/api/incidents/investigation-test/investigation")
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == investigation["id"]
    app.dependency_overrides.clear()


def test_missing_incident_investigation() -> None:
    client, _ = phase4_client()
    response = client.post("/api/incidents/not-found/investigate")
    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"
    app.dependency_overrides.clear()
