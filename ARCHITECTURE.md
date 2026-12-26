# AeroOps — System Architecture

**Document Status:** Phase 2 Specification (Modular Monolith; reflects approved decisions D1–D8)

---

## 1. Architectural Style & Rationale

AeroOps adopts a **modular monolith** with strict dependency inversion:

- **Why not microservices?** At single-airport research scale (120–300 flights/day, 30–100 replications), distributed services add IPC serialisation overhead, container orchestration complexity, and nondeterministic failure modes with zero scientific or throughput benefit.
- **Core separation rule:** The pure-Python simulation kernel (`aeroops_sim`) is completely headless and has **zero imports** from web frameworks (`fastapi`), ORMs (`sqlalchemy`), or UI layers. Both the CLI experiment runner and the FastAPI backend consume the exact same kernel.

---

## 2. High-Level Component Diagram

```mermaid
flowchart TB
    subgraph UI["Frontend Layer (React + TypeScript + Vite + Plotly)"]
        Views["5 MVP Views: Overview, Schedule, Turnaround Gantt, Delay Graph, Scenario Comparison"]
    end

    subgraph API["Backend API Layer (FastAPI + Pydantic)"]
        REST["REST API Routers"]
        Runner["Background Experiment Worker (ProcessPoolExecutor)"]
    end

    subgraph CLI["Headless CLI Layer"]
        BatchCLI["Batch CRN Experiment Runner"]
    end

    subgraph Core["Headless Simulation Kernel (aeroops_sim — Zero Web/DB Imports)"]
        Schemas["Scenario, Policy, Disruption & Provenance Schemas"]
        RNG["Deterministic RNG Stream Manager (CRN)"]
        DES["SimPy DES Engine (Flights, Turnaround DAG, Resources)"]
        Policies["Pluggable Policies (FCFS, Priority, EDF, RollingHorizon CP-SAT)"]
        EventLog["Immutable Event-Sourced Operational Log"]
        Graph["NetworkX Delay Propagation & Resilience Analyzer"]
    end

    subgraph Data["Data & Persistence Layer"]
        Ingest["Data Adapters (US BTS Backbone + Synthetic Generator)"]
        DB["SQLite / PostgreSQL (Run Registry & Summary Metrics)"]
        Artifacts["Parquet / JSON Artifacts (Event Logs, Replications, Graphs)"]
    end

    Views <-->|HTTP / JSON| REST
    REST --> DB
    REST --> Artifacts
    REST --> Runner
    Runner --> Schemas
    BatchCLI --> Schemas
    Ingest --> Schemas
    Schemas --> RNG
    RNG --> DES
    Policies <-->|Online State Snapshot Only| DES
    DES --> EventLog
    EventLog --> Graph
    Graph --> Artifacts
    Graph --> DB
```

---

## 3. Component Responsibilities

| Component | Package / Boundary | Responsibility | Must NOT Do |
| --- | --- | --- | --- |
| **Schemas & Provenance** | `aeroops_sim.schemas` | Pydantic models for airports, flights, turnaround DAGs, disruptions, policies, provenance tags, and run metadata | Perform file I/O, DB access, or HTTP calls |
| **RNG Stream Manager** | `aeroops_sim.rng` | Creates independent seeded `numpy.random.Generator` streams (`arrival_rng`, `turnaround_rng`, `disruption_rng`) for CRN | Use global `random.*` or unseeded `np.random.*` state |
| **DES Engine** | `aeroops_sim.engine` | SimPy environment, resource pools (runways, stands, crew pool), turnaround DAG execution, lock hierarchy, hold buffers | Read future unrevealed events or mutate policy state directly |
| **Disruption Injector** | `aeroops_sim.disruptions` | Schedules bounded runway capacity reductions, gate closures, and turnaround duration multipliers | Perturb non-disruption RNG streams |
| **Allocation Policies** | `aeroops_sim.policies` + `aeroops_opt.cpsat` | `FCFS`, `Priority`, `EDF` inside `aeroops_sim`; `RollingHorizon_CP_SAT` isolated in optional `aeroops_opt` package (no `ortools` imports inside `aeroops_sim`) | Peek past the declared look-ahead horizon `H` |
| **Event Log** | `aeroops_sim.events` | Append-only record of all simulation transitions, resource waits, and blocking entity references | Store pre-aggregated chart-only hacks without raw events |
| **Delay & Resilience Analyzer** | `aeroops_sim.analytics` | Builds NetworkX causal DAG; computes primary vs. reactionary attribution, Mean/P95 KPIs, resilience vector, statistical comparisons | Fabricate or interpolate missing ground truth |
| **Data Adapters** | `aeroops_data` | Parses US BTS-derived schedule/tail-rotation files and runs deterministic synthetic scenario generator | Claim unobservable turnaround/crew parameters are empirical |
| **CLI Runner** | `aeroops_cli` | Runs validation fixtures and CRN Monte Carlo experiment grids; writes Parquet/JSON artifacts | Depend on FastAPI or a running database server |
| **Backend API** | `aeroops_api` | Modular FastAPI `/api/v1` service (routes, services, repositories, SQLAlchemy 2.x + Alembic, `BoundedJobExecutor`) delegating directly to `aeroops_sim.run_simulation()` and `run_crn_experiment()` | Re-implement simulation logic or CRN logic inside route handlers |
| **Frontend** | `frontend/` (`React` + `TypeScript` + `Vite` + `Tailwind` + `Recharts`) | 10-view aviation operations research UI consuming `/api/v1` via central typed client (`TanStack Query`), displaying persistent `Simulated Data` & provenance badges | Generate fake live airport data, duplicate DES/CRN logic, or expose local filesystem paths |

