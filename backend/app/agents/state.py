from typing import Any, TypedDict


class InvestigationState(TypedDict, total=False):
    incident_id: str
    incident: dict[str, Any]
    alerts: list[dict[str, Any]]
    logs: list[dict[str, Any]]
    provider_mode: str
    agent_results: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    hypotheses: list[dict[str, Any]]
    recommendations: list[dict[str, Any]]
    summary: str
