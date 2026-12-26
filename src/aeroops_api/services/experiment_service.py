"""Experiment execution service delegating directly to aeroops_sim.run_crn_experiment."""

from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from aeroops_api.config import APISettings
from aeroops_api.executor import BoundedJobExecutor
from aeroops_api.models.database import ExperimentRow
from aeroops_api.repositories.experiment_repository import ExperimentRepository
from aeroops_cli.main import make_policy
from aeroops_data.synthetic import generate_wave_day_scenario
from aeroops_sim.experiments import ExperimentConfig, run_crn_experiment
from aeroops_sim.resilience import ResilienceConfig
from aeroops_sim.schemas import DisruptionSpec, ScenarioConfig


class ExperimentService:
    def __init__(
        self,
        *,
        settings: APISettings,
        session_factory: sessionmaker[Session],
        executor: BoundedJobExecutor,
    ) -> None:
        self.settings = settings
        self.session_factory = session_factory
        self.executor = executor

    def submit_experiment(
        self,
        *,
        description: str,
        master_seed: int,
        num_replications: int,
        policy_names: list[str],
        num_rotations: int,
        num_runways: int,
        lookahead_horizon_min: float,
        arrival_jitter_sigma_min: float,
        disruptions: list[DisruptionSpec],
        resilience_config: ResilienceConfig | None,
        idempotency_key: str | None = None,
    ) -> tuple[ExperimentRow, bool]:
        """Register and enqueue a CRN batch experiment. Returns (row, deduplicated)."""
        with self.session_factory() as session:
            repo = ExperimentRepository(session)
            if idempotency_key is not None:
                existing = repo.get_by_idempotency_key(idempotency_key)
                if existing is not None:
                    return existing, True

            experiment_id = f"exp-{uuid.uuid4().hex[:12]}"
            config_payload = {
                "experiment_id": experiment_id,
                "description": description,
                "master_seed": master_seed,
                "num_replications": num_replications,
                "policy_names": policy_names,
                "num_rotations": num_rotations,
                "num_runways": num_runways,
                "lookahead_horizon_min": lookahead_horizon_min,
                "arrival_jitter_sigma_min": arrival_jitter_sigma_min,
                "disruptions": [d.model_dump(mode="json") for d in disruptions],
                "resilience_config": (
                    resilience_config.model_dump(mode="json") if resilience_config else None
                ),
            }
            row = repo.create(
                experiment_id=experiment_id,
                description=description,
                master_seed=master_seed,
                num_replications=num_replications,
                policy_names=policy_names,
                config_json=config_payload,
                code_version=self.settings.code_version,
                idempotency_key=idempotency_key,
            )

        self.executor.submit(
            experiment_id,
            lambda: self._execute_job(
                experiment_id=experiment_id,
                description=description,
                master_seed=master_seed,
                num_replications=num_replications,
                policy_names=tuple(policy_names),
                num_rotations=num_rotations,
                num_runways=num_runways,
                lookahead_horizon_min=lookahead_horizon_min,
                arrival_jitter_sigma_min=arrival_jitter_sigma_min,
                disruptions=tuple(disruptions),
                resilience_config=resilience_config,
            ),
        )
        return row, False

    def _execute_job(
        self,
        *,
        experiment_id: str,
        description: str,
        master_seed: int,
        num_replications: int,
        policy_names: tuple[str, ...],
        num_rotations: int,
        num_runways: int,
        lookahead_horizon_min: float,
        arrival_jitter_sigma_min: float,
        disruptions: tuple[DisruptionSpec, ...],
        resilience_config: ResilienceConfig | None,
    ) -> None:
        with self.session_factory() as session:
            ExperimentRepository(session).mark_running(experiment_id)

        try:
            base = generate_wave_day_scenario(
                scenario_id=f"{experiment_id}_baseline",
                num_rotations=num_rotations,
                num_runways=num_runways,
                seed=master_seed,
            )
            scenarios: dict[str, ScenarioConfig] = {"baseline": base}
            if disruptions:
                scenarios["disrupted"] = base.model_copy(
                    update={"scenario_id": f"{experiment_id}_disrupted", "disruptions": disruptions}
                )

            exp_cfg = ExperimentConfig(
                experiment_id=experiment_id,
                description=description,
                master_seed=master_seed,
                num_replications=num_replications,
                policy_names=policy_names,
                lookahead_horizon_min=lookahead_horizon_min,
                arrival_jitter_sigma_min=arrival_jitter_sigma_min,
                resilience_config=resilience_config,
            )
            artifact_dir = (self.settings.artifact_dir / "experiments" / experiment_id).resolve()
            out = run_crn_experiment(
                config=exp_cfg,
                scenarios=scenarios,
                policy_factory=make_policy,
                baseline_scenario_key="baseline",
                code_version=self.settings.code_version,
                output_dir=artifact_dir,
            )

            summary_json = {
                "summary": out.summary,
                "comparisons": [c.model_dump(mode="json") for c in out.comparisons],
                "replication_count": len(out.replications_df),
            }
            result_id = f"res-{uuid.uuid4().hex[:12]}"
            with self.session_factory() as session:
                ExperimentRepository(session).mark_completed(
                    experiment_id=experiment_id,
                    result_id=result_id,
                    summary_json=summary_json,
                    artifact_dir=str(Path("experiments") / experiment_id),
                    artifact_files={
                        "config_json": "config.json",
                        "summary_json": "summary.json",
                        "comparisons_json": "comparisons.json",
                        "replications_parquet": "replications.parquet",
                    },
                )
        except Exception as exc:
            with self.session_factory() as session:
                ExperimentRepository(session).mark_failed(
                    experiment_id, f"{type(exc).__name__}: {exc}"
                )
