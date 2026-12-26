"""Event log consistency, serialization roundtrip, and exact seed determinism tests."""

import json

import pandas as pd

from aeroops_data.synthetic import build_fixture_small, generate_wave_day_scenario
from aeroops_sim.engine import run_simulation


def test_exact_seed_replay_determinism_fixture():
    scenario = build_fixture_small(seed=42)
    r1 = run_simulation(scenario, seed=42, run_id="replay-test")
    r2 = run_simulation(scenario, seed=42, run_id="replay-test")

    e1 = [e.model_dump(mode="json") for e in r1.event_log.events]
    e2 = [e.model_dump(mode="json") for e in r2.event_log.events]
    assert e1 == e2
    assert r1.runway_busy_min == r2.runway_busy_min
    assert r1.stand_busy_min == r2.stand_busy_min
    assert r1.crew_busy_crew_min == r2.crew_busy_crew_min


def test_exact_seed_replay_determinism_wave_day():
    scenario = generate_wave_day_scenario(num_rotations=80, num_runways=2, seed=77)
    r1 = run_simulation(scenario, seed=77, run_id="wave-replay", arrival_jitter_sigma_min=3.0)
    r2 = run_simulation(scenario, seed=77, run_id="wave-replay", arrival_jitter_sigma_min=3.0)

    assert [e.model_dump(mode="json") for e in r1.event_log.events] == [
        e.model_dump(mode="json") for e in r2.event_log.events
    ]


def test_event_log_monotonic_ids_and_non_negative_durations():
    scenario = build_fixture_small(seed=42)
    result = run_simulation(scenario)
    ids = [e.event_id for e in result.event_log.events]
    assert ids == list(range(len(ids)))
    for ev in result.event_log.events:
        assert ev.sim_time_min >= 0.0
        assert ev.duration_min >= 0.0
        assert ev.wait_duration_min >= 0.0


def test_event_log_parquet_and_json_roundtrip(tmp_path):
    scenario = build_fixture_small(seed=42)
    result = run_simulation(scenario, run_id="export-test")

    pq_path = tmp_path / "events.parquet"
    json_path = tmp_path / "events.json"
    result.event_log.to_parquet(pq_path)
    result.event_log.to_json(json_path)

    df = pd.read_parquet(pq_path)
    assert len(df) == len(result.event_log)
    assert "event_type" in df.columns
    assert "wait_reason" in df.columns

    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(loaded) == len(result.event_log)
