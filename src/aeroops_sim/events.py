"""Immutable event-sourced operational log for AeroOps."""

from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import BaseModel, ConfigDict, Field


class EventType(StrEnum):
    FLIGHT_SCHEDULED = "FLIGHT_SCHEDULED"
    APPROACH_READY = "APPROACH_READY"
    LANDING_START = "LANDING_START"
    LANDING_COMPLETE = "LANDING_COMPLETE"
    STAND_HOLD_START = "STAND_HOLD_START"
    STAND_ASSIGNED = "STAND_ASSIGNED"
    TURNAROUND_START = "TURNAROUND_START"
    TASK_REQUESTED = "TASK_REQUESTED"
    TASK_START = "TASK_START"
    TASK_COMPLETE = "TASK_COMPLETE"
    TURNAROUND_COMPLETE = "TURNAROUND_COMPLETE"
    PUSHBACK_READY = "PUSHBACK_READY"
    STAND_RELEASED = "STAND_RELEASED"
    DEPARTURE_REQUESTED = "DEPARTURE_REQUESTED"
    DEPARTURE_START = "DEPARTURE_START"
    DEPARTURE_COMPLETE = "DEPARTURE_COMPLETE"
    FLIGHT_DIVERTED = "FLIGHT_DIVERTED"
    FLIGHT_CANCELLED = "FLIGHT_CANCELLED"
    DISRUPTION_START = "DISRUPTION_START"
    DISRUPTION_END = "DISRUPTION_END"
    RUNWAY_SLOT_ASSIGNED = "RUNWAY_SLOT_ASSIGNED"


class WaitReason(StrEnum):
    NONE = "NONE"
    RUNWAY_BUSY = "RUNWAY_BUSY"
    RUNWAY_CLOSED = "RUNWAY_CLOSED"
    STAND_BUSY = "STAND_BUSY"
    STAND_CLOSED = "STAND_CLOSED"
    CREW_BUSY = "CREW_BUSY"
    INBOUND_LATE = "INBOUND_LATE"
    TASK_PREDECESSOR = "TASK_PREDECESSOR"
    CURFEW_TIMEOUT = "CURFEW_TIMEOUT"


class OperationalEvent(BaseModel):
    """Single immutable event record emitted by the DES kernel."""

    model_config = ConfigDict(frozen=True)

    event_id: int = Field(ge=0)
    run_id: str
    seed: int
    sim_time_min: float = Field(ge=0.0)
    flight_id: str | None = None
    tail_id: str | None = None
    event_type: EventType
    resource_id: str | None = None
    scheduled_time_min: float | None = None
    duration_min: float = Field(default=0.0, ge=0.0)
    wait_duration_min: float = Field(default=0.0, ge=0.0)
    wait_reason: WaitReason = WaitReason.NONE
    blocking_entity_id: str | None = None
    task_name: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EventLog:
    """Append-only operational event log — single source of truth for analytics."""

    def __init__(self, run_id: str, seed: int) -> None:
        self.run_id = run_id
        self.seed = seed
        self._events: list[OperationalEvent] = []
        self._next_id = 0

    def emit(
        self,
        *,
        sim_time_min: float,
        event_type: EventType,
        flight_id: str | None = None,
        tail_id: str | None = None,
        resource_id: str | None = None,
        scheduled_time_min: float | None = None,
        duration_min: float = 0.0,
        wait_duration_min: float = 0.0,
        wait_reason: WaitReason = WaitReason.NONE,
        blocking_entity_id: str | None = None,
        task_name: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> OperationalEvent:
        if sim_time_min < 0.0:
            raise ValueError(f"sim_time_min must be >= 0, got {sim_time_min}")
        if duration_min < 0.0:
            raise ValueError(f"duration_min must be >= 0, got {duration_min}")
        if wait_duration_min < 0.0:
            raise ValueError(f"wait_duration_min must be >= 0, got {wait_duration_min}")

        event = OperationalEvent(
            event_id=self._next_id,
            run_id=self.run_id,
            seed=self.seed,
            sim_time_min=float(sim_time_min),
            flight_id=flight_id,
            tail_id=tail_id,
            event_type=event_type,
            resource_id=resource_id,
            scheduled_time_min=scheduled_time_min,
            duration_min=float(duration_min),
            wait_duration_min=float(wait_duration_min),
            wait_reason=wait_reason,
            blocking_entity_id=blocking_entity_id,
            task_name=task_name,
            metadata=metadata or {},
        )
        self._events.append(event)
        self._next_id += 1
        return event

    @property
    def events(self) -> tuple[OperationalEvent, ...]:
        return tuple(self._events)

    def __len__(self) -> int:
        return len(self._events)

    def to_dataframe(self) -> pd.DataFrame:
        rows = []
        for e in self._events:
            d = e.model_dump(mode="json")
            d["metadata_json"] = json.dumps(d.pop("metadata"), sort_keys=True)
            rows.append(d)
        return pd.DataFrame(rows)

    def to_parquet(self, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        table = pa.Table.from_pandas(self.to_dataframe(), preserve_index=False)
        pq.write_table(table, out)
        return out

    def to_json(self, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = [e.model_dump(mode="json") for e in self._events]
        out.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return out
