"""Scenario registration and retrieval endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from aeroops_api.dependencies import get_db
from aeroops_api.repositories.scenario_repository import ScenarioRepository
from aeroops_api.schemas.requests import CreateScenarioRequest
from aeroops_api.schemas.responses import (
    PaginatedResponse,
    ScenarioDetailResponse,
    ScenarioSummaryResponse,
)

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get(
    "",
    response_model=PaginatedResponse[ScenarioSummaryResponse],
    summary="List registered scenarios",
)
def list_scenarios(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_db),  # noqa: B008
) -> PaginatedResponse[ScenarioSummaryResponse]:
    repo = ScenarioRepository(session)
    rows, total = repo.list(offset=offset, limit=limit)
    return PaginatedResponse(
        items=[ScenarioSummaryResponse.model_validate(r) for r in rows],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/{scenario_id}",
    response_model=ScenarioDetailResponse,
    summary="Retrieve full scenario configuration",
)
def get_scenario(
    scenario_id: str,
    session: Session = Depends(get_db),  # noqa: B008
) -> ScenarioDetailResponse:
    row = ScenarioRepository(session).get(scenario_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found.",
        )
    return ScenarioDetailResponse.model_validate(row)


@router.post(
    "",
    response_model=ScenarioDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a validated scenario configuration",
)
def create_scenario(
    payload: CreateScenarioRequest,
    session: Session = Depends(get_db),  # noqa: B008
) -> ScenarioDetailResponse:
    repo = ScenarioRepository(session)
    if repo.get(payload.scenario.scenario_id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Scenario '{payload.scenario.scenario_id}' already exists.",
        )
    row = repo.create(payload.scenario)
    return ScenarioDetailResponse.model_validate(row)
