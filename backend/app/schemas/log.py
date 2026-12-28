from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LogCreate(BaseModel):
    timestamp: datetime | None = None
    service: str = Field(min_length=1, max_length=100)
    level: str = Field(min_length=1, max_length=20)
    message: str = Field(min_length=1, max_length=10000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class LogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    timestamp: datetime
    service: str
    level: str
    message: str
    metadata: dict[str, Any] = Field(alias="metadata_", serialization_alias="metadata")