---

## 4. Event-Sourced Data Flow

```mermaid
sequenceDiagram
    participant Caller as CLI / API Worker
    participant Kernel as aeroops_sim Engine
    participant Policy as Allocation Policy
    participant Log as Immutable Event Log
    participant Analyzer as NetworkX Analyzer
    participant Store as Parquet / SQLite

    Caller->>Kernel: Run(scenario, policy, seed_set)
    Kernel->>Kernel: Init RNG streams (arrival, turnaround, disruption)
    loop Simulation Clock t in [t_start, t_end]
        Kernel->>Policy: Observe(online_state_snapshot, horizon H)
        Policy-->>Kernel: Allocation / Sequence Decision
        Kernel->>Kernel: Acquire/Release Runways, Stands, Crew Pool
        Kernel->>Log: Append immutable event (timestamp, wait_reason, blocker)
    end
    Kernel-->>Analyzer: Pass complete Event Log
    Analyzer->>Analyzer: Construct Causal DAG & Attribute Primary/Reactionary Delay
    Analyzer->>Analyzer: Compute Bi-Objective KPIs & Resilience Vector
    Analyzer-->>Store: Persist Event Log (Parquet), Metrics & Provenance (SQLite/JSON)
```

---

## 5. Fair Information-Horizon Boundary

To eliminate **clairvoyance bias**, every policy implements the same abstract contract:

```text
decide(snapshot: OnlineStateSnapshot, now: float, horizon: float) -> PolicyDecision
```

The `OnlineStateSnapshot` exposes **only**:
- Flights currently known to be airborne/scheduled within `[now, now + horizon]`.
- Current resource occupancies and *active* disruptions (plus announced end times only if explicitly flagged as known-in-advance).
- Unrevealed stochastic turnaround outcomes and future unannounced disruptions are **strictly excluded**.

---

## 6. High-Level API Boundaries (Phase 6)

| Endpoint Group | Purpose |
| --- | --- |
| `GET/POST /api/scenarios` | List, validate, and register airport/schedule/disruption scenario configs (with provenance tags) |
| `POST /api/runs` | Submit a single simulation run or CRN batch experiment to the background worker |
| `GET /api/runs/{run_id}` | Retrieve run status, provenance metadata, and summary KPIs |
| `GET /api/runs/{run_id}/events` | Filtered/paginated event-log slices (for schedule timeline & turnaround Gantt) |
| `GET /api/runs/{run_id}/propagation` | Causal delay DAG nodes/edges and critical delay chains |
| `GET /api/experiments/{exp_id}/compare` | Side-by-side policy comparison: Mean vs. P95 Pareto data, resilience vectors, recovery curves, and paired test stats |

---

## 7. Persistence Architecture

- **Relational Metadata (`SQLite` local default; `PostgreSQL` optional):** `scenarios`, `experiments`, `runs`, `run_metrics`, `disruption_events_meta`.
- **Columnar Artifacts (`Parquet` / `JSON`):** Immutable raw event logs, per-replication KPI tables, and exported causal graph snapshots keyed by `run_id` and `scenario_hash`.
- **Provenance Key:** Every run stores `{run_id, scenario_hash, policy_name, seed, lookahead_horizon, code_version, created_at}` to enable exact replay.
