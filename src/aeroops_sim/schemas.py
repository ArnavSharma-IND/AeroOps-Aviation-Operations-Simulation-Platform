"""Pydantic v2 schemas and 5-tier provenance taxonomy for AeroOps."""

from __future__ import annotations

import hashlib
import json
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProvenanceTag(StrEnum):
    """Mandatory epistemic provenance classification."""

    REAL_WORLD_DATA = "REAL_WORLD_DATA"
    SYNTHETIC_INPUT = "SYNTHETIC_INPUT"
    MODEL_ASSUMPTION = "MODEL_ASSUMPTION"
    SIMULATION_OUTPUT = "SIMULATION_OUTPUT"
    VALIDATED_CONCLUSION = "VALIDATED_CONCLUSION"


class Provenance(BaseModel):
    """Provenance metadata attached to parameters, scenarios, and outputs."""

    model_config = ConfigDict(frozen=True)

    provenance_tag: ProvenanceTag
    source_ref: str = Field(min_length=1)
    notes: str = ""


class AircraftClass(StrEnum):
    NARROW = "NARROW"
    WIDE = "WIDE"


class PriorityClass(StrEnum):
    LOW = "LOW"
    STANDARD = "STANDARD"
    HIGH = "HIGH"


class Direction(StrEnum):
    ARRIVAL = "ARRIVAL"
    DEPARTURE = "DEPARTURE"


class RunwayMode(StrEnum):
    MIXED = "MIXED"
    ARRIVAL_ONLY = "ARRIVAL_ONLY"
    DEPARTURE_ONLY = "DEPARTURE_ONLY"


class SeparationMode(StrEnum):
    FIXED = "FIXED"
    WTG_PROXY = "WTG_PROXY"


class TurnaroundTaskName(StrEnum):
    DEBOARD = "deboard"
    CLEANING = "cleaning"
    REFUELLING = "refuelling"
    BAGGAGE = "baggage"
    CATERING = "catering"
    BOARDING = "boarding"
    PUSHBACK = "pushback"


PARALLEL_GROUND_TASKS: tuple[TurnaroundTaskName, ...] = (
    TurnaroundTaskName.CLEANING,
    TurnaroundTaskName.REFUELLING,
    TurnaroundTaskName.BAGGAGE,
    TurnaroundTaskName.CATERING,
)

TURNAROUND_PREDECESSORS: dict[TurnaroundTaskName, tuple[TurnaroundTaskName, ...]] = {
    TurnaroundTaskName.DEBOARD: (),
    TurnaroundTaskName.CLEANING: (TurnaroundTaskName.DEBOARD,),
    TurnaroundTaskName.REFUELLING: (TurnaroundTaskName.DEBOARD,),
    TurnaroundTaskName.BAGGAGE: (TurnaroundTaskName.DEBOARD,),
    TurnaroundTaskName.CATERING: (TurnaroundTaskName.DEBOARD,),
    TurnaroundTaskName.BOARDING: PARALLEL_GROUND_TASKS,
    TurnaroundTaskName.PUSHBACK: (TurnaroundTaskName.BOARDING,),
}


class RunwayConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    runway_id: str = Field(min_length=1)
    mode: RunwayMode = RunwayMode.MIXED
    rot_arrival_min: float = Field(default=1.0, gt=0.0)
    rot_departure_min: float = Field(default=0.9, gt=0.0)


class StandConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    stand_id: str = Field(min_length=1)
    allowed_classes: tuple[AircraftClass, ...] = (AircraftClass.NARROW, AircraftClass.WIDE)
    is_contact_gate: bool = True

    @model_validator(mode="after")
    def _non_empty_classes(self) -> StandConfig:
        if not self.allowed_classes:
            raise ValueError(f"Stand {self.stand_id} must allow at least one aircraft class.")
        return self


class AirportConfig(BaseModel):
    """Parameterised generic single-hub airport archetype (D1, D4)."""

    model_config = ConfigDict(frozen=True)

    airport_id: str = Field(min_length=1)
    runways: tuple[RunwayConfig, ...] = Field(min_length=1, max_length=2)
    stands: tuple[StandConfig, ...] = Field(min_length=1)
    crew_pool_capacity: int = Field(ge=1)
    separation_mode: SeparationMode = SeparationMode.FIXED
    fixed_headway_min: float = Field(default=2.0, gt=0.0)
    separation_matrix_min: dict[str, float] = Field(default_factory=dict)
    provenance: Provenance = Field(
        default_factory=lambda: Provenance(
            provenance_tag=ProvenanceTag.MODEL_ASSUMPTION,
            source_ref="AeroOps Phase 3 Parameter Calibration Report",
            notes="Generic single-hub archetype; not a named real-world airport.",
        )
    )

    @model_validator(mode="after")
    def _validate_unique_ids_and_matrix(self) -> AirportConfig:
        rwy_ids = [r.runway_id for r in self.runways]
        if len(rwy_ids) != len(set(rwy_ids)):
            raise ValueError("Runway IDs must be unique.")
        stand_ids = [s.stand_id for s in self.stands]
        if len(stand_ids) != len(set(stand_ids)):
            raise ValueError("Stand IDs must be unique.")
        for key, val in self.separation_matrix_min.items():
            if val <= 0.0:
                raise ValueError(f"Separation matrix entry {key!r} must be > 0, got {val}.")
        return self

    def separation_between(
        self,
        prev_class: AircraftClass,
        prev_op: Direction,
        next_class: AircraftClass,
        next_op: Direction,
    ) -> float:
        """Return minimum separation headway in minutes between consecutive runway operations."""
        if self.separation_mode == SeparationMode.FIXED:
            return self.fixed_headway_min
        key_full = f"{prev_class.value}_{prev_op.value}_TO_{next_class.value}_{next_op.value}"
        if key_full in self.separation_matrix_min:
            return self.separation_matrix_min[key_full]
        key_class = f"{prev_class.value}_TO_{next_class.value}"
        if key_class in self.separation_matrix_min:
            return self.separation_matrix_min[key_class]
        return self.fixed_headway_min


class TaskDurationSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    distribution: Literal["CONSTANT", "TRIANGULAR", "LOGNORMAL"]
    params: dict[str, float]
    min_duration_min: float = Field(ge=0.0)
    max_duration_min: float = Field(gt=0.0)
    crew_units: int = Field(default=1, ge=0)

    @model_validator(mode="after")
    def _validate_bounds_and_params(self) -> TaskDurationSpec:
        if self.max_duration_min < self.min_duration_min:
            raise ValueError("max_duration_min must be >= min_duration_min.")
        if self.distribution == "CONSTANT":
            if "value" not in self.params or self.params["value"] < 0.0:
                raise ValueError("CONSTANT distribution requires non-negative 'value'.")
        elif self.distribution == "TRIANGULAR":
            for req in ("left", "mode", "right"):
                if req not in self.params:
                    raise ValueError(f"TRIANGULAR distribution requires '{req}'.")
            if not (self.params["left"] <= self.params["mode"] <= self.params["right"]):
                raise ValueError("TRIANGULAR requires left <= mode <= right.")
        elif self.distribution == "LOGNORMAL":
            for req in ("mean", "sigma"):
                if req not in self.params:
                    raise ValueError(f"LOGNORMAL distribution requires '{req}'.")
            if self.params["sigma"] < 0.0:
                raise ValueError("LOGNORMAL sigma must be >= 0.")
        return self


class TurnaroundSpec(BaseModel):
    """D5 simplified turnaround DAG specification."""

    model_config = ConfigDict(frozen=True)

    tasks: dict[TurnaroundTaskName, TaskDurationSpec]
    wide_body_scale: float = Field(default=1.6, gt=0.0)
    expedited_factor: float = Field(default=1.0, gt=0.0, le=1.0)
    slack_trigger_min: float = Field(default=0.0, ge=0.0)
    provenance: Provenance = Field(
        default_factory=lambda: Provenance(
            provenance_tag=ProvenanceTag.MODEL_ASSUMPTION,
            source_ref="Airbus A320 AC Ch.5 guided / Phase 3 Calibration Report",
            notes="Simplified research DAG; not certified airline operating procedures.",
        )
    )

    @model_validator(mode="after")
    def _validate_all_tasks_present(self) -> TurnaroundSpec:
        expected = set(TurnaroundTaskName)
        actual = set(self.tasks.keys())
        if actual != expected:
            missing = sorted(t.value for t in expected - actual)
            raise ValueError(f"TurnaroundSpec missing tasks: {missing}")
        return self


class FlightLegRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    flight_id: str = Field(min_length=1)
    tail_id: str = Field(min_length=1)
    direction: Direction
    origin: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    aircraft_class: AircraftClass = AircraftClass.NARROW
    priority_class: PriorityClass = PriorityClass.STANDARD
    scheduled_time_min: float = Field(ge=0.0)
    linked_flight_id: str | None = None
    initial_inbound_delay_min: float = Field(default=0.0, ge=0.0)
    provenance: Provenance = Field(
        default_factory=lambda: Provenance(
            provenance_tag=ProvenanceTag.SYNTHETIC_INPUT,
            source_ref="AeroOps synthetic fixture generator",
        )
    )


class DisruptionType(StrEnum):
    """MVP disruption categories (Phase 5)."""

    RUNWAY_CLOSURE = "RUNWAY_CLOSURE"
    RUNWAY_CAPACITY_REDUCTION = "RUNWAY_CAPACITY_REDUCTION"
    STAND_CLOSURE = "STAND_CLOSURE"
    TURNAROUND_MULTIPLIER = "TURNAROUND_MULTIPLIER"


