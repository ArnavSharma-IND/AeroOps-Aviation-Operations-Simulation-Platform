"""Repository for simulation run and result metadata persistence."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from aeroops_api.models.database import JobStatus, ResultRow, SimulationRunRow


class SimulationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, simulation_id: str) -> SimulationRunRow | None:
        return self.session.get(SimulationRunRow, simulation_id)

    def get_by_idempotency_key(self, key: str) -> SimulationRunRow | None:
        return self.session.scalar(
            select(SimulationRunRow).where(SimulationRunRow.idempotency_key == key)
        )

    def get_result(self, result_id: str) -> ResultRow | None:
        return self.session.get(ResultRow, result_id)

    def create(
        self,
        *,
        simulation_id: str,
        scenario_id: str,
        scenario_hash: str,
        policy_name: str,
        lookahead_horizon_min: float,
        seed: int,
        arrival_jitter_sigma_min: float,
        code_version: str,
        idempotency_key: str | None = None,
    ) -> SimulationRunRow:
        row = SimulationRunRow(
            simulation_id=simulation_id,
            idempotency_key=idempotency_key,
            scenario_id=scenario_id,
            scenario_hash=scenario_hash,
            policy_name=policy_name,
            lookahead_horizon_min=lookahead_horizon_min,
            seed=seed,
            arrival_jitter_sigma_min=arrival_jitter_sigma_min,
            status=JobStatus.QUEUED.value,
            code_version=code_version,
        )
        self.session.add(row)
        self.session.commit()
        self.session.refresh(row)
        return row

    def mark_running(self, simulation_id: str) -> None:
        row = self.session.get(SimulationRunRow, simulation_id)
        if row is not None:
            row.status = JobStatus.RUNNING.value
            row.started_at = datetime.now(UTC)
            self.session.commit()

    def mark_completed(
        self,
        *,
        simulation_id: str,
        result_id: str,
        provenance_json: dict[str, Any],
        summary_json: dict[str, Any],
        artifact_dir: str,
        artifact_files: dict[str, str],
    ) -> None:
        result = ResultRow(
            result_id=result_id,
            result_type="SIMULATION",
            owner_id=simulation_id,
            output_tag="SIMULATION_OUTPUT",
            summary_json=summary_json,
            artifact_dir=artifact_dir,
            artifact_files=artifact_files,
        )
        self.session.add(result)
        row = self.session.get(SimulationRunRow, simulation_id)
        if row is not None:
            row.status = JobStatus.COMPLETED.value
            row.result_id = result_id
            row.provenance_json = provenance_json
            row.completed_at = datetime.now(UTC)
        self.session.commit()

    def mark_failed(self, simulation_id: str, error_message: str) -> None:
        row = self.session.get(SimulationRunRow, simulation_id)
        if row is not None:
            row.status = JobStatus.FAILED.value
            row.error_message = error_message
            row.completed_at = datetime.now(UTC)
            self.session.commit()

    def list(self, *, offset: int = 0, limit: int = 20) -> tuple[list[SimulationRunRow], int]:
        total = int(self.session.scalar(select(func.count()).select_from(SimulationRunRow)) or 0)
        rows = list(
            self.session.scalars(
                select(SimulationRunRow)
                .order_by(SimulationRunRow.created_at.desc(), SimulationRunRow.simulation_id.asc())
                .offset(offset)
                .limit(limit)
            ).all()
        )
        return rows, total
