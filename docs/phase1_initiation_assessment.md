# AeroOps — Phase 1: Project Initiation & Research Feasibility Assessment

> [!IMPORTANT]
> **Status:** Pre-implementation assessment (Phase 1). No application code, datasets, packages, or cloud resources have been created. No major research or architectural decisions have been silently locked in—all unresolved choices are surfaced in the **Open Decision Register** (Section 4) for explicit approval.

---

## Epistemic Boundary & Conventions

To satisfy the project's research-rigour requirements, this document separates:

| Label | Meaning |
| --- | --- |
| **Established fact** | Well-known technical property of tools, public aviation data structures, or OR methodology. |
| **Proposed assumption** | Provisional framing used purely for feasibility analysis; requires explicit sign-off. |
| **Recommendation** | Engineering or methodological option proposed with explicit trade-offs. |
| **Open decision** | Choice intentionally left unlocked pending stakeholder approval. |

**Platform boundary (Established scope):** AeroOps is a *simulation and decision-support research platform*. All outputs are experimental simulation artifacts—not ATC directives, surveillance feeds, certified safety models, or operational instructions.

---

## 1. Critical Analysis of the Research Direction

### Proposed Research Direction
> *"A Discrete-Event Simulation Framework for Airport Resource Allocation, Flight Delay Propagation and Operational Resilience."*

### Strengths
- **Coherent systems problem:** Runways, gates/stands, turnaround tasks, and ground crews are genuinely coupled queues with finite capacity and precedence constraints. Discrete-event simulation (DES) is the standard, well-justified paradigm for studying such stochastic, asynchronous interactions.
- **High analytical leverage:** Combining DES with directed acyclic dependency graphs (delay propagation) and comparative policy evaluation (dispatch heuristics vs. mathematical optimisation) bridges **simulation engineering**, **operations research**, and **software architecture** cleanly.
- **Strong falsifiability potential:** Unlike a passive dashboard, a policy-comparison experiment under controlled disruptions naturally produces testable hypotheses (e.g., trade-offs between total delay, tail delay P95, equity, and resource utilisation).

### Weaknesses & Scope Tensions (Critical Challenge)
1. **Three-thesis breadth risk:** "Resource allocation," "delay propagation," and "operational resilience" are each mature sub-fields. Attempting *full-fidelity* modelling of all turnaround tasks, 7+ resource pools, 8 disruption types, 5 allocation strategies, *and* a 10-view interactive web dashboard simultaneously risks **wide-but-shallow modelling**—where every module is simplified into a toy heuristic, weakening academic credibility.
2. **Conceptual ambiguity of "resilience":** Without a formal mathematical definition (e.g., Bruneau-style resilience triangle / area-under-the-recovery-curve, time-to-recover within a tolerance band, or tail-delay amplification ratio), resilience claims become subjective narrative labels.
3. **Attribution gap between engineering and research:** A polished React dashboard is an *enabling artifact*, not a research contribution. Evaluators/reviewers will judge the project primarily on **model validity, experimental design, statistical rigour, and reproducibility**.

---

## 2. Most Defensible Research Contribution

Comparing three possible research framings:

| Framing | Primary Focus | Defensibility | Main Risk |
| --- | --- | --- | --- |
| **A. Broad Airport Digital Twin** | Model all airside, turnaround, and ground crew subsystems in one UI | Low–Medium (hard to validate end-to-end) | Shallow assumptions; high maintenance burden; weak baseline comparisons |
| **B. Controlled Policy & Resilience Benchmark (Recommended)** | Reproducible DES testbed comparing *allocation/recovery policies* under parameterized capacity shocks via graph-based delay attribution | **High** (clear hypotheses, fair baselines, measurable resilience metrics, modest data requirement) | Requires strict scoping of resources and turnaround granularity |
| **C. Single-Airport Exact Optimisation Study** | Deep mathematical formulation (MILP/CP-SAT) for integrated runway + gate assignment | High (strong OR novelty) | Much narrower software/DES architecture; harder to integrate stochastic turnaround shocks |

**Recommendation:** Adopt **Framing B**. AeroOps' strongest defensible contribution is *not* claiming to replicate a named real-world airport down to every tug vehicle; it is delivering a **deterministic-seeded, extensible DES & delay-attribution framework** that quantifies *how specific resource-allocation and recovery policies alter reactionary delay propagation and recovery dynamics under controlled capacity disruptions*.

---

## 3. Technical Feasibility Evaluation

### Established Facts & Layer-by-Layer Assessment

| Layer | Proposed Technology | Feasibility | Technical Notes & Constraints |
| --- | --- | --- | --- |
| **DES Kernel** | Python + `SimPy` | **High** | Lightweight generator-based DES, ideal for custom resource preemption, priority stores, and conditional waits. Limitation: single-process CPU execution. Large Monte Carlo sweeps (e.g., 100+ replications × 10 scenarios) should run via `multiprocessing` / `ProcessPoolExecutor` outside the API request cycle. |
| **Delay Graph Analysis** | `NetworkX` | **High** | Well-suited for flight/aircraft-rotation/resource dependency DAGs, critical-path attribution, ancestor/descendant delay tracing, and centrality metrics at single-airport scale (100s–2,000s of flight nodes/day). |
| **Optimisation Layer** | `SciPy` / `OR-Tools` / `PuLP` | **Medium–High** | Static or rolling-horizon runway/gate assignment for ~100–500 flights/day is tractable with MILP/CP-SAT (`OR-Tools` CP-SAT is generally far stronger than `scipy.optimize.milp` for discrete scheduling and disjunctive resource constraints). *Caution:* invoking a heavy solver synchronously inside every SimPy event causes severe runtime overhead and potential information-leakage bugs. |
| **Data & Numerics** | `NumPy` + `Pandas` | **High** | Standard stack. For multi-run experiment outputs, columnar **Parquet** files complement relational metadata nicely. |
| **Backend & Storage** | `FastAPI` + `Pydantic` + `SQLAlchemy` + `SQLite`/`PostgreSQL` | **High** | Clean fit. SQLite is sufficient for local research and reproducible single-user experiments; PostgreSQL is justified only if multi-user concurrency or server deployment is later required. |
| **Frontend & Charts** | `React` + `TypeScript` + `Vite` + `Plotly` | **High** | `Plotly` excels at analytical charts (distributions, recovery curves, scatter trade-offs, box/violin plots) and moderate Gantt timelines. Very dense interactive node-link delay networks (500+ nodes) can lag in Plotly; a dedicated graph component or aggregated subgraph view should be evaluated in Phase 3. |
| **Testing & QA** | `Pytest` + `HTTPX` + `Ruff` + `Git` | **High** | Mature tooling. Add **property/invariant tests** (e.g., flow conservation, non-negative durations, no double-booked gate/runway intervals, bit-for-bit seed determinism). |

> [!TIP]
> **Critical dependency note:** Adding `ortools` (Google OR-Tools) to the proposed optimisation stack is strongly recommended over writing custom integer linear programs solely in `scipy`, if CP/MILP scheduling is approved. Do not install anything until Phase 3/4 approval.

---

## 4. Open Decision Register (Do Not Silently Assume)

The following decisions materially affect data requirements, mathematical formulation, and experiment validity. Each must be explicitly approved before drafting the formal specification documents (`REQUIREMENTS.md`, `SIMULATION_METHODOLOGY.md`, etc.) or writing code.

### D1. Airport Archetype / Selection
| Option | Description | Trade-offs |
| --- | --- | --- |
| **A. Generic Single-Hub Archetype (Recommended for MVP)** | Parameterised mid-sized single-airport model (configurable capacities, synthetic wave bank) | Full transparency, zero misleading real-world fidelity claims, easy sensitivity sweeps |
| **B. Named Real-World Reference Airport** | E.g., a US single-runway/dual-runway commercial airport modelled using public schedule/BTS proxies | Stronger applied narrative, *but* requires strict disclaimers wherever internal gate/GSE/separation data is unavailable |
| **C. Multi-Airport Mini-Network** | 2–5 connected airports for network-wide propagation | Captures en-route/hub-spoke cascades, *but* drastically expands state space and scope |

### D2. Dataset Selection & Flight Data Source
| Option | What It Gives You | Critical Limitation |
| --- | --- | --- |
| **A. Fully Synthetic Parametric Schedule** | Complete control over bank structure, slack, fleet mix, and ground-truth parameters | Cannot claim empirical validation against real airport operations |
| **B. Public US BTS On-Time Performance (Recommended Hybrid)** | Real scheduled/actual times, tail numbers (rotation links), carrier/origin/dest, aggregated delay causes | No internal gate assignments, crew pools, or granular turnaround task timestamps |
| **C. OpenSky ADS-B + Public Schedule** | Arrival/departure spacing and runway throughput calibration proxies | Incomplete coverage in some regions; still lacks stand/turnaround ground events |
| **D. Hybrid (Recommended)** | Real schedule & tail-rotation structure + calibrated synthetic turnaround/resource parameters | Must rigorously label every parameter as *empirical* vs. *assumed* |

### D3. Simulation Scale
- **Options:**
  - *Small validation fixture:* 20–40 flights, 4–6 hours (for unit tests, hand-verification, and Gantt inspection).
  - *Single operating day (Recommended baseline):* 120–300 flights, 18–24 hours + warm-up/drain cooldown window.
  - *Multi-day rolling week:* 1,000–2,000 flights (needed only if overnight aircraft recovery or multi-day backlog persistence is a core RQ).
- **Replications:** Target **30–100 independent Monte Carlo seeds** per scenario/policy pair for statistically valid confidence intervals and paired tests (same Common Random Numbers across policies!).

### D4. Resource Scope & Capacities (MVP vs. Extended)
- **MVP Resource Set (Proposed):** Runways (1–2, mixed or segregated mode), Parking Stands/Gates (e.g., narrow-body vs. wide-body compatibility), and **aggregate** Ground Handling Crew pool(s).
- **Deferred / Extended:** Dedicated separate pools for fuel trucks, baggage belts, catering trucks, cleaning crews, and maintenance bays—*add only if empirical bottlenecks justify splitting them*.
- **Decision needed:** Exact initial capacity ratios (demand-to-capacity utilisation regime, e.g., 70% uncongested vs. 90% stressed vs. >100% oversaturated).

### D5. Core Operational Assumptions
Decisions required:
1. **Runway separation rule:** Fixed headway vs. wake-vortex-class matrix (Light/Medium/Heavy) vs. arrival-priority rules.
2. **Gate/stand compatibility:** Homogeneous stands vs. aircraft-size class compatibility (e.g., Code C / Code E).
3. **Turnaround precedence DAG:** Full 10-task model vs. simplified critical-path DAG (deboard → cabin service/clean + fuel/baggage/catering parallel → board → pushback).
4. **Delayed aircraft reaction:** Fixed turnaround duration vs. expedited/compressed turnaround under delay pressure (bounded minimum).
5. **Curfew & diversion policy:** Allow unbounded delay past midnight, enforce slot cancellation thresholds, or divert after *X* minutes.

### D6. Optimisation Objectives & Fairness
- Options:
  - *Pure total delay minimisation:* Minimises sum of arrival + departure delays (can starve low-priority flights).
  - *Weighted delay cost proxy:* Priority-weighted delay (e.g., connecting/wide-body vs. regional) — requires explicit assumption documentation.
  - *Bi-objective / Pareto evaluation (Recommended):* Evaluate **Total/Mean Delay** alongside **Tail Delay (P95)** and **Maximum Delay / Equity** without hiding trade-offs behind an arbitrary magic weight.

### D7. Primary Research Questions & Falsifiable Hypotheses
Recommend locking in **3–4 sharp RQs** (instead of 7 broad ones). Example candidate set:
- **RQ1 (Bottleneck & Propagation):** Under increasing runway capacity loss (e.g., 25%, 50% closure), at what demand-to-capacity ratio does reactionary delay surpass primary delay?
- **RQ2 (Policy Comparison):** How do FCFS, Priority-Based, EDF, and Constraint-Aware/Rolling-Horizon CP-SAT policies compare on mean delay, P95 delay, and turnaround duration under identical disruption seeds?
- **RQ3 (Recovery & Resilience):** How much faster does the airport return to baseline punctuality under proactive slot re-sequencing versus reactive dispatching after a bounded disruption window?

### D8. Validation Level Target
- **Level 1 (Verification):** Code correctness, conservation invariants, analytical queueing sanity checks (e.g., M/D/1 or G/G/1 limiting cases), seed determinism.
- **Level 2 (Face / Structural Validation):** Sensitivity monotonicity (less capacity never reduces average delay under identical CRN arrivals), turnaround bounds match published aviation ranges.
- **Level 3 (Empirical Validation):** Comparison of simulated delay distributions / throughput against held-out real-world BTS/OpenSky data (*only possible if Decision D2 includes real-world data*).

---

## 5. Potential Modelling Challenges

| Challenge | Why It Is Hard | Recommended Handling |
| --- | --- | --- |
| **Circular Resource Deadlocks** | Arriving flight holds a runway exit waiting for a gate while a departing flight occupies that gate waiting for pushback/runway clearance | Enforce explicit **apron/hold-box buffer states** and strict lock-acquisition ordering; write automated deadlock-timeout assertions in tests. |
| **Non-Stationary Banked Schedules** | Real airports operate in arrival/departure waves; steady-state queueing averages smooth away peak collapse | Use **time-bucketed metrics** (15–30 min bins), explicit warm-up/cool-down boundaries, and measure *peak backlog* alongside daily means. |
| **Primary vs. Reactionary Delay Attribution** | A flight delayed by both a late inbound tail *and* a busy runway creates ambiguous single-cause attribution | Construct an explicit **event-level causal DAG** storing `wait_reason`, `blocking_resource`, and `blocking_flight_id`. Compute attribution via longest-path / marginal counterfactual replay. |
| **Clairvoyance / Information Asymmetry** | Comparing an offline MILP (knows future stochastic disruptions) against online FCFS (reacts only to present) is scientifically invalid | Compare policies strictly under **identical information horizons** (e.g., online rolling-horizon re-optimisation using only *known* or *forecast* states at decision epoch `t`). |
| **Resilience Metric Ambiguity** | "Resilience" lacks a universal scalar definition | Report a **vector of metrics**: (1) peak delay degradation, (2) time-to-recover `T_r` (first window returning within threshold `ε` of baseline), (3) integral delay loss (resilience triangle area), and (4) affected-flight ratio. |
| **Stochastic Turnaround Correlation** | Sampling each turnaround subtask independently underestimates extreme tails when disruptions hit multiple tasks simultaneously | Support optional common-shock / disruption-factor multipliers in addition to independent subtask distributions. |

---

## 6. Data Availability Constraints

### Public Data Reality Check (Established Facts)
1. **No single free, open dataset contains complete, end-to-end event logs** combining ATC runway separation, stand/gate allocation, internal turnaround subtask timestamps (cleaning/fuel/catering/baggage), and ground crew rosters.
2. **US BTS On-Time Performance (TranStats)** provides high-quality flight-level schedules, actual times, tail numbers (enabling rotation-chain linking), and coarse delay cause categories—making it the most practical open empirical backbone for *arrival/departure schedules and tail-rotation propagation*.
3. **OpenSky Network** provides ADS-B kinematic data useful for estimating arrival/departure inter-arrival patterns and runway occupancy proxies, *not* internal turnaround operations.
4. **EUROCONTROL** provides strong system-level reports and aggregate benchmarks, though granular flight-level turnaround event logs are generally restricted.

### Mandatory Epistemic Taxonomy (For Every Future Scenario File)
Every parameter in AeroOps should carry a provenance tag:
1. `REAL_WORLD_DATA` — directly observed from a cited public dataset (with download date & license).
2. `SYNTHETIC_INPUT` — procedurally generated schedule, shock, or duration sample.
3. `MODEL_ASSUMPTION` — structural simplification or unobservable operational parameter (e.g., crew pool size).
4. `SIMULATION_OUTPUT` — generated by a recorded run (`seed`, `git_commit`, `scenario_hash`).
5. `VALIDATED_CONCLUSION` — claim supported by statistical tests across replications (and external data if Level 3 is achieved).

---

## 7. Recommended Realistic MVP (Vertical Slice First)

