from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.incident import IncidentSeverity, IncidentStatus


class IncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=5000)
    severity: IncidentSeverity = IncidentSeverity.medium
    affected_services: list[str] = Field(default_factory=list, max_length=50)


class IncidentUpdate(BaseModel):
    status: IncidentStatus | None = None
    resolution_notes: str | None = Field(default=None, max_length=5000)


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    severity: str
    status: str
    affected_services: list[str]
    resolution_notes: str | None
    related_alert_ids: list[str]
    correlation_summary: str | None
    created_at: datetime
    updated_at: datetime
