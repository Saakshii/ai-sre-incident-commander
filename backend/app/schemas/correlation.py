from pydantic import BaseModel


class CorrelationResponse(BaseModel):
    incident_id: str
    alert_ids: list[str]
    reason: str
