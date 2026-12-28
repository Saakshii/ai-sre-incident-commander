import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.phase2_routes import router as phase2_router
from app.api.investigation_routes import router as investigation_router
from app.api.rag_routes import router as rag_router
from app.api.integration_routes import router as integration_router
from app.api.phase7_routes import router as phase7_router
from app.core.config import get_settings
from app.core.database import SessionLocal, create_db_and_tables
from app.integrations.grafana_metrics import run_grafana_metrics_exporter
from app.models.alert import AlertRule
from app.models.incident import Incident
from app.models.log import LogEntry
from app.models.investigation import Investigation
from app.models.historical_incident import HistoricalIncident
import hashlib
from datetime import datetime, timedelta
from uuid import uuid4

@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    settings = get_settings()
    exporter_task = None
    if settings.grafana_metrics_enabled:
        exporter_task = asyncio.create_task(run_grafana_metrics_exporter(settings))
    try:
        yield
    finally:
        if exporter_task is not None:
            exporter_task.cancel()
            try:
                await exporter_task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title="AI SRE Incident Commander",
    description="Local-first incident intelligence and SRE operations platform",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api")
app.include_router(phase2_router)
app.include_router(investigation_router)
app.include_router(rag_router)
app.include_router(integration_router)
app.include_router(phase7_router)


def initialize_database() -> None:
    create_db_and_tables()
    db = SessionLocal()
    try:
        if db.query(AlertRule).count() == 0:
            db.add_all(
                [
                    AlertRule(id=str(uuid4()), name="Repeated application errors", rule_type="repeated_errors", severity="High", threshold=3, window_minutes=30, enabled=True),
                    AlertRule(id=str(uuid4()), name="HTTP 500 response failures", rule_type="http_500", severity="High", threshold=2, window_minutes=15, enabled=True),
                    AlertRule(id=str(uuid4()), name="Database connection failures", rule_type="database_failure", severity="Critical", threshold=2, window_minutes=15, enabled=True),
                    AlertRule(id=str(uuid4()), name="High response latency", rule_type="high_latency", severity="Medium", threshold=3, window_minutes=30, enabled=True),
                    AlertRule(id=str(uuid4()), name="Repeated timeout errors", rule_type="timeout", severity="High", threshold=2, window_minutes=15, enabled=True),
                ]
            )
        if db.query(LogEntry).count() == 0:
            now = datetime.utcnow()
            synthetic_logs = [
                ("Payment Service", "ERROR", "Database connection pool exhausted; unable to reach postgres-primary", {"status": 500}),
                ("Payment Service", "ERROR", "HTTP 500 response while processing checkout", {"status": 500}),
                ("Payment Service", "ERROR", "Database connection refused for transaction retry", {"status": 500}),
                ("Order Service", "ERROR", "Payment dependency timed out after 5000ms", {"timeout": True}),
                ("Order Service", "ERROR", "HTTP 500 response from payment dependency", {"status": 500}),
                ("API Gateway", "WARN", "High latency detected on /checkout, response time 2400ms", {"latency_ms": 2400}),
                ("API Gateway", "WARN", "Slow upstream response from Payment Service", {"latency_ms": 3100}),
                ("API Gateway", "ERROR", "Payment Service unavailable from upstream connection", {"status": 503}),
                ("Inventory Service", "INFO", "Reservation retry completed successfully", {"status": 200}),
                ("Notification Service", "WARN", "Delivery queue processing delay", {"latency_ms": 900}),
            ]
            for index, (service, level, message, metadata) in enumerate(synthetic_logs):
                timestamp = now - timedelta(minutes=len(synthetic_logs) - index)
                fingerprint = hashlib.sha256(
                    f"{service}|{level}|{message}|{timestamp.isoformat()}".encode("utf-8")
                ).hexdigest()
                db.add(LogEntry(id=str(uuid4()), timestamp=timestamp, service=service, level=level, message=message, metadata_=metadata, fingerprint=fingerprint))
        db.commit()
        if db.query(HistoricalIncident).count() == 0:
            db.add_all(
                [
                    HistoricalIncident(
                        id="history-db-001",
                        title="Payment checkout database pool saturation",
                        description="Synthetic payment failures after database connection pool exhaustion.",
                        symptoms=["database connection refused", "HTTP 500", "checkout failures"],
                        affected_services=["Payment Service", "Order Service"],
                        related_logs=["Database connection pool exhausted", "Checkout HTTP 500"],
                        root_cause_findings=["Database connection pool reached configured saturation limit"],
                        resolution="Reduced connection retry amplification and increased safe pool capacity after review.",
                        lessons_learned="Alert on pool utilization and database availability together.",
                        resolved_at=datetime.utcnow() - timedelta(days=21),
                    ),
                    HistoricalIncident(
                        id="history-api-002",
                        title="API Gateway latency from slow upstream",
                        description="Synthetic elevated checkout latency caused by degraded upstream service performance.",
                        symptoms=["high latency", "slow upstream", "timeout"],
                        affected_services=["API Gateway", "Payment Service"],
                        related_logs=["Response time exceeded latency baseline", "Payment dependency timed out"],
                        root_cause_findings=["Upstream dependency latency was sustained and amplified retry delay"],
                        resolution="Adjusted retry policy and reduced upstream timeout after human approval.",
                        lessons_learned="Compare latency with dependency health and retry behavior.",
                        resolved_at=datetime.utcnow() - timedelta(days=14),
                    ),
                    HistoricalIncident(
                        id="history-notify-003",
                        title="Notification deployment delivery delay",
                        description="Synthetic notification backlog followed a deployment configuration change.",
                        symptoms=["delivery queue delay", "notification backlog"],
                        affected_services=["Notification Service"],
                        related_logs=["Delivery queue processing delay", "Consumer configuration mismatch"],
                        root_cause_findings=["Deployment introduced an incompatible queue consumer setting"],
                        resolution="Rolled back the notification deployment after human review.",
                        lessons_learned="Review queue configuration and deployment changes together.",
                        resolved_at=datetime.utcnow() - timedelta(days=7),
                    ),
                ]
            )
            db.commit()
        if db.query(Incident).count() == 0:
            db.add_all(
                [
                    Incident(
                        id="demo-db-001",
                        title="Database connection saturation",
                        description="Synthetic database connection errors detected across checkout services.",
                        severity="Critical",
                        status="Investigating",
                        affected_services=["Payment Service", "Order Service"],
                    ),
                    Incident(
                        id="demo-latency-002",
                        title="Elevated API Gateway latency",
                        description="Synthetic p95 latency has exceeded the demo baseline.",
                        severity="High",
                        status="Identified",
                        affected_services=["API Gateway", "User Service"],
                    ),
                    Incident(
                        id="demo-deploy-003",
                        title="Failed notification deployment",
                        description="Synthetic deployment raised notification delivery failures.",
                        severity="Medium",
                        status="Resolved",
                        affected_services=["Notification Service"],
                        resolution_notes="Demo deployment rolled back after human review.",
                    ),
                ]
            )
            db.commit()
    finally:
        db.close()
