from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class HistoricalIncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=5000)
    symptoms: list[str] = Field(default_factory=list)
    affected_services: list[str] = Field(default_factory=list)
    related_logs: list[str] = Field(default_factory=list)
    root_cause_findings: list[str] = Field(default_factory=list)
    resolution: str = Field(min_length=3, max_length=5000)
    lessons_learned: str = Field(min_length=3, max_length=5000)
    resolved_at: datetime | None = None


class HistoricalIncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    symptoms: list[str]
    affected_services: list[str]
    related_logs: list[str]
    root_cause_findings: list[str]
    resolution: str
    lessons_learned: str
    resolved_at: datetime
