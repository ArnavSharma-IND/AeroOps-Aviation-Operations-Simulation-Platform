# AeroOps — Phase 8 Statistical Analysis Report

**Status:** Executed Paired CRN Analysis (`n = 30` pairs, `α = 0.05`, Holm-Bonferroni adjusted)

---

## 1. Paired Comparisons vs. `FCFS` Baseline (`outputs/phase8/rq2_summary.json`)

| Scenario | Metric | Policy A vs FCFS | Mean Diff (min) | 95% CI | Cohen's `d_z` | Holm `p` | Sig (`α=0.05`) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline` | Mean delay | `Priority` | +0.007 | [-0.024, +0.037] | 0.08 | 1.000 | No |
| `baseline` | P95 delay | `Priority` | +0.252 | [-0.096, +0.600] | 0.27 | 1.000 | No |
| `baseline` | Turnaround | `Priority` | +0.034 | [-0.001, +0.069] | 0.37 | 0.409 | No |
| `baseline` | Mean delay | `EDF` | +0.019 | [-0.015, +0.052] | 0.21 | 1.000 | No |
| `baseline` | P95 delay | `EDF` | -0.020 | [-0.337, +0.297] | -0.02 | 1.000 | No |
| `baseline` | Turnaround | `EDF` | +0.047 | [+0.003, +0.090] | 0.40 | 0.221 | No |
| `baseline` | Mean delay | `CP-SAT` | +0.007 | [-0.029, +0.043] | 0.07 | 1.000 | No |
| `baseline` | P95 delay | `CP-SAT` | -0.126 | [-0.406, +0.154] | -0.17 | 1.000 | No |
| `baseline` | Turnaround | `CP-SAT` | +0.012 | [-0.031, +0.055] | 0.10 | 1.000 | No |
| **`rwy_closure`** | Mean delay | **`Priority`** | **+0.746** | [+0.627, +0.864] | **2.35** | **5.59e-8** | **Yes (worse)** |
| **`rwy_closure`** | P95 delay | **`Priority`** | **+8.429** | [+7.618, +9.240] | **3.88** | **3.35e-8** | **Yes (worse)** |
| **`rwy_closure`** | Turnaround | **`Priority`** | **+1.747** | [+1.553, +1.940] | **3.37** | **3.35e-8** | **Yes (worse)** |
| `rwy_closure` | Mean delay | `EDF` | -0.084 | [-0.149, -0.019] | -0.48 | 0.204 | No |
| `rwy_closure` | P95 delay | `EDF` | -0.470 | [-0.948, +0.008] | -0.37 | 0.606 | No |
| `rwy_closure` | Turnaround | `EDF` | -0.165 | [-0.300, -0.030] | -0.46 | 0.164 | No |
| **`rwy_closure`** | Mean delay | **`CP-SAT`** | **+0.595** | [+0.415, +0.774] | **1.24** | **4.41e-6** | **Yes (worse)** |
| **`rwy_closure`** | P95 delay | **`CP-SAT`** | **+9.067** | [+7.163, +10.972] | **1.78** | **3.35e-8** | **Yes (worse)** |
| **`rwy_closure`** | Turnaround | **`CP-SAT`** | **+1.004** | [+0.695, +1.312] | **1.22** | **1.08e-5** | **Yes (worse)** |

---

## 2. Scientific Interpretation (Hypothesis Verdicts)

- **H1 (RQ1 Crossover):** *Supported structurally in the synthetic single-hub model* — reactionary delay surpasses primary delay between `60` and `100` rotations and grows monotonically with capacity loss.
- **H2a (CP-SAT lowers mean delay vs. FCFS under disruption):** ***FALSIFIED*** under the current myopic single-epoch CP-SAT formulation (`max_delay_weight=1`, queued-only requests, no downstream rotation-chain lookahead). Under the 60-min closure, `RollingHorizon_CP_SAT` produced significantly higher mean delay (+0.59 min), P95 delay (+9.07 min), and turnaround time (+1.00 min) than `FCFS`.
- **H2b (Priority creates tail/equity penalty):** ***SUPPORTED*** — `Priority` significantly worsened P95 delay (+8.43 min, `d_z = 3.88`), max delay (`89.55` vs `72.02` min), mean delay (+0.75 min), and turnaround (+1.75 min) under closure.
- **RQ3 (Proactive vs. Reactive):** ***DEFERRED / NOT TESTED*** — true pre-arrival proactive slot resequencing is not yet implemented. Ordinary online queue dispatchers cannot substitute for pre-arrival slot control.

> *Statistical note:* Unadjusted paired p-values are reported in `outputs/phase8/rq2_summary.json`; only Holm-Bonferroni-adjusted results guide hypothesis verdicts. Statistical significance reflects the modelled synthetic system only—not practical real-world airport claims.
