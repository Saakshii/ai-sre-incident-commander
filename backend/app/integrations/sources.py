import json
from base64 import b64encode
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request

from app.core.config import get_settings
from app.integrations.http_client import open_url
from app.schemas.log import LogCreate
from app.services.logs import ingest_log
from sqlalchemy.orm import Session


class IntegrationRequestError(RuntimeError):
    pass


def _read_json(url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
    request = Request(url, headers=headers or {})
    try:
        with open_url(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise IntegrationRequestError(f"Integration endpoint returned HTTP {error.code}.") from error
    except (OSError, ValueError, TypeError) as error:
        raise IntegrationRequestError("The integration endpoint could not be reached or returned invalid JSON.") from error
    if not isinstance(payload, dict):
        raise IntegrationRequestError("The integration endpoint returned an invalid response.")
    return payload


def query_prometheus() -> dict[str, Any]:
    settings = get_settings()
    if not settings.prometheus_url:
        raise IntegrationRequestError("Prometheus URL is not configured.")
    query = settings.prometheus_query.strip()
    if not query:
        raise IntegrationRequestError("SRE_PROMETHEUS_QUERY is empty.")
    url = f"{settings.prometheus_url.rstrip('/')}/api/v1/query?{urlencode({'query': query})}"
    headers = (
        {"Authorization": f"Bearer {settings.prometheus_bearer_token}"}
        if settings.prometheus_bearer_token
        else None
    )
    payload = _read_json(url, headers)
    if payload.get("status") != "success" or not isinstance(payload.get("data"), dict):
        raise IntegrationRequestError("Prometheus rejected the configured query.")
    data = payload["data"]
    if not isinstance(data.get("result"), list):
        raise IntegrationRequestError("Prometheus returned an invalid query result.")
    return {
        "query": query,
        "result_type": data.get("resultType", "unknown"),
        "results": data["result"],
    }


def _opensearch_headers() -> dict[str, str]:
    settings = get_settings()
    headers = {"Content-Type": "application/json"}
    if settings.opensearch_username and settings.opensearch_password:
        credentials = b64encode(
            f"{settings.opensearch_username}:{settings.opensearch_password}".encode("utf-8")
        ).decode("ascii")
        headers["Authorization"] = f"Basic {credentials}"
    return headers


def import_opensearch_logs(db: Session, limit: int) -> dict[str, int]:
    settings = get_settings()
    if not settings.opensearch_url:
        raise IntegrationRequestError("OpenSearch URL is not configured.")
    index = quote(settings.opensearch_index, safe="-_.*,")
    url = f"{settings.opensearch_url.rstrip('/')}/{index}/_search"
    body = json.dumps(
        {
            "size": limit,
            "sort": [{"@timestamp": {"order": "desc", "unmapped_type": "date"}}],
            "_source": ["@timestamp", "timestamp", "service", "service.name", "log.level", "level", "message"],
            "query": {"match_all": {}},
        }
    ).encode("utf-8")
    request = Request(url, data=body, headers=_opensearch_headers(), method="POST")
    try:
        with open_url(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise IntegrationRequestError(f"OpenSearch returned HTTP {error.code}.") from error
    except (OSError, ValueError, TypeError) as error:
        raise IntegrationRequestError("OpenSearch could not be reached or returned invalid JSON.") from error
    hits_section = payload.get("hits") if isinstance(payload, dict) else None
    if not isinstance(hits_section, dict):
        raise IntegrationRequestError("OpenSearch returned an invalid search result.")
    hits = hits_section.get("hits")
    if not isinstance(hits, list):
        raise IntegrationRequestError("OpenSearch returned an invalid search result.")

    imported = 0
    for hit in hits:
        source = hit.get("_source", {}) if isinstance(hit, dict) else {}
        if not isinstance(source, dict):
            continue
        nested_service = source.get("service")
        service = (
            nested_service.get("name")
            if isinstance(nested_service, dict)
            else nested_service
        ) or source.get("service.name") or "OpenSearch"
        nested_level = source.get("log")
        level = (
            nested_level.get("level")
            if isinstance(nested_level, dict)
            else nested_level
        ) or source.get("level") or "INFO"
        message = source.get("message")
        if not isinstance(message, str) or not message.strip():
            continue
        raw_timestamp = source.get("@timestamp") or source.get("timestamp")
        timestamp = None
        if isinstance(raw_timestamp, str):
            try:
                timestamp = datetime.fromisoformat(raw_timestamp.replace("Z", "+00:00"))
                if timestamp.tzinfo is not None:
                    timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)
            except ValueError:
                timestamp = None
        entry = ingest_log(
            db,
            LogCreate(
                timestamp=timestamp,
                service=str(service)[:100],
                level=str(level).upper()[:20],
                message=message[:10000],
                metadata={"source": "opensearch", "index": str(hit.get("_index", ""))},
            ),
        )
        imported += entry is not None
    return {"fetched": len(hits), "imported": imported, "duplicates_or_invalid": len(hits) - imported}


def kubernetes_overview() -> dict[str, dict[str, int]]:
    settings = get_settings()
    if not settings.kubernetes_api_url:
        raise IntegrationRequestError("Kubernetes API URL is not configured.")
    headers = (
        {"Authorization": f"Bearer {settings.kubernetes_bearer_token}"}
        if settings.kubernetes_bearer_token
        else {}
    )
    base = settings.kubernetes_api_url.rstrip("/")
    pods = _read_json(f"{base}/api/v1/pods", headers).get("items")
    nodes = _read_json(f"{base}/api/v1/nodes", headers).get("items")
    if not isinstance(pods, list) or not isinstance(nodes, list):
        raise IntegrationRequestError("Kubernetes returned an invalid resource list.")
    running_pods = sum(
        1
        for pod in pods
        if isinstance(pod, dict)
        and isinstance(pod.get("status"), dict)
        and pod["status"].get("phase") == "Running"
    )
    ready_nodes = sum(
        1
        for node in nodes
        if isinstance(node, dict)
        and isinstance(node.get("status"), dict)
        and isinstance(node["status"].get("conditions"), list)
        and any(
            isinstance(condition, dict)
            and condition.get("type") == "Ready"
            and condition.get("status") == "True"
            for condition in node.get("status", {}).get("conditions", [])
        )
    )
    return {
        "pods": {"total": len(pods), "running": running_pods},
        "nodes": {"total": len(nodes), "ready": ready_nodes},
    }
