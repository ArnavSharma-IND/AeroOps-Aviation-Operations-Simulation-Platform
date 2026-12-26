"""Tests for NetworkX causal delay DAG, attribution, and curfew diversion/cancellation."""

import networkx as nx

from aeroops_data.synthetic import build_fixture_small, default_turnaround_spec
from aeroops_sim.analytics import analyze_run
from aeroops_sim.engine import run_simulation
from aeroops_sim.schemas import (
    AircraftClass,
    AirportConfig,
    Direction,
    FlightLegRecord,
    RunwayConfig,
    ScenarioConfig,
    StandConfig,
)


def test_delay_graph_is_dag_with_rotation_edges():
    scenario = build_fixture_small(seed=42)
    result = run_simulation(scenario)
    analysis = analyze_run(result, scenario)

    assert nx.is_directed_acyclic_graph(analysis.graph)
    assert analysis.graph.number_of_nodes() == len(scenario.flights)

    rotation_edges = [
        (u, v)
        for u, v, d in analysis.graph.edges(data=True)
        if d.get("edge_type") == "ROTATION"
    ]
    assert len(rotation_edges) == 12
    # Arrival 3 has 12 min initial inbound delay injected in fixture_small.
    assert analysis.primary_delay_by_flight_min.get("ARR-003", 0.0) >= 12.0
    assert analysis.metrics.completed_arrivals == 12
    assert analysis.metrics.completed_departures == 12
    assert analysis.metrics.incomplete_count == 0


def test_resource_contention_edge_captured_for_simultaneous_arrivals():
    airport = AirportConfig(
        airport_id="CONT",
        runways=(RunwayConfig(runway_id="R1"),),
        stands=(StandConfig(stand_id="S1"), StandConfig(stand_id="S2")),
        crew_pool_capacity=8,
        fixed_headway_min=3.0,
    )
    flights = (
        FlightLegRecord(
            flight_id="A1",
            tail_id="T1",
            direction=Direction.ARRIVAL,
            origin="X",
            destination="H",
            aircraft_class=AircraftClass.NARROW,
            scheduled_time_min=10.0,
        ),
        FlightLegRecord(
            flight_id="A2",
            tail_id="T2",
            direction=Direction.ARRIVAL,
            origin="Y",
            destination="H",
            aircraft_class=AircraftClass.NARROW,
            scheduled_time_min=10.0,
        ),
    )
    scenario = ScenarioConfig(
        scenario_id="contention_pair",
        airport=airport,
        flights=flights,
        turnaround=default_turnaround_spec(deterministic=True),
        horizon_end_min=120.0,
        cooldown_end_min=240.0,
    )
    result = run_simulation(scenario)
    analysis = analyze_run(result, scenario)

    assert analysis.graph.has_edge("A1", "A2")
    assert analysis.graph["A1"]["A2"]["edge_type"] == "RESOURCE_CONTENTION"
    assert abs(analysis.graph["A1"]["A2"]["wait_min"] - 3.0) < 1e-9
    assert abs(analysis.reactionary_delay_by_flight_min["A2"] - 3.0) < 1e-9


def test_curfew_diverts_arrival_and_cancels_linked_departure():
    airport = AirportConfig(
        airport_id="CURF",
        runways=(RunwayConfig(runway_id="R1"),),
        stands=(StandConfig(stand_id="S1"),),
        crew_pool_capacity=4,
    )
    flights = (
        FlightLegRecord(
            flight_id="A1",
            tail_id="T1",
            direction=Direction.ARRIVAL,
            origin="X",
            destination="H",
            scheduled_time_min=10.0,
            linked_flight_id="D1",
            initial_inbound_delay_min=120.0,
        ),
        FlightLegRecord(
            flight_id="D1",
            tail_id="T1",
            direction=Direction.DEPARTURE,
            origin="H",
            destination="Y",
            scheduled_time_min=90.0,
        ),
    )
    scenario = ScenarioConfig(
        scenario_id="curfew_test",
        airport=airport,
        flights=flights,
        turnaround=default_turnaround_spec(deterministic=True),
        curfew_max_delay_min=60.0,
        horizon_end_min=200.0,
        cooldown_end_min=300.0,
    )
    result = run_simulation(scenario)
    analysis = analyze_run(result, scenario)
    assert analysis.metrics.diverted_count == 1
    assert analysis.metrics.cancelled_count == 1
    assert analysis.metrics.incomplete_count == 0
