# AeroOps — Phase 4 Implementation & Level 1 Verification Report

**Document Status:** Phase 4 Complete — Awaiting Approval Before Phase 5

> [!IMPORTANT]
> **Validation Boundary (D8):** This report establishes **Level 1 Verification** only (code correctness, invariants, determinism, CRN stability, deadlock freedom, and limiting analytical queueing sanity checks). **Level 2 (structural/face validation) and Level 3 (empirical validation) are NOT claimed from Phase 4 tests alone.**

---

## 1. Directory Structure

```text
AeroOps/
  .python-version                 # Pinned Python 3.13.3 (D9)
  .gitignore
  pyproject.toml                  # Minimal approved dependencies + Ruff/Pytest config (D10)
  uv.lock                         # Locked reproducible dependency graph (D9)
  src/
    aeroops_sim/                  # Headless DES kernel (ZERO web/DB/OR-Tools imports)
      __init__.py
      schemas.py                  # Pydantic v2 models + 5-tier provenance taxonomy
      rng.py                      # 3 independent PCG64 streams + SHA-256 keyed CRN draws
      events.py                   # Immutable EventLog + Parquet/JSON export
      policies.py                 # OnlineStateSnapshot contract + FCFS baseline
      resources.py                # RunwayPool, StandPool, CrewPool (deadlock-safe)
      engine.py                   # SimPy DES kernel, D5 turnaround DAG, curfew handling
      analytics.py                # NetworkX causal DAG, contention_graph, KPIs
    aeroops_data/
      __init__.py
      synthetic.py                # fixture_small (24 flights) + wave_day generator (D11)
    aeroops_cli/
      __init__.py
      main.py                     # CLI (`aeroops generate` / `aeroops run`)
  tests/
    test_schemas.py
    test_rng_crn.py
    test_turnaround_dag.py
    test_resources_invariants.py
    test_event_log_and_determinism.py
    test_delay_attribution.py
    test_queueing_sanity.py
    test_cli_and_isolation.py
  [Phase 1–3 Markdown specs + PHASE_4_COMPLETION_REPORT.md]
```

---

## 2. Implemented Components & Responsibilities

- **`aeroops_sim.schemas`**: Strict Pydantic v2 schemas for `AirportConfig` (1–2 runways validated), `StandConfig` (aircraft class compatibility), `TurnaroundSpec` (all 7 D5 tasks validated), `FlightLegRecord`, `ScenarioConfig` (cross-field link/tail/schedule validation + SHA-256 `canonical_hash()`), `RunProvenance`, `ReplicationMetrics`, and `ProvenanceTag`.
- **`aeroops_sim.rng`**: `RNGStreamManager` using `numpy.random.SeedSequence` + `PCG64` with 3 independent streams (`arrival_rng`, `turnaround_rng`, `disruption_rng`) and cross-platform SHA-256 keyed subtask/jitter sampling for strict CRN stability across policy reordering.
- **`aeroops_sim.events`**: Append-only `EventLog` emitting frozen `OperationalEvent` records with monotonic `event_id`, non-negative duration/wait guards, `wait_reason`, `blocking_entity_id`, and Parquet/JSON export.
- **`aeroops_sim.policies`**: Abstract `AllocationPolicy` consuming strictly bounded `OnlineStateSnapshot` + deterministic `FCFSPolicy`.
- **`aeroops_sim.resources`**:
  - `RunwayPool`: mode compatibility, ROT, separation headway tracking, exact `blocking_flight_id` attribution.
  - `StandPool`: aircraft class compatibility, narrow-stand preservation preference, explicit release notifications.
  - `CrewPool`: aggregate ground handling crew pool with deterministic FIFO waiters and utilisation accrual.
