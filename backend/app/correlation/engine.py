from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.alert import Alert


def correlate_alerts(db: Session, window_minutes: int = 30) -> list[tuple[list[Alert], str]]:
    alerts = sorted(db.query(Alert).all(), key=lambda alert: alert.timestamp)
    groups: list[list[Alert]] = []

    for alert in alerts:
        placed = False
        for group in groups:
            newest = max(item.timestamp for item in group)
            shared_service = alert.service == "Multiple services" or any(
                alert.service == item.service or
                item.service == "Multiple services"
                for item in group
            )
            if alert.timestamp - newest <= timedelta(minutes=window_minutes) and shared_service:
                group.append(alert)
                placed = True
                break
        if not placed:
            groups.append([alert])

    correlations = []
    for group in groups:
        if len(group) < 2:
            continue
        services = sorted({
            item.service
            for item in group
            if item.service != "Multiple services"
        })
        titles = sorted({item.title for item in group})
        reason = (
            f"Potential correlation: {len(group)} alerts occurred within {window_minutes} minutes "
            f"and share overlapping or broad service scope"
            f"{' across ' + ', '.join(services) if services else ''}. "
            f"Symptom groups: {', '.join(titles)}. "
            "This indicates a possible relationship, not a confirmed common root cause."
        )
        correlations.append((group, reason))
    return correlations
