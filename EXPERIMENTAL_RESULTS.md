# AeroOps — Phase 8 Experimental Results

**Status:** Verified Executed Results (`SIMULATION_OUTPUT` from `SYNTHETIC_INPUT` scenarios)

> All tables below report **verbatim outputs** from the executed Phase 8 CRN experiments (`outputs/phase8/`). No results represent real-world airport statistics or empirical validation.

---

## 1. RQ1 — Demand × Runway Capacity Loss Sweep (360 Runs, 30 CRN Reps/Config)

- **Setup:** Single-runway generic hub (`fixed_headway_min=2.0`, `crew_pool_capacity=32`, `24` narrow + `8` wide stands), `FCFS` policy, `arrival_jitter_sigma_min=4.0`, master seed `202601`, disruption window `[120, 300]` min. Runtime: `21.39 s`.

| Rotations (Flights) | Daily `ρ` Proxy | Cap Loss | Primary (min) | Reactionary (min) | Reactionary Share (mean ± sd) | Mean Delay (min) | P95 Delay (min) | Crossover `>50%`? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 60 (120) | 0.222 | 0% | 97.75 | 35.71 | 27.2% ± 5.1% | 1.11 | 5.30 | No |
| 60 (120) | 0.222 | 25% | 97.75 | 45.25 | 32.1% ± 5.4% | 1.19 | 5.37 | No |
| 60 (120) | 0.222 | 50% | 97.75 | 79.29 | 45.2% ± 5.8% | 1.48 | 6.57 | No |
| 100 (200) | 0.370 | 0% | 157.31 | 179.52 | 53.4% ± 3.4% | 1.68 | 6.46 | **Yes** |
| 100 (200) | 0.370 | 25% | 157.31 | 291.70 | 65.1% ± 3.1% | 2.25 | 8.55 | **Yes** |
| 100 (200) | 0.370 | 50% | 157.31 | 1032.87 | 86.8% ± 1.6% | 5.95 | 26.17 | **Yes** |
| 140 (280) | 0.519 | 0% | 222.08 | 449.67 | 67.0% ± 2.8% | 2.40 | 7.61 | **Yes** |
| 140 (280) | 0.519 | 25% | 222.08 | 1187.42 | 84.2% ± 1.9% | 5.03 | 18.12 | **Yes** |
| 140 (280) | 0.519 | 50% | 222.08 | 4106.96 | 94.9% ± 0.6% | 15.46 | 64.68 | **Yes** |
| 180 (360) | 0.667 | 0% | 285.58 | 2227.16 | 88.6% ± 1.1% | 6.98 | 25.86 | **Yes** |
| 180 (360) | 0.667 | 25% | 285.58 | 5710.91 | 95.2% ± 0.5% | 16.66 | 69.83 | **Yes** |
| 180 (360) | 0.667 | 50% | 285.58 | 11771.42 | 97.6% ± 0.2% | 33.49 | 124.10 | **Yes** |

**Finding (H1 — Model-Conditional):** Within this synthetic single-hub model, Gaussian arrival-bank pattern, fixed `2.0 min` headway, `32`-unit crew pool, and `[120, 300] min` capacity-reduction window, reactionary delay exceeded primary delay between `60` and `100` rotations (daily average `ρ ∈ (0.222, 0.370)`; instantaneous wave-bank utilisation is substantially higher than the daily average). Increasing runway capacity loss amplified reactionary share monotonically across the four tested demand levels. **This interval is conditional on the tested synthetic configuration and must not be interpreted as a universal airport congestion threshold.**

---

## 2. RQ2 — 4-Policy CRN Benchmark (240 Runs, 30 CRN Reps/Scenario/Policy)

- **Setup:** Stressed 1-runway hub (`100` rotations = `200` flights, `18` narrow + `6` wide stands, `crew_pool_capacity=20`, `fixed_headway_min=2.0`, `arrival_jitter_sigma_min=4.0`), master seed `202602`, 60-min `RWY-01` closure `[150, 210]`. Runtime: `112.45 s`.
- **CP-SAT Solver Health:** `2,046` total solves, **`0` fallbacks** (`time_limit_s=0.15`, `num_search_workers=1`).

