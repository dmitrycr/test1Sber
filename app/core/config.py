from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Document Package Check Service"
    app_version: str = "0.1.0"
    database_url: str = Field(
        default="postgresql+psycopg://checks:checks@localhost:5432/checks",
        description="SQLAlchemy database URL",
    )
    max_file_size_bytes: int = Field(default=20 * 1024 * 1024, gt=0)
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