class DisruptionSpec(BaseModel):
    """Structured configuration for a controlled operational disruption."""

    model_config = ConfigDict(frozen=True)

    disruption_id: str = Field(min_length=1)
    disruption_type: DisruptionType
    target_resource_ids: tuple[str, ...] = Field(min_length=1)
    start_time_min: float = Field(ge=0.0)
    duration_min: float = Field(gt=0.0)
    severity: float = Field(default=1.0, ge=0.0)
    affected_tasks: tuple[TurnaroundTaskName, ...] | None = None
    announced_in_advance: bool = False
    description: str = ""
    provenance: Provenance = Field(
        default_factory=lambda: Provenance(
            provenance_tag=ProvenanceTag.SYNTHETIC_INPUT,
            source_ref="AeroOps Phase 5 disruption injection spec",
        )
    )

    @property
    def end_time_min(self) -> float:
        return self.start_time_min + self.duration_min

    @model_validator(mode="after")
    def _validate_severity_for_type(self) -> DisruptionSpec:
        if (
            self.disruption_type == DisruptionType.RUNWAY_CAPACITY_REDUCTION
            and self.severity < 1.0
        ):
            raise ValueError(
                "RUNWAY_CAPACITY_REDUCTION severity is a headway multiplier and must be >= 1.0."
            )
        if (
            self.disruption_type == DisruptionType.TURNAROUND_MULTIPLIER
            and self.severity < 1.0
        ):
            raise ValueError("TURNAROUND_MULTIPLIER severity must be >= 1.0.")
        return self


class ScenarioConfig(BaseModel):
    """Complete simulation scenario definition."""

    model_config = ConfigDict(frozen=True)

    scenario_id: str = Field(min_length=1)
    description: str = ""
    airport: AirportConfig
    flights: tuple[FlightLegRecord, ...] = Field(min_length=1)
    turnaround: TurnaroundSpec
    disruptions: tuple[DisruptionSpec, ...] = ()
    horizon_start_min: float = Field(default=0.0, ge=0.0)
    horizon_end_min: float = Field(default=1080.0, gt=0.0)
    cooldown_end_min: float = Field(default=1800.0, gt=0.0)
    curfew_max_delay_min: float | None = Field(default=None, gt=0.0)
    seed: int = 42
    provenance: Provenance = Field(
        default_factory=lambda: Provenance(
            provenance_tag=ProvenanceTag.SYNTHETIC_INPUT,
            source_ref="AeroOps synthetic scenario",
        )
    )

    @model_validator(mode="after")
    def _validate_scenario(self) -> ScenarioConfig:
        if self.cooldown_end_min < self.horizon_end_min:
            raise ValueError("cooldown_end_min must be >= horizon_end_min.")
        if self.horizon_end_min <= self.horizon_start_min:
            raise ValueError("horizon_end_min must be > horizon_start_min.")

        by_id: dict[str, FlightLegRecord] = {}
        for f in self.flights:
            if f.flight_id in by_id:
                raise ValueError(f"Duplicate flight_id: {f.flight_id}")
            by_id[f.flight_id] = f

        for f in self.flights:
            if f.linked_flight_id is not None:
                if f.linked_flight_id not in by_id:
                    raise ValueError(
                        f"Flight {f.flight_id} links to unknown flight {f.linked_flight_id}."
                    )
                linked = by_id[f.linked_flight_id]
                if f.direction == Direction.ARRIVAL and linked.direction != Direction.DEPARTURE:
                    raise ValueError(
                        f"Arrival {f.flight_id} must link to a DEPARTURE, got {linked.direction}."
                    )
                if f.tail_id != linked.tail_id:
                    raise ValueError(
                        f"Linked flights {f.flight_id} and {linked.flight_id} "
                        "must share tail_id."
                    )
                if (
                    f.direction == Direction.ARRIVAL
                    and linked.scheduled_time_min < f.scheduled_time_min
                ):
                    raise ValueError(
                        f"Departure {linked.flight_id} scheduled before arrival {f.flight_id}."
                    )
        return self

    def canonical_hash(self) -> str:
        """Return deterministic SHA-256 hash of canonical JSON representation."""
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class RunProvenance(BaseModel):
    model_config = ConfigDict(frozen=True)

    run_id: str
    scenario_id: str
    scenario_hash: str
    policy_name: str
    lookahead_horizon_min: float
    seed: int
    code_version: str
    created_at_utc: str
    provenance_counts: dict[str, int]
    output_tag: ProvenanceTag = ProvenanceTag.SIMULATION_OUTPUT


class ReplicationMetrics(BaseModel):
    """Bi-objective primary KPIs (D6) and secondary operational diagnostics."""

    model_config = ConfigDict(frozen=True)

    # Bi-objective principal metrics (D6)
    mean_delay_min: float
    p95_delay_min: float

    # Secondary diagnostics
    mean_arrival_delay_min: float
    mean_departure_delay_min: float
    median_delay_min: float
    max_delay_min: float
    total_delay_min: float
    primary_delay_min: float
    reactionary_delay_min: float
    primary_delay_share: float
    reactionary_delay_share: float
    mean_turnaround_min: float
    otp_15_ratio: float
    runway_utilisation: float
    stand_utilisation: float
    crew_utilisation: float
    total_flights: int
    completed_arrivals: int
    completed_departures: int
    cancelled_count: int
    diverted_count: int
    incomplete_count: int
    output_tag: ProvenanceTag = ProvenanceTag.SIMULATION_OUTPUT
