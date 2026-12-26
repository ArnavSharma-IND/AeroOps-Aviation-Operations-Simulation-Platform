# AeroOps — CRN Experiment & Statistical Methodology

**Document Status:** Phase 5 Specification & Implementation Record

---

## 1. Common Random Numbers (CRN) Protocol

AeroOps implements Law's synchronised CRN design across competing policies and disruption levels:

1. **Master seed → replication seeds:** `derive_replication_seeds(master_seed, R)` spawns `R` independent child seeds via `numpy.random.SeedSequence`.
2. **Three independent streams per replication:** `arrival_rng`, `turnaround_rng`, and `disruption_rng` (`PCG64`).
3. **Entity-keyed draws:** Turnaround task durations and arrival jitter are keyed deterministically by `(stream_seed, tail_id, flight_id, task_name)` via SHA-256 so queue reordering under `Priority`, `EDF`, or `RollingHorizon_CP_SAT` **never** shifts another flight's random draws.
4. **Paired comparisons:** For every replication `r = 0..R-1`, all policies and disruption scenarios execute under the exact same `rep_seed`.

---

## 2. Fair Information-Horizon Rule

All competing policies implement `AllocationPolicy.select_runway_request(snapshot, eligible)` and receive an identical `OnlineStateSnapshot`:
- `now_min`: current simulation clock.
- `lookahead_horizon_min`: shared declared horizon `H`.
- `pending_runway_requests` / `pending_stand_requests`: only flights currently waiting in queue.
- `active_disruptions`: only disruptions active at `now_min`, with `end_time_min=None` unless `announced_in_advance=True`.
- Future stochastic task durations and unannounced future disruptions are **never exposed**.

---

## 3. Statistical Testing & Reporting Rules

Implemented in `src/aeroops_sim/stats.py`:
- **Paired summary:** `mean_a`, `mean_b`, `mean_diff = mean(A - B)`, 95% Student-t CI for `mean_diff`.
- **Effect size:** Paired Cohen's `d_z = mean(diff) / std(diff, ddof=1)`.
- **Hypothesis tests:**
  - Paired t-test (`scipy.stats.ttest_rel`) where difference normality is defensible.
  - Wilcoxon signed-rank test (`scipy.stats.wilcoxon`) as non-parametric default for skewed delay distributions (gracefully returns `p = 1.0` when all paired diffs are zero).
- **Multiple-comparison adjustment:** Holm-Bonferroni step-down procedure (`holm_bonferroni`) across all policy-vs-baseline comparisons in the experiment batch (`α = 0.05`).
- **Interpretation guardrails:**
  - p-values are **not** presented as proof of practical importance.
  - Statistical significance is **never** claimed without actual replicated experiment outputs.
  - All Phase 5 smoke runs are tagged `SIMULATION_OUTPUT` (`SYNTHETIC_INPUT` scenarios) and are **not** empirical real-world validation.

---

## 4. Artifact Persistence

`run_crn_experiment(..., output_dir=...)` writes:
- `config.json` — full `ExperimentConfig` (including `master_seed`, `resilience_config`, `alpha`).
- `replications.parquet` — one row per `(scenario_key, policy_name, replication_idx)` with `seed`, `scenario_hash`, KPIs, and resilience metrics.
- `summary.json` — aggregated mean/std per `(scenario_key, policy_name)`, `replication_seeds`, `code_version`, timestamp, and provenance tag.
- `comparisons.json` — paired test outputs with CIs, Cohen's `d_z`, raw and Holm-Bonferroni adjusted p-values.
