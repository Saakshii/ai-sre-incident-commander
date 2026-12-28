import argparse
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError

BACKEND_PATH = Path(__file__).resolve().parents[1] / "backend"
os.chdir(BACKEND_PATH)
sys.path.insert(0, str(BACKEND_PATH))

from app.core.config import get_settings
from app.integrations.grafana_metrics import send_otlp_metrics


def push_metrics() -> bool:
    settings = get_settings()
    if not settings.otlp_endpoint or not settings.otlp_headers:
        print(
            "Set OTEL_EXPORTER_OTLP_ENDPOINT and OTEL_EXPORTER_OTLP_HEADERS in the project-root .env.",
            file=sys.stderr,
            flush=True,
        )
        return False
    try:
        status = send_otlp_metrics(settings.otlp_endpoint, settings.otlp_headers)
        if 200 <= status < 300:
            print(f"Grafana Cloud accepted application metrics (HTTP {status}).", flush=True)
            return True
        print(f"Grafana Cloud returned HTTP {status}.", file=sys.stderr, flush=True)
    except HTTPError as error:
        print(
            f"Grafana Cloud rejected the request (HTTP {error.code}); check the OTLP endpoint and token scope.",
            file=sys.stderr,
            flush=True,
        )
    except URLError as error:
        print(f"Could not reach the Grafana Cloud OTLP endpoint: {error.reason}", file=sys.stderr, flush=True)
    except ValueError as error:
        print(f"Invalid Grafana Cloud OTLP configuration: {error}", file=sys.stderr, flush=True)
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

    if not args.watch:
        return 0 if push_metrics() else 1

    print(f"Streaming simulated service metrics every {args.interval} seconds. Press Ctrl+C to stop.", flush=True)
    try:
        while True:
            push_metrics()
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Grafana Cloud metric streaming stopped.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
