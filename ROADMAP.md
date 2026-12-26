# AeroOps — Phased Development Roadmap

**Document Status:** Phase 2 Specification (reflects approved decisions D1–D8)

> **Guiding Principle:** Simulation verification, causal delay attribution, and reproducible CRN experiments **strictly precede** backend polish and frontend dashboard development.

---

## 1. Phase Overview

```mermaid
flowchart LR
    P1["Phase 1: Initiation & Feasibility (Approved)"] --> P2["Phase 2: Formal Specs (Current)"]
    P2 --> P3["Phase 3: Literature & Data Prep"]
    P3 --> P4["Phase 4: Headless DES Core & Verification"]
    P4 --> P5["Phase 5: Disruptions, Policies & Experiments"]
    P5 --> P6["Phase 6: FastAPI & Persistence"]
    P6 --> P7["Phase 7: React Control-Room UI"]
    P7 --> P8["Phase 8: Validation & Final Report"]
```

---

## 2. Detailed Phases, Milestones & Acceptance Criteria

### Phase 1 — Project Initiation & Research Feasibility *(Completed & Approved)*
- **Outputs:** `phase1_initiation_assessment.md`; decisions D1–D8 approved with mandatory clarifications.

### Phase 2 — Formal Specification & Research Design *(Current)*
- **Outputs:** All 8 internally consistent specification docs (`README.md`, `RESEARCH_PROBLEM.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `SIMULATION_METHODOLOGY.md`, `DATA_STRATEGY.md`, `ROADMAP.md`, `TECH_STACK.md`).
- **Exit Gate:** User reviews and approves Phase 2 documents; internal consistency verified; zero application code written.

### Phase 3 — Literature Review & Data Preparation
- **Key Tasks:**
  1. Focused review of airport DES, turnaround critical-path modelling, delay propagation graphs, and rolling-horizon runway/gate scheduling literature (to ground default turnaround bounds and RQ baselines).
  2. Define concrete repository layout (`pyproject.toml`, `src/aeroops_sim`, `src/aeroops_data`, `src/aeroops_cli`, `tests/`) and approve dependency list.
  3. Build deterministic synthetic schedule generator + 20–40 flight validation fixture.
  4. (Optional within Phase 3) Define and test US BTS On-Time Performance ingestion/cleaning script on a single representative period with provenance tags.
- **Dependencies:** Phase 2 approval.
- **Exit Gate:** Literature notes with real, verified citations; schema-validated synthetic fixture and baseline day scenario ready with explicit provenance tags.

### Phase 4 — Headless DES Core & Level 1 Verification
- **Key Tasks:**
  1. Implement `aeroops_sim.schemas`, `aeroops_sim.rng` (3 independent CRN streams), and immutable `EventLog`.
  2. Implement SimPy DES kernel: runways (1–2), compatible parking stands/gates, aggregate ground handling crew pool, apron/departure buffers.
  3. Implement turnaround precedence DAG (`Deboard → {Clean, Fuel, Bag, Cater} → Board → Pushback`).
  4. Implement `NetworkX` causal delay propagation graph and primary vs. reactionary delay decomposition.
  5. Implement `FCFS` baseline policy.
- **Dependencies:** Phase 3 exit gate.
- **Exit Gate (Level 1 Verification):**
  - Automated `pytest` suite passes (unit, entity conservation, DAG precedence, no double-booking, no deadlocks).
  - Exact deterministic seed-replay test passes.
  - Analytical queueing sanity check passes on limiting single-runway fixture.
  - Zero web/DB imports inside `aeroops_sim`.

### Phase 5 — Disruptions, Policies & CRN Experiment Runner
- **Key Tasks:**
  1. Implement 3 MVP disruptions (runway capacity reduction/closure, gate closure, turnaround multiplier) on `disruption_rng`.
  2. Implement `Priority`, `EDF`, and `RollingHorizon_CP_SAT` (OR-Tools CP-SAT with timeout fallback) under identical `OnlineStateSnapshot` horizons.
  3. Implement proactive slot resequencing vs. reactive dispatching modes (**RQ3**).
  4. Implement bi-objective metrics (**Mean**, **P95**), secondary diagnostics, and 4-component resilience vector (`ΔD_peak`, `T_r`, `L_int`, `R_aff`).
  5. Implement headless CLI batch CRN runner (`aeroops_cli`) exporting Parquet/JSON + paired statistical tests (Wilcoxon/t-test with Holm-Bonferroni correction).
  6. Execute full **RQ1, RQ2, RQ3** baseline experiment matrices (30–100 CRN replications).
- **Dependencies:** Phase 4 exit gate.
- **Exit Gate (Level 2 Structural Validation):**
  - Monotonicity checks pass (lower capacity never reduces mean delay under CRN).
  - RQ1/RQ2/RQ3 results reproducible from CLI with saved run IDs, scenario hashes, and provenance records.
  - Solver runtime profile confirms feasibility of replication budget.

### Phase 6 — Backend API & Persistence Integration
- **Key Tasks:**
  1. Implement SQLAlchemy metadata schema (SQLite local default) and Parquet artifact reader/writer.
  2. Implement FastAPI REST routers per [ARCHITECTURE.md](./ARCHITECTURE.md).
  3. Integrate `ProcessPoolExecutor` background runner for non-blocking CRN experiment execution.
- **Dependencies:** Phase 5 exit gate.
- **Exit Gate:** `HTTPX` integration tests pass; API-executed run reproduces CLI event log and KPIs bit-for-bit for the same `(scenario_hash, policy, seed)`.

### Phase 7 — Frontend Control-Room Dashboard
- **Key Tasks:**
  1. Scaffold `React` + `TypeScript` + `Vite` + `Plotly` app with aviation control-room aesthetic (dark navy foundation, muted cyan/blue accents, amber delay warnings, green recovered states).
  2. Build 5 MVP views: Overview Dashboard, Flight Schedule & Timeline, Aircraft Turnaround Gantt, Delay Propagation Graph, Scenario Comparison & Recovery Curves (including Mean vs. P95 Pareto plot).
  3. Add persistent `"SIMULATED / EXPERIMENTAL DATA"` banner and parameter provenance inspector.
- **Dependencies:** Phase 6 exit gate.
- **Exit Gate:** All views render strictly from real API simulation outputs (zero hardcoded mock data); responsive layout and clean error/loading states verified.

### Phase 8 — Validation Synthesis, Sensitivity Analysis & Final Report
- **Key Tasks:**
  1. Run sensitivity sweeps over key `MODEL_ASSUMPTION` parameters (e.g., crew pool size, separation headway, turnaround variance, look-ahead horizon `H`).
  2. Decide whether Level 3 empirical comparison is feasible and warranted; if not, state explicitly why not.
  3. Write final research report, limitations audit, reproduction instructions, and demo walkthrough.
- **Dependencies:** Phase 7 exit gate.
- **Exit Gate:** Every claim in the final report traces directly to a reproducible experiment artifact, run ID, and statistical test output.

---

## 3. Top Program Risks & Mitigations

| Risk | Mitigation Built Into Roadmap |
| --- | --- |
| Premature UI work hiding flawed DES logic | UI gated strictly behind Phases 4–5 verification & experiment matrices |
| CP-SAT solver latency blowing up Monte Carlo runs | Time-capped epochs + early profiling in Phase 5 + `EDF` timeout fallback + parallel workers |
| Unfair policy comparisons (clairvoyance bias) | Single `OnlineStateSnapshot` policy contract enforced at architecture level |
| Real-world data gaps mislabelled as empirical truth | Mandatory 5-tier provenance taxonomy on every input and chart |
| Scope creep into secondary resource pools | Deferred past MVP unless RQ1/RQ2 sensitivity analysis shows aggregate crew pool masks a dominant bottleneck |
