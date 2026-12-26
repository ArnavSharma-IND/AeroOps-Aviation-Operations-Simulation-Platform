# AeroOps — Phase 5 Completion Report

**Document Status:** Phase 5 Complete — Stopped & Awaiting Approval Before Phase 6

> [!IMPORTANT]
> **No Phase 6 work started.** FastAPI, SQLAlchemy, and frontend dependencies were **not** installed. All smoke-run outputs below are `SIMULATION_OUTPUT` artifacts generated from `SYNTHETIC_INPUT` scenarios—no empirical validation or RQ1 crossover threshold is claimed.

---

## 1. Files Created & Modified

### Created (Code & Tests)
- `src/aeroops_opt/__init__.py` & `src/aeroops_opt/cpsat.py` — Isolated OR-Tools `RollingHorizonCPSATPolicy` (single-threaded reproducible CP-SAT + `EDF` fallback).
- `src/aeroops_sim/resilience.py` — Independent 4-component resilience vector (`peak_delay_degradation_min`, `time_to_recovery_min`, `integral_delay_loss`, `affected_flight_ratio`).
- `src/aeroops_sim/stats.py` — Paired t-test, Wilcoxon signed-rank test, 95% Student-t CI, paired Cohen's `d_z`, and Holm-Bonferroni adjustment.
- `src/aeroops_sim/experiments.py` — Reproducible CRN batch runner (`ExperimentConfig`, `derive_replication_seeds`, `run_crn_experiment`) persisting JSON + Parquet artifacts.
- `tests/test_phase5_policies.py` — Multi-flight runway queue competition, CP-SAT determinism/fallback, and unannounced disruption horizon check.
- `tests/test_phase5_disruptions.py` — Runway closure, runway capacity reduction, stand closure/reassignment, and targeted turnaround duration multiplier.
- `tests/test_phase5_critical_path.py` — Critical-path backward-pass identification and zero double-counting invariants.
- `tests/test_phase5_resilience_and_stats.py` — Hand-calculable recovered/unrecovered resilience fixtures, exact Holm-Bonferroni math, paired test edge cases, and CRN experiment determinism/persistence.

### Created (Documentation)
- [EXPERIMENT_METHODOLOGY.md](./EXPERIMENT_METHODOLOGY.md)
- [POLICY_COMPARISON.md](./POLICY_COMPARISON.md)
- [DISRUPTION_AND_RESILIENCE_METRICS.md](./DISRUPTION_AND_RESILIENCE_METRICS.md)
- [PHASE_5_COMPLETION_REPORT.md](./PHASE_5_COMPLETION_REPORT.md)

### Modified
- `pyproject.toml`, `uv.lock` — Added optional extra `opt = ["ortools>=9.11,<10.0"]` and registered `src/aeroops_opt`.
- `src/aeroops_sim/schemas.py` — Added `DisruptionType`, `DisruptionSpec`, and `ScenarioConfig.disruptions`.
- `src/aeroops_sim/events.py` — Added `DISRUPTION_START`, `DISRUPTION_END`, `RUNWAY_SLOT_ASSIGNED`.
- `src/aeroops_sim/policies.py` — Added `ActiveDisruptionView`, `PriorityPolicy`, `EDFPolicy`, and extended `OnlineStateSnapshot`.
- `src/aeroops_sim/resources.py` — Added runway closures, headway multipliers, stand closures, and closed-stand blocker reporting.
- `src/aeroops_sim/engine.py` — Replaced singleton runway evaluation with central multi-flight `_runway_dispatcher()` and `_run_disruption()`.
- `src/aeroops_sim/analytics.py` — Added critical-path-bounded primary vs. reactionary attribution and fixed `RUNWAY_SLOT_ASSIGNED` duplicate wait-edge accumulation caught by regression test.
- `src/aeroops_sim/__init__.py` — Exported new Phase 5 APIs (and `SimulationResult`).
- `src/aeroops_cli/main.py` — Added `--policy` option to `run` and new `aeroops experiment` subcommand.
- `README.md`, `ARCHITECTURE.md`, `SIMULATION_METHODOLOGY.md`, `REQUIREMENTS.md` — Updated for Phase 5 alignment.

---

## 2. Dependencies Installed

Installed via `uv sync --extra opt` (Python `3.13.3`, `uv.lock` updated):
- Direct addition: **`ortools==9.15.6755`** (inside optional `opt` extra; non-CP-SAT policies require zero OR-Tools).
- Transitive additions (4): `absl-py==2.5.1`, `immutabledict==4.3.1`, `protobuf==6.33.6` (plus editable `aeroops==0.1.0`).
- **Not installed:** `fastapi`, `sqlalchemy`, `uvicorn`, frontend/Node packages.

