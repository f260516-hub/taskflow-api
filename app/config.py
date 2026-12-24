"""Application settings, read from environment variables."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("TASKFLOW_DATABASE_URL", "sqlite:///./taskflow.db")
    secret_key: str = os.getenv("TASKFLOW_SECRET_KEY", "dev-only-secret-change-me-in-production-0123456789")
    token_ttl_minutes: int = int(os.getenv("TASKFLOW_TOKEN_TTL_MINUTES", "60"))
    algorithm: str = "HS256"


settings = Settings()
