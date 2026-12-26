"""Simulation execution service delegating directly to aeroops_sim.run_simulation."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from aeroops_api.config import APISettings
from aeroops_api.executor import BoundedJobExecutor
from aeroops_api.models.database import SimulationRunRow
from aeroops_api.repositories.scenario_repository import ScenarioRepository
from aeroops_api.repositories.simulation_repository import SimulationRepository
from aeroops_cli.main import make_policy
from aeroops_sim.analytics import analyze_run, has_completed_all_flights
from aeroops_sim.engine import run_simulation
from aeroops_sim.schemas import ScenarioConfig


class ScenarioNotFoundError(LookupError):
    """Raised when a requested scenario does not exist."""


class SimulationService:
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

    def submit_simulation(
        self,
        *,
        scenario_id: str,
        policy_name: str,
        lookahead_horizon_min: float,
        seed: int,
        arrival_jitter_sigma_min: float = 0.0,
        idempotency_key: str | None = None,
    ) -> tuple[SimulationRunRow, bool]:
        """Register and enqueue a simulation run. Returns (row, deduplicated)."""
        with self.session_factory() as session:
            sim_repo = SimulationRepository(session)
            if idempotency_key is not None:
                existing = sim_repo.get_by_idempotency_key(idempotency_key)
                if existing is not None:
                    return existing, True

            scen_repo = ScenarioRepository(session)
            scen_row = scen_repo.get(scenario_id)
            if scen_row is None:
                raise ScenarioNotFoundError(f"Scenario '{scenario_id}' not found.")

            simulation_id = f"sim-{uuid.uuid4().hex[:12]}"
            row = sim_repo.create(
                simulation_id=simulation_id,
                scenario_id=scenario_id,
                scenario_hash=scen_row.scenario_hash,
                policy_name=policy_name,
                lookahead_horizon_min=lookahead_horizon_min,
                seed=seed,
                arrival_jitter_sigma_min=arrival_jitter_sigma_min,
                code_version=self.settings.code_version,
                idempotency_key=idempotency_key,
            )
            scenario_payload = scen_row.config_json

        self.executor.submit(
            simulation_id,
            lambda: self._execute_job(
                simulation_id=simulation_id,
                scenario_payload=scenario_payload,
                policy_name=policy_name,
                lookahead_horizon_min=lookahead_horizon_min,
                seed=seed,
                arrival_jitter_sigma_min=arrival_jitter_sigma_min,
            ),
        )
        return row, False

    def _execute_job(
        self,
        *,
        simulation_id: str,
        scenario_payload: dict,
        policy_name: str,
        lookahead_horizon_min: float,
        seed: int,
        arrival_jitter_sigma_min: float,
    ) -> None:
        with self.session_factory() as session:
            repo = SimulationRepository(session)
            repo.mark_running(simulation_id)

        try:
            scenario = ScenarioConfig.model_validate(scenario_payload)
            policy = make_policy(
                policy_name, lookahead_horizon_min=lookahead_horizon_min, seed=seed
            )
            result = run_simulation(
                scenario=scenario,
                policy=policy,
                seed=seed,
                run_id=simulation_id,
                code_version=self.settings.code_version,
                arrival_jitter_sigma_min=arrival_jitter_sigma_min,
            )
            analysis = analyze_run(result, scenario)

            artifact_dir = (self.settings.artifact_dir / "simulations" / simulation_id).resolve()
            artifact_dir.mkdir(parents=True, exist_ok=True)
            events_path = artifact_dir / "events.parquet"
            summary_path = artifact_dir / "summary.json"
            result.event_log.to_parquet(events_path)

            summary_json = {
                "metrics": analysis.metrics.model_dump(mode="json"),
                "graph_nodes": analysis.graph.number_of_nodes(),
                "graph_edges": analysis.graph.number_of_edges(),
                "events_emitted": len(result.event_log),
                "all_flights_completed": has_completed_all_flights(scenario, result),
            }
            summary_path.write_text(json.dumps(summary_json, indent=2), encoding="utf-8")

            result_id = f"res-{uuid.uuid4().hex[:12]}"
            with self.session_factory() as session:
                repo = SimulationRepository(session)
                repo.mark_completed(
                    simulation_id=simulation_id,
                    result_id=result_id,
                    provenance_json=result.run_provenance.model_dump(mode="json"),
                    summary_json=summary_json,
                    artifact_dir=str(Path("simulations") / simulation_id),
                    artifact_files={
                        "events_parquet": "events.parquet",
                        "summary_json": "summary.json",
                    },
                )
        except Exception as exc:
            with self.session_factory() as session:
                repo = SimulationRepository(session)
                repo.mark_failed(simulation_id, f"{type(exc).__name__}: {exc}")