---

## 3. Commands Executed & Outcomes

- `uv sync --extra opt` → Resolved 25 packages, installed `ortools==9.15.6755`.
- `uv run ruff check src tests` → **All checks passed (0 errors).**
- `uv run pytest -v` → **36 passed, 0 failed in 6.83s** (all 22 Phase 4 tests preserved + 14 new Phase 5 tests).
- `uv run aeroops run --preset fixture_small --policy RollingHorizon_CP_SAT --seed 42` → Completed (`all_flights_completed: true`, `440` events, `24` nodes, `35` edges; exact attribution `primary_delay_min: 12.0 + reactionary_delay_min: 550.8 = total_delay_min: 562.8`).
- `uv run aeroops experiment --experiment-id smoke_p5 --policies FCFS,Priority,EDF,RollingHorizon_CP_SAT --disruption runway_closure --rotations 40 --runways 1 --replications 3 --master-seed 2026 --out-dir outputs/smoke_p5` → Completed cleanly; persisted `config.json`, `summary.json`, `comparisons.json`, `replications.parquet`.

### Regression Caught & Fixed
- **Double-counted runway edge wait:** Adding `RUNWAY_SLOT_ASSIGNED` caused Phase 4's `test_resource_contention_edge_captured_for_simultaneous_arrivals` to report `6.0` instead of `3.0` (summing both audit and execution events). Fixed in `src/aeroops_sim/analytics.py` by skipping `RUNWAY_SLOT_ASSIGNED` during edge/raw-wait accumulation; regression test now passes cleanly.

---

## 4. Smoke-Test CRN Experiment Notes (`smoke_p5`)
- **Scale:** 40 rotations (80 flights), 1 runway, 60-min `RWY-01` closure, 4 policies, `n_pairs = 3` replications (smoke test only — *not* a powered research conclusion).
- **Example output (`rwy_closure`):**
  - `FCFS` mean delay `1.600 min`, P95 `6.119 min`.
  - `Priority` mean delay `1.625 min`, P95 `5.480 min` (Holm-adjusted `p = 1.0`, `significant_at_alpha = false`).
  - `EDF` & `RollingHorizon_CP_SAT` mean delay `1.600 min`, P95 `5.839 min` (Holm-adjusted `p = 1.0`, `significant_at_alpha = false`).
- **Interpretation:** Zero claims of statistical significance or policy superiority are made from this 3-seed smoke run. Full `30–100` replication stressed sweeps are ready to execute whenever authorised.

---

## 5. Known Limitations & Deferred Work

1. **RQ3 proactive pre-arrival slot resequencing:** All 4 policies currently operate on the online pending runway queue (`APPROACH_READY` / `DEPARTURE_REQUESTED`). True pre-arrival slot resequencing (tentative slot reassignment/ground-holding over `[t, t+H]` before flights enter the physical queue) is deferred as a dedicated follow-up extension for RQ3.
2. **RQ1 crossover threshold `ρ*`:** The measurement pipeline is implemented, **but the crossover threshold has NOT been established yet**—a full `(ρ, δ_r)` CRN grid experiment has not yet been run.
3. **Full-scale 30–100 replication study:** Only a 3-seed CLI smoke experiment was executed in Phase 5.
4. **Level 3 empirical validation:** Deferred pending optional manual US BTS dataset ingestion.

---

## 6. Completion Criteria Status

| # | Criterion | Status |
| --- | --- | --- |
| 1 | All 22 Phase 4 tests remain passing | **Met** |
| 2 | New Phase 5 tests pass (14 tests) | **Met** |
| 3 | Ruff passes (0 errors) | **Met** |
| 4 | Multi-flight runway policy competition works | **Met** |
| 5 | CP-SAT integration is functional, isolated & bounded | **Met** |
| 6 | Critical-path delay attribution works (no double-counting) | **Met** |
| 7 | All 3 disruption categories work | **Met** |
| 8 | All 4 independent resilience metrics implemented | **Met** |
| 9 | CRN experiments reproducible & persisted (JSON/Parquet) | **Met** |
| 10 | Statistical comparison outputs verified | **Met** |
| 11 | Documentation updated & created | **Met** |
| 12 | `PHASE_5_COMPLETION_REPORT.md` complete | **Met** |

*Stopped cleanly after Phase 5. Awaiting explicit approval before Phase 6.*
