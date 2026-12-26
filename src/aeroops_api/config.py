"""Environment-driven API configuration using pydantic-settings."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class APISettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AEROOPS_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "AeroOps API"
    api_version: str = "0.1.0"
    database_url: str = "sqlite:///./outputs/aeroops.db"
    artifact_dir: Path = Path("./outputs/artifacts")
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    max_workers: int = Field(default=2, ge=1, le=8)
    max_pending_jobs: int = Field(default=20, ge=1, le=200)
    max_replications: int = Field(default=100, ge=1, le=200)
    max_rotations: int = Field(default=150, ge=1, le=500)
    default_page_limit: int = Field(default=20, ge=1, le=100)
    max_page_limit: int = Field(default=100, ge=1, le=500)
    code_version: str = "0.1.0"
