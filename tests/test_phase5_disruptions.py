"""Phase 5 tests: runway, stand, and turnaround disruption behaviour."""

from aeroops_data.synthetic import default_turnaround_spec
from aeroops_sim.engine import run_simulation
from aeroops_sim.events import EventType, WaitReason
from aeroops_sim.schemas import (
    AircraftClass,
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


def test_runway_closure_delays_arrival_until_reopening():
    airport = AirportConfig(
        airport_id="RWYDIS",
        runways=(RunwayConfig(runway_id="R1"),),
        stands=(StandConfig(stand_id="S1"),),
        crew_pool_capacity=4,
    )
    flight = FlightLegRecord(
        flight_id="A1",
        tail_id="T1",
        direction=Direction.ARRIVAL,
        origin="X",
        destination="H",
        scheduled_time_min=20.0,
    )
    closure = DisruptionSpec(
        disruption_id="CLS-R1",
        disruption_type=DisruptionType.RUNWAY_CLOSURE,
        target_resource_ids=("R1",),
        start_time_min=10.0,
        duration_min=30.0,
    )
    scenario = ScenarioConfig(
        scenario_id="rwy_closure",
        airport=airport,
        flights=(flight,),
        turnaround=default_turnaround_spec(deterministic=True),
        disruptions=(closure,),
        horizon_end_min=120.0,
        cooldown_end_min=200.0,
    )
    result = run_simulation(scenario)
    landing_ev = next(e for e in result.event_log.events if e.event_type == EventType.LANDING_START)
    assert abs(landing_ev.sim_time_min - 40.0) < 1e-9
    assert landing_ev.wait_reason == WaitReason.RUNWAY_CLOSED
    assert landing_ev.blocking_entity_id == "CLS-R1"

    dis_events = [
        e.event_type
        for e in result.event_log.events
        if e.event_type in (EventType.DISRUPTION_START, EventType.DISRUPTION_END)
    ]
    assert dis_events == [EventType.DISRUPTION_START, EventType.DISRUPTION_END]


def test_runway_capacity_reduction_inflates_headway():
    airport = AirportConfig(
        airport_id="CAPRED",
        runways=(RunwayConfig(runway_id="R1", rot_arrival_min=1.0),),
        stands=(StandConfig(stand_id="S1"), StandConfig(stand_id="S2")),
        crew_pool_capacity=8,
        fixed_headway_min=2.0,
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
        FlightLegRecord(
            flight_id="A2",
            tail_id="T2",
            direction=Direction.ARRIVAL,
            origin="Y",
            destination="H",
            scheduled_time_min=20.0,
        ),
    )
    cap_red = DisruptionSpec(
        disruption_id="CAP-2X",
        disruption_type=DisruptionType.RUNWAY_CAPACITY_REDUCTION,
        target_resource_ids=("R1",),
        start_time_min=10.0,
        duration_min=40.0,
        severity=2.5,  # Effective headway = 2.0 * 2.5 = 5.0 min
    )
    scenario = ScenarioConfig(
        scenario_id="cap_red",
        airport=airport,
        flights=flights,
        turnaround=default_turnaround_spec(deterministic=True),
        disruptions=(cap_red,),
        horizon_end_min=120.0,
        cooldown_end_min=200.0,
    )
    result = run_simulation(scenario)
    starts = sorted(
        ev.sim_time_min
        for ev in result.event_log.events
        if ev.event_type == EventType.LANDING_START
    )
    assert abs(starts[1] - starts[0] - 5.0) < 1e-9


def test_stand_closure_reassigns_compatible_stand():
    airport = AirportConfig(
        airport_id="STDDIS",
        runways=(RunwayConfig(runway_id="R1"),),
        stands=(
            StandConfig(stand_id="S-W1", allowed_classes=(AircraftClass.WIDE,)),
            StandConfig(
                stand_id="S-W2",
                allowed_classes=(AircraftClass.NARROW, AircraftClass.WIDE),
            ),
            StandConfig(stand_id="S-N1", allowed_classes=(AircraftClass.NARROW,)),
        ),
        crew_pool_capacity=8,
    )
    wide_flight = FlightLegRecord(
        flight_id="AW",
        tail_id="TW",
        direction=Direction.ARRIVAL,
        origin="X",
        destination="H",
        aircraft_class=AircraftClass.WIDE,
        scheduled_time_min=20.0,
    )
    close_w1 = DisruptionSpec(
        disruption_id="CLS-W1",
        disruption_type=DisruptionType.STAND_CLOSURE,
        target_resource_ids=("S-W1",),
        start_time_min=0.0,
        duration_min=60.0,
    )
    scenario = ScenarioConfig(
        scenario_id="stand_closure",
        airport=airport,
        flights=(wide_flight,),
        turnaround=default_turnaround_spec(deterministic=True),
        disruptions=(close_w1,),
        horizon_end_min=120.0,
        cooldown_end_min=240.0,
    )
    result = run_simulation(scenario)
    assign_ev = next(e for e in result.event_log.events if e.event_type == EventType.STAND_ASSIGNED)
    assert assign_ev.resource_id == "S-W2"


def test_turnaround_multiplier_scales_only_targeted_task():
    airport = AirportConfig(
        airport_id="TURNDIS",
        runways=(RunwayConfig(runway_id="R1"),),
        stands=(StandConfig(stand_id="S1"),),
        crew_pool_capacity=8,
    )
    flight = FlightLegRecord(
        flight_id="A1",
        tail_id="T1",
        direction=Direction.ARRIVAL,
        origin="X",
        destination="H",
        scheduled_time_min=20.0,
    )
    slow_fuel = DisruptionSpec(
        disruption_id="FUEL-2X",
        disruption_type=DisruptionType.TURNAROUND_MULTIPLIER,
        target_resource_ids=("ALL",),
        start_time_min=0.0,
        duration_min=200.0,
        severity=2.0,
        affected_tasks=(TurnaroundTaskName.REFUELLING,),
    )
    scenario = ScenarioConfig(
        scenario_id="turn_dis",
        airport=airport,
        flights=(flight,),
        turnaround=default_turnaround_spec(deterministic=True),
        disruptions=(slow_fuel,),
        horizon_end_min=200.0,
        cooldown_end_min=300.0,
    )
    result = run_simulation(scenario)
    task_durs = {
        e.task_name: e.duration_min
        for e in result.event_log.events
        if e.event_type == EventType.TASK_COMPLETE
    }
    # Deterministic refuelling is 14.0 -> 28.0; cleaning stays 15.0.
    assert abs(task_durs[TurnaroundTaskName.REFUELLING.value] - 28.0) < 1e-9
    assert abs(task_durs[TurnaroundTaskName.CLEANING.value] - 15.0) < 1e-9
