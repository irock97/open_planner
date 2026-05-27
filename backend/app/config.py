from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Personal Daily Assistant"
    database_url: str = "sqlite:///./assistant.db"
    cors_origins: str = "http://localhost:3000"
    scheduler_enabled: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_prefix="ASSISTANT_", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
