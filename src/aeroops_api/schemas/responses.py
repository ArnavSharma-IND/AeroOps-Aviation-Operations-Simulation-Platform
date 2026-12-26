"""Structured REST API response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ErrorResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    error: str
    detail: str
    status_code: int


class HealthResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: str
    api_version: str
    database: str
    in_flight_jobs: int
    max_workers: int
    max_pending_jobs: int
    simulation_boundary: str = (
        "Experimental discrete-event simulation outputs only; not real-world ATC data."
    )


class ScenarioSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    scenario_id: str
    scenario_hash: str
    description: str
    num_flights: int
    num_runways: int
    provenance_tag: str
    created_at: datetime


class ScenarioDetailResponse(ScenarioSummaryResponse):
    config_json: dict[str, Any]


class SimulationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    simulation_id: str
    scenario_id: str
    scenario_hash: str
    policy_name: str
    lookahead_horizon_min: float
    seed: int
    arrival_jitter_sigma_min: float
    status: str
    error_message: str | None
    result_id: str | None
    provenance_json: dict[str, Any]
    code_version: str
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    deduplicated: bool = False


class ExperimentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    experiment_id: str
    description: str
    status: str
    master_seed: int
    num_replications: int
    policy_names: list[str]
    error_message: str | None
    result_id: str | None
    code_version: str
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    deduplicated: bool = False


class JobStatusResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    status: str
    error_message: str | None = None
    result_id: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ResultResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    result_id: str
    result_type: str
    owner_id: str
    output_tag: str
    summary: dict[str, Any]
    artifact_files: dict[str, str]
    created_at: datetime
    replications: list[dict[str, Any]] | None = None


class PaginatedResponse[T](BaseModel):
    items: list[T]
    total: int
    offset: int
    limit: int
