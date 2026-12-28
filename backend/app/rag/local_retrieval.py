import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.historical_incident import HistoricalIncident


def _terms(text: str) -> set[str]:
    stop_words = {"the", "and", "for", "was", "with", "from", "service", "incident"}
    return {
        term
        for term in re.findall(r"[a-z0-9]+", text.lower())
        if len(term) >= 3 and term not in stop_words
    }


def _historical_text(item: HistoricalIncident) -> str:
    return " ".join([
        item.title,
        item.description,
        " ".join(item.symptoms),
        " ".join(item.affected_services),
        " ".join(item.related_logs),
        " ".join(item.root_cause_findings),
        item.resolution,
        item.lessons_learned,
    ])


def retrieve_similar_incidents(
    db: Session,
    title: str,
    description: str,
    symptoms: list[str] | None = None,
    affected_services: list[str] | None = None,
    limit: int = 5,
) -> list[dict]:
    query_text = " ".join([
        title,
        description,
        " ".join(symptoms or []),
        " ".join(affected_services or []),
    ])
    query_terms = _terms(query_text)
    if not query_terms:
        return []

    matches = []
    records = list(db.scalars(select(HistoricalIncident)))
    for record in records:
        record_terms = _terms(_historical_text(record))
        overlap = query_terms & record_terms
        if not overlap:
            continue

        score = len(overlap)
        shared_services = set(record.affected_services) & set(affected_services or [])
        score += len(shared_services) * 3
        matches.append({
            "id": record.id,
            "title": record.title,
            "description": record.description,
            "symptoms": record.symptoms,
            "affected_services": record.affected_services,
            "root_cause_findings": record.root_cause_findings,
            "resolution": record.resolution,
            "lessons_learned": record.lessons_learned,
            "resolved_at": record.resolved_at.isoformat(),
            "similarity_score": score,
            "shared_terms": sorted(overlap),
            "shared_services": sorted(shared_services),
            "disclaimer": (
                "A historical match is a similarity clue, not proof that this incident "
                "has the same root cause."
            ),
        })

    matches.sort(
        key=lambda item: (
            item["similarity_score"],
            item["resolved_at"],
        ),
        reverse=True,
    )
    return matches[:limit]
