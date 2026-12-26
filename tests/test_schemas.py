"""Unit tests for AeroOps Pydantic v2 schemas and provenance invariants."""

import pytest
from pydantic import ValidationError

from aeroops_data.synthetic import build_fixture_small, default_turnaround_spec
from aeroops_sim.schemas import (
    AircraftClass,
    AirportConfig,
    Direction,
    FlightLegRecord,
    ProvenanceTag,
    RunwayConfig,
    ScenarioConfig,
    StandConfig,
)


def test_provenance_taxonomy_values():
    assert {t.value for t in ProvenanceTag} == {
        "REAL_WORLD_DATA",
        "SYNTHETIC_INPUT",
        "MODEL_ASSUMPTION",
        "SIMULATION_OUTPUT",
        "VALIDATED_CONCLUSION",
    }


def test_canonical_hash_deterministic():
    s1 = build_fixture_small(seed=42)
    s2 = build_fixture_small(seed=42)
    s3 = build_fixture_small(seed=99)
    assert s1.canonical_hash() == s2.canonical_hash()
    assert s1.canonical_hash() != s3.canonical_hash()


def test_rejects_duplicate_runway_ids():
    with pytest.raises(ValidationError, match="unique"):
        AirportConfig(
            airport_id="DUP",
            runways=(RunwayConfig(runway_id="R1"), RunwayConfig(runway_id="R1")),
            stands=(StandConfig(stand_id="S1"),),
            crew_pool_capacity=2,
        )


def test_rejects_more_than_two_runways_in_mvp():
    with pytest.raises(ValidationError):
        AirportConfig(
            airport_id="TOO_MANY",
            runways=(
                RunwayConfig(runway_id="R1"),
                RunwayConfig(runway_id="R2"),
                RunwayConfig(runway_id="R3"),
            ),
            stands=(StandConfig(stand_id="S1"),),
            crew_pool_capacity=2,
        )


def test_rejects_mismatched_linked_tail_id():
    airport = AirportConfig(
        airport_id="A1",
        runways=(RunwayConfig(runway_id="R1"),),
        stands=(StandConfig(stand_id="S1"),),
        crew_pool_capacity=4,
    )
    arr = FlightLegRecord(
        flight_id="A1",
        tail_id="T1",
        direction=Direction.ARRIVAL,
        origin="X",
        destination="H",
        aircraft_class=AircraftClass.NARROW,
        scheduled_time_min=10.0,
        linked_flight_id="D1",
    )
    dep = FlightLegRecord(
        flight_id="D1",
        tail_id="T2",
        direction=Direction.DEPARTURE,
        origin="H",
        destination="Y",
        aircraft_class=AircraftClass.NARROW,
        scheduled_time_min=90.0,
    )
    with pytest.raises(ValidationError, match="tail_id"):
        ScenarioConfig(
            scenario_id="bad_link",
            airport=airport,
            flights=(arr, dep),
            turnaround=default_turnaround_spec(deterministic=True),
        )