| Scenario | Policy | Mean Delay (min) | P95 Delay (min) | Max Delay (min) | Turnaround (min) | Stand Util | Crew Util |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline` | `FCFS` | 2.36 ± 0.27 | 9.80 ± 1.70 | 22.06 | 59.54 | 0.230 | 0.485 |
| `baseline` | `EDF` | 2.38 ± 0.31 | 9.78 ± 1.76 | 20.68 | 59.59 | 0.230 | 0.485 |
| `baseline` | `Priority` | 2.36 ± 0.29 | 10.05 ± 1.73 | 23.27 | 59.58 | 0.230 | 0.485 |
| `baseline` | `RollingHorizon_CP_SAT` | 2.37 ± 0.31 | 9.67 ± 1.79 | 20.96 | 59.55 | 0.230 | 0.485 |
| `rwy_closure` | `FCFS` | 10.58 ± 0.72 | 57.30 ± 3.12 | 72.02 | 59.61 | 0.230 | 0.485 |
| `rwy_closure` | `EDF` | 10.50 ± 0.63 | 56.83 ± 2.94 | 70.14 | 59.45 | 0.229 | 0.485 |
| `rwy_closure` | `Priority` | 11.33 ± 0.78 | 65.73 ± 2.34 | 89.55 | 61.36 | 0.237 | 0.485 |
| `rwy_closure` | `RollingHorizon_CP_SAT` | 11.18 ± 0.76 | 66.37 ± 5.37 | 91.59 | 60.62 | 0.234 | 0.485 |

**RQ2 Subgroup Evidence Note (`H2b`):** All metrics above are **aggregate policy-level outcomes** across all flights (`outputs/phase8/rq2/replications.parquet`, 240 rows × 32 columns). No per-priority-class (`HIGH`, `STANDARD`, `LOW`) delay columns or per-flight event logs were persisted in the Phase 8 experiment artifacts; therefore, high-priority vs. low-priority trade-offs claimed by the original **H2b** cannot be evaluated from these artifacts.

**RQ2 Resilience Vector Summary (Reactive Dispatch Only; `rwy_closure` vs. paired `baseline`):**

| Policy | Recovered (out of 30) | `ΔD_peak` Mean (min) | `T_r` Mean (min) | `L_int` Mean | `R_aff` Mean |
| --- | --- | --- | --- | --- | --- |
| `FCFS` | 30 / 30 | 55.69 | 145.0 | 4889.96 | 0.240 |
| `EDF` | 30 / 30 | 55.75 | 147.0 | 4813.09 | 0.242 |
| `Priority` | 30 / 30 | 55.37 | 150.0 | 5348.48 | 0.221 |
| `RollingHorizon_CP_SAT` | 30 / 30 | 63.75 | 150.0 | 5177.11 | 0.236 |

---

## 3. Sensitivity Analysis (15 CRN Reps/Config, `FCFS`, `rwy_closure_60`)

| Sweep | Parameter | Mean Delay (min) | P95 Delay (min) |
| --- | --- | --- | --- |
| Crew Pool | `12` units | **23.69** | **77.35** |
| Crew Pool | `20` units | 6.53 | 37.40 |
| Crew Pool | `32` units | 6.08 | 37.14 |
| Narrow Stands | `8` stands (+6 wide) | 6.15 | 37.15 |
| Narrow Stands | `16` stands (+6 wide) | 6.15 | 37.15 |
| Narrow Stands | `24` stands (+6 wide) | 6.15 | 37.15 |

**Observation:** In this demand regime, **ground crew capacity is sharply binding below 20 units** (`3.6×` higher mean delay at 12 vs. 20 units), whereas narrow-stand count between 8 and 24 is non-binding.
