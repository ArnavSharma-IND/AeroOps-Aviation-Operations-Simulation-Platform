# AeroOps — Validation & Verification Report

**Status:** Level 1 Verified · Level 2 Structurally Validated · Level 3 Empirical Deferred

---

## 1. Level 1 — Implementation Verification (Complete)

| Check | Evidence | Status |
| --- | --- | --- |
| Event ordering & monotonic IDs | `test_event_log_and_determinism.py` | **PASS** |
| Flight state transitions & conservation | `test_resources_invariants.py` | **PASS** |
| Runway separation & no-overlap | `test_resources_invariants.py`, `test_phase5_disruptions.py` | **PASS** |
| Stand compatibility & closure reassignment | `test_resources_invariants.py`, `test_phase5_disruptions.py` | **PASS** |
| Turnaround DAG precedence & parallelism | `test_turnaround_dag.py` | **PASS** |
| Deadlock freedom under extreme contention | `test_extreme_contention_no_deadlock` | **PASS** |
| Exact deterministic G/D/1 queueing check | `test_queueing_sanity.py` | **PASS** |
| Critical-path attribution & zero double-counting | `test_phase5_critical_path.py` | **PASS** |
| Signed-int32 OR-Tools seed handling | **Bug found & fixed in Phase 8** (`cpsat.py` `& 0x7FFFFFFF` + regression test) | **PASS** |
| Headless kernel isolation (no web/DB/OR-Tools) | `test_cli_and_isolation.py` | **PASS** |
| API, Alembic migrations, path safety, bounded queue | `test_phase6_api.py` (42/42 backend tests) | **PASS** |
| Frontend lint, unit tests, production build | `tsc --noEmit` (0 err), Vitest (`10/10` as of `202d396`; `7/7` at Phase 8), Vite build (`7.04 s`) | **PASS** |
| Live Chrome CDP browser acceptance (`202d396`) | 55 route × viewport checks, mobile `Escape`/`aria-expanded`, `390×844` zero overflow, `/comparison` 18/18 bars rendered, 0 console/network errors | **PASS** |

---

## 2. Level 2 — Structural & Conceptual Validation (Complete)

- **Monotonic congestion response (RQ1):** Mean delay, P95 delay, and reactionary share increase strictly monotonically across all 4 demand levels and all 3 runway capacity-loss regimes (`0%`, `25%`, `50%`).
- **Expected resource bottleneck behaviour:** Ground crew pool tightening (`20 → 12`) sharply increases delay (`6.53 → 23.69 min`), while excess narrow-stand capacity (`8 → 24`) produces flat delay (`6.152 min`).
- **Policy fairness & non-clairvoyance:** Verified via `SpyPolicy` test confirming unannounced disruption end times remain `None` inside `OnlineStateSnapshot`.
- **Negative result integrity:** Myopic CP-SAT performed worse than `FCFS`/`EDF` under severe closure — confirming the simulator does **not** hardcode or bias optimisation policies toward winning.

---

## 3. Level 3 — Empirical Validation (Deferred)

**Not claimed.** Real-world empirical validation requires ingested historical reference data (e.g., manual US BTS On-Time Performance extract + holdout distributional calibration), which remains deferred outside Phase 8 scope.
