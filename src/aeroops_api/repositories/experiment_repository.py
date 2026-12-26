"""Repository for experiment metadata and result persistence."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from aeroops_api.models.database import ExperimentRow, JobStatus, ResultRow


class ExperimentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, experiment_id: str) -> ExperimentRow | None:
        return self.session.get(ExperimentRow, experiment_id)

    def get_by_idempotency_key(self, key: str) -> ExperimentRow | None:
        return self.session.scalar(
            select(ExperimentRow).where(ExperimentRow.idempotency_key == key)
        )

    def get_result(self, result_id: str) -> ResultRow | None:
        return self.session.get(ResultRow, result_id)

    def create(
        self,
        *,
        experiment_id: str,
        description: str,
        master_seed: int,
        num_replications: int,
        policy_names: list[str],
        config_json: dict[str, Any],
        code_version: str,
        idempotency_key: str | None = None,
    ) -> ExperimentRow:
        row = ExperimentRow(
            experiment_id=experiment_id,
            idempotency_key=idempotency_key,
            description=description,
            status=JobStatus.QUEUED.value,
            master_seed=master_seed,
            num_replications=num_replications,
            policy_names=policy_names,
            config_json=config_json,
            code_version=code_version,
        )
        self.session.add(row)
        self.session.commit()
        self.session.refresh(row)
        return row

    def mark_running(self, experiment_id: str) -> None:
        row = self.session.get(ExperimentRow, experiment_id)
        if row is not None:
            row.status = JobStatus.RUNNING.value
            row.started_at = datetime.now(UTC)
            self.session.commit()

    def mark_completed(
        self,
        *,
        experiment_id: str,
        result_id: str,
        summary_json: dict[str, Any],
        artifact_dir: str,
        artifact_files: dict[str, str],
    ) -> None:
        result = ResultRow(
            result_id=result_id,
            result_type="EXPERIMENT",
            owner_id=experiment_id,
            output_tag="SIMULATION_OUTPUT",
            summary_json=summary_json,
            artifact_dir=artifact_dir,
            artifact_files=artifact_files,
        )
        self.session.add(result)
        row = self.session.get(ExperimentRow, experiment_id)
        if row is not None:
            row.status = JobStatus.COMPLETED.value
            row.result_id = result_id
            row.completed_at = datetime.now(UTC)
        self.session.commit()

    def mark_failed(self, experiment_id: str, error_message: str) -> None:
        row = self.session.get(ExperimentRow, experiment_id)
        if row is not None:
            row.status = JobStatus.FAILED.value
            row.error_message = error_message
            row.completed_at = datetime.now(UTC)
            self.session.commit()

    def list(self, *, offset: int = 0, limit: int = 20) -> tuple[list[ExperimentRow], int]:
        total = int(self.session.scalar(select(func.count()).select_from(ExperimentRow)) or 0)
        rows = list(
            self.session.scalars(
                select(ExperimentRow)
                .order_by(ExperimentRow.created_at.desc(), ExperimentRow.experiment_id.asc())
                .offset(offset)
                .limit(limit)
            ).all()
        )
        return rows, total
