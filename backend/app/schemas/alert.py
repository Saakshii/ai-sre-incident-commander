from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    severity: str
    status: str
    service: str
    evidence: list[str]
    timestamp: datetime


class AlertRuleCreate(BaseModel):
    name: str = Field(min_length=3, max_length=200)
    rule_type: Literal[
        "repeated_errors",
        "http_500",
        "database_failure",
        "high_latency",
        "service_unavailable",
        "timeout",
    ]
    severity: Literal["Critical", "High", "Medium", "Low"]
    threshold: float = Field(gt=0)
    window_minutes: int = Field(gt=0, le=1440)
    enabled: bool = True


class AlertRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    rule_type: str
    severity: str
    threshold: float
    window_minutes: int
    enabled: bool
