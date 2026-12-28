from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI SRE Incident Commander"
    environment: str = "local"
    database_url: str = "sqlite:///./incident_commander.db"
    ai_provider: str = "rule-based"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    prometheus_url: str | None = None
    opensearch_url: str | None = None
    grafana_url: str | None = None
    kubernetes_api_url: str | None = None
    kubernetes_bearer_token: str | None = None
    slack_webhook_url: str | None = None
    teams_webhook_url: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SRE_",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
