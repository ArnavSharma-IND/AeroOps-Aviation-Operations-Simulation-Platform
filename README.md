# AeroOps

**Aviation Operations Simulation & Decision-Support Research Platform**

> **Research Direction:** *"A Discrete-Event Simulation Framework for Airport Resource Allocation, Flight Delay Propagation and Operational Resilience."*

> **Status:** Phase 8 — Final Validation, Experimental Evaluation & Research Refinement complete. Level 1 Verified, Level 2 Structurally Validated, Level 3 Empirical Deferred.

---

## 1. Boundary Statement

AeroOps is a **simulation and decision-support research platform**. All outputs are experimental simulation artifacts intended for academic analysis, algorithm comparison, and methodology development.

AeroOps is **not**:
- An air traffic control (ATC) system or movement-instruction tool.
- A real-time aircraft surveillance or flight-tracking system.
- A certified aviation safety model or operational management system.

Simplified operational rules used in the simulator are explicit research assumptions (`MODEL_ASSUMPTION`), not certified aviation operating procedures.

---

## 2. Problem Statement

Airports operate as tightly coupled queueing networks where runways, compatible parking stands/gates, aircraft turnaround activities, and ground handling crews share finite capacity. Under high demand or bounded disruptions (e.g., temporary runway closure, gate outage, or turnaround slowdown), a single primary delay propagates across shared resources and aircraft tail rotations into disproportionate reactionary delays.

Evaluating resource-allocation and recovery policies fairly requires a **reproducible, controlled simulation testbed** that enforces identical random shock sequences and identical information horizons across competing policies—something passive dashboards or offline clairvoyant optimisers cannot provide.

---

## 3. Research Scope & Core Capabilities

Per the approved Phase 1 decisions (**D1–D8**):

| Area | Approved Scope |
| --- | --- |
| **Airport Archetype (D1)** | Generic, parameterised single-hub airport |
| **Data Strategy (D2)** | Hybrid: public flight schedules & tail rotations (proposed backbone: US BTS On-Time Performance) + synthetic generator for controlled experiments |
| **Simulation Scale (D3)** | 20–40 flights (validation fixtures); 120–300 flights/day (baseline); 30–100 Monte Carlo replications with Common Random Numbers (CRN) |
| **MVP Resources (D4)** | 1–2 configurable runways, compatible parking stands/gates, aggregate ground handling crew pool (dedicated sub-pools deferred) |
| **Turnaround Model (D5)** | Precedence DAG: `Deboard → {Cleaning, Refuelling, Baggage, Catering} → Boarding → Pushback` |
| **Evaluation (D6)** | Bi-objective primary comparison (**Mean flight delay**, **P95 flight delay**) + resilience metric vector (**peak delay degradation**, **time to recovery**, **integral delay loss**, **affected-flight ratio**) |
| **Research Questions (D7)** | RQ1 (runway loss vs. reactionary crossover), RQ2 (policy comparison), RQ3 (proactive resequencing vs. reactive dispatch) |
| **Validation Target (D8)** | Level 1 (Verification) + Level 2 (Face/Structural Validation); Level 3 (Empirical) deferred until suitable reference data & methodology exist |

---

## 4. Technology Stack

Summary (full rationale and alternatives in [TECH_STACK.md](./TECH_STACK.md)):

- **Simulation & Analytics:** Python, SimPy, NumPy, Pandas, NetworkX, SciPy, Google OR-Tools (CP-SAT, recommended for constraint-aware scheduling), PyArrow/Parquet.
- **Backend:** FastAPI, Pydantic, SQLAlchemy, SQLite (local default), PostgreSQL (optional later).
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Recharts, React Router, TanStack Query, Lucide React.
- **Quality & Reproducibility:** Pytest, HTTPX, Ruff, Git/GitHub.

---

## 5. Architecture Overview

AeroOps uses a **modular monolith** with a headless, pure-Python simulation kernel (`aeroops_sim`) completely decoupled from FastAPI, SQLAlchemy, and React. An immutable, event-sourced operational log serves as the single source of truth for delay-propagation DAG construction, KPIs, Gantt timelines, and recovery curves. See [ARCHITECTURE.md](./ARCHITECTURE.md).

---

## 6. Development Progress

Tracked in full (with Git commit hashes and verification evidence) in [docs/DEVELOPMENT_PROGRESS.md](./docs/DEVELOPMENT_PROGRESS.md).

