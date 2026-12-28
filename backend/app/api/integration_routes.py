from fastapi import APIRouter

from app.integrations.adapters import all_integration_statuses
from app.monitoring.service_health import get_service_metrics

router = APIRouter(prefix="/api")


@router.get("/integrations/status")
def integration_statuses() -> dict[str, list[dict[str, str]]]:
    return {"integrations": all_integration_statuses()}


@router.get("/monitoring/services")
def service_monitoring() -> dict[str, list[dict]]:
    return {"services": get_service_metrics()}
