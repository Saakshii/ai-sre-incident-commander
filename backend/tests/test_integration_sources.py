import json
from types import SimpleNamespace

from app.integrations import sources


class JsonResponse:
    def __init__(self, payload: dict):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self):
        return self.payload


def test_prometheus_query_uses_configured_query_and_auth(monkeypatch) -> None:
    captured = {}

    def fake_open_url(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return JsonResponse(
            {
                "status": "success",
                "data": {"resultType": "vector", "result": [{"metric": {"job": "api"}}]},
            }
        )

    monkeypatch.setattr(
        sources,
        "get_settings",
        lambda: SimpleNamespace(
            prometheus_url="http://prometheus:9090/",
            prometheus_query="up",
            prometheus_bearer_token="test-token",
        ),
    )
    monkeypatch.setattr(sources, "open_url", fake_open_url)

    result = sources.query_prometheus()

    assert result["result_type"] == "vector"
    assert len(result["results"]) == 1
    assert captured["request"].full_url == "http://prometheus:9090/api/v1/query?query=up"
    assert captured["request"].get_header("Authorization") == "Bearer test-token"
    assert captured["timeout"] == 8


def test_opensearch_import_maps_logs_and_reports_duplicates(monkeypatch) -> None:
    captured_payloads = []
    monkeypatch.setattr(
        sources,
        "get_settings",
        lambda: SimpleNamespace(
            opensearch_url="http://opensearch:9200",
            opensearch_index="logs-*",
            opensearch_username="user",
            opensearch_password="pass",
        ),
    )
    monkeypatch.setattr(
        sources,
        "open_url",
        lambda *_args, **_kwargs: JsonResponse(
            {
                "hits": {
                    "hits": [
                        {
                            "_index": "logs-2026.12.29",
                            "_source": {
                                "@timestamp": "2026-12-29T00:00:00Z",
                                "service": {"name": "checkout"},
                                "log": {"level": "error"},
                                "message": "payment failed",
                            },
                        },
                        {"_source": {"message": "duplicate"}},
                    ]
                }
            }
        ),
    )

    def fake_ingest(_db, payload):
        captured_payloads.append(payload)
        return payload if len(captured_payloads) == 1 else None

    monkeypatch.setattr(sources, "ingest_log", fake_ingest)

    result = sources.import_opensearch_logs(db=None, limit=20)

    assert result == {"fetched": 2, "imported": 1, "duplicates_or_invalid": 1}
    assert captured_payloads[0].service == "checkout"
    assert captured_payloads[0].level == "ERROR"
    assert captured_payloads[0].metadata["source"] == "opensearch"


def test_kubernetes_overview_counts_running_pods_and_ready_nodes(monkeypatch) -> None:
    responses = iter(
        [
            JsonResponse(
                {
                    "items": [
                        {"status": {"phase": "Running"}},
                        {"status": {"phase": "Pending"}},
                    ]
                }
            ),
            JsonResponse(
                {
                    "items": [
                        {"status": {"conditions": [{"type": "Ready", "status": "True"}]}},
                        {"status": {"conditions": [{"type": "Ready", "status": "False"}]}},
                    ]
                }
            ),
        ]
    )
    monkeypatch.setattr(
        sources,
        "get_settings",
        lambda: SimpleNamespace(
            kubernetes_api_url="https://kubernetes.example",
            kubernetes_bearer_token="test-token",
        ),
    )
    monkeypatch.setattr(sources, "open_url", lambda *_args, **_kwargs: next(responses))

    assert sources.kubernetes_overview() == {
        "pods": {"total": 2, "running": 1},
        "nodes": {"total": 2, "ready": 1},
    }