| Phase | Title | Status | Report |
| --- | --- | --- | --- |
| 1 | Project Initiation & Feasibility Assessment | [x] Completed | [phase1_initiation_assessment.md](./docs/phase1_initiation_assessment.md) |
| 2 | Formal Specification & Research Design | [x] Completed | Core specs (`RESEARCH_PROBLEM.md`, `ARCHITECTURE.md`, etc.) |
| 3 | Literature Review & Data Preparation | [x] Completed | [PHASE_3_COMPLETION_REPORT.md](./PHASE_3_COMPLETION_REPORT.md) |
| 4 | Headless DES Core & Level 1 Verification | [x] Completed | [PHASE_4_COMPLETION_REPORT.md](./PHASE_4_COMPLETION_REPORT.md) |
| 5 | Disruptions, Policies & CRN Experiment Runner | [x] Completed | [PHASE_5_COMPLETION_REPORT.md](./PHASE_5_COMPLETION_REPORT.md) |
| 6 | Backend API & Persistence Integration | [x] Completed | [PHASE_6_COMPLETION_REPORT.md](./PHASE_6_COMPLETION_REPORT.md) |
| 7 | Frontend Control-Room Dashboard | [x] Completed | [PHASE_7_COMPLETION_REPORT.md](./PHASE_7_COMPLETION_REPORT.md) |
| 8 | Validation, Statistical Evaluation & Final Report | [x] Completed | [PHASE_8_COMPLETION_REPORT.md](./PHASE_8_COMPLETION_REPORT.md) |

Detailed milestones, dependencies, and acceptance criteria are tracked in [ROADMAP.md](./ROADMAP.md).

---

## 7. Quickstart (Reproducible `uv` & Frontend Setup)

```powershell
# Pin Python 3.13.3 (.python-version) and install locked dependencies
# Use `uv sync` alone for the headless DES kernel, or include optional extras:
uv sync --extra opt --extra api

# Install locked frontend dependencies
npm --prefix frontend ci

# Run backend lint checks and verification test suite
uv run ruff check src tests
uv run pytest -v

# Run frontend typecheck, unit tests, and production build
npm --prefix frontend run lint
npm --prefix frontend run test
npm --prefix frontend run build

# Start FastAPI backend (default SQLite persistence: ./outputs/aeroops.db)
uv run uvicorn aeroops_api.main:app --host 127.0.0.1 --port 8000

# Start React/Vite frontend development server (in a separate terminal)
npm --prefix frontend run dev

# Generate a deterministic 24-flight fixture and run the headless FCFS CLI
uv run aeroops generate --preset fixture_small --seed 42 --out outputs/fixture_small.json
uv run aeroops run --scenario-json outputs/fixture_small.json --seed 42 --events-parquet outputs/events.parquet

# Run a 160-flight synthetic single-hub wave day with any policy
uv run aeroops run --preset wave_day --policy EDF --rotations 80 --runways 2 --seed 42

# Run a reproducible CRN batch experiment comparing all 4 policies under runway closure
uv run aeroops experiment --experiment-id smoke_p5 --policies FCFS,Priority,EDF,RollingHorizon_CP_SAT --disruption runway_closure --rotations 40 --runways 1 --replications 3 --master-seed 2026 --out-dir outputs/smoke_p5
```

---

## 8. Specification & Research Report Index

1. [README.md](./README.md) — Project overview, scope, and navigation.
2. [RESEARCH_PROBLEM.md](./RESEARCH_PROBLEM.md) — Problem formulation, RQs, falsifiable hypotheses, variables, and contributions.
3. [REQUIREMENTS.md](./REQUIREMENTS.md) — Functional, non-functional, user roles, use cases, and constraints.
4. [ARCHITECTURE.md](./ARCHITECTURE.md) — Modular monolith design, component boundaries, data flow, and API surface.
5. [SIMULATION_METHODOLOGY.md](./SIMULATION_METHODOLOGY.md) — DES formulation, turnaround DAG, policies, delay attribution, resilience vector, and verification.
6. [DATA_STRATEGY.md](./DATA_STRATEGY.md) — Provenance taxonomy, hybrid dataset design, synthetic generator, and validation boundaries.
7. [ROADMAP.md](./ROADMAP.md) — Phased execution plan, gates, and acceptance criteria.
8. [TECH_STACK.md](./TECH_STACK.md) — Technology choices, justifications, alternatives, and integration boundaries.
9. [FINAL_RESEARCH_REPORT.md](./FINAL_RESEARCH_REPORT.md) — Consolidated research synthesis, findings, and references.
10. [EXPERIMENTAL_RESULTS.md](./EXPERIMENTAL_RESULTS.md) — Verbatim Phase 8 RQ1, RQ2, resilience, and sensitivity tables.
11. [STATISTICAL_ANALYSIS_REPORT.md](./STATISTICAL_ANALYSIS_REPORT.md) — Paired CRN comparisons, unadjusted 95% CIs, Cohen's `d_z`, and Holm-Bonferroni Wilcoxon p-values.
12. [VALIDATION_AND_VERIFICATION_REPORT.md](./VALIDATION_AND_VERIFICATION_REPORT.md) — Level 1 verification, Level 2 structural validation, and Level 3 deferral status.
13. [REPRODUCIBILITY_REPORT.md](./REPRODUCIBILITY_REPORT.md) — Environment versions, exact replay results, and reproduction commands.
14. [LIMITATIONS_AND_FUTURE_WORK.md](./LIMITATIONS_AND_FUTURE_WORK.md) — Validity threats, operational limits, and prioritised future work.
15. [CHANGELOG.md](./CHANGELOG.md) — Milestone history and deferred scope summary.
16. [LICENSE](./LICENSE) — MIT License.
17. [CITATION.cff](./CITATION.cff) — Software citation metadata.
