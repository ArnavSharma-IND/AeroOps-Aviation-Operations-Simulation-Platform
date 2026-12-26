# AeroOps — Simulation & Experimental Methodology

**Document Status:** Phase 2 Specification (reflects approved decisions D1–D8)

---

## 1. Simulation Paradigm

AeroOps uses **process-based discrete-event simulation (DES)** implemented in Python (`SimPy`). Time advances asynchronously from event to event across a single operating day (**120–300 flights**, plus configurable warm-up and cool-down windows) or a small validation fixture (**20–40 flights**).

DES is selected over continuous time-stepping or analytical steady-state queueing formulas because airport operations involve:
- Non-stationary arrival/departure banks (waves).
- Finite-capacity, mutually exclusive resources with compatibility rules.
- Precedence-constrained parallel turnaround tasks.
- Discrete disruption windows and state-dependent recovery policies.

---

## 2. Entities & Resources (MVP Scope, D4)

### Entities
- **Aircraft (Tail):** Persistent unit linking consecutive inbound and outbound flight legs (`tail_id`). Carries aircraft size class (e.g., `NARROW` / `WIDE` proxy corresponding to stand compatibility).
- **Flight Leg:** Scheduled arrival or departure (`flight_id`, `tail_id`, `origin`, `destination`, `scheduled_time`, `priority_class`, `linked_flight_id`).
- **Turnaround Job:** Composite workflow executed for an aircraft between inbound arrival and outbound departure.

### Resources
1. **Runways (1–2 configurable):** Shared or segregated arrival/departure mode. Subject to configurable inter-operation separation times and temporary capacity reduction/closure disruptions.
2. **Parking Stands / Gates (configurable count & class compatibility):** Occupied from `ON_STAND` until `PUSHBACK_READY` completes. Supports aircraft size-class compatibility (`NARROW` vs. `WIDE` or flexible composite stands).
3. **Aggregate Ground Handling Crew Pool (configurable count):** Shared labour resource supporting turnaround tasks. Dedicated pools for fuel trucks, baggage carts, catering, and maintenance bays are **deferred** past MVP unless experimental evidence justifies disaggregating them (**D4**).

---

## 3. Aircraft Turnaround Precedence DAG (D5)

Every turnaround is modelled as a directed acyclic graph of discrete activities:

```mermaid
flowchart LR
    Deboard["Deboarding"] --> Clean["Cleaning"]
    Deboard --> Fuel["Refuelling"]
    Deboard --> Bag["Baggage Handling"]
    Deboard --> Cater["Catering"]
    Clean --> Board["Boarding"]
    Fuel --> Board
    Bag --> Board
    Cater --> Board
    Board --> Push["Pushback Prep"]
```

- **Parallel execution:** Cleaning, refuelling, baggage handling, and catering execute concurrently once deboarding completes, subject to aggregate ground handling crew pool availability.
- **Durations & bounds:** Each subtask duration is sampled from a configurable parametric distribution (e.g., shifted log-normal or triangular) clipped by explicit `[min_duration, max_duration]` bounds to avoid physically implausible samples. All default parameters are tagged `MODEL_ASSUMPTION` or `SYNTHETIC_INPUT` (never presented as certified operating procedures).
- **Delayed-aircraft handling:** Configurable mode—either (a) baseline nominal distribution, or (b) bounded expedited turnaround factor when departure slack falls below a threshold (never below `min_duration`).

---

## 4. State Transitions & Deadlock Prevention

### Flight Lifecycle States
```text
SCHEDULED → APPROACH → LANDING_QUEUE → LANDED → STAND_HOLD → ON_STAND
          → TURNAROUND → PUSHBACK_READY → DEPARTURE_QUEUE → DEPARTED
```
Optional terminal states under curfew/timeout policy: `CANCELLED`, `DIVERTED`.

### Deadlock Prevention (Critical Invariant)
To prevent circular wait deadlocks (e.g., an arriving aircraft holding a runway exit while waiting for a stand occupied by a departing aircraft waiting for runway clearance):
1. An explicit **apron hold buffer** sits between `LANDED` and `ON_STAND` so a landing flight immediately frees the runway after runway occupancy time (ROT).
2. A departing flight releases its stand at pushback completion into a **departure queue buffer** before requesting runway takeoff clearance.
3. Automated tests verify zero indefinite holds and conservation of active entities (`arrived == departed + cancelled + diverted + in_system_at_end`).

