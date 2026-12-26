# AeroOps — System Requirements Specification

**Document Status:** Phase 2 Specification (reflects approved decisions D1–D8)

---

## 1. User Roles

| Role | Primary Goals | Key Interactions |
| --- | --- | --- |
| **Operations Researcher** | Design controlled experiments, compare policies fairly, inspect delay attribution and statistical significance | Defines scenarios, runs CRN Monte Carlo batches via CLI or workspace, exports Parquet/JSON/reports |
| **Simulation Engineer** | Maintain DES kernel correctness, verify invariants, extend policies or disruption models | Writes/runs `pytest` verification suites, profiles runtimes, validates event-log schemas |
| **Decision-Support Analyst / Reviewer** | Explore simulation results visually, inspect turnaround timelines, disruption recovery curves, and parameter provenance | Uses the React/Plotly dashboard to compare baseline vs. disrupted scenarios and read methodology metadata |

---

## 2. Functional Requirements

### FR-1: Scenario & Airport Configuration
- **FR-1.1:** Support loading airport configurations from validated JSON/YAML/Pydantic schemas representing a generic single-hub airport (**D1**): 1–2 runways, compatible stands/gates (with aircraft size-class compatibility), and aggregate ground handling crew pool size (**D4**).
- **FR-1.2:** Every configurable parameter **must** carry an explicit provenance tag from the approved taxonomy: `REAL_WORLD_DATA`, `SYNTHETIC_INPUT`, `MODEL_ASSUMPTION`, `SIMULATION_OUTPUT`, or `VALIDATED_CONCLUSION`.
- **FR-1.3:** Support validation fixtures (20–40 flights), single-day baselines (120–300 flights/day), and configurable warm-up/cool-down windows (**D3**).
- **FR-1.4:** Support both hybrid imported schedules (US BTS-derived schedule + tail rotations) and deterministic synthetic schedule generation (**D2**).

### FR-2: Discrete-Event Simulation Kernel (`aeroops_sim`)
- **FR-2.1:** Model flight lifecycle transitions: `SCHEDULED → EN_ROUTE/APPROACH → LANDING_QUEUE → LANDED → STAND_HOLD → ON_STAND → TURNAROUND → PUSHBACK_READY → DEPARTURE_QUEUE → DEPARTED` (plus `CANCELLED` / `DIVERTED` under configurable curfew/timeout rules).
- **FR-2.2:** Model the turnaround precedence DAG (**D5**): `Deboard → Parallel {Cleaning, Refuelling, Baggage, Catering} → Boarding → Pushback`.
- **FR-2.3:** Enforce resource capacities, compatibility constraints (stand ↔ aircraft class), runway separation rules, and lock-acquisition ordering to prevent circular deadlocks.
- **FR-2.4:** Emit an immutable, structured event-sourced operational log capturing timestamps, entity IDs, resource IDs, wait reasons, and blocking entities for every state transition and queueing delay.
- **FR-2.5:** Maintain strict separation of RNG streams (`arrival_rng`, `turnaround_rng`, `disruption_rng`) so Common Random Numbers (CRN) hold across competing policies.

### FR-3: Disruption Injection
- **FR-3.1:** Support controlled, parameterised disruption specs with onset time, duration, severity, affected resources, and recovery condition.
- **FR-3.2:** MVP disruption types:
  1. Runway capacity reduction / temporary closure.
  2. Gate/stand closure.
  3. Turnaround duration multiplier (weather or ground-handling shock).
- **FR-3.3:** Inject disruptions via the dedicated `disruption_rng` stream without altering unrelated random draws.

### FR-4: Allocation & Recovery Policies
- **FR-4.1:** Implement a pluggable policy interface receiving an **online state snapshot** at decision epoch `t` (enforcing identical information horizons across policies to prevent clairvoyance bias).
- **FR-4.2:** MVP policies (**D7**) — implemented in Phase 5:
  - `FCFS` (First Come, First Served baseline).
  - `Priority` (priority-class ordering).
  - `EDF` (Earliest Deadline First by scheduled departure).
  - `RollingHorizon_CP_SAT` (constraint-aware rolling-horizon re-optimisation in isolated `aeroops_opt` package with configurable look-ahead window `H`, single-threaded reproducibility, and `EDF` timeout fallback).
- **FR-4.3:** Support proactive slot resequencing vs. reactive dispatching modes for **RQ3**.

### FR-5: Delay Propagation & Resilience Analytics
- **FR-5.1:** Build a directed acyclic causal dependency graph (`NetworkX`) from the immutable event log linking flights, aircraft tail rotations, and shared resource waits.
- **FR-5.2:** Quantify primary vs. reactionary delay shares, delay propagation chains, and bottleneck resource contention counts.
- **FR-5.3:** Compute bi-objective primary metrics (**D6**): **Mean flight delay** and **P95 flight delay**; secondary metrics: median delay, max delay, total delay, punctuality rates, turnaround duration, affected-flight ratio, and resource utilisation.
- **FR-5.4:** Compute the 4-component resilience vector (**D6**): **Peak delay degradation (`ΔD_peak`)**, **Time to recovery (`T_r`)**, **Integral delay loss (`L_int`)**, and **Affected-flight ratio (`R_aff`)**.

