"""Allocation policy contract enforcing fair online information horizons."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from aeroops_sim.schemas import AircraftClass, Direction, DisruptionType, PriorityClass

_PRIORITY_RANK: dict[PriorityClass, int] = {
    PriorityClass.HIGH: 0,
    PriorityClass.STANDARD: 1,
    PriorityClass.LOW: 2,
}


@dataclass(frozen=True)
class QueuedRequest:
    """Single resource request visible to an online allocation policy."""

    flight_id: str
    tail_id: str
    direction: Direction
    aircraft_class: AircraftClass
    priority_class: PriorityClass
    request_time_min: float
    scheduled_time_min: float


@dataclass(frozen=True)
class ActiveDisruptionView:
    """Information-horizon-safe view of a disruption visible to policies."""

    disruption_id: str
    disruption_type: DisruptionType
    target_resource_ids: tuple[str, ...]
    start_time_min: float
    end_time_min: float | None  # None when end time is not revealed in advance
    severity: float


@dataclass(frozen=True)
class OnlineStateSnapshot:
    """Bounded snapshot passed to policies — excludes unrevealed future outcomes."""

    now_min: float
    lookahead_horizon_min: float
    pending_runway_requests: tuple[QueuedRequest, ...]
    pending_stand_requests: tuple[QueuedRequest, ...]
    active_disruptions: tuple[ActiveDisruptionView, ...] = ()
    available_runway_ids: tuple[str, ...] = ()
    fixed_headway_min: float = 2.0


class AllocationPolicy(ABC):
    """Abstract interface for airport resource-allocation and sequencing policies."""

    name: str
    lookahead_horizon_min: float

    @abstractmethod
    def select_runway_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        """Select the next eligible runway request to serve."""

    @abstractmethod
    def select_stand_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        """Select the next eligible stand request to serve."""


class FCFSPolicy(AllocationPolicy):
    """First Come, First Served baseline with deterministic tie-breaking."""

    name = "FCFS"

    def __init__(self, lookahead_horizon_min: float = 60.0) -> None:
        self.lookahead_horizon_min = lookahead_horizon_min

    @staticmethod
    def _sort_key(req: QueuedRequest) -> tuple[float, float, str]:
        return (req.request_time_min, req.scheduled_time_min, req.flight_id)

    def select_runway_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        del snapshot
        return min(eligible, key=self._sort_key)

    def select_stand_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        del snapshot
        return min(eligible, key=self._sort_key)


class PriorityPolicy(AllocationPolicy):
    """Non-preemptive priority-class ordering (HIGH -> STANDARD -> LOW), FCFS ties."""

    name = "Priority"

    def __init__(self, lookahead_horizon_min: float = 60.0) -> None:
        self.lookahead_horizon_min = lookahead_horizon_min

    @staticmethod
    def _sort_key(req: QueuedRequest) -> tuple[int, float, float, str]:
        return (
            _PRIORITY_RANK[req.priority_class],
            req.request_time_min,
            req.scheduled_time_min,
            req.flight_id,
        )

    def select_runway_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        del snapshot
        return min(eligible, key=self._sort_key)

    def select_stand_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        del snapshot
        return min(eligible, key=self._sort_key)


class EDFPolicy(AllocationPolicy):
    """Earliest Deadline First ordering by scheduled milestone time, FCFS ties."""

    name = "EDF"

    def __init__(self, lookahead_horizon_min: float = 60.0) -> None:
        self.lookahead_horizon_min = lookahead_horizon_min

    @staticmethod
    def _sort_key(req: QueuedRequest) -> tuple[float, float, int, str]:
        return (
            req.scheduled_time_min,
            req.request_time_min,
            _PRIORITY_RANK[req.priority_class],
            req.flight_id,
        )

    def select_runway_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        del snapshot
        return min(eligible, key=self._sort_key)

    def select_stand_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        del snapshot
        return min(eligible, key=self._sort_key)
