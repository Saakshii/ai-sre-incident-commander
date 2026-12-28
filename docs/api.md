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
| GET | `/api/monitoring/services` | Read synthetic service metrics |
| GET | `/api/demo/scenarios` | List controlled demo scenarios |
| POST | `/api/demo/trigger` | Trigger a synthetic scenario |

## Reports

- `GET /api/incidents/{id}/report/markdown`
- `GET /api/incidents/{id}/report/html`
- `GET /api/incidents/{id}/report/pdf`

All data is local unless an optional integration or LLM provider is configured.
