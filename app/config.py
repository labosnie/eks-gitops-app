import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    log_level: str
    database_url: str


def load_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "incident-platform-api"),
        app_env=os.getenv("APP_ENV", "development"),
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        database_url=os.getenv(
            "DATABASE_URL",
            "sqlite+pysqlite:///./incident-platform.db",
        ),
    )


settings = load_settings()
