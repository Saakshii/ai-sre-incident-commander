from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.demo.scenarios import SCENARIOS, run_scenario
from app.integrations.adapters import send_webhook
from app.reports.incident_report import html_report, markdown_report, pdf_report
from app.services.incidents import get_incident
from app.core.config import get_settings

router = APIRouter(prefix="/api")


class DemoRequest(BaseModel):
    scenario: str = Field(min_length=3, max_length=100)


@router.get("/demo/scenarios")
def demo_scenarios() -> dict:
    return {
        "simulated": True,
        "scenarios": [
            {"id": name, "title": details["title"], "severity": details["severity"]}
            for name, details in SCENARIOS.items()
        ],
    }


@router.post("/demo/trigger")
def trigger_demo(payload: DemoRequest, db: Session = Depends(get_db)) -> dict:
    result = run_scenario(db, payload.scenario)
    if result is None:
        raise HTTPException(status_code=404, detail="Unknown demo scenario")
    incident, alert, log = result
    message = f"AI SRE demo incident triggered: {incident.title} ({incident.severity})."
    settings = get_settings()
    if settings.slack_webhook_url:
        send_webhook("Slack", message)
    if settings.teams_webhook_url:
        send_webhook("Microsoft Teams", message)
    return {
        "simulated": True,
        "incident_id": incident.id,
        "alert_id": alert.id,
        "log_id": log.id,
        "message": "Synthetic demo scenario triggered. No real infrastructure was contacted.",
    }


@router.get("/incidents/{incident_id}/report/markdown")
def incident_markdown_report(
    incident_id: str,
    db: Session = Depends(get_db),
) -> PlainTextResponse:
    incident = get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return PlainTextResponse(
        markdown_report(db, incident),
        headers={"Content-Disposition": f'inline; filename="{incident_id}-incident-report.md"'},
        media_type="text/markdown",
    )


@router.get("/incidents/{incident_id}/report/pdf")
def incident_pdf_report(
    incident_id: str,
    db: Session = Depends(get_db),
) -> Response:
    incident = get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return Response(
        pdf_report(db, incident),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{incident_id}-incident-report.pdf"'},
    )


@router.get("/incidents/{incident_id}/report/html")
def incident_html_report(
    incident_id: str,
    db: Session = Depends(get_db),
) -> HTMLResponse:
    incident = get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return HTMLResponse(html_report(db, incident))