- **`aeroops_sim.engine`**: Headless SimPy DES engine with explicit apron hold buffer (between landing ROT and stand acquisition), D5 turnaround DAG (`deboard → {cleaning, refuelling, baggage, catering} → boarding → pushback`), immediate stand release prior to departure queue buffer, and optional curfew diversion/cancellation.
- **`aeroops_sim.analytics`**: Builds both a strictly acyclic causal flight DAG (`graph`) and the full directed contention graph (`contention_graph`, preserving concurrent mutual crew-wait edges), decomposes primary vs. reactionary wait-minutes, and computes bi-objective primary KPIs (`mean_delay_min`, `p95_delay_min`) plus secondary diagnostics.
- **`aeroops_data.synthetic`**: Deterministic `build_fixture_small()` (24 flights, 12 rotations) and `generate_wave_day_scenario()` (3 Gaussian arrival banks, configurable 1–2 runways, stands, crew pool).
- **`aeroops_cli.main`**: Headless CLI calling `aeroops_sim.run_simulation` directly (identical entry point for future Phase 6 FastAPI backend).

---

## 3. Dependency Installation Summary (D9 & D10)

- **Environment:** `uv 0.13.16`, pinned Python `3.13.3` (`.python-version`, `uv.lock`).
- **Approved direct dependencies installed (9 only):** `simpy==4.1.2`, `numpy==2.5.5`, `pandas==3.1.2`, `networkx==3.7`, `pydantic==2.14.4`, `pyarrow==24.0.0`, `scipy==1.18.1`, `pytest==9.2.0`, `ruff==0.17.8`.
- **Total locked packages (including transitive):** 21 (including editable `aeroops`).
- **Explicitly excluded (not installed):** `ortools`, `fastapi`, `sqlalchemy`, `uvicorn`, frontend/Node packages.

---

## 4. Test Inventory & Results

- **Lint:** `uv run ruff check src tests` → **All checks passed (0 errors).**
- **Tests:** `uv run pytest -v` → **22 passed, 0 failed in 1.88s.**

| Test File | Count | Verifies |
| --- | --- | --- |
| `tests/test_schemas.py` | 5 | 5-tier provenance taxonomy, canonical hash determinism, duplicate/excess runway rejection, mismatched tail link rejection |
| `tests/test_rng_crn.py` | 3 | Keyed subtask draw order invariance (CRN), bounds & wide-body scaling, seed divergence |
| `tests/test_turnaround_dag.py` | 1 | Strict D5 precedence invariants & confirmed parallel ground-task overlap |
| `tests/test_resources_invariants.py` | 2 | Zero overlapping runway ops & headway respected, zero double-booked stands, class compatibility, crew capacity respected, deadlock-free stress test (1 runway / 3 stands / 2 crew / 60 flights) |
| `tests/test_event_log_and_determinism.py` | 4 | Bit-for-bit replay determinism (`fixture_small` & `wave_day`), monotonic event IDs, non-negative durations, Parquet & JSON roundtrip |
| `tests/test_delay_attribution.py` | 3 | DAG acyclicity + rotation edges, simultaneous arrival contention attribution, curfew diversion & linked cancellation |
| `tests/test_queueing_sanity.py` | 2 | Underloaded deterministic zero-delay check; overloaded deterministic G/D/1 exact formula match (`delay_i = i * (headway - interarrival)`) |
| `tests/test_cli_and_isolation.py` | 2 | AST scan proving zero web/DB/OR-Tools imports in `aeroops_sim`; CLI `generate` + `run` Parquet/JSON roundtrip |

### Issues Discovered & Resolved During Verification
1. **SimPy sub-generator delegation (`engine.py`):** Initial `yield self._run_departure(...)` raised `RuntimeError: Invalid yield value` in SimPy; fixed cleanly with `yield from self._run_departure(...)`.
2. **Flight-level mutual crew-wait cycles (`analytics.py`):** Two overlapping turnarounds competing for the shared crew pool can block each other on *different* subtasks, creating a 2-cycle when projected solely onto flight-level nodes. Fixed by keeping `analysis.graph` as a strictly acyclic causal flight DAG (`enforce_dag=True`) while preserving every mutual contention edge in `analysis.contention_graph` (`enforce_dag=False`).

---

## 5. Reproducibility & Smoke-Test Evidence

