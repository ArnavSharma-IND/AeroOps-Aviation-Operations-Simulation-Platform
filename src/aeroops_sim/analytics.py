"""NetworkX causal delay propagation, critical-path attribution, and bi-objective KPIs.

Critical-path-bounded attribution rules (Phase 5):
- Within each turnaround DAG (`deboard -> {clean, fuel, bag, cater} -> boarding -> pushback`),
  we compute the actual backward-pass critical path from executed task timestamps.
  Only tasks with zero slack (`latest_end - actual_end <= 1e-6`) lie on the critical path.
  Waits on non-critical parallel tasks are recorded separately and NOT counted toward
  turnaround delay propagation (preventing parallel-task double-counting).
- For every flight leg `f`, actual schedule delay `D_f = max(0, actual_start_f - scheduled_f)`
  is partitioned strictly so that:
      primary_delay_by_flight_min[f] + reactionary_delay_by_flight_min[f] <= D_f + 1e-9
  where:
  - Exogenous inbound arrival lateness, runway closures, and direct turnaround disruption
    overruns on the critical path are classified as `primary`.
  - Runway contention waits (`RUNWAY_BUSY`), stand contention waits (`STAND_BUSY`),
    critical-path crew waits (`CREW_BUSY`), and propagated inbound-rotation delays are
    classified as `reactionary` (subject to the non-overlapping cap `D_f`).
- Cumulative raw subtask wait-minutes are exposed separately via `raw_wait_minutes_by_flight`
  for resource diagnostics.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import networkx as nx
import numpy as np

from aeroops_sim.engine import SimulationResult
from aeroops_sim.events import EventType, WaitReason
from aeroops_sim.schemas import (
    TURNAROUND_PREDECESSORS,
    Direction,
    ReplicationMetrics,
    ScenarioConfig,
    TurnaroundTaskName,
)


@dataclass(frozen=True)
class TurnaroundCriticalPath:
    arrival_flight_id: str
    critical_tasks: tuple[str, ...]
    non_critical_tasks: tuple[str, ...]
    critical_crew_wait_min: float
    critical_disruption_overrun_min: float
    non_critical_wait_min: float
    total_duration_min: float


@dataclass(frozen=True)
class DelayAnalysisResult:
    graph: nx.DiGraph
    contention_graph: nx.DiGraph
    metrics: ReplicationMetrics
    per_flight_delay_min: dict[str, float]
    primary_delay_by_flight_min: dict[str, float]
    reactionary_delay_by_flight_min: dict[str, float]
    raw_wait_minutes_by_flight: dict[str, float]
    turnaround_critical_paths: dict[str, TurnaroundCriticalPath]


def _compute_turnaround_critical_paths(
    result: SimulationResult,
) -> dict[str, TurnaroundCriticalPath]:
    """Identify executed critical-path tasks per turnaround rotation via backward pass."""
    task_starts: dict[str, dict[str, float]] = defaultdict(dict)
    task_ends: dict[str, dict[str, float]] = defaultdict(dict)
    task_waits: dict[str, dict[str, float]] = defaultdict(dict)
    task_overruns: dict[str, dict[str, float]] = defaultdict(dict)
    turn_durations: dict[str, float] = {}

    for ev in result.event_log.events:
        if ev.flight_id is None:
            continue
        if ev.event_type == EventType.TASK_START and ev.task_name is not None:
            task_starts[ev.flight_id][ev.task_name] = ev.sim_time_min
            task_waits[ev.flight_id][ev.task_name] = ev.wait_duration_min
        elif ev.event_type == EventType.TASK_COMPLETE and ev.task_name is not None:
            task_ends[ev.flight_id][ev.task_name] = ev.sim_time_min
            base_dur = float(ev.metadata.get("base_duration_min", ev.duration_min))
            task_overruns[ev.flight_id][ev.task_name] = max(0.0, ev.duration_min - base_dur)
        elif ev.event_type == EventType.TURNAROUND_COMPLETE:
            turn_durations[ev.flight_id] = ev.duration_min

    # Build successor adjacency from approved D5 DAG definition.
    successors: dict[str, list[str]] = defaultdict(list)
    for child, preds in TURNAROUND_PREDECESSORS.items():
        for pred in preds:
            successors[pred.value].append(child.value)

    results: dict[str, TurnaroundCriticalPath] = {}
    tol = 1e-6

    for fid, starts in task_starts.items():
        ends = task_ends[fid]
        if len(ends) < len(TurnaroundTaskName):
            continue

        # Backward pass over the executed schedule: a task is on the actual critical path
        # iff its completion time equals the start time of at least one critical successor
        # (with pushback as the terminal critical task).
        critical: set[str] = {TurnaroundTaskName.PUSHBACK.value}
        reverse_order = [
            TurnaroundTaskName.BOARDING.value,
            TurnaroundTaskName.CLEANING.value,
            TurnaroundTaskName.REFUELLING.value,
            TurnaroundTaskName.BAGGAGE.value,
            TurnaroundTaskName.CATERING.value,
            TurnaroundTaskName.DEBOARD.value,
        ]
        for t in reverse_order:
            t_end = ends[t]
            is_tight = any(
                succ in critical and abs(starts[succ] - t_end) <= tol
                for succ in successors[t]
            )
            if is_tight:
                critical.add(t)

        crit_list = tuple(t.value for t in TurnaroundTaskName if t.value in critical)
        non_crit_list = tuple(t.value for t in TurnaroundTaskName if t.value not in critical)
        crit_wait = sum(task_waits[fid].get(t, 0.0) for t in crit_list)
        crit_overrun = sum(task_overruns[fid].get(t, 0.0) for t in crit_list)
        non_crit_wait = sum(task_waits[fid].get(t, 0.0) for t in non_crit_list)

        results[fid] = TurnaroundCriticalPath(
            arrival_flight_id=fid,
            critical_tasks=crit_list,
            non_critical_tasks=non_crit_list,
            critical_crew_wait_min=crit_wait,
            critical_disruption_overrun_min=crit_overrun,
            non_critical_wait_min=non_crit_wait,
            total_duration_min=turn_durations.get(fid, 0.0),
        )
    return results


def build_delay_graph(
    result: SimulationResult,
    scenario: ScenarioConfig,
    *,
    enforce_dag: bool = True,
) -> nx.DiGraph:
    """Construct causal flight dependency graph from the immutable EventLog.

    When ``enforce_dag=True`` (default), returns a strictly acyclic flight-level
    causal DAG; mutual concurrent crew-wait back-edges are preserved in full when
    calling with ``enforce_dag=False`` (``analysis.contention_graph``).
    """
    graph = nx.DiGraph()
    for f in scenario.flights:
        graph.add_node(
            f.flight_id,
            tail_id=f.tail_id,
            direction=f.direction.value,
            scheduled_time_min=f.scheduled_time_min,
            aircraft_class=f.aircraft_class.value,
            priority_class=f.priority_class.value,
        )
        if f.linked_flight_id is not None:
            graph.add_edge(
                f.flight_id,
                f.linked_flight_id,
                edge_type="ROTATION",
            )

    for ev in result.event_log.events:
        # Runway wait is emitted on both RUNWAY_SLOT_ASSIGNED (audit) and
        # LANDING_START / DEPARTURE_START (execution); skip the audit duplicate here.
        if ev.event_type == EventType.RUNWAY_SLOT_ASSIGNED:
            continue
        if (
            ev.flight_id is not None
            and ev.blocking_entity_id is not None
            and ev.blocking_entity_id in graph
            and ev.flight_id != ev.blocking_entity_id
            and ev.wait_duration_min > 0.0
        ):
            edge_type = (
                "ROTATION"
                if ev.wait_reason == WaitReason.INBOUND_LATE
                else "RESOURCE_CONTENTION"
            )
            if graph.has_edge(ev.blocking_entity_id, ev.flight_id):
                prev_wait = graph[ev.blocking_entity_id][ev.flight_id].get("wait_min", 0.0)
                graph[ev.blocking_entity_id][ev.flight_id]["wait_min"] = (
                    prev_wait + ev.wait_duration_min
                )
            else:
                if enforce_dag and nx.has_path(graph, ev.flight_id, ev.blocking_entity_id):
                    continue
                graph.add_edge(
                    ev.blocking_entity_id,
                    ev.flight_id,
                    edge_type=edge_type,
                    wait_reason=ev.wait_reason.value,
                    wait_min=ev.wait_duration_min,
                )
    return graph


def analyze_run(result: SimulationResult, scenario: ScenarioConfig) -> DelayAnalysisResult:
    """Compute critical-path-bounded primary/reactionary delay attribution and D6 KPIs."""
    graph = build_delay_graph(result, scenario, enforce_dag=True)
    contention_graph = build_delay_graph(result, scenario, enforce_dag=False)
    critical_paths = _compute_turnaround_critical_paths(result)

    arrival_delays: list[float] = []
    departure_delays: list[float] = []
    per_flight_delay: dict[str, float] = {}
    primary_by_flight: dict[str, float] = {}
    reactionary_by_flight: dict[str, float] = {}
    raw_waits_by_flight: dict[str, float] = defaultdict(float)
    turnaround_durations: list[float] = []

    completed_arrivals = 0
    completed_departures = 0
    cancelled_count = 0
    diverted_count = 0

    # Map outbound departure -> inbound arrival for rotation attribution.
    inbound_for_dep: dict[str, str] = {
        f.linked_flight_id: f.flight_id
        for f in scenario.flights
        if f.direction == Direction.ARRIVAL and f.linked_flight_id is not None
    }

    # Collect per-flight primary & reactionary evidence (raw).
    arr_inbound_late: dict[str, float] = {}
    arr_rwy_wait: dict[str, tuple[float, WaitReason]] = {}
    dep_rwy_wait: dict[str, tuple[float, WaitReason]] = {}

    for ev in result.event_log.events:
        fid = ev.flight_id
        if fid is None:
            continue

        if ev.wait_duration_min > 0.0 and ev.event_type != EventType.RUNWAY_SLOT_ASSIGNED:
            raw_waits_by_flight[fid] += ev.wait_duration_min

        if ev.event_type == EventType.APPROACH_READY and ev.wait_duration_min > 0.0:
            arr_inbound_late[fid] = ev.wait_duration_min
        elif ev.event_type == EventType.LANDING_START and ev.scheduled_time_min is not None:
            delay = max(0.0, ev.sim_time_min - ev.scheduled_time_min)
            arrival_delays.append(delay)
            per_flight_delay[fid] = delay
            completed_arrivals += 1
            if ev.wait_duration_min > 0.0:
                arr_rwy_wait[fid] = (ev.wait_duration_min, ev.wait_reason)
        elif ev.event_type == EventType.DEPARTURE_START and ev.scheduled_time_min is not None:
            delay = max(0.0, ev.sim_time_min - ev.scheduled_time_min)
            departure_delays.append(delay)
            per_flight_delay[fid] = delay
            completed_departures += 1
            if ev.wait_duration_min > 0.0:
                dep_rwy_wait[fid] = (ev.wait_duration_min, ev.wait_reason)
        elif ev.event_type == EventType.TURNAROUND_COMPLETE:
            turnaround_durations.append(ev.duration_min)
        elif ev.event_type == EventType.FLIGHT_CANCELLED:
            cancelled_count += 1
        elif ev.event_type == EventType.FLIGHT_DIVERTED:
            diverted_count += 1

    # Partition each completed flight's actual schedule delay D_f cleanly (no double-counting).
    for f in scenario.flights:
        fid = f.flight_id
        if fid not in per_flight_delay:
            continue
        actual_delay = per_flight_delay[fid]
        remaining = actual_delay
        prim = 0.0
        react = 0.0

        if f.direction == Direction.ARRIVAL:
            # 1. Exogenous inbound delay is primary.
            exog = min(remaining, arr_inbound_late.get(fid, 0.0))
            prim += exog
            remaining -= exog

            # 2. Runway wait: RUNWAY_CLOSED -> primary; RUNWAY_BUSY -> reactionary.
            r_wait, r_reason = arr_rwy_wait.get(fid, (0.0, WaitReason.NONE))
            r_alloc = min(remaining, r_wait)
            if r_reason == WaitReason.RUNWAY_CLOSED:
                prim += r_alloc
            else:
                react += r_alloc
            remaining -= r_alloc
        else:
            # Departure leg:
            # 1. Runway wait at departure.
            r_wait, r_reason = dep_rwy_wait.get(fid, (0.0, WaitReason.NONE))
            r_alloc = min(remaining, r_wait)
            if r_reason == WaitReason.RUNWAY_CLOSED:
                prim += r_alloc
            else:
                react += r_alloc
            remaining -= r_alloc

            # 2. Direct turnaround disruption overrun on the CRITICAL PATH -> primary.
            arr_id = inbound_for_dep.get(fid)
            if arr_id is not None and arr_id in critical_paths and remaining > 0.0:
                cp = critical_paths[arr_id]
                overrun_alloc = min(remaining, cp.critical_disruption_overrun_min)
                prim += overrun_alloc
                remaining -= overrun_alloc

            # 3. Any remaining late-departure delay came from propagated inbound/stand/
            #    critical-path crew contention -> reactionary.
            if remaining > 0.0:
                react += remaining
                remaining = 0.0

        primary_by_flight[fid] = prim
        reactionary_by_flight[fid] = react

    all_delays = np.array(list(per_flight_delay.values()), dtype=float)
    if len(all_delays) == 0:
        mean_delay = p95_delay = median_delay = max_delay = total_delay = 0.0
        otp_15 = 1.0
    else:
        mean_delay = float(np.mean(all_delays))
        p95_delay = float(np.percentile(all_delays, 95))
        median_delay = float(np.median(all_delays))
        max_delay = float(np.max(all_delays))
        total_delay = float(np.sum(all_delays))
        otp_15 = float(np.mean(all_delays <= 15.0))

    total_primary = float(sum(primary_by_flight.values()))
    total_reactionary = float(sum(reactionary_by_flight.values()))
    attr_sum = total_primary + total_reactionary
    primary_share = total_primary / attr_sum if attr_sum > 0.0 else 0.0
    reactionary_share = total_reactionary / attr_sum if attr_sum > 0.0 else 0.0

    window_min = max(1.0, scenario.horizon_end_min - scenario.horizon_start_min)
    rwy_util = float(
        sum(result.runway_busy_min.values()) / (len(scenario.airport.runways) * window_min)
    )
    stand_util = float(
        sum(result.stand_busy_min.values()) / (len(scenario.airport.stands) * window_min)
    )
    crew_util = float(
        result.crew_busy_crew_min / (scenario.airport.crew_pool_capacity * window_min)
    )

    total_flights = len(scenario.flights)
    terminal_count = completed_arrivals + completed_departures + cancelled_count + diverted_count
    incomplete_count = max(0, total_flights - terminal_count)

    metrics = ReplicationMetrics(
        mean_delay_min=mean_delay,
        p95_delay_min=p95_delay,
        mean_arrival_delay_min=float(np.mean(arrival_delays)) if arrival_delays else 0.0,
        mean_departure_delay_min=float(np.mean(departure_delays)) if departure_delays else 0.0,
        median_delay_min=median_delay,
        max_delay_min=max_delay,
        total_delay_min=total_delay,
        primary_delay_min=total_primary,
        reactionary_delay_min=total_reactionary,
        primary_delay_share=primary_share,
        reactionary_delay_share=reactionary_share,
        mean_turnaround_min=float(np.mean(turnaround_durations)) if turnaround_durations else 0.0,
        otp_15_ratio=otp_15,
        runway_utilisation=rwy_util,
        stand_utilisation=stand_util,
        crew_utilisation=crew_util,
        total_flights=total_flights,
        completed_arrivals=completed_arrivals,
        completed_departures=completed_departures,
        cancelled_count=cancelled_count,
        diverted_count=diverted_count,
        incomplete_count=incomplete_count,
    )

    return DelayAnalysisResult(
        graph=graph,
        contention_graph=contention_graph,
        metrics=metrics,
        per_flight_delay_min=per_flight_delay,
        primary_delay_by_flight_min=primary_by_flight,
        reactionary_delay_by_flight_min=reactionary_by_flight,
        raw_wait_minutes_by_flight=dict(raw_waits_by_flight),
        turnaround_critical_paths=critical_paths,
    )


def has_completed_all_flights(scenario: ScenarioConfig, result: SimulationResult) -> bool:
    """Verify every scheduled flight reached a terminal event."""
    arr_count = sum(1 for f in scenario.flights if f.direction == Direction.ARRIVAL)
    dep_count = sum(1 for f in scenario.flights if f.direction == Direction.DEPARTURE)
    done_arr = sum(
        1
        for e in result.event_log.events
        if e.event_type in {EventType.LANDING_COMPLETE, EventType.FLIGHT_DIVERTED}
    )
    done_dep = sum(
        1
        for e in result.event_log.events
        if e.event_type in {EventType.DEPARTURE_COMPLETE, EventType.FLIGHT_CANCELLED}
    )
    return done_arr == arr_count and done_dep == dep_count
