"""Unified results lookup endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from aeroops_api.dependencies import get_db, get_result_service
from aeroops_api.models.database import ResultRow
from aeroops_api.schemas.responses import ResultResponse
from aeroops_api.services.result_service import ResultService, UnsafeArtifactPathError

router = APIRouter(prefix="/results", tags=["results"])


@router.get(
    "/{result_id}",
    response_model=ResultResponse,
    summary="Retrieve persisted simulation or experiment result",
)
def get_result(
    result_id: str,
    include_replications: bool = Query(default=False),
    session: Session = Depends(get_db),  # noqa: B008
    result_service: ResultService = Depends(get_result_service),  # noqa: B008
) -> ResultResponse:
    row = session.get(ResultRow, result_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Result '{result_id}' not found.",
        )
    try:
        payload = result_service.build_result_payload(
            row, include_replications=include_replications
        )
    except UnsafeArtifactPathError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    return ResultResponse(**payload)