Executed command:
```powershell
uv run aeroops run --preset wave_day --rotations 80 --runways 2 --seed 42 --run-id smoke-wave-160
```
- **Result (`SIMULATION_OUTPUT`):**
  - `scenario_hash`: `1c5487dea8e4d2e38dbdc9b5bb78873da4d173c9903a7a30845e0d8a1668838c`
  - `all_flights_completed`: `true` (80 arrivals + 80 departures, 0 cancelled, 0 diverted, 0 incomplete)
  - `events_emitted`: `2722`
  - `graph_nodes`: `160`, `graph_edges`: `115`
  - `mean_delay_min`: `0.119`, `p95_delay_min`: `0.103`, `max_delay_min`: `6.273`, `mean_turnaround_min`: `58.515`
  - *Note:* Low baseline delay on this smoke test reflects an uncongested 2-runway / 22-stand / 24-crew default config; stressed `(ρ, δ_r)` sweeps belong to Phase 5 (**RQ1–RQ3**).

---

## 6. Known Limitations & Unresolved Issues

1. **Wait-minute sum vs. schedule-deviation delay:** `primary_delay_min` and `reactionary_delay_min` currently sum event-level wait durations across *individual turnaround subtasks* and departure requests, so `reactionary_delay_min` can exceed `total_delay_min` (which measures arrival/departure schedule deviation). In Phase 5, we should add critical-path-projected attribution alongside cumulative subtask wait-minutes so **RQ1** crossover ratios (`ρ*`) are strictly bounded and non-overlapping.
2. **Simultaneous runway queue selection hook:** `AirportDES` currently evaluates `policy.select_runway_request(...)` immediately upon arrival/readiness against the singleton request when reserving a slot ahead of time. Phase 5 **must** introduce a true pending runway dispatch queue (epoch-batched or release-time selection) so `Priority`, `EDF`, and `RollingHorizon_CP_SAT` actually compete over multi-flight queues!
3. **Disruptions not yet implemented:** Runway capacity reduction, stand closure, and turnaround multiplier disruptions are scoped for Phase 5.
4. **No Level 2/3 validation claims:** Structural monotonicity sweeps (Level 2) belong to Phase 5; empirical validation (Level 3) remains deferred.

---

## 7. Acceptance Criteria Evidence Matrix

| Criterion | Status | Evidence |
| --- | --- | --- |
| Pinned Python + `uv` + `uv.lock` | **Met** | `.python-version` (`3.13.3`), `pyproject.toml`, `uv.lock` |
| Approved Phase 4 deps only | **Met** | 9 direct deps only; no OR-Tools/FastAPI/SQLAlchemy/frontend |
| Headless kernel isolation | **Met** | `test_simulation_kernel_has_no_web_db_or_deferred_imports` PASSED |
| Determinism & CRN stability | **Met** | `test_exact_seed_replay_*` + `test_keyed_subtask_draws_invariant_to_call_order` PASSED |
| Turnaround DAG & resource invariants | **Met** | `test_turnaround_dag_precedence_and_parallelism` + `test_resources_invariants` PASSED |
| Deadlock freedom | **Met** | `test_extreme_contention_no_deadlock` PASSED |
| Analytical queueing sanity check | **Met** | `test_queueing_sanity.py` (exact G/D/1 match) PASSED |
| Provenance preservation | **Met** | 5-tier `ProvenanceTag` enforced in schemas, events, run metadata, and CLI output |

---

## 8. Recommended Next Steps (Phase 5 Proposal — Pending Approval)

1. Approve installing `ortools` (for `RollingHorizon_CP_SAT`) while keeping web/DB/frontend deferred until Phase 6–7.
2. Refactor runway dispatching to hold requests in a true multi-flight pending queue so `FCFS`, `Priority`, `EDF`, and `RollingHorizon_CP_SAT` compete over identical snapshots.
3. Add critical-path-bounded primary vs. reactionary attribution for RQ1.
4. Implement the 3 MVP disruptions, the 4-component resilience vector (`ΔD_peak`, `T_r`, `L_int`, `R_aff`), and the CRN Monte Carlo batch CLI runner with paired statistical tests (Wilcoxon/paired t-test + Holm-Bonferroni).

*Awaiting explicit approval before starting Phase 5.*
