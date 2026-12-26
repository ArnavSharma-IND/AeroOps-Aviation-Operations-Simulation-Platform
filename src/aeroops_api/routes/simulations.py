"""Simulation submission, status, and result retrieval endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from aeroops_api.dependencies import get_db, get_result_service, get_simulation_service
from aeroops_api.executor import QueueFullError
from aeroops_api.repositories.simulation_repository import SimulationRepository
from aeroops_api.schemas.requests import SubmitSimulationRequest
from aeroops_api.schemas.responses import (
    JobStatusResponse,
    PaginatedResponse,
    ResultResponse,
    SimulationResponse,
)
from aeroops_api.services.result_service import ResultService
from aeroops_api.services.simulation_service import ScenarioNotFoundError, SimulationService

router = APIRouter(prefix="/simulations", tags=["simulations"])


@router.post(
    "",
    response_model=SimulationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit a single headless DES simulation run",
)
def submit_simulation(
    payload: SubmitSimulationRequest,
    service: SimulationService = Depends(get_simulation_service),  # noqa: B008
) -> SimulationResponse:
    try:
        row, deduplicated = service.submit_simulation(
            scenario_id=payload.scenario_id,
            policy_name=payload.policy_name,
            lookahead_horizon_min=payload.lookahead_horizon_min,
            seed=payload.seed,
            arrival_jitter_sigma_min=payload.arrival_jitter_sigma_min,
            idempotency_key=payload.idempotency_key,
        )
    except ScenarioNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except QueueFullError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)
        ) from exc

    resp = SimulationResponse.model_validate(row)
    return resp.model_copy(update={"deduplicated": deduplicated})


@router.get(
    "",
    response_model=PaginatedResponse[SimulationResponse],
    summary="List simulation runs",
)
def list_simulations(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_db),  # noqa: B008
) -> PaginatedResponse[SimulationResponse]:
    rows, total = SimulationRepository(session).list(offset=offset, limit=limit)
    return PaginatedResponse(
        items=[SimulationResponse.model_validate(r) for r in rows],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/{simulation_id}",
    response_model=SimulationResponse,
    summary="Get simulation run details",
)
def get_simulation(
    simulation_id: str,
    session: Session = Depends(get_db),  # noqa: B008
) -> SimulationResponse:
    row = SimulationRepository(session).get(simulation_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found.",
        )
    return SimulationResponse.model_validate(row)


@router.get(
    "/{simulation_id}/status",
    response_model=JobStatusResponse,
    summary="Get simulation execution status",
)
def get_simulation_status(
    simulation_id: str,
    session: Session = Depends(get_db),  # noqa: B008
) -> JobStatusResponse:
    row = SimulationRepository(session).get(simulation_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found.",
        )
    return JobStatusResponse(
        id=row.simulation_id,
        status=row.status,
        error_message=row.error_message,
        result_id=row.result_id,
        started_at=row.started_at,
        completed_at=row.completed_at,
    )


@router.get(
    "/{simulation_id}/results",
    response_model=ResultResponse,
    summary="Retrieve simulation results",
)
def get_simulation_results(
    simulation_id: str,
    session: Session = Depends(get_db),  # noqa: B008
    result_service: ResultService = Depends(get_result_service),  # noqa: B008
) -> ResultResponse:
    repo = SimulationRepository(session)
    row = repo.get(simulation_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found.",
        )
    if row.result_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Simulation '{simulation_id}' has no completed results (status={row.status}).",
        )
    res_row = repo.get_result(row.result_id)
    if res_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Result '{row.result_id}' not found.",
        )
    return ResultResponse(**result_service.build_result_payload(res_row))
