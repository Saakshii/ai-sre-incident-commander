from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import create_db_and_tables
from app.main import app


def test_integration_statuses_do_not_require_configuration() -> None:
    get_settings.cache_clear()
    create_db_and_tables()
    client = TestClient(app)
    response = client.get("/api/integrations/status")
    assert response.status_code == 200
    integrations = response.json()["integrations"]
    assert {item["name"] for item in integrations} >= {
        "Prometheus",
        "OpenSearch",
        "Grafana",
        "Kubernetes",
        "Slack",
        "Microsoft Teams",
        "Ollama",
    }
    assert all("token" not in str(item).lower() for item in integrations)
    assert all("http://" not in str(item).lower() for item in integrations)
    assert all("https://" not in str(item).lower() for item in integrations)


def test_monitoring_service_metrics_are_marked_simulated() -> None:
    client = TestClient(app)
    response = client.get("/api/monitoring/services")
    assert response.status_code == 200
    services = response.json()["services"]
    assert len(services) >= 5
    assert all(service["simulated"] is True for service in services)
    assert all(service["request_volume"] >= 0 for service in services)


def test_integration_test_endpoint_rejects_unknown_names() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/integrations/test/unknown",
        json={"message": "test"},
    )
    assert response.status_code == 404
