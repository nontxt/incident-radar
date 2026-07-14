"""Application settings, read from the environment or a local .env file."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Incident Radar"
    version: str = "0.4.0"

    database_url: str = "sqlite:///./incident_radar.db"

    # Used to build the human-facing link to an incident.
    public_base_url: str = "https://radar.internal.example.com"

    log_level: str = "INFO"

    def incident_url(self, reference: str) -> str:
        return f"{self.public_base_url.rstrip('/')}/incidents/{reference}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