---

## 5. Key Operational Assumptions (D5)

All assumptions below are **explicit, configurable `MODEL_ASSUMPTION` items**—not certified aviation standards:

| Assumption | Default MVP Treatment | Configurable Alternative |
| --- | --- | --- |
| **Runway separation** | Fixed minimum headway per operation pair (arr-arr, dep-dep, arr-dep, dep-arr) | Size-class (wake-category proxy) separation matrix |
| **Stand compatibility** | Two classes (`NARROW`, `WIDE`) with optional dual-use stands | Homogeneous stands (ablation baseline) |
| **Task concurrency** | 4 parallel ground services after deboarding | Sequential fallback (ablation baseline) |
| **Ground crew allocation** | Aggregate crew pool acquired per active turnaround service | Uncapacitated crew (upper-bound ablation) |
| **Delayed-aircraft turnaround** | Nominal stochastic duration | Bounded expedited compression factor |
| **Curfew / extreme delay** | Allow completion past nominal day end during cool-down window | Hard curfew cancellation / diversion after threshold `T_max` |

---

## 6. Event-Sourced Operational Log

The DES emits immutable events as the **single source of truth**:

| Field | Description |
| --- | --- |
| `event_id` | Monotonically increasing integer within run |
| `run_id` / `seed` | Experiment provenance identifier |
| `sim_time` | Simulated clock time (minutes from horizon start) |
| `flight_id` / `tail_id` | Entity identifiers |
| `event_type` | e.g., `LANDING_REQUESTED`, `LANDING_START`, `STAND_ASSIGNED`, `TASK_START`, `TASK_END`, `DISRUPTION_START`, `DISRUPTION_END`, `DEPARTURE_COMPLETE` |
| `resource_id` | Assigned runway, stand, or crew pool unit |
| `scheduled_time` | Reference scheduled milestone (if applicable) |
| `wait_duration` | Time spent blocked since request |
| `wait_reason` | Enum: `NONE`, `RUNWAY_BUSY`, `RUNWAY_CLOSED`, `STAND_BUSY`, `STAND_CLOSED`, `CREW_BUSY`, `INBOUND_LATE`, `TASK_PREDECESSOR` |
| `blocking_entity_id` | Preceding `flight_id` or `disruption_id` causing the wait (if identifiable) |

---

## 7. Delay Propagation & Causal Attribution (`NetworkX`)

From the event log, AeroOps constructs a directed acyclic dependency graph `G = (V, E)`:
- **Nodes (`V`):** Flight legs (and optionally critical turnaround milestones).
- **Edges (`E`):**
  - *Rotation edge:* Inbound leg → outbound leg sharing `tail_id`.
  - *Resource-contention edge:* Blocking flight → blocked flight (runway/stand/crew wait).
  - *Disruption edge:* Active disruption window → directly affected flight/resource.

**Primary vs. Reactionary Delay Decomposition:**
- **Primary delay (`D_primary`):** Delay introduced externally (e.g., inbound late arrival at simulation boundary) or directly caused by an exogenous disruption window or excess stochastic task duration above baseline expectation.
- **Reactionary delay (`D_reactionary`):** Delay propagated across *rotation edges* or *resource-contention edges* originating from another delayed flight.
- When a flight has multiple upstream blockers, attribution records both the **critical-path blocker** (longest causal chain to readiness) and the full upstream ancestor set for network-level centrality analysis.

---

## 8. Allocation & Recovery Policies (D7)

All policies consume the identical `OnlineStateSnapshot` at decision epoch `t`:

1. **`FCFS` (Baseline):** Strict arrival/request timestamp order; deterministic tie-breaker `(request_time, scheduled_time, flight_id)`.
2. **`Priority`:** Non-preemptive ordering by priority class (e.g., connecting/wide-body/high-priority), breaking ties by FCFS.
3. **`EDF` (Earliest Deadline First):** Orders queued requests by earliest scheduled departure/slot deadline.
4. **`RollingHorizon_CP_SAT`:** At fixed decision epochs `Δt` (or disruption triggers), solves a bounded-horizon (`[t, t + H]`) constraint-programming scheduling subproblem (OR-Tools CP-SAT) minimising bi-objective-aware delay metrics (configurable lexicographic or epsilon-constraint on Mean vs. P95 proxy) subject to separation, compatibility, and precedence constraints. Falls back safely to `EDF` on solver timeout (logged explicitly).