Rather than building all 10 dashboard views and 8 disruptions at once, build a **scientifically complete vertical slice**:

### In Scope for MVP
1. **Pure Python DES Engine (`SimPy`):** Single airport, configurable 1–2 runways, configurable compatible stands/gates, 1 aggregate ground crew pool.
2. **Simplified Realistic Turnaround DAG:** Parallel critical-path structure (deboard → {clean, refuel, baggage, catering} → board → pushback).
3. **3 Controlled Disruption Types:**
   - Runway capacity reduction / temporary closure.
   - Gate/stand closure.
   - Turnaround duration multiplier (weather / ground-handling shock).
4. **4 Comparable Policies (Fair Information Horizon):**
   - `FCFS` (baseline).
   - `Priority-Based` (e.g., wide-body / high-priority departure slack).
   - `EDF` (Earliest Deadline First by scheduled departure).
   - `Rolling-Horizon Constraint-Aware / CP-SAT` (experimental optimisation benchmark).
5. **Delay Propagation Engine (`NetworkX`):** Causal DAG recording primary vs. reactionary delays, bottleneck resource counts, and critical delay chains.
6. **Reproducible Experiment Runner (CLI):** Fixed Common Random Numbers (CRN), batch Monte Carlo execution, JSON/Parquet outputs, summary statistics (mean, median, P90/P95, CI, paired Wilcoxon/t-test).
7. **Core UI (5 Focused Views Initially):** Overview Dashboard, Flight Schedule & Timeline, Turnaround Gantt, Delay Propagation Graph, and Scenario Comparison / Recovery Curves.

### Explicitly Deferred Past MVP
- Multi-airport network simulation.
- Micro-level apron taxiway routing geometry (2D physics/surface radar).
- Full stochastic maintenance defect / unscheduled AOG logistics.
- Metaheuristics (GA/SA/RL) unless exact/CP-SAT baselines hit proven runtime walls.
- User authentication, multi-tenant RBAC, cloud Kubernetes deployment, or live external flight API feeds.

---

## 8. Recommended Research-Grade System Architecture

**Recommendation:** Use a **modular monolith** with strict dependency inversion—*not* microservices. Microservices would add deployment, serialization, and debugging overhead with zero scientific benefit at single-airport research scale.

```mermaid
flowchart TB
    subgraph UI["Frontend (React + TypeScript + Vite + Plotly)"]
        Dash["Analysis & Scenario Comparison UI"]
    end

    subgraph API["Backend API Layer (FastAPI + Pydantic)"]
        Routes["REST Endpoints (Scenarios, Runs, Experiments, Metrics)"]
        Worker["Background Experiment Runner (ProcessPoolExecutor)"]
    end

    subgraph Core["Pure Simulation Kernel (Zero Web/DB Imports)"]
        Config["Scenario & Policy Schemas"]
        Sim["SimPy DES Engine (Flights, Turnaround, Resources)"]
        Disrupt["Disruption Injector & Event Log"]
        Opt["Allocation Policies (FCFS, Priority, EDF, CP-SAT)"]
        Graph["NetworkX Delay Propagation & Resilience Analyzer"]
    end

    subgraph Store["Persistence Layer"]
        DB["SQLite / PostgreSQL (Metadata, Run Registry, Metrics)"]
        Files["Parquet / JSON Artifacts (Event Logs, Replications)"]
    end

    Dash <-->|JSON / HTTP| Routes
    Routes --> DB
    Routes --> Worker
    Worker --> Config
    Config --> Sim
    Disrupt --> Sim
    Opt <--> Sim
    Sim --> Graph
    Graph --> Files
    Graph --> DB
```

### Key Architectural Invariants
1. **Headless Simulation Core:** The simulation package must run cleanly via CLI or `pytest` with **zero imports** from `fastapi`, `sqlalchemy`, or UI code.
2. **Event-Sourced Log as Single Source of Truth:** The DES emits structured, immutable events (`flight_id`, `tail_id`, `event_type`, `resource_id`, `sim_time`, `scheduled_time`, `wait_reason`, `blocking_entity`). Delay propagation, KPIs, Gantt charts, and recovery curves are *all* derived deterministically from this log.
3. **Common Random Numbers (CRN) Support:** Separate RNG streams (`arrival_rng`, `turnaround_rng`, `disruption_rng`) ensure changing a scheduling policy does not perturb the underlying stochastic shock sequence.
4. **Immutable Experiment Provenance:** Every run persists `{run_id, scenario_hash, policy_name, seed, code_version, created_at, parameter_provenance}`.

