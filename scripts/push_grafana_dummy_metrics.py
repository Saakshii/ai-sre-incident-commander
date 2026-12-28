import argparse
import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit, urlunsplit
from urllib.request import Request, urlopen

BACKEND_PATH = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_PATH))

from app.monitoring.service_health import get_service_metrics


def read_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name.strip()] = value
    return values


def metrics_url(endpoint: str) -> str:
    parsed = urlsplit(endpoint.strip())
    if parsed.scheme != "https" or not parsed.netloc or parsed.query or parsed.fragment:
        raise ValueError("Enter the HTTPS OTLP endpoint from your Grafana Cloud stack.")

    path = parsed.path.rstrip("/")
    if not path.endswith("/v1/metrics"):
        path = f"{path}/v1/metrics"
    return urlunsplit((parsed.scheme, parsed.netloc, path, "", ""))


def authorization_header(value: str) -> str:
    value = value.strip().strip("\"'")
    if value.startswith("OTEL_EXPORTER_OTLP_HEADERS="):
        value = value.partition("=")[2].strip().strip("\"'")
    name, separator, content = value.partition("=")
    if not separator or name.strip().lower() != "authorization":
        raise ValueError("Paste the Authorization entry from OTEL_EXPORTER_OTLP_HEADERS.")

    content = unquote(content.strip())
    if not content.lower().startswith("basic "):
        raise ValueError("Expected Grafana Cloud Basic authorization from the OTLP setup.")
    return content


def make_payload() -> bytes:
    now = str(time.time_ns())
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
            {"timeUnixNano": now, "asInt": str(service["request_volume"]), "attributes": attributes}
        )
        metric_points["ai_sre_demo_error_rate_percent"].append(
            {"timeUnixNano": now, "asDouble": service["error_rate"], "attributes": attributes}
        )
        metric_points["ai_sre_demo_response_latency_ms"].append(
            {"timeUnixNano": now, "asInt": str(service["response_latency_ms"]), "attributes": attributes}
        )
        metric_points["ai_sre_demo_service_health"].append(
            {
                "timeUnixNano": now,
                "asInt": "1" if service["status"].lower() == "healthy" else "0",
                "attributes": attributes,
            }
        )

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
    ]
    payload = {
        "resourceMetrics": [
            {
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "ai-sre-incident-commander-demo"}},
                        {"key": "deployment.environment", "value": {"stringValue": "demo"}},
                    ]
                },
                "scopeMetrics": [
                    {
                        "scope": {"name": "ai-sre-incident-commander-demo", "version": "1.0.0"},
                        "metrics": metrics,
                    }
                ],
            }
        ]
    }
    return json.dumps(payload).encode("utf-8")


def push_metrics(url: str, authorization: str) -> bool:
    request = Request(
        url,
        data=make_payload(),
        headers={
            "Authorization": authorization,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=20) as response:
            if not 200 <= response.status < 300:
                print(f"Grafana Cloud returned HTTP {response.status}.", file=sys.stderr, flush=True)
                return False
            print(f"Grafana Cloud accepted simulated service metrics (HTTP {response.status}).", flush=True)
            return True
    except HTTPError as error:
        print(
            f"Grafana Cloud rejected the request (HTTP {error.code}); check the OTLP endpoint and token scope.",
            file=sys.stderr,
            flush=True,
        )
    except URLError as error:
        print(f"Could not reach the Grafana Cloud OTLP endpoint: {error.reason}", file=sys.stderr, flush=True)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Push synthetic service metrics to Grafana Cloud.")
    parser.add_argument(
        "--watch",
        action="store_true",
        help="push immediately, then repeat at the configured interval",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="seconds between pushes in watch mode (default: 60)",
    )
    args = parser.parse_args()
    if args.interval < 15:
        parser.error("--interval must be at least 15 seconds")

    env_values = read_dotenv(Path(__file__).resolve().parents[1] / ".env")
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT") or env_values.get(
        "OTEL_EXPORTER_OTLP_ENDPOINT", ""
    )
    auth_value = os.environ.get("OTEL_EXPORTER_OTLP_HEADERS") or env_values.get(
        "OTEL_EXPORTER_OTLP_HEADERS", ""
    )
    missing = [
        name
        for name, value in (
            ("OTEL_EXPORTER_OTLP_ENDPOINT", endpoint),
            ("OTEL_EXPORTER_OTLP_HEADERS", auth_value),
        )
        if not value
    ]
    if missing:
        print(
            "Add the Grafana Cloud OpenTelemetry values to the root .env: "
            + ", ".join(missing),
            file=sys.stderr,
            flush=True,
        )
        return 2

    try:
        url = metrics_url(endpoint)
        authorization = authorization_header(auth_value)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2

    if not args.watch:
        return 0 if push_metrics(url, authorization) else 1

    print(f"Streaming simulated service metrics every {args.interval} seconds. Press Ctrl+C to stop.", flush=True)
    try:
        while True:
            push_metrics(url, authorization)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Grafana Cloud metric streaming stopped.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
