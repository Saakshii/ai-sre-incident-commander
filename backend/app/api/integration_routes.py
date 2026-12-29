from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.integrations.adapters import all_integration_statuses, send_webhook
from app.integrations.sources import (
    IntegrationRequestError,
    import_opensearch_logs,
    kubernetes_overview,
    query_prometheus,
)
from app.monitoring.service_health import get_service_metrics

router = APIRouter(prefix="/api")


@router.get("/integrations/status")
def integration_statuses() -> dict[str, list[dict[str, str]]]:
    return {"integrations": all_integration_statuses()}


class IntegrationTestRequest(BaseModel):
    message: str = Field(default="AI SRE Incident Commander integration test.", min_length=1, max_length=1000)


@router.post("/integrations/test/{name}")
def test_integration(name: str, payload: IntegrationTestRequest) -> dict[str, str]:
    normalized_name = name.strip().lower().replace("-", " ")
    normalized = {
        "slack": "Slack",
        "microsoft teams": "Microsoft Teams",
        "teams": "Microsoft Teams",
    }.get(normalized_name)
    if normalized is None:
        raise HTTPException(status_code=404, detail="Only Slack and Microsoft Teams test delivery is supported.")
    return send_webhook(normalized, payload.message).as_dict()


@router.get("/integrations/prometheus/query")
def prometheus_query() -> dict:
    try:
        return query_prometheus()
    except IntegrationRequestError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@router.post("/integrations/opensearch/import-logs")
def opensearch_import_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    try:
        return import_opensearch_logs(db, limit)
    except IntegrationRequestError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@router.get("/integrations/kubernetes/overview")
def kubernetes_cluster_overview() -> dict:
    try:
        return kubernetes_overview()
    except IntegrationRequestError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@router.get("/monitoring/services")
def service_monitoring() -> dict[str, list[dict]]:
    return {"services": get_service_metrics()}
