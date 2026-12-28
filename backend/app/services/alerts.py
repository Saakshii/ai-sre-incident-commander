from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import Alert, AlertRule
from app.schemas.alert import AlertRuleCreate


def list_alerts(db: Session, status: str | None = None) -> list[Alert]:
    statement = select(Alert).order_by(Alert.timestamp.desc())
    if status:
        statement = statement.where(Alert.status == status)
    return list(db.scalars(statement))


def list_rules(db: Session) -> list[AlertRule]:
    return list(db.scalars(select(AlertRule).order_by(AlertRule.name)))


def create_rule(db: Session, payload: AlertRuleCreate) -> AlertRule:
    rule = AlertRule(id=str(uuid4()), **payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule
