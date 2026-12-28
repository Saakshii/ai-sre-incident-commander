from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


def phase2_client():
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


def test_json_and_text_log_ingestion_and_filtering() -> None:
    client, _ = phase2_client()

    response = client.post(
        "/api/logs",
        json={
            "timestamp": "2026-12-28T10:00:00",
            "service": "Payment Service",
            "level": "error",
            "message": "Database connection refused",
            "metadata": {"status": 500},
        },
    )
    assert response.status_code == 201
    assert response.json()["level"] == "ERROR"

    duplicate = client.post(
        "/api/logs",
        json={
            "timestamp": "2026-12-28T10:00:00",
            "service": "Payment Service",
            "level": "error",
            "message": "Database connection refused",
            "metadata": {"status": 500},
        },
    )
    assert duplicate.status_code == 409

    text = client.post(
        "/api/logs/text?service=API%20Gateway&level=WARN",
        json={"message": "High latency detected on checkout"},
    )
    assert text.status_code == 201

    filtered = client.get("/api/logs?service=Payment&level=ERROR")
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    app.dependency_overrides.clear()


def test_alert_rule_creation_and_detection() -> None:
    client, session = phase2_client()
    for index in range(3):
        response = client.post(
            "/api/logs",
            json={
                "service": "Payment Service",
                "level": "ERROR",
                "message": f"Database connection failed attempt {index}",
                "metadata": {"status": 500},
            },
        )
        assert response.status_code == 201

    rule = client.post(
        "/api/alert-rules",
        json={
            "name": "Database outage test",
            "rule_type": "database_failure",
            "severity": "Critical",
            "threshold": 3,
            "window_minutes": 30,
        },
    )
    assert rule.status_code == 201

    detected = client.post("/api/alerts/detect")
    assert detected.status_code == 200
    assert any(alert["title"] == "Database outage test" for alert in detected.json())
    app.dependency_overrides.clear()
