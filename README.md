# AI SRE Incident Commander

A local-first incident intelligence platform for SRE and DevOps teams. The project provides SQLite-backed incident management, synthetic monitoring data, alert detection and correlation, a rule-based or optional Ollama investigation workflow, local historical retrieval and professional incident reports.

## Features in Phase 1

- FastAPI backend with automatic OpenAPI documentation
- SQLite persistence through SQLAlchemy
- Incident create, read, update, filtering and validation
- Synthetic demo incidents
- React and TypeScript overview dashboard
- Recharts observability visualization
- Docker Compose startup support
- Pytest API coverage

## Features in Phase 2

- JSON and plain-text log ingestion
- Duplicate log prevention
- Log filtering by service, level and message
- Synthetic logs for multiple demo services
- Configurable alert rules
- Rule-based repeated-error, HTTP 500, database, latency, availability and timeout detection
- Supporting evidence on generated alerts
- Recent alert and log views in the dashboard

## Features in Phase 3

- Time and service-aware alert correlation
- Correlation explanations that clearly distinguish hypotheses from confirmed causes
- Preserved individual related alert IDs
- Incident lifecycle status validation
- Chronological incident timelines
- Correlation and timeline dashboard views

## Features in Phase 4

- LangGraph multi-agent investigation workflow
- Alert, log, metrics, deployment, RCA and recommendation agents
- Structured Pydantic-compatible findings
- Rule-based fallback with no API key or external service
- Optional Ollama provider through environment configuration
- Human-approved, non-destructive recommendation output
- Investigation history persisted in SQLite

## Features in Phase 5

- SQLite historical incident knowledge base
- Local weighted text retrieval with no external vector database
- Matching by symptoms, title, description and affected services
- Previous resolution and lessons-learned display
- Historical similarity disclaimers
- Historical matches attached to investigations

## Features in Phase 6

- Independent optional integration adapters
- Prometheus query and health checks, OpenSearch log import, and Kubernetes pod/node overview
- Slack and Microsoft Teams configuration status
- Graceful unavailable and not-configured states
- Synthetic service monitoring metrics clearly labeled as simulated
- Optional periodic Grafana Cloud OTLP export with current incident and alert counts
- Slack and Microsoft Teams notification delivery for demo incidents and completed investigations
- Integration secrets are never included in API responses

## Features in Phase 7

- Controlled Demo Centre scenarios
- Synthetic database, payment, latency, deployment and cascade incidents
- Markdown incident report export
- PDF incident report export
- Print-friendly HTML report
- Incident report links from the dashboard


## Architecture

```text
React Dashboard
      |
      v
FastAPI REST API
      |
      v
Incident services
      |
      v
SQLAlchemy -> SQLite
      |
      +--> Ollama (optional investigation summaries)
      |
      +--> Grafana Cloud OTLP metrics (optional periodic export)
```

See [architecture documentation](docs/architecture.md) for module boundaries.

## Quick start

### Configuration URLs

| Purpose | Default URL |
|---|---|
| Dashboard | `http://localhost:5173` |
| API | `http://localhost:8000` |
| API documentation | `http://localhost:8000/docs` |
| Health endpoint | `http://localhost:8000/api/health` |
| Ollama | `http://localhost:11434` |
| Prometheus (optional) | `http://localhost:9090` |
| OpenSearch (optional) | `http://localhost:9200` |
| Grafana (optional) | `http://localhost:3000` |

Copy `.env.example` to `.env` and keep webhook URLs and Kubernetes credentials private.
The backend loads this project-root `.env` even when started from the `backend` folder.

To use the local Ollama model, set `SRE_AI_PROVIDER=ollama` and confirm the configured model
is available at `SRE_OLLAMA_BASE_URL`; generation may take up to 90 seconds by default.
To stream metrics to Grafana Cloud, set
`SRE_GRAFANA_METRICS_ENABLED=true` and provide `OTEL_EXPORTER_OTLP_ENDPOINT` and
`OTEL_EXPORTER_OTLP_HEADERS`; restart the backend after changing these settings. The exporter
sends simulated service measurements and live incident/alert counts every 60 seconds by default.
Only the incident and alert counts are live application data; this does not export traces.

Set `SRE_CORS_ORIGINS` to a comma-separated list when your frontend runs on a different origin.

### Backend

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API documentation is at `http://localhost:8000/docs`.

## Docker Compose

```powershell
docker compose up --build
```

The Compose services expose the API at `http://localhost:8000` and the dashboard at `http://localhost:5173`.

## API overview

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Local application health |
| GET | `/api/incidents` | List incidents; supports `severity` and `status` filters |
| POST | `/api/incidents` | Create an incident |
| GET | `/api/incidents/{id}` | Retrieve one incident |
| PATCH | `/api/incidents/{id}` | Change status or resolution notes |
| POST | `/api/incidents/{id}/investigate` | Run evidence-based investigation |
| GET | `/api/historical-incidents/search` | Search the local knowledge base |
| GET | `/api/integrations/status` | Read optional integration status |
| POST | `/api/demo/trigger` | Trigger a synthetic demo scenario |

See [API documentation](docs/api.md).

## Testing

```powershell
cd backend
python -m pytest
```

The frontend is validated with:

```powershell
cd frontend
npm run build
```

## Screenshots

Dashboard screenshots can be added here after running the application locally.

## Known limitations

- Authentication is intentionally omitted from the local foundation.
- Prometheus, OpenSearch and Kubernetes require reachable endpoints and suitable credentials; their query/import/overview actions are exposed in Settings.
- Historical retrieval uses weighted local text search until optional vector search is implemented.
- Service-health dashboard values remain synthetic; only incident/alert counts are live in Grafana until real service metrics are configured.
- Slack and Microsoft Teams notifications require their webhook URLs to be configured and tested.
- External infrastructure operations are not executed.

See [installation](docs/installation.md), [architecture](docs/architecture.md), [security](docs/security.md), [agent workflow](docs/agent-workflow.md) and [contributing](CONTRIBUTING.md).