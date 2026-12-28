from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


def test_health_and_incident_crud() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    created = client.post(
        "/api/incidents",
        json={
            "title": "Test incident",
            "description": "Synthetic test incident",
            "severity": "High",
            "affected_services": ["Test Service"],
        },
    )
    assert created.status_code == 201
    incident = created.json()

    detail = client.get(f"/api/incidents/{incident['id']}")
    assert detail.status_code == 200
    assert detail.json()["title"] == "Test incident"

    updated = client.patch(
        f"/api/incidents/{incident['id']}",
        json={"status": "Resolved", "resolution_notes": "Test resolution"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "Resolved"

    app.dependency_overrides.clear()
