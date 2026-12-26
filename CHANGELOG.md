# Changelog

All notable milestones and post-Phase-8 corrections for **AeroOps** are recorded in this file.

The platform is a research-oriented discrete-event simulation (DES) framework. Outputs are experimental simulation artifacts (`SYNTHETIC_INPUT` / `SIMULATION_OUTPUT`), not live ATC, surveillance, or certified safety data.

## [v1.0.0-research] — 2026-12-26 (Candidate)

### Post-Phase-8 Corrections & QA

- **`202d396` — Frontend accessibility and responsive QA (`fix: complete frontend accessibility and responsive QA`)**
  - Added `Escape` key handler (with cleanup) and `aria-expanded` state on `MobileNavigation`.
  - Fixed mobile `390×844` inner `body.scrollWidth` overflow on `/overview`, `/archive`, and `/delays` while preserving intentional `.overflow-x-auto` table scrolling.
  - Added `isAnimationActive={false}` to the three `<Bar>` series on `/comparison` so all 18 bars render deterministically under React 19 + Recharts 2.15.1.
  - Verified live via Chrome CDP (`http://127.0.0.1:9222`), 42 backend tests, and 10 frontend Vitest tests (0 console/network errors).
- **`31d64f6` — Cohen's `d_z` near-zero-variance correction (`fix: guard Cohen's dz against near-zero paired variance`)**
  - Added scale-aware zero-variance guard (`1e-12 * max(1.0, max|a|, max|b|)`) in `src/aeroops_sim/stats.py` returning `cohens_dz = None`, `paired_t_stat = None`, and `paired_t_pvalue = None` with `zero_variance_note` rather than emitting spurious floating-point magnitudes.
  - Updated frontend Policy Comparison table to display `N/A` cleanly with tooltip and added backend/frontend regression tests.
- **`85e2f27` — Cinematic frontend redesign (`frontend: implement cinematic AeroOps design system`)**
  - Applied monochrome `#000000` ECHOID-inspired design system with `Sora` (200/300/400) and `JetBrains Mono` (300/400/500), full-bleed landing page, unified `AppShell`, and redesigned all 10 operational routes.
- **`8aa7350` — Research conclusions and documentation alignment (`research: align hypothesis conclusions and documentation with evidence`)**
  - Aligned `README.md`, `RESEARCH_PROBLEM.md` (`Recharts`, not `Plotly`), `EXPERIMENTAL_RESULTS.md`, `STATISTICAL_ANALYSIS_REPORT.md`, `FINAL_RESEARCH_REPORT.md`, and `PHASE_8_COMPLETION_REPORT.md`.
  - Marked original **H2b** as **NOT ESTABLISHED** (no per-priority-class subgroup outcomes persisted in Phase 8 artifacts), clarified **RQ1** crossover as model-conditional, and separated raw paired-t `p`, raw Wilcoxon `p`, unadjusted 95% Student-t CIs, Cohen's `d_z`, and Holm-Bonferroni-adjusted Wilcoxon `p`.

### Development Phases (Phases 1–8)

- **`5665079` — Phase 8: Research Evaluation and Validation**
  - Executed RQ1 (`360` runs), RQ2 (`240` runs, `2,046` CP-SAT solves, `0` fallbacks), and sensitivity experiments.
  - Fixed signed-int32 `SatParameters.random_seed` handling in `src/aeroops_opt/cpsat.py`.
  - Delivered `FINAL_RESEARCH_REPORT.md`, `EXPERIMENTAL_RESULTS.md`, `STATISTICAL_ANALYSIS_REPORT.md`, `VALIDATION_AND_VERIFICATION_REPORT.md`, `REPRODUCIBILITY_REPORT.md`, `LIMITATIONS_AND_FUTURE_WORK.md`, and `PHASE_8_COMPLETION_REPORT.md`.
- **`1476fc5` — Phase 7: Frontend Development & Full-Stack Integration**
  - Implemented 10-view React 19 / TypeScript / Vite / Tailwind CSS / Recharts / TanStack Query frontend connected to `/api/v1`.
- **`fbfba6e` — Phase 6: API, Persistence & Backend Integration**
  - Implemented versioned FastAPI REST API (`/api/v1`), SQLAlchemy 2.x models, Alembic migrations, SQLite default persistence, and `BoundedJobExecutor`.
- **`4f175f2` — Phase 5: Disruptions, Policies & CRN Experiment Runner**
  - Implemented multi-flight runway queue dispatching (`FCFS`, `Priority`, `EDF`, isolated `RollingHorizon_CP_SAT`), runway/stand/turnaround disruptions, critical-path-bounded delay attribution, 4-component resilience vector, and paired CRN batch experiment runner with statistics.
- **`9c96783` — Phase 4: Headless DES Core & Level 1 Verification**
  - Established `uv` + Python `3.13.3` environment, headless `SimPy` simulation kernel, turnaround DAG, immutable event log, `PCG64` RNG streams, NetworkX delay graph, synthetic wave-bank generator, CLI, and 22 Level 1 verification tests.
- **`fb78423` — Phase 3: Literature Review & Data Preparation**
  - Completed literature review, research gap analysis, US BTS data source audit, schema specification, synthetic generation spec, and parameter calibration report.
- **`2da9748` — Phase 2: Formal Specification & Research Design**
  - Authored `README.md`, `RESEARCH_PROBLEM.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md`, `SIMULATION_METHODOLOGY.md`, `DATA_STRATEGY.md`, `ROADMAP.md`, and `TECH_STACK.md`.
- **`01fd484` — Phase 1: Initiation & Feasibility Assessment**
  - Established project scope, research direction, and approved decisions `D1–D8`.

### Explicitly Deferred Scope (Not Included in `v1.0.0-research`)

- **H2b subgroup evidence:** Per-priority-class (`HIGH`, `STANDARD`, `LOW`) delay outcomes were not persisted in Phase 8 artifacts.
- **RQ3 proactive pre-arrival slot resequencing:** True pre-arrival slot control/ground-holding before `APPROACH_READY` is deferred.
- **Level 3 empirical validation:** Manual US BTS On-Time Performance ingestion and holdout calibration are deferred.
- **API & executor extensions:** Raw per-flight causal DAG adjacency endpoints, continuous bucketed recovery-curve endpoints, server-side scenario generator endpoint, and persistent restart-recoverable job execution are deferred.
- **Disaggregated resource pools & auth:** Dedicated fuel, baggage, catering, and maintenance pools, as well as authentication/TLS for multi-user deployment, are deferred.
