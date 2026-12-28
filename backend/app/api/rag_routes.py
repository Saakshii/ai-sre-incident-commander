from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.rag.local_retrieval import retrieve_similar_incidents
from app.schemas.historical_incident import (
    HistoricalIncidentCreate,
    HistoricalIncidentResponse,
)
from app.services.historical_incidents import (
    create_historical_incident,
    list_historical_incidents,
)

router = APIRouter(prefix="/api")


@router.get("/historical-incidents", response_model=list[HistoricalIncidentResponse])
def historical_incidents(db: Session = Depends(get_db)) -> list[HistoricalIncidentResponse]:
    return [
        HistoricalIncidentResponse.model_validate(record)
        for record in list_historical_incidents(db)
    ]


@router.post(
    "/historical-incidents",
    response_model=HistoricalIncidentResponse,
    status_code=201,
)
def add_historical_incident(
    payload: HistoricalIncidentCreate,
    db: Session = Depends(get_db),
) -> HistoricalIncidentResponse:
    return HistoricalIncidentResponse.model_validate(
        create_historical_incident(db, payload)
    )


@router.get("/historical-incidents/search")
def search_historical_incidents(
    q: str = Query(default="", min_length=0, max_length=1000),
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
) -> list[dict]:
    title, description = (q, q) if q else ("", "")
    return retrieve_similar_incidents(
        db,
        title=title,
        description=description,
        limit=limit,
    )
