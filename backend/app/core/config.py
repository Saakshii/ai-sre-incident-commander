from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "AI SRE Incident Commander"
    environment: str = "local"
    database_url: str = "sqlite:///./incident_commander.db"
    ai_provider: Literal["rule-based", "ollama"] = "rule-based"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_timeout_seconds: int = 90
    grafana_metrics_enabled: bool = False
    grafana_metrics_interval_seconds: int = 60
    otlp_endpoint: str | None = Field(
        default=None,
        validation_alias="OTEL_EXPORTER_OTLP_ENDPOINT",
    )
    otlp_headers: str | None = Field(
        default=None,
        validation_alias="OTEL_EXPORTER_OTLP_HEADERS",
    )
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173"
    )
    prometheus_url: str | None = None
    prometheus_bearer_token: str | None = None
    prometheus_query: str = "up"
    opensearch_url: str | None = None
    opensearch_username: str | None = None
    opensearch_password: str | None = None
    opensearch_index: str = "logs-*"
    grafana_url: str | None = None
    kubernetes_api_url: str | None = None
    kubernetes_bearer_token: str | None = None
    slack_webhook_url: str | None = None
    teams_webhook_url: str | None = None

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_prefix="SRE_",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
