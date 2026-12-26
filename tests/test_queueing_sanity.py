"""Level 1 analytical queueing sanity checks (limiting deterministic G/D/1 cases)."""

from aeroops_data.synthetic import default_turnaround_spec
from aeroops_sim.analytics import analyze_run
from aeroops_sim.engine import run_simulation
from aeroops_sim.schemas import (
    AirportConfig,
    Direction,
    FlightLegRecord,
    RunwayConfig,
    ScenarioConfig,
    StandConfig,
)


def _single_runway_arrival_stream(n: int, interarrival_min: float, headway_min: float):
    airport = AirportConfig(
        airport_id="QUEUE-SANITY",
        runways=(RunwayConfig(runway_id="R1", rot_arrival_min=1.0, rot_departure_min=1.0),),
        stands=tuple(StandConfig(stand_id=f"S{i}") for i in range(n)),
        crew_pool_capacity=n * 4,
        fixed_headway_min=headway_min,
    )
    flights = tuple(
        FlightLegRecord(
            flight_id=f"A-{i:02d}",
            tail_id=f"T-{i:02d}",
            direction=Direction.ARRIVAL,
            origin="X",
            destination="H",
            scheduled_time_min=10.0 + i * interarrival_min,
        )
        for i in range(n)
    )
    return ScenarioConfig(
        scenario_id="gd1_sanity",
        airport=airport,
        flights=flights,
        turnaround=default_turnaround_spec(deterministic=True),
        horizon_end_min=300.0,
        cooldown_end_min=600.0,
    )


def test_underloaded_deterministic_stream_zero_delay():
    scenario = _single_runway_arrival_stream(n=10, interarrival_min=4.0, headway_min=2.0)
    analysis = analyze_run(run_simulation(scenario), scenario)
    assert analysis.metrics.mean_arrival_delay_min == 0.0
    assert analysis.metrics.max_delay_min == 0.0


def test_overloaded_deterministic_stream_matches_exact_gd1_formula():
    """For arrivals every 2 min with headway 3 min, flight i waits exactly i * (3 - 2) min."""
    n = 10
    interarrival = 2.0
    headway = 3.0
    scenario = _single_runway_arrival_stream(
        n=n, interarrival_min=interarrival, headway_min=headway
    )
    analysis = analyze_run(run_simulation(scenario), scenario)

    expected_delays = [i * (headway - interarrival) for i in range(n)]
    expected_mean = sum(expected_delays) / n
    expected_max = max(expected_delays)

    assert abs(analysis.metrics.mean_arrival_delay_min - expected_mean) < 1e-9
    assert abs(analysis.metrics.max_delay_min - expected_max) < 1e-9
