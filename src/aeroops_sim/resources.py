"""Deterministic SimPy resource pools with disruption support (Phase 5)."""

from __future__ import annotations

from dataclasses import dataclass, field

import simpy

from aeroops_sim.schemas import (
    AircraftClass,
    AirportConfig,
    Direction,
    RunwayConfig,
    RunwayMode,
    StandConfig,
)


@dataclass
class RunwayState:
    config: RunwayConfig
    busy_until: float = 0.0
    last_class: AircraftClass | None = None
    last_op: Direction | None = None
    last_flight_id: str | None = None
    total_busy_min: float = 0.0
    closed_by: dict[str, float] = field(default_factory=dict)
    headway_multipliers: dict[str, float] = field(default_factory=dict)

    @property
    def is_closed(self) -> bool:
        return bool(self.closed_by)

    def current_headway_multiplier(self) -> float:
        if not self.headway_multipliers:
            return 1.0
        return max(self.headway_multipliers.values())

    def closure_blocker(self) -> str | None:
        if not self.closed_by:
            return None
        return sorted(self.closed_by.keys())[0]


@dataclass(frozen=True)
class RunwayReservation:
    runway_id: str
    start_time_min: float
    complete_time_min: float
    rot_min: float
    blocking_flight_id: str | None
    blocked_by_closure: bool = False


class RunwayPool:
    """Tracks runway availability, mode compatibility, ROT, headways, and disruptions."""

    def __init__(self, airport: AirportConfig) -> None:
        self.airport = airport
        self.states: dict[str, RunwayState] = {
            r.runway_id: RunwayState(config=r) for r in airport.runways
        }

    def _compatible(self, state: RunwayState, op: Direction) -> bool:
        mode = state.config.mode
        if mode == RunwayMode.MIXED:
            return True
        if mode == RunwayMode.ARRIVAL_ONLY:
            return op == Direction.ARRIVAL
        return op == Direction.DEPARTURE

    def set_closure(self, runway_id: str, disruption_id: str, active: bool) -> None:
        targets = (
            list(self.states.keys())
            if runway_id == "ALL"
            else ([runway_id] if runway_id in self.states else [])
        )
        for rid in targets:
            if active:
                self.states[rid].closed_by[disruption_id] = 1.0
            else:
                self.states[rid].closed_by.pop(disruption_id, None)

    def set_headway_multiplier(
        self, runway_id: str, disruption_id: str, multiplier: float | None
    ) -> None:
        targets = (
            list(self.states.keys())
            if runway_id == "ALL"
            else ([runway_id] if runway_id in self.states else [])
        )
        for rid in targets:
            if multiplier is None:
                self.states[rid].headway_multipliers.pop(disruption_id, None)
            else:
                self.states[rid].headway_multipliers[disruption_id] = multiplier

    def available_runway_ids(self, now: float, op: Direction | None = None) -> tuple[str, ...]:
        ready: list[str] = []
        for state in self.states.values():
            if state.is_closed:
                continue
            if op is not None and not self._compatible(state, op):
                continue
            if state.busy_until <= now + 1e-9:
                ready.append(state.config.runway_id)
        ready.sort()
        return tuple(ready)

    def next_open_busy_time(self, now: float) -> float | None:
        times = [
            state.busy_until
            for state in self.states.values()
            if not state.is_closed and state.busy_until > now + 1e-9
        ]
        return min(times) if times else None

    def any_closed_for(self, op: Direction) -> str | None:
        for state in self.states.values():
            if self._compatible(state, op) and state.is_closed:
                return state.closure_blocker()
        return None

    def earliest_slot(
        self,
        now: float,
        op: Direction,
        aircraft_class: AircraftClass,
        *,
        allow_closed: bool = False,
    ) -> RunwayReservation | None:
        best: RunwayReservation | None = None
        for state in self.states.values():
            if not self._compatible(state, op):
                continue
            if state.is_closed and not allow_closed:
                continue
            start = max(now, state.busy_until)
            blocker = state.last_flight_id if start > now else None
            rot = (
                state.config.rot_arrival_min
                if op == Direction.ARRIVAL
                else state.config.rot_departure_min
            )
            candidate = RunwayReservation(
                runway_id=state.config.runway_id,
                start_time_min=start,
                complete_time_min=start + rot,
                rot_min=rot,
                blocking_flight_id=blocker,
                blocked_by_closure=False,
            )
            if best is None or (
                candidate.start_time_min,
                candidate.runway_id,
            ) < (
                best.start_time_min,
                best.runway_id,
            ):
                best = candidate
        return best

    def commit(
        self,
        reservation: RunwayReservation,
        flight_id: str,
        op: Direction,
        aircraft_class: AircraftClass,
    ) -> None:
        state = self.states[reservation.runway_id]
        rot = reservation.rot_min
        if state.last_class is not None and state.last_op is not None:
            base_headway = self.airport.separation_between(
                state.last_class,
                state.last_op,
                aircraft_class,
                op,
            )
        else:
            base_headway = self.airport.fixed_headway_min
        min_headway = base_headway * state.current_headway_multiplier()
        next_available = max(
            reservation.complete_time_min,
            reservation.start_time_min + min_headway,
        )
        state.busy_until = max(state.busy_until, next_available)
        state.last_class = aircraft_class
        state.last_op = op
        state.last_flight_id = flight_id
        state.total_busy_min += rot


