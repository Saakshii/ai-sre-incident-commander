import json
import logging
import ssl
import urllib.request
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

from app.core.config import get_settings
from app.integrations.base import IntegrationStatus
from app.integrations.http_client import open_url

logger = logging.getLogger(__name__)


def _probe(name: str, url: str, headers: dict[str, str] | None = None) -> IntegrationStatus:
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with open_url(request, timeout=3) as response:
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
    headers = (
        {"Authorization": f"Bearer {settings.prometheus_bearer_token}"}
        if settings.prometheus_bearer_token
        else None
    )
    return _probe("Prometheus", settings.prometheus_url.rstrip("/") + "/-/healthy", headers)


def opensearch_status() -> IntegrationStatus:
    settings = get_settings()
    if not settings.opensearch_url:
        return IntegrationStatus("OpenSearch", "not_configured", "No OpenSearch URL configured.")
    headers = None
    if settings.opensearch_username and settings.opensearch_password:
        credentials = b64encode(
            f"{settings.opensearch_username}:{settings.opensearch_password}".encode("utf-8")
        ).decode("ascii")
        headers = {"Authorization": f"Basic {credentials}"}
    return _probe("OpenSearch", settings.opensearch_url.rstrip("/") + "/", headers)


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


def ollama_status() -> IntegrationStatus:
    settings = get_settings()
    if settings.ai_provider.lower() != "ollama":
        return IntegrationStatus("Ollama", "not_configured", "Ollama provider is not selected.")
    request = urllib.request.Request(settings.ollama_base_url.rstrip("/") + "/api/tags")
    try:
        with open_url(request, timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("models"), list):
            return IntegrationStatus("Ollama", "unavailable", "Ollama returned an invalid model list.")
        installed_models = {
            model.get("name", "").removesuffix(":latest")
            for model in payload.get("models", [])
            if isinstance(model, dict) and isinstance(model.get("name"), str)
        }
        selected_model = settings.ollama_model.removesuffix(":latest")
        if selected_model not in installed_models:
            return IntegrationStatus(
                "Ollama",
                "unavailable",
                f"Ollama is reachable, but model '{settings.ollama_model}' is not installed.",
            )
        return IntegrationStatus(
            "Ollama",
            "configured",
            "API and model are present; inference still depends on available memory.",
        )
    except HTTPError as error:
        return IntegrationStatus("Ollama", "unavailable", f"Ollama returned HTTP {error.code}.")
    except (URLError, TimeoutError, ssl.SSLError, OSError, json.JSONDecodeError, TypeError):
        return IntegrationStatus("Ollama", "unavailable", "Ollama API could not be reached or parsed.")


def webhook_status(name: str, configured: bool) -> IntegrationStatus:
    if not configured:
        return IntegrationStatus(name, "not_configured", "No webhook URL configured.")
    settings = get_settings()
    url = settings.slack_webhook_url if name == "Slack" else settings.teams_webhook_url
    parsed = urlsplit(url or "")
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        return IntegrationStatus(name, "unavailable", "Webhook URL is invalid.")
    return IntegrationStatus(name, "configured", "Webhook URL is configured; delivery is verified with Test.")


def send_webhook(name: str, text: str) -> IntegrationStatus:
    settings = get_settings()
    url = settings.slack_webhook_url if name == "Slack" else settings.teams_webhook_url
    if not url:
        return IntegrationStatus(name, "not_configured", "No webhook URL configured.")
    parsed = urlsplit(url)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        return IntegrationStatus(name, "unavailable", "Webhook URL is invalid.")

    if name == "Microsoft Teams":
        payload = json.dumps({"text": text}).encode("utf-8")
    else:
        payload = json.dumps({"text": text}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with open_url(request, timeout=5) as response:
            if 200 <= response.status < 300:
                return IntegrationStatus(name, "healthy", "Test notification delivered successfully.")
            logger.warning("Webhook delivery to %s returned HTTP %s.", name, response.status)
            return IntegrationStatus(name, "unavailable", f"Webhook returned HTTP {response.status}.")
    except HTTPError as error:
        logger.warning("Webhook delivery to %s returned HTTP %s.", name, error.code)
        return IntegrationStatus(name, "unavailable", f"Webhook returned HTTP {error.code}.")
    except (URLError, TimeoutError, ssl.SSLError, OSError):
        logger.exception("Webhook delivery to %s failed.", name)
        return IntegrationStatus(name, "unavailable", "Webhook endpoint could not be reached.")


def all_integration_statuses() -> list[dict[str, str]]:
    settings = get_settings()
    checks = [
        prometheus_status,
        opensearch_status,
        grafana_status,
        kubernetes_status,
        lambda: webhook_status("Slack", bool(settings.slack_webhook_url)),
        lambda: webhook_status("Microsoft Teams", bool(settings.teams_webhook_url)),
        ollama_status,
    ]
    with ThreadPoolExecutor(max_workers=len(checks)) as executor:
        statuses = list(executor.map(lambda check: check(), checks))
    return [status.as_dict() for status in statuses]
