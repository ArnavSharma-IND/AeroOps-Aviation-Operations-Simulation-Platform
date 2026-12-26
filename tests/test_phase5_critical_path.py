"""Phase 5 tests: critical-path turnaround attribution and no double-counting."""

from aeroops_data.synthetic import build_fixture_small, default_turnaround_spec
from aeroops_sim.analytics import analyze_run
from aeroops_sim.engine import run_simulation
from aeroops_sim.schemas import (
    AirportConfig,
    Direction,
    DisruptionSpec,
    DisruptionType,
    FlightLegRecord,
    RunwayConfig,
    ScenarioConfig,
    StandConfig,
    TurnaroundTaskName,
)


def test_primary_plus_reactionary_never_exceeds_actual_delay():
    scenario = build_fixture_small(seed=42)
    analysis = analyze_run(run_simulation(scenario), scenario)

    for fid, actual in analysis.per_flight_delay_min.items():
        prim = analysis.primary_delay_by_flight_min[fid]
        react = analysis.reactionary_delay_by_flight_min[fid]
        assert prim >= 0.0
        assert react >= 0.0
        assert prim + react <= actual + 1e-9


def test_parallel_non_critical_tasks_excluded_from_critical_path():
    """In deterministic turnaround: deboard(9), baggage(16) > clean(15)/fuel(14)/cater(12)."""
    airport = AirportConfig(
        airport_id="CPTEST",
        runways=(RunwayConfig(runway_id="R1"),),
        stands=(StandConfig(stand_id="S1"),),
        crew_pool_capacity=8,
    )
    arr = FlightLegRecord(
        flight_id="A1",
        tail_id="T1",
        direction=Direction.ARRIVAL,
        origin="X",
        destination="H",
        scheduled_time_min=10.0,
        linked_flight_id="D1",
    )
    dep = FlightLegRecord(
        flight_id="D1",
        tail_id="T1",
        direction=Direction.DEPARTURE,
        origin="H",
        destination="Y",
        scheduled_time_min=55.0,
    )
    # Double refuelling (14 -> 28) so refuelling becomes critical instead of baggage (16).
    dis = DisruptionSpec(
        disruption_id="FUEL-2X",
        disruption_type=DisruptionType.TURNAROUND_MULTIPLIER,
        target_resource_ids=("ALL",),
        start_time_min=0.0,
        duration_min=100.0,
        severity=2.0,
        affected_tasks=(TurnaroundTaskName.REFUELLING,),
    )
    scenario = ScenarioConfig(
        scenario_id="cp_shift",
        airport=airport,
        flights=(arr, dep),
        turnaround=default_turnaround_spec(deterministic=True),
        disruptions=(dis,),
        horizon_end_min=120.0,
        cooldown_end_min=240.0,
    )
    analysis = analyze_run(run_simulation(scenario), scenario)
    cp = analysis.turnaround_critical_paths["A1"]

    assert TurnaroundTaskName.REFUELLING.value in cp.critical_tasks
    assert TurnaroundTaskName.BAGGAGE.value in cp.non_critical_tasks
    assert TurnaroundTaskName.CATERING.value in cp.non_critical_tasks
    assert abs(cp.critical_disruption_overrun_min - 14.0) < 1e-9
    # Departure delay is attributed as primary (critical disruption overrun), not double-counted.
    assert analysis.primary_delay_by_flight_min["D1"] > 0.0
    assert (
        analysis.primary_delay_by_flight_min["D1"]
        + analysis.reactionary_delay_by_flight_min["D1"]
        <= analysis.per_flight_delay_min["D1"] + 1e-9
    )
