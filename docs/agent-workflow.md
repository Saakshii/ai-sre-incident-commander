# Agent Investigation Workflow

Phase 4 uses LangGraph to execute a deterministic, evidence-based incident investigation.

```text
Alert Analysis
      |
      v
Log Investigation
      |
      v
Metrics Investigation
      |
      v
Deployment Investigation
      |
      v
Root Cause Analysis
      |
      v
Recommendation Agent
      |
      v
Human Review
```

## Modes

- `rule-based`: default mode, with no external provider or API key.
- `ollama`: optional summary generation when `SRE_AI_PROVIDER=ollama` and Ollama is reachable.

If Ollama is unavailable, the application automatically reports `rule-based`.

## Evidence boundaries

Agents only use supplied logs, alerts and incident metadata. Metrics and deployment findings state insufficient evidence when snapshots or deployment events are unavailable. No agent claims that a recommendation was executed.

## API

- `POST /api/incidents/{id}/investigate`
- `GET /api/incidents/{id}/investigation`
