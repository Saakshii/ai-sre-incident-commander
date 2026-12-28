from datetime import datetime
from enum import Enum

from sqlalchemy import JSON, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class IncidentSeverity(str, Enum):
    critical = "Critical"
    high = "High"
    medium = "Medium"
    low = "Low"


class IncidentStatus(str, Enum):
    new = "New"
    investigating = "Investigating"
    identified = "Identified"
    mitigating = "Mitigating"
    resolved = "Resolved"
    closed = "Closed"


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="New")
    affected_services: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_alert_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    correlation_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
