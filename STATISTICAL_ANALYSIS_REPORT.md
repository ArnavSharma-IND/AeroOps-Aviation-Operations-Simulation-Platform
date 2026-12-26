# AeroOps — Phase 8 Statistical Analysis Report

**Status:** Executed Paired CRN Analysis (`n = 30` pairs per comparison, `α = 0.05`)

> [!IMPORTANT]
> **Audit Clarification on Multiple Testing & Intervals:**
> - Confidence intervals (`95% CI`) are **unadjusted** pairwise Student-t intervals for `mean(Policy A − FCFS)` (`df = n − 1 = 29`). They are **not** multiplicity-adjusted.
> - **Holm-Bonferroni adjusted p-values** (`holm_adjusted_pvalue`) are computed across the 18 paired **Wilcoxon signed-rank p-values** in `rq2_summary.json` (falling back to `paired_t_pvalue` only if Wilcoxon cannot be computed).
> - Raw paired t-test p-values, raw Wilcoxon signed-rank p-values, effect sizes (paired Cohen's `d_z`), unadjusted CIs, and Holm-adjusted p-values are listed separately below.

---

## 1. Paired Comparisons vs. `FCFS` Baseline (`outputs/phase8/rq2_summary.json`, `n = 30` pairs)

| Scenario | Metric | Policy A vs FCFS | Mean Diff (min) | Unadj. 95% CI | Cohen's `d_z` | Raw Paired-t `p` | Raw Wilcoxon `p` | Holm `p` (Wilcoxon) | Sig (`α=0.05`, Holm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline` | Mean delay | `Priority` | +0.007 | [-0.024, +0.037] | 0.08 | 0.650 | 0.820 | 1.000 | No |
| `baseline` | P95 delay | `Priority` | +0.252 | [-0.096, +0.600] | 0.27 | 0.150 | 0.567 | 1.000 | No |
| `baseline` | Turnaround | `Priority` | +0.034 | [-0.001, +0.069] | 0.37 | 0.055 | 0.045 | 0.409 | No |
| `baseline` | Mean delay | `EDF` | +0.019 | [-0.015, +0.052] | 0.21 | 0.266 | 0.246 | 1.000 | No |
| `baseline` | P95 delay | `EDF` | -0.020 | [-0.337, +0.297] | -0.02 | 0.897 | 0.552 | 1.000 | No |
| `baseline` | Turnaround | `EDF` | +0.047 | [+0.003, +0.090] | 0.40 | 0.037 | 0.022 | 0.221 | No |
| `baseline` | Mean delay | `CP-SAT` | +0.007 | [-0.029, +0.043] | 0.07 | 0.694 | 1.000 | 1.000 | No |
| `baseline` | P95 delay | `CP-SAT` | -0.126 | [-0.406, +0.154] | -0.17 | 0.365 | 0.275 | 1.000 | No |
| `baseline` | Turnaround | `CP-SAT` | +0.012 | [-0.031, +0.055] | 0.10 | 0.587 | 0.543 | 1.000 | No |
| **`rwy_closure`** | Mean delay | **`Priority`** | **+0.746** | [+0.627, +0.864] | **2.35** | 1.64e-13 | 3.73e-9 | **5.59e-8** | **Yes (worse)** |
| **`rwy_closure`** | P95 delay | **`Priority`** | **+8.429** | [+7.618, +9.240] | **3.88** | 3.10e-19 | 1.86e-9 | **3.35e-8** | **Yes (worse)** |
| **`rwy_closure`** | Turnaround | **`Priority`** | **+1.747** | [+1.553, +1.940] | **3.37** | 1.45e-17 | 1.86e-9 | **3.35e-8** | **Yes (worse)** |
| `rwy_closure` | Mean delay | `EDF` | -0.084 | [-0.149, -0.019] | -0.48 | 0.013 | 0.019 | 0.204 | No |
| `rwy_closure` | P95 delay | `EDF` | -0.470 | [-0.948, +0.008] | -0.37 | 0.054 | 0.076 | 0.606 | No |
| `rwy_closure` | Turnaround | `EDF` | -0.165 | [-0.300, -0.030] | -0.46 | 0.018 | 0.014 | 0.164 | No |
| **`rwy_closure`** | Mean delay | **`CP-SAT`** | **+0.595** | [+0.415, +0.774] | **1.24** | 1.92e-7 | 3.15e-7 | **4.41e-6** | **Yes (worse)** |
| **`rwy_closure`** | P95 delay | **`CP-SAT`** | **+9.067** | [+7.163, +10.972] | **1.78** | 1.20e-10 | 1.86e-9 | **3.35e-8** | **Yes (worse)** |
| **`rwy_closure`** | Turnaround | **`CP-SAT`** | **+1.004** | [+0.695, +1.312] | **1.22** | 2.66e-7 | 8.33e-7 | **1.08e-5** | **Yes (worse)** |

---

## 2. Scientific Interpretation (Hypothesis Verdicts)

- **H1 (RQ1 Crossover):** *Model-conditional support* — within the synthetic single-hub model, tested demand levels (`60–180` rotations), fixed `2.0 min` runway headway, Gaussian arrival-bank schedule, and `[120, 300] min` capacity-reduction window, reactionary delay surpassed primary delay between `60` and `100` rotations (daily average `ρ ∈ (0.222, 0.370)`). This is **not** a universal airport congestion threshold.
- **H2a (CP-SAT lowers mean delay vs. FCFS under disruption):** ***FALSIFIED*** under the current myopic single-epoch CP-SAT formulation (`max_delay_weight=1`, queued-only requests, no downstream rotation-chain lookahead). Under the 60-min closure, `RollingHorizon_CP_SAT` produced significantly higher aggregate mean delay (+0.595 min), P95 delay (+9.067 min), and turnaround time (+1.004 min) than `FCFS`.
- **H2b (Original wording — Priority reduces delay for high-priority flights relative to FCFS at the cost of higher P95 or maximum delay for low-priority flights):** ***NOT ESTABLISHED*** from existing Phase 8 artifacts.
  - **Evidence gap:** `outputs/phase8/rq2/replications.parquet` (240 rows × 32 columns) stores **aggregate policy-level metrics only** — no per-priority-class (`HIGH`, `STANDARD`, `LOW`) delay columns or per-flight event logs were persisted.
  - **What the aggregate evidence DOES show:** Under the 60-min runway closure, `Priority` performed **significantly worse than `FCFS` on aggregate policy-level metrics** (mean delay +0.746 min, P95 delay +8.429 min, mean turnaround +1.747 min; Holm-adjusted Wilcoxon `p ≤ 5.59e-8`). It is **not** claimed that high-priority flights benefited or that low-priority flights specifically absorbed the tail penalty.
- **RQ3 (Proactive vs. Reactive):** ***DEFERRED / NOT TESTED*** — true pre-arrival proactive slot resequencing is not yet implemented. Ordinary online queue dispatchers cannot substitute for pre-arrival slot control.

> *Statistical note:* Unadjusted 95% Student-t CIs and raw p-values are shown alongside Holm-Bonferroni-adjusted Wilcoxon p-values for transparency. Only Holm-adjusted p-values determine the `Sig` column. Statistical significance reflects the modelled synthetic system only—not practical real-world airport claims.
