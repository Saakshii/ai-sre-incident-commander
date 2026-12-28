# Phase 1 Architecture

The initial system uses a modular local-first architecture:

```text
React Dashboard
      |
      v
FastAPI REST API
      |
      v
Service layer -> SQLAlchemy -> SQLite
```

## Backend boundaries

- `app/api`: HTTP routes only
- `app/core`: configuration and database setup
- `app/models`: SQLAlchemy persistence models
- `app/schemas`: Pydantic request and response contracts
- `app/services`: incident business operations

Future alert, correlation, agent, and RAG components will be added as separate modules.

## Data flow

1. The dashboard requests `/api/incidents`.
2. The route delegates to the incident service.
3. SQLAlchemy reads or writes SQLite.
4. Pydantic serializes a stable API response.

The foundation has no required external service and clearly separates demo data from real production integrations.
