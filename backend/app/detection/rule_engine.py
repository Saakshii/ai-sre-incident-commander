from datetime import datetime, timedelta
from typing import Iterable

from sqlalchemy.orm import Session

from app.models.alert import Alert, AlertRule
from app.models.log import LogEntry


def _matching_logs(logs: Iterable[LogEntry], rule_type: str) -> list[LogEntry]:
    matches = []
    for log in logs:
        message = log.message.lower()
        metadata = log.metadata_
        if rule_type == "http_500":
            matched = "500" in message or metadata.get("status") == 500
        elif rule_type == "database_failure":
            matched = any(term in message for term in ("database", "postgres", "mysql", "connection pool", "connection refused"))
        elif rule_type == "service_unavailable":
            matched = any(term in message for term in ("unavailable", "down", "unreachable", "connection refused"))
        elif rule_type == "timeout":
            matched = "timeout" in message or "timed out" in message
        elif rule_type == "high_latency":
            matched = any(term in message for term in ("latency", "slow", "response time")) or isinstance(metadata.get("latency_ms"), (int, float))
        else:
            matched = False
        if matched:
            matches.append(log)
    return matches


def evaluate_rule(db: Session, rule: AlertRule, logs: list[LogEntry]) -> Alert | None:
    now = datetime.utcnow()
    recent = [
        log
        for log in logs
        if log.timestamp >= now - timedelta(minutes=rule.window_minutes)
    ]

    if rule.rule_type == "repeated_errors":
        matches = [log for log in recent if log.level in {"ERROR", "CRITICAL"}]
    elif rule.rule_type in {"http_500", "database_failure", "service_unavailable", "timeout", "high_latency"}:
        matches = _matching_logs(recent, rule.rule_type)
    else:
        matches = []

    if len(matches) < rule.threshold:
        return None

    services = sorted({log.service for log in matches})
    service = ", ".join(services) if len(services) == 1 else "Multiple services"
    evidence = [
        f"{log.timestamp.isoformat()}Z {log.service} [{log.level}] {log.message}"
        for log in sorted(matches, key=lambda item: item.timestamp)[-5:]
    ]

    existing = next(
        (
            alert
            for alert in db.query(Alert).all()
            if alert.title == rule.name and alert.service == service
        ),
        None,
    )
    if existing:
        existing.evidence = evidence
        db.commit()
        return existing

    alert = Alert(
        id=__import__("uuid").uuid4().hex,
        title=rule.name,
        description=f"Detected {len(matches)} matching log entries within {rule.window_minutes} minutes.",
        severity=rule.severity,
        status="Open",
        service=service,
        evidence=evidence,
        timestamp=now,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def run_detection(db: Session) -> list[Alert]:
    rules = list(db.query(AlertRule).filter(AlertRule.enabled.is_(True)).all())
    logs = list(db.query(LogEntry).all())
    alerts = []
    for rule in rules:
        alert = evaluate_rule(db, rule, logs)
        if alert:
            alerts.append(alert)
    return alerts