---

## 9. Risk Register & Mitigation Strategies

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| **Scope creep into UI/features over OR depth** | High | High | Gate UI work strictly behind verified CLI engine + passing baseline experiments. |
| **Toy model lacking credibility** | Medium | High | Use real tail-rotation/schedule structure if approved (D2-D); document every assumption with sensitivity sweeps. |
| **Unfair policy comparisons (clairvoyance bias)** | Medium | High | Enforce identical online state snapshots for all policies; document look-ahead window explicitly. |
| **Slow Monte Carlo / CP-SAT runtimes** | Medium | Medium | Profile single-day run early; cap solver time budget per decision epoch; parallelize replications across CPU cores. |
| **Nondeterministic simulation bugs** | Medium | High | Explicit seeded RNG streams, deterministic tie-breakers (e.g., `(priority, scheduled_time, flight_id)`), and determinism unit tests. |
| **Data gaps misreported as validated truth** | Medium | High | Mandatory provenance labels on all scenario parameters and UI banners marking outputs as *simulated*. |
| **Hidden deadlocks in coupled resources** | Low–Medium | High | Strict lock hierarchy + hold-buffer states + automated invariant & deadlock tests. |

---

## 10. Refined Phased Development Roadmap

Refining the provisional 8-phase plan so **scientific verification precedes UI construction**:

| Phase | Name | Key Outputs | Exit Gate / Acceptance Criteria |
| --- | --- | --- | --- |
| **1** | **Project Initiation & Feasibility** *(Current)* | This assessment + Open Decision Register | User approves decisions D1–D8 |
| **2** | **Formal Specification & Research Design** | The 8 initial markdown docs (`README.md`, `RESEARCH_PROBLEM.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `SIMULATION_METHODOLOGY.md`, `DATA_STRATEGY.md`, `ROADMAP.md`, `TECH_STACK.md`) | Internal consistency check; all assumptions & hypotheses documented |
| **3** | **Literature & Data Preparation** | Targeted OR/DES literature synthesis + (if approved) data schema/ingestion adapter + synthetic generator spec | Reproducible fixture datasets + provenance table ready |
| **4** | **Headless DES Core & Verification** | `SimPy` engine, turnaround DAG, resource locks, event logger, `NetworkX` causal delay graph | Unit/invariant tests pass; analytical queueing checks; deterministic seed reproduction |
| **5** | **Disruptions, Policies & Experiment Runner** | 3 MVP disruptions, FCFS/Priority/EDF/CP-SAT policies, CRN Monte Carlo CLI runner, resilience metrics | Complete baseline vs. disrupted experiment matrix exported cleanly to JSON/Parquet |
| **6** | **Backend API & Persistence Integration** | `FastAPI` REST service, `SQLAlchemy` metadata store, background runner | Integration tests (`HTTPX`) pass; runs reproduce CLI outputs identically |
| **7** | **Frontend Control-Room Dashboard** | `React` + `TS` + `Plotly` UI consuming real simulated API outputs | Clear "SIMULATED DATA" labeling; Gantt, propagation graph, recovery curves, and scenario diff work end-to-end |
| **8** | **Validation, Statistical Analysis & Final Report** | Sensitivity sweeps, statistical significance tests, limitations audit, technical & research documentation | Every claim linked to reproducible experiment artifacts and run IDs |

---

## Next Step (Approval Required)

Please review and confirm your preferences on **Decisions D1–D8** in Section 4 (or approve the recommended defaults). Once approved, I will proceed to **Phase 2: drafting the 8 internally consistent specification documents** (`README.md`, `RESEARCH_PROBLEM.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `SIMULATION_METHODOLOGY.md`, `DATA_STRATEGY.md`, `ROADMAP.md`, `TECH_STACK.md`) in the workspace—still with zero application code or package installs until you approve Phase 4.
