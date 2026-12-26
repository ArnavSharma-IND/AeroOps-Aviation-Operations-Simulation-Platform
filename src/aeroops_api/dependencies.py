"""FastAPI dependency injection wiring."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Request
from sqlalchemy.orm import Session

from aeroops_api.config import APISettings
from aeroops_api.executor import BoundedJobExecutor
from aeroops_api.services.experiment_service import ExperimentService
from aeroops_api.services.result_service import ResultService
from aeroops_api.services.simulation_service import SimulationService


def get_settings(request: Request) -> APISettings:
    return request.app.state.settings


def get_executor(request: Request) -> BoundedJobExecutor:
    return request.app.state.executor


def get_db(request: Request) -> Generator[Session]:
    session_factory = request.app.state.session_factory
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def get_simulation_service(request: Request) -> SimulationService:
    return SimulationService(
        settings=request.app.state.settings,
        session_factory=request.app.state.session_factory,
        executor=request.app.state.executor,
    )


def get_experiment_service(request: Request) -> ExperimentService:
    return ExperimentService(
        settings=request.app.state.settings,
        session_factory=request.app.state.session_factory,
        executor=request.app.state.executor,
    )


def get_result_service(request: Request) -> ResultService:
    return ResultService(settings=request.app.state.settings)
