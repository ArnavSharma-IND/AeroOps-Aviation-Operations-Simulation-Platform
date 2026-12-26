"""CRN experiment submission, status, and result retrieval endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from aeroops_api.config import APISettings
from aeroops_api.dependencies import (
    get_db,
    get_experiment_service,
    get_result_service,
    get_settings,
)
from aeroops_api.executor import QueueFullError
from aeroops_api.repositories.experiment_repository import ExperimentRepository
from aeroops_api.schemas.requests import SubmitExperimentRequest
from aeroops_api.schemas.responses import (
    ExperimentResponse,
    JobStatusResponse,
    PaginatedResponse,
    ResultResponse,
)
from aeroops_api.services.experiment_service import ExperimentService
from aeroops_api.services.result_service import ResultService

router = APIRouter(prefix="/experiments", tags=["experiments"])


@router.post(
    "",
    response_model=ExperimentResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit a reproducible CRN batch experiment",
)
def submit_experiment(
    payload: SubmitExperimentRequest,
    settings: APISettings = Depends(get_settings),  # noqa: B008
    service: ExperimentService = Depends(get_experiment_service),  # noqa: B008
) -> ExperimentResponse:
    if payload.num_replications > settings.max_replications:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"num_replications exceeds server bound ({settings.max_replications}).",
        )
    if payload.num_rotations > settings.max_rotations:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"num_rotations exceeds server bound ({settings.max_rotations}).",
        )
    try:
        row, deduplicated = service.submit_experiment(
            description=payload.description,
            master_seed=payload.master_seed,
            num_replications=payload.num_replications,
            policy_names=list(payload.policy_names),
            num_rotations=payload.num_rotations,
            num_runways=payload.num_runways,
            lookahead_horizon_min=payload.lookahead_horizon_min,
            arrival_jitter_sigma_min=payload.arrival_jitter_sigma_min,
            disruptions=payload.disruptions,
            resilience_config=payload.resilience_config,
            idempotency_key=payload.idempotency_key,
        )
    except QueueFullError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)
        ) from exc

    resp = ExperimentResponse.model_validate(row)
    return resp.model_copy(update={"deduplicated": deduplicated})


@router.get(
    "",
    response_model=PaginatedResponse[ExperimentResponse],
    summary="List experiments",
)
def list_experiments(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_db),  # noqa: B008
) -> PaginatedResponse[ExperimentResponse]:
    rows, total = ExperimentRepository(session).list(offset=offset, limit=limit)
    return PaginatedResponse(
        items=[ExperimentResponse.model_validate(r) for r in rows],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/{experiment_id}",
    response_model=ExperimentResponse,
    summary="Get experiment details",
)
def get_experiment(
    experiment_id: str,
    session: Session = Depends(get_db),  # noqa: B008
) -> ExperimentResponse:
    row = ExperimentRepository(session).get(experiment_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment '{experiment_id}' not found.",
        )
    return ExperimentResponse.model_validate(row)


@router.get(
    "/{experiment_id}/status",
    response_model=JobStatusResponse,
    summary="Get experiment execution status",
)
def get_experiment_status(
    experiment_id: str,
    session: Session = Depends(get_db),  # noqa: B008
) -> JobStatusResponse:
    row = ExperimentRepository(session).get(experiment_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment '{experiment_id}' not found.",
        )
    return JobStatusResponse(
        id=row.experiment_id,
        status=row.status,
        error_message=row.error_message,
        result_id=row.result_id,
        started_at=row.started_at,
        completed_at=row.completed_at,
    )


@router.get(
    "/{experiment_id}/results",
    response_model=ResultResponse,
    summary="Retrieve experiment aggregate and per-replication results",
)
def get_experiment_results(
    experiment_id: str,
    include_replications: bool = Query(default=False),
    session: Session = Depends(get_db),  # noqa: B008
    result_service: ResultService = Depends(get_result_service),  # noqa: B008
) -> ResultResponse:
    repo = ExperimentRepository(session)
    row = repo.get(experiment_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment '{experiment_id}' not found.",
        )
    if row.result_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Experiment '{experiment_id}' has no completed results (status={row.status}).",
        )
    res_row = repo.get_result(row.result_id)
    if res_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Result '{row.result_id}' not found.",
        )
    return ResultResponse(
        **result_service.build_result_payload(
            res_row, include_replications=include_replications
        )
    )
