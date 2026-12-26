"""Phase 6 API, persistence, migration, safety, and bounded-execution tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from aeroops_api.config import APISettings
from aeroops_api.executor import BoundedJobExecutor, QueueFullError
from aeroops_api.main import create_app
from aeroops_api.models.database import build_engine
from aeroops_api.services.result_service import ResultService, UnsafeArtifactPathError
from aeroops_data.synthetic import build_fixture_small


def _test_client(tmp_path: Path, **overrides) -> tuple[TestClient, APISettings]:
    settings = APISettings(
        database_url=f"sqlite:///{tmp_path / 'test_aeroops.db'}",
        artifact_dir=tmp_path / "artifacts",
        max_workers=2,
        max_pending_jobs=10,
        max_replications=20,
        max_rotations=50,
        **overrides,
    )
    app = create_app(settings=settings, init_schema=True)
    return TestClient(app), settings


def test_health_endpoint(tmp_path: Path):
    client, _ = _test_client(tmp_path)
    with client:
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["database"] == "connected"
        assert body["max_workers"] == 2
        assert "simulation" in body["simulation_boundary"].lower()


def test_scenario_crud_conflict_and_pagination(tmp_path: Path):
    client, _ = _test_client(tmp_path)
    fixture = build_fixture_small(seed=42)
    with client:
        # Invalid scenario payload rejected.
        bad = client.post("/api/v1/scenarios", json={"scenario": {"scenario_id": "bad"}})
        assert bad.status_code == 422

        # Create valid scenario.
        r1 = client.post("/api/v1/scenarios", json={"scenario": fixture.model_dump(mode="json")})
        assert r1.status_code == 201
        assert r1.json()["scenario_id"] == "fixture_small"
        assert r1.json()["provenance_tag"] == "SYNTHETIC_INPUT"

        # Duplicate scenario rejected with 409.
        r_dup = client.post(
            "/api/v1/scenarios", json={"scenario": fixture.model_dump(mode="json")}
        )
        assert r_dup.status_code == 409

        # Get by ID and paginate.
        r_get = client.get("/api/v1/scenarios/fixture_small")
        assert r_get.status_code == 200
        assert r_get.json()["num_flights"] == 24

        r_list = client.get("/api/v1/scenarios?offset=0&limit=10")
        assert r_list.status_code == 200
        assert r_list.json()["total"] == 1
        assert len(r_list.json()["items"]) == 1

        # Missing scenario returns 404.
        r_404 = client.get("/api/v1/scenarios/nonexistent")
        assert r_404.status_code == 404
        assert r_404.json()["error"] == "HTTP_ERROR"


def test_simulation_lifecycle_deduplication_and_results(tmp_path: Path):
    client, settings = _test_client(tmp_path)
    fixture = build_fixture_small(seed=42)
    with client:
        client.post("/api/v1/scenarios", json={"scenario": fixture.model_dump(mode="json")})

        # Missing scenario fails cleanly with 404.
        r_miss = client.post(
            "/api/v1/simulations",
            json={"scenario_id": "missing", "policy_name": "FCFS", "seed": 42},
        )
        assert r_miss.status_code == 404

        # Submit simulation with idempotency key.
        req_body = {
            "scenario_id": "fixture_small",
            "policy_name": "EDF",
            "seed": 42,
            "idempotency_key": "sim-key-1",
        }
        r_sub = client.post("/api/v1/simulations", json=req_body)
        assert r_sub.status_code == 202
        sim_id = r_sub.json()["simulation_id"]
        assert r_sub.json()["deduplicated"] is False

        # Duplicate idempotency key returns existing run cleanly.
        r_dup = client.post("/api/v1/simulations", json=req_body)
        assert r_dup.status_code == 202
        assert r_dup.json()["simulation_id"] == sim_id
        assert r_dup.json()["deduplicated"] is True

        # Wait for bounded background executor to complete.
        client.app.state.executor.wait_all(timeout=15.0)

        r_status = client.get(f"/api/v1/simulations/{sim_id}/status")
        assert r_status.status_code == 200
        assert r_status.json()["status"] == "COMPLETED"
        result_id = r_status.json()["result_id"]
        assert result_id is not None

        r_res = client.get(f"/api/v1/simulations/{sim_id}/results")
        assert r_res.status_code == 200
        body = r_res.json()
        assert body["output_tag"] == "SIMULATION_OUTPUT"
        assert body["summary"]["all_flights_completed"] is True
        assert (settings.artifact_dir / "simulations" / sim_id / "events.parquet").exists()

        # Unified /results/{result_id} endpoint matches.
        r_unified = client.get(f"/api/v1/results/{result_id}")
        assert r_unified.status_code == 200
        assert r_unified.json()["owner_id"] == sim_id

        # List endpoint pagination.
        r_list = client.get("/api/v1/simulations?offset=0&limit=5")
        assert r_list.status_code == 200
        assert r_list.json()["total"] == 1


def test_experiment_lifecycle_bounds_and_replications(tmp_path: Path):
    client, settings = _test_client(tmp_path)
    with client:
        # Exceeding server replication bound rejected with 422.
        r_bound = client.post(
            "/api/v1/experiments",
            json={"num_replications": 99, "num_rotations": 10},
        )
        assert r_bound.status_code == 422

        # Submit valid small CRN experiment.
        req_body = {
            "description": "API CRN smoke",
            "master_seed": 2026,
            "num_replications": 2,
            "policy_names": ["FCFS", "EDF"],
            "num_rotations": 15,
            "num_runways": 1,
            "arrival_jitter_sigma_min": 2.0,
            "disruptions": [
                {
                    "disruption_id": "D_RWY",
                    "disruption_type": "RUNWAY_CLOSURE",
                    "target_resource_ids": ["RWY-01"],
                    "start_time_min": 160.0,
                    "duration_min": 30.0,
                }
            ],
            "idempotency_key": "exp-key-1",
        }
        r_sub = client.post("/api/v1/experiments", json=req_body)
        assert r_sub.status_code == 202
        exp_id = r_sub.json()["experiment_id"]

        # Duplicate submission deduplicated.
        r_dup = client.post("/api/v1/experiments", json=req_body)
        assert r_dup.status_code == 202
        assert r_dup.json()["experiment_id"] == exp_id
        assert r_dup.json()["deduplicated"] is True

        client.app.state.executor.wait_all(timeout=30.0)

        r_status = client.get(f"/api/v1/experiments/{exp_id}/status")
        assert r_status.status_code == 200
        assert r_status.json()["status"] == "COMPLETED"

        r_res = client.get(f"/api/v1/experiments/{exp_id}/results?include_replications=true")
        assert r_res.status_code == 200
        body = r_res.json()
        assert body["output_tag"] == "SIMULATION_OUTPUT"
        assert len(body["replications"]) == 8  # 2 scenarios * 2 policies * 2 replications
        assert (settings.artifact_dir / "experiments" / exp_id / "replications.parquet").exists()


def test_alembic_upgrade_and_downgrade(tmp_path: Path):
    db_path = tmp_path / "alembic_test.db"
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")

    command.upgrade(alembic_cfg, "head")
    engine = build_engine(f"sqlite:///{db_path}")
    tables = set(inspect(engine).get_table_names())
    assert {"scenarios", "results", "simulation_runs", "experiments"}.issubset(tables)

    command.downgrade(alembic_cfg, "base")
    tables_after = set(inspect(engine).get_table_names())
    assert not ({"scenarios", "results", "simulation_runs", "experiments"} & tables_after)
    engine.dispose()


def test_bounded_executor_queue_limit_and_safe_path(tmp_path: Path):
    import threading

    gate = threading.Event()
    ex = BoundedJobExecutor(max_workers=1, max_pending_jobs=1)
    try:
        assert ex.submit("j1", lambda: gate.wait(timeout=2.0)) is True
        with pytest.raises(QueueFullError):
            ex.submit("j2", lambda: None)
    finally:
        gate.set()
        ex.shutdown(wait=True)

    settings = APISettings(artifact_dir=tmp_path / "artifacts")
    rs = ResultService(settings=settings)
    with pytest.raises(UnsafeArtifactPathError):
        rs._safe_resolve("../../etc", "passwd")
