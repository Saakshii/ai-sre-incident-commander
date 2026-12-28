import ssl
import urllib.request
from urllib.error import HTTPError, URLError

from app.core.config import get_settings
from app.integrations.base import IntegrationStatus


def _probe(name: str, url: str, headers: dict[str, str] | None = None) -> IntegrationStatus:
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            if 200 <= response.status < 400:
                return IntegrationStatus(name, "healthy", "Endpoint responded successfully.")
            return IntegrationStatus(name, "unavailable", f"Endpoint returned HTTP {response.status}.")
    except HTTPError as error:
        return IntegrationStatus(name, "unavailable", f"Endpoint returned HTTP {error.code}.")
    except (URLError, TimeoutError, ssl.SSLError, OSError):
        return IntegrationStatus(name, "unavailable", "Endpoint could not be reached.")


def prometheus_status() -> IntegrationStatus:
    settings = get_settings()
    if not settings.prometheus_url:
        return IntegrationStatus("Prometheus", "not_configured", "No Prometheus URL configured.")
    return _probe("Prometheus", settings.prometheus_url.rstrip("/") + "/-/healthy")


def opensearch_status() -> IntegrationStatus:
    settings = get_settings()
    if not settings.opensearch_url:
        return IntegrationStatus("OpenSearch", "not_configured", "No OpenSearch URL configured.")
    return _probe("OpenSearch", settings.opensearch_url.rstrip("/") + "/")


def grafana_status() -> IntegrationStatus:
    settings = get_settings()
    if not settings.grafana_url:
        return IntegrationStatus("Grafana", "not_configured", "No Grafana URL configured.")
    return _probe("Grafana", settings.grafana_url.rstrip("/") + "/api/health")


def kubernetes_status() -> IntegrationStatus:
    settings = get_settings()
    if not settings.kubernetes_api_url:
        return IntegrationStatus("Kubernetes", "not_configured", "No Kubernetes API URL configured.")
    headers = (
        {"Authorization": f"Bearer {settings.kubernetes_bearer_token}"}
        if settings.kubernetes_bearer_token
        else {}
    )
    return _probe(
        "Kubernetes",
        settings.kubernetes_api_url.rstrip("/") + "/version",
        headers,
    )


def webhook_status(name: str, configured: bool) -> IntegrationStatus:
    if configured:
        return IntegrationStatus(name, "healthy", "Webhook URL is configured.")
    return IntegrationStatus(name, "not_configured", "No webhook URL configured.")


def all_integration_statuses() -> list[dict[str, str]]:
    settings = get_settings()
    statuses = [
        prometheus_status(),
        opensearch_status(),
        grafana_status(),
        kubernetes_status(),
        webhook_status("Slack", bool(settings.slack_webhook_url)),
        webhook_status("Microsoft Teams", bool(settings.teams_webhook_url)),
        IntegrationStatus("Ollama", "healthy" if settings.ai_provider.lower() == "ollama" else "not_configured",
                          "Ollama provider selected." if settings.ai_provider.lower() == "ollama"
                          else "Ollama is optional and not selected."),
    ]
    return [status.as_dict() for status in statuses]
