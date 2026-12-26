"""Resource allocation, compatibility, conservation, and deadlock invariants."""

from collections import defaultdict

from aeroops_data.synthetic import build_fixture_small, generate_wave_day_scenario
from aeroops_sim.analytics import has_completed_all_flights
from aeroops_sim.engine import run_simulation
from aeroops_sim.events import EventType
from aeroops_sim.schemas import AircraftClass


def _assert_resource_invariants(scenario, result):
    assert has_completed_all_flights(scenario, result)

    # 1. Runway no-overlap & minimum headway invariant.
    rwy_ops: dict[str, list[tuple[float, float, str]]] = defaultdict(list)
    open_rwy: dict[str, tuple[float, str]] = {}
    for ev in result.event_log.events:
        if ev.event_type in (EventType.LANDING_START, EventType.DEPARTURE_START):
            assert ev.flight_id is not None and ev.resource_id is not None
            open_rwy[ev.flight_id] = (ev.sim_time_min, ev.resource_id)
        elif ev.event_type in (EventType.LANDING_COMPLETE, EventType.DEPARTURE_COMPLETE):
            assert ev.flight_id is not None
            start_t, rwy_id = open_rwy.pop(ev.flight_id)
            assert ev.sim_time_min >= start_t
            rwy_ops[rwy_id].append((start_t, ev.sim_time_min, ev.flight_id))

    for ops in rwy_ops.values():
        ops.sort()
        for i in range(1, len(ops)):
            prev_s, prev_e, _ = ops[i - 1]
            curr_s, _, _ = ops[i]
            assert curr_s >= prev_e - 1e-9
            assert curr_s - prev_s >= scenario.airport.fixed_headway_min - 1e-9

    # 2. Stand no-overlap & aircraft-class compatibility invariant.
    flights_by_id = {f.flight_id: f for f in scenario.flights}
    stands_by_id = {s.stand_id: s for s in scenario.airport.stands}
    stand_holder: dict[str, str] = {}
    for ev in result.event_log.events:
        if ev.event_type == EventType.STAND_ASSIGNED:
            assert ev.resource_id is not None and ev.flight_id is not None
            assert ev.resource_id not in stand_holder, f"Double-booked stand {ev.resource_id}"
            f = flights_by_id[ev.flight_id]
            s = stands_by_id[ev.resource_id]
            assert f.aircraft_class in s.allowed_classes
            if f.aircraft_class == AircraftClass.WIDE:
                assert AircraftClass.WIDE in s.allowed_classes
            stand_holder[ev.resource_id] = ev.flight_id
        elif ev.event_type == EventType.STAND_RELEASED:
            assert ev.resource_id is not None
            assert stand_holder.pop(ev.resource_id) == ev.flight_id
    assert not stand_holder, f"Unclaimed stands left occupied: {stand_holder}"

    # 3. Crew pool capacity never exceeded.
    in_use = 0
    task_units = {k.value: v.crew_units for k, v in scenario.turnaround.tasks.items()}
    for ev in result.event_log.events:
        if ev.event_type == EventType.TASK_START and ev.task_name is not None:
            in_use += task_units[ev.task_name]
            assert in_use <= scenario.airport.crew_pool_capacity
        elif ev.event_type == EventType.TASK_COMPLETE and ev.task_name is not None:
            in_use -= task_units[ev.task_name]
            assert in_use >= 0
    assert in_use == 0


def test_fixture_small_invariants():
    scenario = build_fixture_small(seed=42)
    result = run_simulation(scenario)
    _assert_resource_invariants(scenario, result)


def test_extreme_contention_no_deadlock():
    """Tightly constrained hub (1 runway, 2 narrow + 1 wide stand, 2 crew) completes cleanly."""
    scenario = generate_wave_day_scenario(
        scenario_id="stress_deadlock_check",
        num_rotations=30,
        num_runways=1,
        num_narrow_stands=2,
        num_wide_stands=1,
        crew_pool_capacity=2,
        seed=101,
    )
    result = run_simulation(scenario)
    _assert_resource_invariants(scenario, result)
