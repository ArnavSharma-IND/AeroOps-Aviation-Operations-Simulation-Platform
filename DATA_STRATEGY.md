# AeroOps — Data & Provenance Strategy

**Document Status:** Phase 2 Specification (Hybrid Strategy D2; Validation Target D8)

> [!NOTE]
> No datasets have been downloaded yet. This document defines the approved data architecture, provenance rules, quality checks, and synthetic generation strategy to be executed in Phase 3.

---

## 1. Mandatory Epistemic & Provenance Taxonomy

Every parameter, input file, metric, and research statement in AeroOps **must** carry one of five provenance tags:

| Tag | Definition | Example |
| --- | --- | --- |
| `REAL_WORLD_DATA` | Directly observed value from a cited public dataset (with source, extraction date, and license recorded) | Scheduled departure time or `tail_num` rotation link from US BTS On-Time Performance |
| `SYNTHETIC_INPUT` | Procedurally generated schedule, demand bank, turnaround duration sample, or disruption shock | Parameterised 200-flight wave schedule; synthetic 45-min runway outage |
| `MODEL_ASSUMPTION` | Unobservable operational parameter or structural simplification chosen for modelling | Aggregate ground crew pool count; stand class mapping; runway headway rule |
| `SIMULATION_OUTPUT` | Artifact produced by executing `aeroops_sim` under recorded `(scenario_hash, policy, seed)` | Mean delay, P95 delay, causal propagation DAG, recovery curve |
| `VALIDATED_CONCLUSION` | Finding supported by documented statistical tests across CRN replications (and external data if Level 3 is achieved) | Hypothesis test result from RQ1/RQ2/RQ3 with CI and p-value |

---

## 2. Hybrid Data Strategy (Approved D2)

Because **no single free public dataset** provides complete end-to-end event logs covering ATC runway separation, stand assignments, internal turnaround subtask timestamps, and ground crew rosters, AeroOps uses a **hybrid strategy**:

1. **Empirical Backbone (Proposed): US BTS On-Time Performance (TranStats)**
   - **What it provides:** Flight date, carrier, origin, destination, scheduled/actual departure and arrival times, wheels-off/wheels-on timestamps, aircraft tail numbers (`TAIL_NUM`) for rotation chaining, and coarse delay cause indicators.
   - **What it does NOT provide:** Internal gate/stand IDs, runway assignment/separation logs, ground crew pool rosters, or individual turnaround subtask durations (deboarding, cleaning, refuelling, baggage, catering).
   - **Usage rule:** When extracting a representative single-day schedule and tail-rotation skeleton from BTS for the generic single-hub model (**D1**), every derived schedule field is tagged `REAL_WORLD_DATA`, while *all* unobservable resource capacities, stand mappings, separation rules, and subtask durations remain tagged `MODEL_ASSUMPTION` or `SYNTHETIC_INPUT`.

2. **Secondary Reference Candidates (Optional / Future Phase 3+)**
   - **OpenSky Network (ADS-B):** Potential proxy for arrival/departure inter-arrival spacing or runway throughput checks (subject to regional coverage and data licensing).
   - **EUROCONTROL Public Reports / Performance Reviews:** Potential aggregate reference ranges for Level 2 face-validation sanity checks (no fabricated values; cite exact report and edition when consulted).

3. **Deterministic Synthetic Data Generator**
   - Generates reproducible single-day schedules (120–300 flights) with configurable wave/bank structure (morning/midday/evening banks), turnaround slack distributions, aircraft size mix (`NARROW` / `WIDE`), priority classes, and tail-rotation chains.
   - Enables exact **RQ1** demand-to-capacity sweeps (`ρ ∈ {0.60, 0.75, 0.85, 0.95, 1.05}`) without confounding real-world seasonality or missing records.
   - Generates compact **20–40 flight validation fixtures** for Level 1 unit tests and manual timeline inspection.

---

## 3. Data Quality & Preprocessing Requirements (Phase 3)

Before any real-world BTS extract enters a simulation scenario:

1. **Schema Validation:** Strict Pydantic validation of timestamps, UTC/local timezone normalisation, non-empty identifiers, and positive flight durations.
2. **Rotation Integrity:** Verify tail-number chains satisfy physical ordering (`inbound_scheduled_arrival < outbound_scheduled_departure`); flag and handle overnight boundary flights or missing return legs explicitly (do not silently drop without logging).
3. **Cancellation & Diversion Handling:** Document how cancelled/diverted records in historical BTS files are filtered or flagged so scheduled demand vs. realised operations are never conflated.
4. **Missing Value Policy:** Explicit report of missing counts; zero silent imputation of operational timestamps.
5. **Reproducible Snapshots:** Store raw data extraction metadata (source URL, date range, filter criteria, SHA-256 hash) without committing huge raw dumps directly into Git.

---

## 4. Synthetic Input Schema Overview

Scenario files (JSON/YAML) separate:
- `metadata`: `scenario_id`, `description`, `provenance_summary`, `schema_version`.
- `airport`: runway definitions (count 1–2, mode, headway/separation assumptions), stand/gate definitions (count, size compatibility), aggregate ground crew pool count.
- `schedule`: list of flights with `flight_id`, `tail_id`, `direction`, `aircraft_class`, `priority_class`, `scheduled_time`, `linked_flight_id`, and `provenance_tag`.
- `turnaround_spec`: DAG subtask distribution parameters + `[min, max]` bounds + expedited compression rule.
- `disruptions`: list of disruption descriptors (`type`, `start_time`, `duration`, `severity`, `target_resource`, `announced_in_advance`).
- `experiment_config`: seed list / CRN base seed, warm-up/cool-down windows, look-ahead horizon `H`, decision cadence `Δt`, tolerance `ε`, hold window `τ`.

---

## 5. Validation Strategy & Boundaries (Approved D8)

| Level | Scope | Status Target | Rule |
| --- | --- | --- | --- |
| **Level 1 — Verification** | Code correctness, determinism, DAG precedence, conservation, queueing limits | **Required (MVP)** | Gate for Phase 4 exit |
| **Level 2 — Face / Structural** | Sensitivity monotonicity, congestion nonlinearity, realistic published parameter bounds | **Required (MVP)** | Gate for Phase 5/8 |
| **Level 3 — Empirical** | Statistical comparison of simulated delay distributions against held-out real-world BTS/OpenSky data | **Optional / Deferred** | Must **NOT** be claimed merely because BTS schedules are used as input |

---

## 6. Data Licensing & Ethics Notes

- Only publicly accessible, non-personal, non-proprietary aviation schedule/performance data may be used.
- Verify exact redistribution terms of US BTS TranStats and OpenSky Network before storing or sharing processed extracts publicly.
- Clearly distinguish AeroOps experimental outputs from official airline or airport statistics in every chart, report, and README note.
