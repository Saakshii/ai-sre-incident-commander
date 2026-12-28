from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AgentFinding(BaseModel):
    agent: str
    status: Literal["completed", "unavailable", "failed"]
    summary: str
    evidence: list[str] = Field(default_factory=list)


class Evidence(BaseModel):
    source: str
    fact: str
    timestamp: datetime | None = None


class Hypothesis(BaseModel):
    title: str
    evidence_strength: Literal["Strong", "Moderate", "Weak", "Insufficient"]
    explanation: str
    supporting_evidence: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)


class Recommendation(BaseModel):
    action: str
    expected_impact: str
    risk: Literal["Low", "Medium", "High"]
    verification: str
    approval_required: bool = True


class InvestigationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    status: str
    mode: str
    summary: str
    agent_results: list[dict]
    evidence: list[dict]
    hypotheses: list[dict]
    recommendations: list[dict]
    historical_matches: list[dict]
    created_at: datetime
