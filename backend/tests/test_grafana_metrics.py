import asyncio
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.agents import provider
from app.integrations import adapters, grafana_metrics
from app import main


def test_metrics_url_and_authorization_header_normalize_otlp_settings() -> None:
    assert grafana_metrics.metrics_url("https://example.grafana.net/otlp/") == (
        "https://example.grafana.net/otlp/v1/metrics"
    )
    assert grafana_metrics.metrics_url(
        "https://example.grafana.net/otlp/v1/metrics"
    ) == "https://example.grafana.net/otlp/v1/metrics"
    assert grafana_metrics.authorization_header("Authorization=Basic%20abc123") == "Basic abc123"


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://example.grafana.net/otlp",
        "https://example.grafana.net/otlp?token=abc",
        "https://user:pass@example.grafana.net/otlp",
    ],
)
def test_invalid_otlp_endpoints_are_rejected(endpoint: str) -> None:
    with pytest.raises(ValueError):
        grafana_metrics.metrics_url(endpoint)


@pytest.mark.parametrize("headers", ["Bearer abc", "Authorization=Basic"])
def test_invalid_otlp_authorization_is_rejected(headers: str) -> None:
    with pytest.raises(ValueError):
        grafana_metrics.authorization_header(headers)


def test_otlp_payload_contains_simulated_services_and_live_counts(monkeypatch) -> None:
    monkeypatch.setattr(
        grafana_metrics,
        "get_service_metrics",
        lambda: [
            {
                "service": "API Gateway",
                "status": "Healthy",
                "request_volume": 42,
                "error_rate": 0.5,
                "response_latency_ms": 120,
            }
        ],
    )
    monkeypatch.setattr(grafana_metrics, "_current_incident_counts", lambda: (3, 4))

    payload = json.loads(grafana_metrics.build_otlp_payload())
    metrics = payload["resourceMetrics"][0]["scopeMetrics"][0]["metrics"]
    metric_points = {metric["name"]: metric["gauge"]["dataPoints"] for metric in metrics}

    assert metric_points["ai_sre_demo_requests_per_minute"][0]["asInt"] == "42"
    assert metric_points["ai_sre_open_incidents"][0]["asInt"] == "3"
    assert metric_points["ai_sre_open_alerts"][0]["asInt"] == "4"


def test_send_otlp_metrics_uses_normalized_endpoint_and_auth(monkeypatch) -> None:
    class AcceptedResponse:
        status = 202

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return AcceptedResponse()

    monkeypatch.setattr(grafana_metrics, "build_otlp_payload", lambda: b"{}")
    monkeypatch.setattr(grafana_metrics, "open_url", fake_urlopen)

    assert grafana_metrics.send_otlp_metrics(
        "https://example.grafana.net/otlp",
        "Authorization=Basic%20abc123",
    ) == 202
    request = captured["request"]
    assert request.full_url == "https://example.grafana.net/otlp/v1/metrics"
    assert request.get_header("Authorization") == "Basic abc123"
    assert captured["timeout"] == 20


def test_enabled_exporter_reports_missing_credentials_without_upload(caplog) -> None:
    settings = Settings(_env_file=None, grafana_metrics_enabled=True)

    asyncio.run(grafana_metrics.run_grafana_metrics_exporter(settings))

    assert "OTEL_EXPORTER_OTLP_ENDPOINT" in caplog.text


def test_application_lifespan_starts_and_stops_exporter(monkeypatch) -> None:
    started = asyncio.Event()
    stopped = asyncio.Event()

    async def fake_exporter(_settings):
        started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped.set()
            raise

    monkeypatch.setattr(main, "initialize_database", lambda: None)
    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: Settings(_env_file=None, grafana_metrics_enabled=True),
    )
    monkeypatch.setattr(main, "run_grafana_metrics_exporter", fake_exporter)

    async def run_lifespan():
        async with main.lifespan(main.app):
            await asyncio.wait_for(started.wait(), timeout=1)
        assert stopped.is_set()

    asyncio.run(run_lifespan())


def test_cors_allows_local_production_preview_origin() -> None:
    response = TestClient(main.app).options(
        "/api/health",
        headers={
            "Origin": "http://localhost:4173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:4173"


def test_ollama_status_checks_selected_model_availability(monkeypatch) -> None:
    class OllamaResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return b'{"models":[{"name":"llama3.2:latest"}]}'

    monkeypatch.setattr(
        adapters,
        "get_settings",
        lambda: SimpleNamespace(
            ai_provider="ollama",
            ollama_base_url="http://localhost:11434",
            ollama_model="llama3.2",
        ),
    )
    monkeypatch.setattr(adapters, "open_url", lambda *_args, **_kwargs: OllamaResponse())

    assert adapters.ollama_status().status == "configured"


def test_ollama_status_reports_missing_selected_model(monkeypatch) -> None:
    class OllamaResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return b'{"models":[{"name":"other-model:latest"}]}'

    monkeypatch.setattr(
        adapters,
        "get_settings",
        lambda: SimpleNamespace(
            ai_provider="ollama",
            ollama_base_url="http://localhost:11434",
            ollama_model="llama3.2",
        ),
    )
    monkeypatch.setattr(adapters, "open_url", lambda *_args, **_kwargs: OllamaResponse())

    status = adapters.ollama_status()
    assert status.status == "unavailable"
    assert "not installed" in status.detail


def test_configured_webhook_is_not_marked_healthy_until_tested(monkeypatch) -> None:
    monkeypatch.setattr(
        adapters,
        "get_settings",
        lambda: SimpleNamespace(
            slack_webhook_url="https://hooks.slack.com/services/test",
            teams_webhook_url=None,
        ),
    )

    status = adapters.webhook_status("Slack", True)
    assert status.status == "configured"
    assert "verified with Test" in status.detail


def test_ollama_generation_uses_configured_long_timeout(monkeypatch) -> None:
    captured = {}

    class OllamaResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return b'{"response":"summary"}'

    def fake_urlopen(request, timeout):
        captured["timeout"] = timeout
        captured["payload"] = json.loads(request.data)
        return OllamaResponse()

    monkeypatch.setattr(
        provider,
        "get_settings",
        lambda: SimpleNamespace(
            ai_provider="ollama",
            ollama_model="llama3.2",
            ollama_base_url="http://localhost:11434",
            ollama_timeout_seconds=90,
        ),
    )
    monkeypatch.setattr(provider.urllib.request, "urlopen", fake_urlopen)

    assert provider.generate_optional_summary("summarize") == "summary"
    assert captured["timeout"] == 90
    assert captured["payload"]["keep_alive"] == 0
    assert captured["payload"]["options"] == {
        "num_gpu": 0,
        "num_ctx": 512,
        "num_predict": 64,
    }
