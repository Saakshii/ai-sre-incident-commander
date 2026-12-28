from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.detection.rule_engine import run_detection
from app.schemas.alert import AlertResponse, AlertRuleCreate, AlertRuleResponse
from app.schemas.log import LogCreate, LogResponse
from app.services.alerts import create_rule, list_alerts, list_rules
from app.services.logs import ingest_log, list_logs

router = APIRouter(prefix="/api")


@router.post("/logs", response_model=LogResponse, status_code=201)
def ingest(payload: LogCreate, db: Session = Depends(get_db)) -> LogResponse:
    entry = ingest_log(db, payload)
    if entry is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=409, detail="Duplicate log entry")
    return LogResponse.model_validate(entry)


@router.post("/logs/text", status_code=201)
def ingest_text(
    message: str = Body(..., embed=True),
    service: str = Query(..., min_length=1, max_length=100),
    level: str = Query("INFO", min_length=1, max_length=20),
    db: Session = Depends(get_db),
) -> dict:
    entry = ingest_log(
        db,
        LogCreate(service=service, level=level, message=message),
    )
    if entry is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=409, detail="Duplicate log entry")
    return {"status": "ingested", "id": entry.id}


@router.get("/logs", response_model=list[LogResponse])
def logs(
    service: str | None = None,
    level: str | None = None,
    query: str | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[LogResponse]:
    return [LogResponse.model_validate(entry) for entry in list_logs(db, service, level, query, limit)]


@router.get("/alerts", response_model=list[AlertResponse])
def alerts(status: str | None = None, db: Session = Depends(get_db)) -> list[AlertResponse]:
    return [AlertResponse.model_validate(alert) for alert in list_alerts(db, status)]


@router.post("/alerts/detect", response_model=list[AlertResponse])
def detect(db: Session = Depends(get_db)) -> list[AlertResponse]:
    return [AlertResponse.model_validate(alert) for alert in run_detection(db)]


@router.get("/alert-rules", response_model=list[AlertRuleResponse])
def rules(db: Session = Depends(get_db)) -> list[AlertRuleResponse]:
    return [AlertRuleResponse.model_validate(rule) for rule in list_rules(db)]


@router.post("/alert-rules", response_model=AlertRuleResponse, status_code=201)
def add_rule(payload: AlertRuleCreate, db: Session = Depends(get_db)) -> AlertRuleResponse:
    return AlertRuleResponse.model_validate(create_rule(db, payload))
