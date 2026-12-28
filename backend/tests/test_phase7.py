from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


def phase7_client():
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
    return TestClient(app)


def test_demo_scenarios_and_trigger() -> None:
    client = phase7_client()
    scenarios = client.get("/api/demo/scenarios")
    assert scenarios.status_code == 200
    assert scenarios.json()["simulated"] is True
    ids = {item["id"] for item in scenarios.json()["scenarios"]}
    assert "database_connection_failure" in ids
    assert "cascading_microservice_failure" in ids

    triggered = client.post(
        "/api/demo/trigger",
        json={"scenario": "payment_service_errors"},
    )
    assert triggered.status_code == 200
    assert triggered.json()["simulated"] is True
    assert triggered.json()["incident_id"]

    unknown = client.post(
        "/api/demo/trigger",
        json={"scenario": "unknown_scenario"},
    )
    assert unknown.status_code == 404
    app.dependency_overrides.clear()


def test_incident_reports() -> None:
    client = phase7_client()
    triggered = client.post(
        "/api/demo/trigger",
        json={"scenario": "high_api_latency"},
    )
    incident_id = triggered.json()["incident_id"]

    markdown = client.get(f"/api/incidents/{incident_id}/report/markdown")
    assert markdown.status_code == 200
    assert "# Incident Report:" in markdown.text
    assert "Demo:" in markdown.text

    html = client.get(f"/api/incidents/{incident_id}/report/html")
    assert html.status_code == 200
    assert "<html>" in html.text

    pdf = client.get(f"/api/incidents/{incident_id}/report/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")
    app.dependency_overrides.clear()
