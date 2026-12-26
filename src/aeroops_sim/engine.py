"""Headless SimPy discrete-event simulation kernel for AeroOps (Phase 4 & Phase 5).

No imports from FastAPI, SQLAlchemy, OR-Tools, or frontend libraries are permitted here.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

import simpy

from aeroops_sim.events import EventLog, EventType, WaitReason
from aeroops_sim.policies import (
    ActiveDisruptionView,
    AllocationPolicy,
    FCFSPolicy,
    OnlineStateSnapshot,
    QueuedRequest,
)
from aeroops_sim.resources import CrewPool, RunwayPool, RunwayReservation, StandPool
from aeroops_sim.rng import RNGStreamManager
from aeroops_sim.schemas import (
    PARALLEL_GROUND_TASKS,
    Direction,
    DisruptionSpec,
    DisruptionType,
    FlightLegRecord,
    ProvenanceTag,
    RunProvenance,
    ScenarioConfig,
    TurnaroundTaskName,
)


@dataclass(frozen=True)
class SimulationResult:
    run_provenance: RunProvenance
    event_log: EventLog
    runway_busy_min: dict[str, float]
    stand_busy_min: dict[str, float]
    crew_busy_crew_min: float
    sim_end_time_min: float


def _count_provenance(scenario: ScenarioConfig) -> dict[str, int]:
    counts: dict[str, int] = {tag.value: 0 for tag in ProvenanceTag}
    counts[scenario.provenance.provenance_tag.value] += 1
    counts[scenario.airport.provenance.provenance_tag.value] += 1
    counts[scenario.turnaround.provenance.provenance_tag.value] += 1
    for f in scenario.flights:
        counts[f.provenance.provenance_tag.value] += 1
    for d in scenario.disruptions:
        counts[d.provenance.provenance_tag.value] += 1
    return counts


class AirportDES:
    """SimPy process coordinator with multi-flight runway dispatch queue & disruptions."""

    def __init__(
        self,
        scenario: ScenarioConfig,
        policy: AllocationPolicy,
        seed: int,
        run_id: str,
        code_version: str = "dev",
        arrival_jitter_sigma_min: float = 0.0,
    ) -> None:
        self.scenario = scenario
        self.policy = policy
        self.seed = seed
        self.run_id = run_id
        self.code_version = code_version
        self.arrival_jitter_sigma_min = arrival_jitter_sigma_min

        self.env = simpy.Environment(initial_time=scenario.horizon_start_min)
        self.rng = RNGStreamManager(seed)
        self.event_log = EventLog(run_id=run_id, seed=seed)

        self.runways = RunwayPool(scenario.airport)
        self.stands = StandPool(self.env, scenario.airport)
        self.crews = CrewPool(self.env, scenario.airport.crew_pool_capacity)

        self.flights_by_id: dict[str, FlightLegRecord] = {
            f.flight_id: f for f in scenario.flights
        }
        self._pending_runway_reqs: dict[str, QueuedRequest] = {}
        self._runway_grant_events: dict[str, simpy.Event] = {}
        self._runway_blockers: dict[str, tuple[str | None, WaitReason]] = {}
        self._pending_stand_reqs: dict[str, QueuedRequest] = {}
        self._active_disruptions: dict[str, DisruptionSpec] = {}
        self._dispatch_wakeup: simpy.Event = self.env.event()
        self._active_flights_remaining: int = len(scenario.flights)

        # Register deterministic scheduled flight events.
        for f in sorted(scenario.flights, key=lambda x: (x.scheduled_time_min, x.flight_id)):
            self.event_log.emit(
                sim_time_min=scenario.horizon_start_min,
                event_type=EventType.FLIGHT_SCHEDULED,
                flight_id=f.flight_id,
                tail_id=f.tail_id,
                scheduled_time_min=f.scheduled_time_min,
                metadata={
                    "direction": f.direction.value,
                    "aircraft_class": f.aircraft_class.value,
                    "priority_class": f.priority_class.value,
                    "linked_flight_id": f.linked_flight_id,
                    "initial_inbound_delay_min": f.initial_inbound_delay_min,
                },
            )

    def _wake_dispatcher(self) -> None:
        if not self._dispatch_wakeup.triggered:
            self._dispatch_wakeup.succeed()

    def _snapshot(self, now: float) -> OnlineStateSnapshot:
        disruption_views = tuple(
            ActiveDisruptionView(
                disruption_id=d.disruption_id,
                disruption_type=d.disruption_type,
                target_resource_ids=d.target_resource_ids,
                start_time_min=d.start_time_min,
                end_time_min=d.end_time_min if d.announced_in_advance else None,
                severity=d.severity,
            )
            for d in sorted(self._active_disruptions.values(), key=lambda x: x.disruption_id)
        )
        return OnlineStateSnapshot(
            now_min=now,
            lookahead_horizon_min=self.policy.lookahead_horizon_min,
            pending_runway_requests=tuple(
                sorted(
                    self._pending_runway_reqs.values(),
                    key=lambda r: (r.request_time_min, r.scheduled_time_min, r.flight_id),
                )
            ),
            pending_stand_requests=tuple(
                sorted(
                    self._pending_stand_reqs.values(),
                    key=lambda r: (r.request_time_min, r.scheduled_time_min, r.flight_id),
                )
            ),
            active_disruptions=disruption_views,
            available_runway_ids=self.runways.available_runway_ids(now),
            fixed_headway_min=self.scenario.airport.fixed_headway_min,
        )

    def _active_turnaround_multiplier(self, task_name: TurnaroundTaskName) -> float:
        mult = 1.0
        for d in self._active_disruptions.values():
            if d.disruption_type != DisruptionType.TURNAROUND_MULTIPLIER:
                continue
            if d.affected_tasks is None or task_name in d.affected_tasks:
                mult = max(mult, d.severity)
        return mult

    def _run_disruption(self, spec: DisruptionSpec) -> simpy.events.Event:
        delay_to_start = max(0.0, spec.start_time_min - float(self.env.now))
        if delay_to_start > 0.0:
            yield self.env.timeout(delay_to_start)

        self._active_disruptions[spec.disruption_id] = spec
        if spec.disruption_type == DisruptionType.RUNWAY_CLOSURE:
            for rid in spec.target_resource_ids:
                self.runways.set_closure(rid, spec.disruption_id, active=True)
        elif spec.disruption_type == DisruptionType.RUNWAY_CAPACITY_REDUCTION:
            for rid in spec.target_resource_ids:
                self.runways.set_headway_multiplier(rid, spec.disruption_id, spec.severity)
        elif spec.disruption_type == DisruptionType.STAND_CLOSURE:
            for sid in spec.target_resource_ids:
                self.stands.set_closure(sid, spec.disruption_id, active=True)

        self.event_log.emit(
            sim_time_min=float(self.env.now),
            event_type=EventType.DISRUPTION_START,
            resource_id=",".join(spec.target_resource_ids),
            duration_min=spec.duration_min,
            metadata={
                "disruption_id": spec.disruption_id,
                "disruption_type": spec.disruption_type.value,
                "severity": spec.severity,
                "announced_in_advance": spec.announced_in_advance,
            },
        )
        self._wake_dispatcher()

        yield self.env.timeout(spec.duration_min)

        self._active_disruptions.pop(spec.disruption_id, None)
        if spec.disruption_type == DisruptionType.RUNWAY_CLOSURE:
            for rid in spec.target_resource_ids:
                self.runways.set_closure(rid, spec.disruption_id, active=False)
        elif spec.disruption_type == DisruptionType.RUNWAY_CAPACITY_REDUCTION:
            for rid in spec.target_resource_ids:
                self.runways.set_headway_multiplier(rid, spec.disruption_id, None)
        elif spec.disruption_type == DisruptionType.STAND_CLOSURE:
            for sid in spec.target_resource_ids:
                self.stands.set_closure(sid, spec.disruption_id, active=False)

        self.event_log.emit(
            sim_time_min=float(self.env.now),
            event_type=EventType.DISRUPTION_END,
            resource_id=",".join(spec.target_resource_ids),
            duration_min=spec.duration_min,
            metadata={
                "disruption_id": spec.disruption_id,
                "disruption_type": spec.disruption_type.value,
            },
        )
        self._wake_dispatcher()

    def _runway_dispatcher(self) -> simpy.events.Event:
        """Central multi-flight runway dispatcher using identical OnlineStateSnapshot."""
        while self._active_flights_remaining > 0 or self._pending_runway_reqs:
            if not self._pending_runway_reqs:
                ev = self._dispatch_wakeup
                yield ev
                self._dispatch_wakeup = self.env.event()
                continue

            # Zero-time yield so all requests arriving at the same simulation timestamp
            # enter _pending_runway_reqs before the policy chooses among them.
            yield self.env.timeout(0.0)
            now = float(self.env.now)

            eligible: list[QueuedRequest] = []
            for req in self._pending_runway_reqs.values():
                if self.runways.available_runway_ids(now, req.direction):
                    eligible.append(req)

            if not eligible:
                # Record first-seen blocker reason for waiting requests (closure vs. busy).
                for req in self._pending_runway_reqs.values():
                    if req.flight_id not in self._runway_blockers:
                        res = self.runways.earliest_slot(now, req.direction, req.aircraft_class)
                        if res is None:
                            closure_id = self.runways.any_closed_for(req.direction)
                            self._runway_blockers[req.flight_id] = (
                                closure_id,
                                WaitReason.RUNWAY_CLOSED,
                            )
                        elif res.blocking_flight_id is not None:
                            self._runway_blockers[req.flight_id] = (
                                res.blocking_flight_id,
                                WaitReason.RUNWAY_BUSY,
                            )

                next_busy = self.runways.next_open_busy_time(now)
                wait_ev = self._dispatch_wakeup
                if next_busy is not None:
                    timeout_ev = self.env.timeout(max(0.0, next_busy - now))
                    yield simpy.AnyOf(self.env, [wait_ev, timeout_ev])
                else:
                    yield wait_ev
                self._dispatch_wakeup = self.env.event()
                continue

            eligible_tuple = tuple(
                sorted(
                    eligible,
                    key=lambda r: (r.request_time_min, r.scheduled_time_min, r.flight_id),
                )
            )
            snapshot = self._snapshot(now)
            chosen = self.policy.select_runway_request(snapshot, eligible_tuple)
            if chosen.flight_id not in self._pending_runway_reqs:
                raise RuntimeError(f"Policy selected unknown flight_id: {chosen.flight_id}")

            res = self.runways.earliest_slot(now, chosen.direction, chosen.aircraft_class)
            if res is None or res.start_time_min > now + 1e-9:
                raise RuntimeError(
                    f"Runway dispatcher selected {chosen.flight_id} without an open runway."
                )

            blocker_info = self._runway_blockers.pop(chosen.flight_id, None)
            effective_blocker = blocker_info[0] if blocker_info else res.blocking_flight_id
            effective_reason = blocker_info[1] if blocker_info else WaitReason.RUNWAY_BUSY

            self.runways.commit(res, chosen.flight_id, chosen.direction, chosen.aircraft_class)
            self._pending_runway_reqs.pop(chosen.flight_id)
            grant_ev = self._runway_grant_events.pop(chosen.flight_id)
            wait_min = max(0.0, now - chosen.request_time_min)

            self.event_log.emit(
                sim_time_min=now,
                event_type=EventType.RUNWAY_SLOT_ASSIGNED,
                flight_id=chosen.flight_id,
                tail_id=chosen.tail_id,
                resource_id=res.runway_id,
                scheduled_time_min=chosen.scheduled_time_min,
                wait_duration_min=wait_min,
                wait_reason=effective_reason if wait_min > 0.0 else WaitReason.NONE,
                blocking_entity_id=effective_blocker if wait_min > 0.0 else None,
                metadata={
                    "policy": self.policy.name,
                    "queue_size": len(eligible_tuple),
                },
            )
            grant_ev.succeed(
                (
                    RunwayReservation(
                        runway_id=res.runway_id,
                        start_time_min=now,
                        complete_time_min=now + res.rot_min,
                        rot_min=res.rot_min,
                        blocking_flight_id=effective_blocker if wait_min > 0.0 else None,
                        blocked_by_closure=(effective_reason == WaitReason.RUNWAY_CLOSED),
                    ),
                    effective_reason if wait_min > 0.0 else WaitReason.NONE,
                )
            )

    def _request_runway_slot(self, req: QueuedRequest) -> simpy.Event:
        grant_ev = self.env.event()
        self._pending_runway_reqs[req.flight_id] = req
        self._runway_grant_events[req.flight_id] = grant_ev
        self._wake_dispatcher()
        return grant_ev

    def _run_task(
        self,
        arrival: FlightLegRecord,
        task_name: TurnaroundTaskName,
        expedited_factor: float,
    ) -> simpy.Event:
        def _proc() -> simpy.events.Event:
            spec = self.scenario.turnaround.tasks[task_name]
            req_time = float(self.env.now)
            self.event_log.emit(
                sim_time_min=req_time,
                event_type=EventType.TASK_REQUESTED,
                flight_id=arrival.flight_id,
                tail_id=arrival.tail_id,
                task_name=task_name.value,
                metadata={"crew_units": spec.crew_units},
            )

            holder_id = f"{arrival.flight_id}::{task_name.value}"
            blocker: str | None = None
            while not self.crews.try_acquire(holder_id, spec.crew_units):
                if blocker is None:
                    blocker = self.crews.likely_blocker()
                yield self.crews.wait_for_change()

            start_time = float(self.env.now)
            wait_min = max(0.0, start_time - req_time)
            disruption_mult = self._active_turnaround_multiplier(task_name)
            base_dur = self.rng.sample_task_duration(
                tail_id=arrival.tail_id,
                flight_id=arrival.flight_id,
                task_name=task_name,
                spec=spec,
                aircraft_class=arrival.aircraft_class,
                wide_body_scale=self.scenario.turnaround.wide_body_scale,
                expedited_factor=expedited_factor,
            )
            dur = base_dur * disruption_mult
            self.event_log.emit(
                sim_time_min=start_time,
                event_type=EventType.TASK_START,
                flight_id=arrival.flight_id,
                tail_id=arrival.tail_id,
                resource_id="CREW_POOL" if spec.crew_units > 0 else None,
                task_name=task_name.value,
                wait_duration_min=wait_min,
                wait_reason=WaitReason.CREW_BUSY if wait_min > 0.0 else WaitReason.NONE,
                blocking_entity_id=blocker if wait_min > 0.0 else None,
                metadata={"disruption_multiplier": disruption_mult},
            )
            yield self.env.timeout(dur)
            self.crews.release(holder_id, spec.crew_units)
            self.event_log.emit(
                sim_time_min=float(self.env.now),
                event_type=EventType.TASK_COMPLETE,
                flight_id=arrival.flight_id,
                tail_id=arrival.tail_id,
                resource_id="CREW_POOL" if spec.crew_units > 0 else None,
                task_name=task_name.value,
                duration_min=dur,
                metadata={"base_duration_min": base_dur, "disruption_multiplier": disruption_mult},
            )

        return self.env.process(_proc())

    def _run_arrival_and_turnaround(self, arrival: FlightLegRecord) -> simpy.events.Event:
        jitter = self.rng.sample_arrival_jitter(
            tail_id=arrival.tail_id,
            flight_id=arrival.flight_id,
            sigma_min=self.arrival_jitter_sigma_min,
        )
        approach_time = max(
            self.scenario.horizon_start_min,
            arrival.scheduled_time_min + arrival.initial_inbound_delay_min + jitter,
        )
        if approach_time > self.env.now:
            yield self.env.timeout(approach_time - self.env.now)

        # Curfew check before entering approach queue.
        inbound_delay = max(0.0, float(self.env.now) - arrival.scheduled_time_min)
        if (
            self.scenario.curfew_max_delay_min is not None
            and inbound_delay > self.scenario.curfew_max_delay_min
        ):
            self.event_log.emit(
                sim_time_min=float(self.env.now),
                event_type=EventType.FLIGHT_DIVERTED,
                flight_id=arrival.flight_id,
                tail_id=arrival.tail_id,
                scheduled_time_min=arrival.scheduled_time_min,
                wait_duration_min=inbound_delay,
                wait_reason=WaitReason.CURFEW_TIMEOUT,
            )
            self._active_flights_remaining -= 1
            if arrival.linked_flight_id is not None:
                dep = self.flights_by_id[arrival.linked_flight_id]
                self.event_log.emit(
                    sim_time_min=float(self.env.now),
                    event_type=EventType.FLIGHT_CANCELLED,
                    flight_id=dep.flight_id,
                    tail_id=dep.tail_id,
                    scheduled_time_min=dep.scheduled_time_min,
                    wait_reason=WaitReason.INBOUND_LATE,
                    blocking_entity_id=arrival.flight_id,
                )
                self._active_flights_remaining -= 1
            self._wake_dispatcher()
            return

        req_time = float(self.env.now)
        self.event_log.emit(
            sim_time_min=req_time,
            event_type=EventType.APPROACH_READY,
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            scheduled_time_min=arrival.scheduled_time_min,
            wait_duration_min=max(0.0, req_time - arrival.scheduled_time_min),
            wait_reason=(
                WaitReason.INBOUND_LATE
                if req_time > arrival.scheduled_time_min
                else WaitReason.NONE
            ),
        )

        # Enter central multi-flight runway dispatch queue.
        rwy_req = QueuedRequest(
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            direction=Direction.ARRIVAL,
            aircraft_class=arrival.aircraft_class,
            priority_class=arrival.priority_class,
            request_time_min=req_time,
            scheduled_time_min=arrival.scheduled_time_min,
        )
        res, wait_reason = yield self._request_runway_slot(rwy_req)
        wait_rwy = max(0.0, float(self.env.now) - req_time)

        self.event_log.emit(
            sim_time_min=float(self.env.now),
            event_type=EventType.LANDING_START,
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            resource_id=res.runway_id,
            scheduled_time_min=arrival.scheduled_time_min,
            wait_duration_min=wait_rwy,
            wait_reason=wait_reason if wait_rwy > 0.0 else WaitReason.NONE,
            blocking_entity_id=res.blocking_flight_id if wait_rwy > 0.0 else None,
        )
        yield self.env.timeout(res.rot_min)
        self.event_log.emit(
            sim_time_min=float(self.env.now),
            event_type=EventType.LANDING_COMPLETE,
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            resource_id=res.runway_id,
            scheduled_time_min=arrival.scheduled_time_min,
            duration_min=res.rot_min,
        )
        self._active_flights_remaining -= 1

        # Apron hold buffer: runway is now free before requesting stand.
        stand_req_time = float(self.env.now)
        stand_id = self.stands.acquire_immediate(arrival.flight_id, arrival.aircraft_class)
        stand_blocker: str | None = None
        stand_wait_reason = WaitReason.NONE
        if stand_id is None:
            stand_blocker, closed_only = self.stands.likely_blocker(arrival.aircraft_class)
            stand_wait_reason = WaitReason.STAND_CLOSED if closed_only else WaitReason.STAND_BUSY
            self.event_log.emit(
                sim_time_min=stand_req_time,
                event_type=EventType.STAND_HOLD_START,
                flight_id=arrival.flight_id,
                tail_id=arrival.tail_id,
                wait_reason=stand_wait_reason,
                blocking_entity_id=stand_blocker,
            )
            stand_req = QueuedRequest(
                flight_id=arrival.flight_id,
                tail_id=arrival.tail_id,
                direction=Direction.ARRIVAL,
                aircraft_class=arrival.aircraft_class,
                priority_class=arrival.priority_class,
                request_time_min=stand_req_time,
                scheduled_time_min=arrival.scheduled_time_min,
            )
            self._pending_stand_reqs[arrival.flight_id] = stand_req
            while stand_id is None:
                yield self.stands.wait_for_change()
                stand_id = self.stands.acquire_immediate(
                    arrival.flight_id, arrival.aircraft_class
                )
            self._pending_stand_reqs.pop(arrival.flight_id, None)

        stand_wait = max(0.0, float(self.env.now) - stand_req_time)
        self.event_log.emit(
            sim_time_min=float(self.env.now),
            event_type=EventType.STAND_ASSIGNED,
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            resource_id=stand_id,
            wait_duration_min=stand_wait,
            wait_reason=stand_wait_reason if stand_wait > 0.0 else WaitReason.NONE,
            blocking_entity_id=stand_blocker if stand_wait > 0.0 else None,
        )

        # Turnaround DAG (D5): Deboard -> Parallel {Clean, Fuel, Bag, Cater} -> Board -> Pushback.
        turn_start = float(self.env.now)
        expedited = 1.0
        linked_dep: FlightLegRecord | None = (
            self.flights_by_id[arrival.linked_flight_id]
            if arrival.linked_flight_id is not None
            else None
        )
        if linked_dep is not None:
            slack = linked_dep.scheduled_time_min - turn_start
            if slack < self.scenario.turnaround.slack_trigger_min:
                expedited = self.scenario.turnaround.expedited_factor

        self.event_log.emit(
            sim_time_min=turn_start,
            event_type=EventType.TURNAROUND_START,
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            resource_id=stand_id,
            metadata={"expedited_factor": expedited},
        )

        yield self._run_task(arrival, TurnaroundTaskName.DEBOARD, expedited)
        parallel_procs = [
            self._run_task(arrival, t_name, expedited) for t_name in PARALLEL_GROUND_TASKS
        ]
        yield simpy.AllOf(self.env, parallel_procs)
        yield self._run_task(arrival, TurnaroundTaskName.BOARDING, expedited)
        yield self._run_task(arrival, TurnaroundTaskName.PUSHBACK, expedited)

        turn_end = float(self.env.now)
        self.event_log.emit(
            sim_time_min=turn_end,
            event_type=EventType.TURNAROUND_COMPLETE,
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            resource_id=stand_id,
            duration_min=max(0.0, turn_end - turn_start),
        )
        self.event_log.emit(
            sim_time_min=turn_end,
            event_type=EventType.PUSHBACK_READY,
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            resource_id=stand_id,
        )

        # Release stand immediately before departure queue buffer (prevents circular deadlock).
        self.stands.release(stand_id, arrival.flight_id)
        self.event_log.emit(
            sim_time_min=turn_end,
            event_type=EventType.STAND_RELEASED,
            flight_id=arrival.flight_id,
            tail_id=arrival.tail_id,
            resource_id=stand_id,
        )

        if linked_dep is not None:
            yield from self._run_departure(
                linked_dep,
                ready_time_min=turn_end,
                inbound_blocker=arrival.flight_id,
            )

    def _run_departure(
        self,
        dep: FlightLegRecord,
        ready_time_min: float,
        inbound_blocker: str | None = None,
    ) -> simpy.events.Event:
        target_start = max(ready_time_min, dep.scheduled_time_min)
        if target_start > self.env.now:
            yield self.env.timeout(target_start - self.env.now)

        req_time = float(self.env.now)
        late_from_inbound = max(0.0, req_time - dep.scheduled_time_min)
        self.event_log.emit(
            sim_time_min=req_time,
            event_type=EventType.DEPARTURE_REQUESTED,
            flight_id=dep.flight_id,
            tail_id=dep.tail_id,
            scheduled_time_min=dep.scheduled_time_min,
            wait_duration_min=late_from_inbound,
            wait_reason=(
                WaitReason.INBOUND_LATE
                if late_from_inbound > 0.0 and inbound_blocker is not None
                else WaitReason.NONE
            ),
            blocking_entity_id=inbound_blocker if late_from_inbound > 0.0 else None,
        )

        rwy_req = QueuedRequest(
            flight_id=dep.flight_id,
            tail_id=dep.tail_id,
            direction=Direction.DEPARTURE,
            aircraft_class=dep.aircraft_class,
            priority_class=dep.priority_class,
            request_time_min=req_time,
            scheduled_time_min=dep.scheduled_time_min,
        )
        res, wait_reason = yield self._request_runway_slot(rwy_req)
        wait_rwy = max(0.0, float(self.env.now) - req_time)

        self.event_log.emit(
            sim_time_min=float(self.env.now),
            event_type=EventType.DEPARTURE_START,
            flight_id=dep.flight_id,
            tail_id=dep.tail_id,
            resource_id=res.runway_id,
            scheduled_time_min=dep.scheduled_time_min,
            wait_duration_min=wait_rwy,
            wait_reason=wait_reason if wait_rwy > 0.0 else WaitReason.NONE,
            blocking_entity_id=res.blocking_flight_id if wait_rwy > 0.0 else None,
        )
        yield self.env.timeout(res.rot_min)
        self.event_log.emit(
            sim_time_min=float(self.env.now),
            event_type=EventType.DEPARTURE_COMPLETE,
            flight_id=dep.flight_id,
            tail_id=dep.tail_id,
            resource_id=res.runway_id,
            scheduled_time_min=dep.scheduled_time_min,
            duration_min=res.rot_min,
        )
        self._active_flights_remaining -= 1
        self._wake_dispatcher()

    def run(self) -> SimulationResult:
        # Start central multi-flight runway dispatcher.
        self.env.process(self._runway_dispatcher())

        # Start disruption injectors.
        for d in sorted(
            self.scenario.disruptions,
            key=lambda x: (x.start_time_min, x.disruption_id),
        ):
            self.env.process(self._run_disruption(d))

        linked_dep_ids = {
            f.linked_flight_id
            for f in self.scenario.flights
            if f.direction == Direction.ARRIVAL and f.linked_flight_id is not None
        }

        for f in sorted(self.scenario.flights, key=lambda x: (x.scheduled_time_min, x.flight_id)):
            if f.direction == Direction.ARRIVAL:
                self.env.process(self._run_arrival_and_turnaround(f))
            elif f.flight_id not in linked_dep_ids:
                self.env.process(self._run_departure(f, ready_time_min=f.scheduled_time_min))

        self.env.run(until=self.scenario.cooldown_end_min)
        self.crews.finalize()

        runway_busy = {r_id: st.total_busy_min for r_id, st in self.runways.states.items()}
        stand_busy = {s_id: st.total_busy_min for s_id, st in self.stands.states.items()}

        run_prov = RunProvenance(
            run_id=self.run_id,
            scenario_id=self.scenario.scenario_id,
            scenario_hash=self.scenario.canonical_hash(),
            policy_name=self.policy.name,
            lookahead_horizon_min=self.policy.lookahead_horizon_min,
            seed=self.seed,
            code_version=self.code_version,
            created_at_utc=datetime.now(UTC).isoformat(),
            provenance_counts=_count_provenance(self.scenario),
        )
        return SimulationResult(
            run_provenance=run_prov,
            event_log=self.event_log,
            runway_busy_min=runway_busy,
            stand_busy_min=stand_busy,
            crew_busy_crew_min=self.crews.total_busy_crew_min,
            sim_end_time_min=float(self.env.now),
        )


def run_simulation(
    scenario: ScenarioConfig,
    policy: AllocationPolicy | None = None,
    seed: int | None = None,
    run_id: str | None = None,
    code_version: str = "dev",
    arrival_jitter_sigma_min: float = 0.0,
) -> SimulationResult:
    """Public headless entry point for CLI and future API execution."""
    active_policy = policy if policy is not None else FCFSPolicy()
    active_seed = scenario.seed if seed is None else int(seed)
    active_run_id = run_id if run_id is not None else f"run-{uuid.uuid4().hex[:12]}"
    sim = AirportDES(
        scenario=scenario,
        policy=active_policy,
        seed=active_seed,
        run_id=active_run_id,
        code_version=code_version,
        arrival_jitter_sigma_min=arrival_jitter_sigma_min,
    )
    return sim.run()
