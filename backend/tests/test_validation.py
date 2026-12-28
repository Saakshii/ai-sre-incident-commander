from fastapi.testclient import TestClient

from app.core.database import create_db_and_tables
from app.main import app


def test_invalid_incident_is_rejected() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/incidents",
        json={"title": "x", "description": "", "affected_services": []},
    )
    assert response.status_code == 422


def test_missing_incident_is_reported() -> None:
    create_db_and_tables()
    client = TestClient(app)
    response = client.get("/api/incidents/does-not-exist")
    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"
