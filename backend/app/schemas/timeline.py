from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TimelineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    event_type: str
    message: str
    timestamp: datetime
