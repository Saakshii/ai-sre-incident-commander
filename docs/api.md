# API Overview

The API is documented interactively at `http://localhost:8000/docs`.

## Core endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Local health status |
| GET | `/api/logs` | Search normalized synthetic or ingested logs |
| POST | `/api/logs` | Ingest a JSON log |
| POST | `/api/logs/text` | Ingest a plain-text log |
| GET | `/api/alerts` | List alerts |
| POST | `/api/alerts/detect` | Run configured detection rules |
| GET | `/api/alert-rules` | List alert rules |
| POST | `/api/alert-rules` | Create an alert rule |
| GET | `/api/incidents` | List incidents |
| POST | `/api/incidents` | Create an incident |
| PATCH | `/api/incidents/{id}` | Update lifecycle or resolution details |
| POST | `/api/incidents/correlate` | Correlate potentially related alerts |
| GET | `/api/incidents/{id}/timeline` | Read chronological timeline |
| POST | `/api/incidents/{id}/investigate` | Run the investigation workflow |
| GET | `/api/incidents/{id}/investigation` | Read the latest investigation |
| GET | `/api/historical-incidents` | List historical incidents |
| GET | `/api/historical-incidents/search` | Search historical knowledge locally |
| GET | `/api/integrations/status` | Read integration connection status |
| POST | `/api/integrations/test/slack` | Send a test Slack webhook notification |
| POST | `/api/integrations/test/microsoft-teams` | Send a test Microsoft Teams webhook notification |
| GET | `/api/integrations/prometheus/query` | Run the configured Prometheus instant query |
| POST | `/api/integrations/opensearch/import-logs` | Import recent OpenSearch logs into the local log store |
| GET | `/api/integrations/kubernetes/overview` | Read pod and node readiness counts |
| GET | `/api/monitoring/services` | Read synthetic service metrics |
| GET | `/api/demo/scenarios` | List controlled demo scenarios |
| POST | `/api/demo/trigger` | Trigger a synthetic scenario |

## Reports

- `GET /api/incidents/{id}/report/markdown`
- `GET /api/incidents/{id}/report/html`
- `GET /api/incidents/{id}/report/pdf`

Prometheus uses `SRE_PROMETHEUS_QUERY` (default `up`). OpenSearch import uses
`SRE_OPENSEARCH_INDEX` (default `logs-*`). Integration credentials are read from
the backend environment and are never returned by these endpoints.

All data is local unless an optional integration or LLM provider is configured.
