import asyncio
import json
import logging
import time
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.integrations.http_client import open_url
from app.models.alert import Alert
from app.models.incident import Incident
from app.monitoring.service_health import get_service_metrics

logger = logging.getLogger(__name__)


def metrics_url(endpoint: str) -> str:
    parsed = urlsplit(endpoint.strip())
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Grafana OTLP endpoint must be an HTTPS base URL.")
    path = parsed.path.rstrip("/")
    if not path.endswith("/v1/metrics"):
        path = f"{path}/v1/metrics"
    return urlunsplit((parsed.scheme, parsed.netloc, path, "", ""))


def authorization_header(value: str) -> str:
    raw = unquote(value.strip().strip("\"'"))
    if raw.startswith("OTEL_EXPORTER_OTLP_HEADERS="):
        raw = raw.partition("=")[2].strip().strip("\"'")
    name, separator, content = raw.partition("=")
    if not separator or name.strip().lower() != "authorization":
        raise ValueError("OTLP headers must contain an Authorization entry.")
    credentials = content.strip().split(maxsplit=1)
    if len(credentials) != 2 or credentials[0].lower() != "basic" or not credentials[1]:
        raise ValueError("Grafana Cloud OTLP authorization must use Basic authentication.")
    return content.strip()


def _current_incident_counts() -> tuple[int, int]:
    db = SessionLocal()
    try:
        open_incidents = (
            db.query(Incident)
            .filter(Incident.status.notin_(("Resolved", "Closed")))
            .count()
        )
        open_alerts = db.query(Alert).filter(Alert.status == "Open").count()
        return open_incidents, open_alerts
    finally:
        db.close()


def build_otlp_payload() -> bytes:
    timestamp = str(time.time_ns())
    services = get_service_metrics()
    metric_points: dict[str, list[dict]] = {
        "ai_sre_demo_requests_per_minute": [],
        "ai_sre_demo_error_rate_percent": [],
        "ai_sre_demo_response_latency_ms": [],
        "ai_sre_demo_service_health": [],
    }

    for service in services:
        attributes = [
            {"key": "service", "value": {"stringValue": service["service"]}},
            {"key": "health_status", "value": {"stringValue": service["status"]}},
        ]
        metric_points["ai_sre_demo_requests_per_minute"].append(
            {"timeUnixNano": timestamp, "asInt": str(service["request_volume"]), "attributes": attributes}
        )
        metric_points["ai_sre_demo_error_rate_percent"].append(
            {"timeUnixNano": timestamp, "asDouble": service["error_rate"], "attributes": attributes}
        )
        metric_points["ai_sre_demo_response_latency_ms"].append(
            {"timeUnixNano": timestamp, "asInt": str(service["response_latency_ms"]), "attributes": attributes}
        )
        metric_points["ai_sre_demo_service_health"].append(
            {
                "timeUnixNano": timestamp,
                "asInt": "1" if service["status"].lower() == "healthy" else "0",
                "attributes": attributes,
            }
        )

    open_incidents, open_alerts = _current_incident_counts()
    metrics = [
        {
            "name": "ai_sre_demo_requests_per_minute",
            "description": "Simulated request volume by service.",
            "unit": "{request}/min",
            "gauge": {"dataPoints": metric_points["ai_sre_demo_requests_per_minute"]},
        },
        {
            "name": "ai_sre_demo_error_rate_percent",
            "description": "Simulated error rate percentage by service.",
            "unit": "%",
            "gauge": {"dataPoints": metric_points["ai_sre_demo_error_rate_percent"]},
        },
        {
            "name": "ai_sre_demo_response_latency_ms",
            "description": "Simulated response latency in milliseconds by service.",
            "unit": "ms",
            "gauge": {"dataPoints": metric_points["ai_sre_demo_response_latency_ms"]},
        },
        {
            "name": "ai_sre_demo_service_health",
            "description": "Simulated service health; one is healthy and zero is degraded.",
            "unit": "1",
            "gauge": {"dataPoints": metric_points["ai_sre_demo_service_health"]},
        },
        {
            "name": "ai_sre_open_incidents",
            "description": "Current number of unresolved incidents in this application.",
            "unit": "{incident}",
            "gauge": {"dataPoints": [{"timeUnixNano": timestamp, "asInt": str(open_incidents)}]},
        },
        {
            "name": "ai_sre_open_alerts",
            "description": "Current number of open alerts in this application.",
            "unit": "{alert}",
            "gauge": {"dataPoints": [{"timeUnixNano": timestamp, "asInt": str(open_alerts)}]},
        },
    ]
    payload = {
        "resourceMetrics": [
            {
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "ai-sre-incident-commander"}},
                        {"key": "deployment.environment", "value": {"stringValue": "demo"}},
                    ]
                },
                "scopeMetrics": [
                    {
                        "scope": {"name": "ai-sre-incident-commander", "version": "1.0.0"},
                        "metrics": metrics,
                    }
                ],
            }
        ]
    }
    return json.dumps(payload).encode("utf-8")


def send_otlp_metrics(endpoint: str, authorization: str) -> int:
    request = Request(
        metrics_url(endpoint),
        data=build_otlp_payload(),
        headers={
            "Authorization": authorization_header(authorization),
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with open_url(request, timeout=20) as response:
        if not 200 <= response.status < 300:
            raise URLError(f"Grafana Cloud returned HTTP {response.status}.")
        return response.status


async def run_grafana_metrics_exporter(settings: Settings) -> None:
    endpoint = settings.otlp_endpoint
    headers = settings.otlp_headers
    if not endpoint or not headers:
        logger.error(
            "Grafana metrics export is enabled, but OTEL_EXPORTER_OTLP_ENDPOINT "
            "or OTEL_EXPORTER_OTLP_HEADERS is missing from the project-root .env."
        )
        return
    if settings.grafana_metrics_interval_seconds < 15:
        logger.error("Grafana metrics interval must be at least 15 seconds; exporter not started.")
        return

    try:
        metrics_url(endpoint)
        authorization_header(headers)
    except ValueError:
        logger.exception("Grafana OTLP configuration is invalid; exporter not started.")
        return

    logger.info(
        "Grafana synthetic telemetry enabled with a %s-second interval.",
        settings.grafana_metrics_interval_seconds,
    )
    while True:
        try:
            status = await asyncio.to_thread(send_otlp_metrics, endpoint, headers)
            logger.info("Grafana Cloud accepted incident-commander telemetry (HTTP %s).", status)
        except HTTPError as error:
            logger.error("Grafana Cloud rejected telemetry (HTTP %s).", error.code)
        except (URLError, TimeoutError, OSError, ValueError, TypeError, SQLAlchemyError):
            logger.exception("Grafana Cloud telemetry upload failed.")
        await asyncio.sleep(settings.grafana_metrics_interval_seconds)