For **RQ3**, the proactive mode re-sequences future queued/approaching slots within `[t, t + H]` upon disruption onset; the reactive mode only orders entities when they physically enter a resource queue.

---

## 9. Evaluation Metrics & Resilience Vector (D6)

### Principal Bi-Objective Metrics (No Hidden Arbitrary Weights)
- **Mean Flight Delay:** Arithmetic mean of `max(0, actual_time - scheduled_time)` (reported separately for arrival, departure, and combined where relevant).
- **P95 Flight Delay:** 95th percentile of flight delay across the operating day (captures extreme tail impact).

### Secondary Diagnostic Metrics
- Median delay, Maximum delay (equity/starvation check), Total accumulated delay.
- Arrival/Departure punctuality (e.g., share within `≤ 15 min` of schedule).
- Average turnaround duration and turnaround slack erosion.
- Resource utilisation (runway, stand, crew pool) and resource conflict/wait counts.
- Throughput (operations/hour).

### Resilience Metric Vector (Disrupted vs. Paired CRN Baseline)
Let `D_b(t)` be the time-bucketed average delay in the undisturbed baseline and `D_d(t)` in the paired disrupted run:

1. **Peak Delay Degradation (`ΔD_peak`):** `max_t (D_d(t) - D_b(t))`.
2. **Time to Recovery (`T_r`):** Earliest time after disruption end such that `D_d(t) - D_b(t) ≤ ε` continuously for a hold window `τ` (both `ε` and `τ` reported explicitly).
3. **Integral Delay Loss (`L_int`):** Area under `max(0, D_d(t) - D_b(t))` over the disruption and recovery horizon (resilience triangle area, in flight-minutes or delay-minutes²).
4. **Affected-Flight Ratio (`R_aff`):** Fraction of flights in the run experiencing incremental delay `> ε` relative to their paired CRN baseline run.

---

*(Phase 5 update: critical-path backward-pass attribution, multi-flight runway dispatch queue, disruption mechanics, exact CP-SAT formulation, and independent resilience vector equations are documented in detail in [DISRUPTION_AND_RESILIENCE_METRICS.md](./DISRUPTION_AND_RESILIENCE_METRICS.md), [POLICY_COMPARISON.md](./POLICY_COMPARISON.md), and [EXPERIMENT_METHODOLOGY.md](./EXPERIMENT_METHODOLOGY.md).)*

## 10. Randomness, CRN & Statistical Protocol

- **Three independent RNG streams** (`numpy.random.PCG64` via `SeedSequence`): `arrival_rng`, `turnaround_rng`, `disruption_rng`.
- **Common Random Numbers (CRN):** Policy comparisons (`FCFS` vs. `Priority` vs. `EDF` vs. `CP-SAT`) reuse the exact same `(arrival_rng, turnaround_rng, disruption_rng)` seed tuple for each replication `r = 1..R`.
- **Replications (`D3`):** `R ∈ [30, 100]` independent seed tuples per scenario/policy cell, justified by confidence-interval half-width precision.
- **Statistical Testing:** Report mean/median, 95% confidence intervals, and paired tests (Wilcoxon signed-rank for skewed delays; paired t-test when normality holds) with Holm-Bonferroni correction across multi-policy comparisons (`α = 0.05`).

---

## 11. Verification & Validation Plan (D8)

### Level 1 — Verification (Required Before UI)
- Deterministic exact replay test for identical seeds.
- Entity conservation and non-negative duration invariants.
- Turnaround DAG precedence check (no child starts before all parents end).
- Zero double-booked runway/stand intervals and zero deadlocks.
- Analytical queueing sanity checks (limiting M/D/1 or G/D/1 single-runway, zero-turnaround special case).

### Level 2 — Face / Structural Validation (Required Initial Target)
- Sensitivity monotonicity: reducing runway/stand/crew capacity never lowers mean delay under identical CRN inputs.
- Demand-to-capacity stress test: delay grows nonlinearly as utilisation approaches saturation (`ρ → 1`).
- Parameter range review ensuring default turnaround durations fall inside documented aviation operational ranges (cited when adopted in Phase 3).

### Level 3 — Empirical Validation (Deferred / Optional)
- Comparing simulated delay distributions or throughput against held-out real-world BTS/OpenSky data. **Will not be claimed** merely because real schedules serve as simulation inputs.