@dataclass
class StandState:
    config: StandConfig
    occupied_by: str | None = None
    last_released_by: str | None = None
    busy_since: float | None = None
    total_busy_min: float = 0.0
    closed_by: dict[str, bool] = field(default_factory=dict)

    @property
    def is_closed(self) -> bool:
        return bool(self.closed_by)


class StandPool:
    """Tracks compatible parking stands/gates, closures, and wait notifications."""

    def __init__(self, env: simpy.Environment, airport: AirportConfig) -> None:
        self.env = env
        self.states: dict[str, StandState] = {
            s.stand_id: StandState(config=s) for s in airport.stands
        }
        self._wait_events: list[simpy.Event] = []

    def set_closure(self, stand_id: str, disruption_id: str, active: bool) -> None:
        targets = (
            list(self.states.keys())
            if stand_id == "ALL"
            else ([stand_id] if stand_id in self.states else [])
        )
        for sid in targets:
            if active:
                self.states[sid].closed_by[disruption_id] = True
            else:
                self.states[sid].closed_by.pop(disruption_id, None)
        if not active:
            self._notify()

    def _notify(self) -> None:
        pending = self._wait_events
        self._wait_events = []
        for ev in pending:
            if not ev.triggered:
                ev.succeed()

    def acquire_immediate(self, flight_id: str, aircraft_class: AircraftClass) -> str | None:
        # Prefer narrow-only stands for narrow-body aircraft to preserve wide-body flexibility.
        compatible = [
            st
            for st in self.states.values()
            if (
                st.occupied_by is None
                and not st.is_closed
                and aircraft_class in st.config.allowed_classes
            )
        ]
        if not compatible:
            return None
        compatible.sort(key=lambda st: (len(st.config.allowed_classes), st.config.stand_id))
        chosen = compatible[0]
        chosen.occupied_by = flight_id
        chosen.busy_since = float(self.env.now)
        return chosen.config.stand_id

    def likely_blocker(self, aircraft_class: AircraftClass) -> tuple[str | None, bool]:
        """Return (blocking_entity_id, is_closed_only)."""
        occupants = [
            st.occupied_by
            for st in self.states.values()
            if st.occupied_by is not None and aircraft_class in st.config.allowed_classes
        ]
        closed_ids = [
            sorted(st.closed_by.keys())[0]
            for st in self.states.values()
            if st.is_closed and aircraft_class in st.config.allowed_classes
        ]
        if occupants:
            occupants.sort()
            return occupants[0], False
        if closed_ids:
            closed_ids.sort()
            return closed_ids[0], True
        return None, False

    def release(self, stand_id: str, flight_id: str) -> None:
        st = self.states[stand_id]
        if st.occupied_by != flight_id:
            raise RuntimeError(
                f"Stand {stand_id} release mismatch: held by {st.occupied_by}, got {flight_id}."
            )
        if st.busy_since is not None:
            st.total_busy_min += max(0.0, float(self.env.now) - st.busy_since)
        st.occupied_by = None
        st.last_released_by = flight_id
        st.busy_since = None
        self._notify()

    def wait_for_change(self) -> simpy.Event:
        ev = self.env.event()
        self._wait_events.append(ev)
        return ev


class CrewPool:
    """Aggregate ground handling crew pool (D4) with deterministic FIFO waiters."""

    def __init__(self, env: simpy.Environment, capacity: int) -> None:
        self.env = env
        self.capacity = int(capacity)
        self.available = int(capacity)
        self.active_holders: dict[str, int] = {}
        self.total_busy_crew_min = 0.0
        self._last_update = float(env.now)
        self._wait_events: list[simpy.Event] = []

    def _accrue(self) -> None:
        now = float(self.env.now)
        dt = max(0.0, now - self._last_update)
        in_use = self.capacity - self.available
        self.total_busy_crew_min += in_use * dt
        self._last_update = now

    def try_acquire(self, holder_id: str, units: int) -> bool:
        if units == 0:
            return True
        if units > self.capacity:
            raise ValueError(
                f"Task requires {units} crew units but pool capacity is {self.capacity}."
            )
        if self.available >= units:
            self._accrue()
            self.available -= units
            self.active_holders[holder_id] = self.active_holders.get(holder_id, 0) + units
            return True
        return False

    def likely_blocker(self) -> str | None:
        if not self.active_holders:
            return None
        first_key = sorted(self.active_holders.keys())[0]
        return first_key.split("::", 1)[0]

    def release(self, holder_id: str, units: int) -> None:
        if units == 0:
            return
        self._accrue()
        held = self.active_holders.get(holder_id, 0)
        if held < units:
            raise RuntimeError(f"Crew release mismatch for {holder_id}: held {held}, rel {units}.")
        self.available += units
        if held == units:
            del self.active_holders[holder_id]
        else:
            self.active_holders[holder_id] = held - units
        pending = self._wait_events
        self._wait_events = []
        for ev in pending:
            if not ev.triggered:
                ev.succeed()

    def wait_for_change(self) -> simpy.Event:
        ev = self.env.event()
        self._wait_events.append(ev)
        return ev

    def finalize(self) -> None:
        self._accrue()
