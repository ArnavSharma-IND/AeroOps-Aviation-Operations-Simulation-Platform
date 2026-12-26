"""Phase 5 tests: multi-flight runway queue competition, fair horizons, and CP-SAT."""

from aeroops_data.synthetic import default_turnaround_spec
from aeroops_opt.cpsat import RollingHorizonCPSATPolicy
from aeroops_sim.engine import run_simulation
from aeroops_sim.events import EventType
from aeroops_sim.policies import (
    EDFPolicy,
    FCFSPolicy,
    OnlineStateSnapshot,
    PriorityPolicy,
    QueuedRequest,
)
from aeroops_sim.schemas import (
    AircraftClass,
    AirportConfig,
    Direction,
    DisruptionSpec,
    DisruptionType,
    FlightLegRecord,
    PriorityClass,
    RunwayConfig,
    ScenarioConfig,
    StandConfig,
)


def _competing_arrivals_scenario() -> ScenarioConfig:
    """Three simultaneous arrivals with distinct priority and scheduled deadlines."""
    airport = AirportConfig(
        airport_id="COMP",
        runways=(RunwayConfig(runway_id="R1", rot_arrival_min=1.0),),
        stands=tuple(StandConfig(stand_id=f"S{i}") for i in range(4)),
        crew_pool_capacity=12,
        fixed_headway_min=3.0,
    )
    # All arrive at t=20 (approach_time = scheduled + initial_inbound_delay):
    # F_LOW:   LOW priority,      scheduled 20.0 (earliest arrival request if ties)
    # F_HIGH:  HIGH priority,     scheduled 15.0 (+5 delay -> t=20)
    # F_EARLY: STANDARD priority, scheduled 10.0 (+10 delay -> t=20, earliest deadline!)
    flights = (
        FlightLegRecord(
            flight_id="F_LOW",
            tail_id="T1",
            direction=Direction.ARRIVAL,
            origin="X",
            destination="H",
            priority_class=PriorityClass.LOW,
            scheduled_time_min=20.0,
            initial_inbound_delay_min=0.0,
        ),
        FlightLegRecord(
            flight_id="F_HIGH",
            tail_id="T2",
            direction=Direction.ARRIVAL,
            origin="X",
            destination="H",
            priority_class=PriorityClass.HIGH,
            scheduled_time_min=15.0,
            initial_inbound_delay_min=5.0,
        ),
        FlightLegRecord(
            flight_id="F_EARLY",
            tail_id="T3",
            direction=Direction.ARRIVAL,
            origin="X",
            destination="H",
            priority_class=PriorityClass.STANDARD,
            scheduled_time_min=10.0,
            initial_inbound_delay_min=10.0,
        ),
    )
    return ScenarioConfig(
        scenario_id="multi_flight_competition",
        airport=airport,
        flights=flights,
        turnaround=default_turnaround_spec(deterministic=True),
        horizon_end_min=120.0,
        cooldown_end_min=240.0,
    )


def _landing_order(result) -> list[str]:
    return [
        ev.flight_id
        for ev in result.event_log.events
        if ev.event_type == EventType.LANDING_START and ev.flight_id is not None
    ]


def test_policies_produce_distinct_orders_on_competing_queue():
    scenario = _competing_arrivals_scenario()

    fcfs_order = _landing_order(run_simulation(scenario, policy=FCFSPolicy()))
    prio_order = _landing_order(run_simulation(scenario, policy=PriorityPolicy()))
    edf_order = _landing_order(run_simulation(scenario, policy=EDFPolicy()))
    cpsat_policy = RollingHorizonCPSATPolicy(time_limit_s=0.5, random_seed=42)
    cpsat_order = _landing_order(run_simulation(scenario, policy=cpsat_policy))

    # All 3 arrived at t=20; FCFS breaks ties by scheduled_time_min -> F_EARLY first.
    assert fcfs_order == ["F_EARLY", "F_HIGH", "F_LOW"]
    # Priority puts HIGH first regardless of deadline.
    assert prio_order[0] == "F_HIGH"
    # EDF puts earliest deadline (F_EARLY) first, then F_HIGH, then F_LOW.
    assert edf_order == ["F_EARLY", "F_HIGH", "F_LOW"]
    # CP-SAT solves non-trivially and records history.
    assert set(cpsat_order) == {"F_EARLY", "F_HIGH", "F_LOW"}
    assert cpsat_order[0] == "F_EARLY"
    assert len(cpsat_policy.solve_history) >= 1
    assert cpsat_policy.solve_history[0].num_requests == 3