### FR-6: Experiment Management & Reproducibility
- **FR-6.1:** Provide a headless CLI experiment runner executing batch CRN Monte Carlo matrices (30–100 replications per scenario/policy pair, **D3**).
- **FR-6.2:** Persist immutable run provenance metadata: `{run_id, scenario_hash, policy_name, seed, lookahead_horizon, code_version, created_at, provenance_summary}`.
- **FR-6.3:** Perform paired statistical comparisons (e.g., confidence intervals, Wilcoxon signed-rank / paired t-test, multiple-comparison correction).
- **FR-6.4:** Export raw event logs and aggregated replication summaries as Parquet/JSON.

### FR-7: Backend API & Persistence (Phase 6 — Implemented)
- **FR-7.1:** Expose versioned `/api/v1` REST endpoints (FastAPI + Pydantic) for health, scenarios, simulations, experiments, status, and results — see [API_DOCUMENTATION.md](./API_DOCUMENTATION.md).
- **FR-7.2:** Store run metadata and summary metrics in SQLite (PostgreSQL-compatible) via SQLAlchemy 2.x + Alembic migrations; store bulk event logs and replication tables in path-contained Parquet/JSON artifacts — see [DATABASE_SCHEMA.md](./DATABASE_SCHEMA.md).
- **FR-7.3:** Delegate directly to `aeroops_sim.run_simulation()` and `run_crn_experiment()` so API runs match CLI runs identically for the same `(scenario_hash, policy, seed)`.

### FR-8: Frontend Dashboard (Phase 7 — Implemented)
- **FR-8.1:** Display a persistent, unmistakable **"Simulated Data"** badge and `SimulationNotice` on every analytical view.
- **FR-8.2:** Provide 10 responsive views consuming `/api/v1`: Overview, Airport Operations, Simulations, Experiments, Policy Comparison, Disruptions, Delay Analysis, Resilience Analysis, Results Archive, and Settings — see [FRONTEND_ARCHITECTURE.md](./FRONTEND_ARCHITECTURE.md).
- **FR-8.3:** Surface parameter provenance tags clearly and document backend API gaps honestly rather than inventing data or endpoints.

---

## 3. Non-Functional Requirements

| ID | Category | Requirement |
| --- | --- | --- |
| **NFR-1** | **Determinism** | Identical `(scenario_config, policy_config, seed_set)` **must** produce bit-for-bit identical event logs and KPIs on the same platform/dependency versions. |
| **NFR-2** | **Isolation** | `aeroops_sim` **must** contain zero imports from `fastapi`, `sqlalchemy`, or frontend libraries. |
| **NFR-3** | **Performance** | Target benchmark (to be profiled in Phase 4): a single 300-flight operating day under heuristic policies should complete in seconds on standard laptop hardware; CP-SAT decision epochs must enforce an explicit time limit so 30–100 CRN replications complete feasibly via parallel workers. |
| **NFR-4** | **Type Safety & Validation** | Strict Python type hints, Pydantic v2 schema validation at system boundaries, and TypeScript strict mode in the frontend. |
| **NFR-5** | **Testability** | Automated `pytest` coverage for unit tests, invariant/deadlock checks, analytical queueing sanity checks (Level 1), and sensitivity monotonicity tests (Level 2). |
| **NFR-6** | **Observability** | Structured logging with run/seed context; explicit error surfaces (never silently swallow solver timeouts or infeasible states). |
| **NFR-7** | **Epistemic Integrity** | Zero hardcoded experimental outputs, zero fabricated aviation benchmarks, and clear visual/text distinction between empirical inputs and simulated outputs. |

---

## 4. Key Use Cases

1. **UC-1 — Verify Baseline Fixture:** Engineer runs a 20–40 flight deterministic fixture via CLI, inspects the event log, and verifies turnaround DAG precedence, resource capacity limits, and seed determinism.
2. **UC-2 — Execute RQ1 Crossover Sweep:** Researcher configures a `(ρ, δ_r)` grid with 30+ CRN seeds, runs batch execution, and plots primary vs. reactionary delay shares to locate `ρ*`.
3. **UC-3 — Compare Allocation Policies (RQ2):** Researcher runs `FCFS`, `Priority`, `EDF`, and `RollingHorizon_CP_SAT` against identical disrupted seed sets and evaluates the Mean vs. P95 delay Pareto front and turnaround stats.
4. **UC-4 — Evaluate Recovery Resilience (RQ3):** Researcher triggers a bounded runway outage and compares reactive dispatch vs. proactive slot resequencing on `(ΔD_peak, T_r, L_int, R_aff)`.
5. **UC-5 — Visual Inspection in Dashboard:** Analyst opens a completed experiment in the React UI, inspects a delayed tail-rotation chain on the propagation graph, drills into its turnaround Gantt timeline, and verifies the scenario's provenance tags.

---

## 5. System Constraints

- Single-machine local execution is the baseline target; cloud deployment is out of scope unless later justified.
- Modular monolith architecture only—no microservices without documented technical justification.
- Frontend development is gated behind Phase 4–5 simulation verification and reproducible CLI experiment results.
