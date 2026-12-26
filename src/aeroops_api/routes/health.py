"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from aeroops_api.config import APISettings
from aeroops_api.dependencies import get_db, get_executor, get_settings
from aeroops_api.executor import BoundedJobExecutor
from aeroops_api.schemas.responses import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="API and database health status")
def health_check(
    settings: APISettings = Depends(get_settings),  # noqa: B008
    executor: BoundedJobExecutor = Depends(get_executor),  # noqa: B008
    session: Session = Depends(get_db),  # noqa: B008
) -> HealthResponse:
    session.execute(text("SELECT 1"))
    return HealthResponse(
        status="ok",
        api_version=settings.api_version,
        database="connected",
        in_flight_jobs=executor.in_flight_count,
        max_workers=executor.max_workers,
        max_pending_jobs=executor.max_pending_jobs,
    )