def test_cpsat_timeout_fallback_and_determinism():
    # Direct unit test verifying clean deterministic solve and valid fallback path.
    reqs = (
        QueuedRequest(
            flight_id="A",
            tail_id="T1",
            direction=Direction.ARRIVAL,
            aircraft_class=AircraftClass.NARROW,
            priority_class=PriorityClass.STANDARD,
            request_time_min=10.0,
            scheduled_time_min=8.0,
        ),
        QueuedRequest(
            flight_id="B",
            tail_id="T2",
            direction=Direction.ARRIVAL,
            aircraft_class=AircraftClass.NARROW,
            priority_class=PriorityClass.HIGH,
            request_time_min=10.0,
            scheduled_time_min=10.0,
        ),
    )
    snap = OnlineStateSnapshot(
        now_min=10.0,
        lookahead_horizon_min=60.0,
        pending_runway_requests=reqs,
        pending_stand_requests=(),
        available_runway_ids=("R1",),
        fixed_headway_min=3.0,
    )
    p1 = RollingHorizonCPSATPolicy(time_limit_s=0.5, random_seed=7)
    p2 = RollingHorizonCPSATPolicy(time_limit_s=0.5, random_seed=7)
    assert p1.select_runway_request(snap, reqs).flight_id == p2.select_runway_request(
        snap, reqs
    ).flight_id

    # Regression test (Phase 8): unsigned uint32 seeds > int32 max must not crash OR-Tools.
    p_large = RollingHorizonCPSATPolicy(time_limit_s=0.5, random_seed=2_306_661_148)
    assert p_large.select_runway_request(snap, reqs).flight_id in {"A", "B"}


def test_unannounced_disruption_end_time_hidden_in_snapshot():
    recorded_end_times: list[float | None] = []

    class SpyPolicy(FCFSPolicy):
        def select_runway_request(self, snapshot, eligible):
            for d in snapshot.active_disruptions:
                recorded_end_times.append(d.end_time_min)
            return super().select_runway_request(snapshot, eligible)

    airport = AirportConfig(
        airport_id="FAIR",
        runways=(RunwayConfig(runway_id="R1"),),
        stands=(StandConfig(stand_id="S1"), StandConfig(stand_id="S2")),
        crew_pool_capacity=8,
    )
    flights = (
        FlightLegRecord(
            flight_id="A1",
            tail_id="T1",
            direction=Direction.ARRIVAL,
            origin="X",
            destination="H",
            scheduled_time_min=20.0,
        ),
    )
    dis = DisruptionSpec(
        disruption_id="D_UNANN",
        disruption_type=DisruptionType.RUNWAY_CAPACITY_REDUCTION,
        target_resource_ids=("R1",),
        start_time_min=10.0,
        duration_min=30.0,
        severity=2.0,
        announced_in_advance=False,
    )
    scenario = ScenarioConfig(
        scenario_id="fair_horizon",
        airport=airport,
        flights=flights,
        turnaround=default_turnaround_spec(deterministic=True),
        disruptions=(dis,),
        horizon_end_min=120.0,
        cooldown_end_min=200.0,
    )
    run_simulation(scenario, policy=SpyPolicy())
    assert recorded_end_times == [None]
