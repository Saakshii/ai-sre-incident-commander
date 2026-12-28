from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.investigation import InvestigationResponse
from app.services.investigations import get_investigation, run_investigation
from app.core.config import get_settings
from app.integrations.adapters import send_webhook

router = APIRouter(prefix="/api/incidents")


@router.post("/{incident_id}/investigate", response_model=InvestigationResponse)
def investigate(incident_id: str, db: Session = Depends(get_db)) -> InvestigationResponse:
    investigation = run_investigation(db, incident_id)
    if investigation is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    settings = get_settings()
    message = f"AI SRE investigation completed for incident {incident_id}: {investigation.summary}"
    if settings.slack_webhook_url:
        send_webhook("Slack", message)
    if settings.teams_webhook_url:
        send_webhook("Microsoft Teams", message)
    return InvestigationResponse.model_validate(investigation)


@router.get("/{incident_id}/investigation", response_model=InvestigationResponse)
def investigation_detail(
    incident_id: str,
    db: Session = Depends(get_db),
) -> InvestigationResponse:
    investigation = get_investigation(db, incident_id)
    if investigation is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return InvestigationResponse.model_validate(investigation)
