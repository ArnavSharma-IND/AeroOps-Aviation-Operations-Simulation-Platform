# AeroOps — Data Schema Specification

**Document Status:** Phase 3 Deliverable (Contract for Pydantic v2 schemas in Phase 4)

---

## 1. Common Provenance Envelope

Every dataset manifest, scenario file, and operational parameter block carries explicit provenance metadata:

```json
{
  "provenance_tag": "REAL_WORLD_DATA | SYNTHETIC_INPUT | MODEL_ASSUMPTION | SIMULATION_OUTPUT | VALIDATED_CONCLUSION",
  "source_ref": "string (e.g., US BTS TranStats 2024-XX extract | SyntheticGenerator v1 | Airbus A320 AC Ch.5)",
  "notes": "string (uncertainty or simplification notes)"
}
```

---

## 2. Core Input Schemas

### 2.1 `AirportConfig`
| Field | Type | Constraints / Notes |
| --- | --- | --- |
| `airport_id` | `str` | Generic archetype identifier (e.g., `SYN-HUB-01`) |
| `runways` | `list[RunwayConfig]` | Length 1–2 (**D4**) |
| `stands` | `list[StandConfig]` | Compatible parking stands/gates |
| `crew_pool_capacity` | `int` | `>= 1`; aggregate ground handling crew pool (**D4**) |
| `separation_mode` | `Literal["FIXED", "WTG_PROXY"]` | Headway model (**D5**) |
| `separation_matrix_min` | `dict[str, float]` | Positive minutes per operation/class pair |
| `provenance` | `Provenance` | Typically `MODEL_ASSUMPTION` |

### 2.2 `RunwayConfig` & `StandConfig`
- `RunwayConfig`: `runway_id: str`, `mode: Literal["MIXED", "ARRIVAL_ONLY", "DEPARTURE_ONLY"]`, `rot_arrival_min: float > 0`, `rot_departure_min: float > 0`.
- `StandConfig`: `stand_id: str`, `allowed_classes: list[Literal["NARROW", "WIDE"]]`, `is_contact_gate: bool`.

### 2.3 `FlightLegRecord`
| Field | Type | Notes |
| --- | --- | --- |
| `flight_id` | `str` | Unique within scenario |
| `tail_id` | `str` | Aircraft registration / synthetic tail ID |
| `direction` | `Literal["ARRIVAL", "DEPARTURE"]` | Relative to modelled hub |
| `origin` / `destination` | `str` | Airport code or synthetic spoke label |
| `aircraft_class` | `Literal["NARROW", "WIDE"]` | Stand compatibility class |
| `priority_class` | `Literal["LOW", "STANDARD", "HIGH"]` | Used by `Priority` policy |
| `scheduled_time_min` | `float` | Minutes from scenario epoch `t = 0` |
| `linked_flight_id` | `str \| None` | Outbound leg paired with inbound leg (same `tail_id`) |
| `initial_inbound_delay_min` | `float >= 0` | Exogenous boundary arrival delay |
| `provenance` | `Provenance` | `REAL_WORLD_DATA` (BTS backbone) or `SYNTHETIC_INPUT` |

### 2.4 `TurnaroundSpec` (D5 DAG)
Defines distribution family, parameters, `[min_min, max_min]` bounds, and crew units required for each of the 7 DAG tasks:
`deboard`, `cleaning`, `refuelling`, `baggage`, `catering`, `boarding`, `pushback`.
Also specifies optional `expedited_factor ∈ (0, 1]` and `slack_trigger_min`.

### 2.5 `DisruptionSpec`
| Field | Type | Notes |
| --- | --- | --- |
| `disruption_id` | `str` | Unique identifier |
| `type` | `Literal["RUNWAY_CAPACITY_REDUCTION", "STAND_CLOSURE", "TURNAROUND_MULTIPLIER"]` | MVP 3 disruption types |
| `target_resource_ids` | `list[str]` | Affected runway(s), stand(s), or `["ALL"]` |
| `start_time_min` | `float >= 0` | Disruption onset |
| `duration_min` | `float > 0` | Disruption duration |
| `severity` | `float > 0` | E.g., capacity factor / multiplier (semantics validated per type) |
| `announced_in_advance` | `bool` | Controls visibility in `OnlineStateSnapshot` (fair horizon rule) |
| `provenance` | `Provenance` | `SYNTHETIC_INPUT` |

---

## 3. Core Output Schemas

### 3.1 `OperationalEvent` (Immutable Event-Sourced Log → Parquet)
`event_id: int`, `run_id: str`, `seed: int`, `sim_time_min: float`, `flight_id: str | None`, `tail_id: str | None`, `event_type: str`, `resource_id: str | None`, `scheduled_time_min: float | None`, `wait_duration_min: float`, `wait_reason: str`, `blocking_entity_id: str | None`.

### 3.2 `RunProvenance` (SQLite Registry + JSON Sidecar)
`run_id: str`, `experiment_id: str | None`, `scenario_id: str`, `scenario_hash: str` (SHA-256 of canonical config), `policy_name: str`, `lookahead_horizon_min: float`, `decision_cadence_min: float`, `seed_tuple: dict[str, int]`, `code_version: str` (Git SHA), `created_at: str` (ISO-8601 UTC), `provenance_counts: dict[str, int]`.

### 3.3 `ReplicationMetrics` (Parquet / SQLite Summary)
- **Bi-objective primary (D6):** `mean_delay_min`, `p95_delay_min`.
- **Secondary:** `median_delay_min`, `max_delay_min`, `total_delay_min`, `primary_delay_share`, `reactionary_delay_share`, `mean_turnaround_min`, `otp_15_ratio`, `runway_utilisation`, `stand_utilisation`, `crew_utilisation`, `cancelled_count`, `diverted_count`.
- **Resilience vector (vs. paired CRN baseline, D6):** `peak_delay_degradation_min`, `time_to_recovery_min`, `integral_delay_loss`, `affected_flight_ratio`, plus explicit `epsilon_min` and `hold_window_min` parameters.
