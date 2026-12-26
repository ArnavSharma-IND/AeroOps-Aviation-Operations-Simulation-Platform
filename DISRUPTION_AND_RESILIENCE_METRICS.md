# AeroOps — Disruptions, Critical-Path Attribution & Resilience Metrics

**Document Status:** Phase 5 Implementation Record

---

## 1. Disruption Categories Implemented

All disruptions use `DisruptionSpec` (`SYNTHETIC_INPUT`), execute inside SimPy via `_run_disruption()`, emit `DISRUPTION_START` / `DISRUPTION_END` audit events, and respect `announced_in_advance` visibility rules:

| Type | Target | Mechanism | Key Wait Reason |
| --- | --- | --- | --- |
| **`RUNWAY_CLOSURE`** | Runway ID(s) or `"ALL"` | Removes runway from eligible pool for `[start, start+duration)` | `RUNWAY_CLOSED` |
| **`RUNWAY_CAPACITY_REDUCTION`** | Runway ID(s) or `"ALL"` | Multiplies minimum separation headway by `severity ≥ 1.0` | `RUNWAY_BUSY` |
| **`STAND_CLOSURE`** | Stand ID(s) or `"ALL"` | Removes stand from pool; compatible stands reassigned automatically | `STAND_CLOSED` |
| **`TURNAROUND_MULTIPLIER`** | `"ALL"` + optional `affected_tasks` | Multiplies sampled duration of active targeted subtask(s) by `severity ≥ 1.0` | Logged in `metadata.disruption_multiplier` |

---

## 2. Critical-Path-Bounded Delay Attribution (`src/aeroops_sim/analytics.py`)

For each completed turnaround (`deboard → {cleaning, refuelling, baggage, catering} → boarding → pushback`):
1. **Backward-pass critical path:** Starting from `pushback` (always critical), a task `u` is marked **critical** iff `actual_end(u)` equals `actual_start(v)` (within `1e-6` min) for at least one critical successor `v`.
2. **No parallel double-counting:** Waits and disruption overruns on **non-critical** parallel tasks are tracked separately (`non_critical_wait_min`) and excluded from turnaround propagation.
3. **Bounded per-flight partition:** For every completed flight `f` with actual schedule delay $D_f = \max(0, t_{\text{start},f} - t_{\text{sched},f})$:
   $$D_{\text{primary}, f} + D_{\text{reactionary}, f} \le D_f$$
   - Arrivals: exogenous `INBOUND_LATE` and `RUNWAY_CLOSED` waits → **primary**; `RUNWAY_BUSY` waits → **reactionary**.
   - Departures: `RUNWAY_CLOSED` waits and critical-path `TURNAROUND_MULTIPLIER` overruns → **primary**; `RUNWAY_BUSY` waits and remaining propagated inbound/stand/critical-crew delays → **reactionary**.
4. Cumulative subtask waits remain available separately in `raw_wait_minutes_by_flight`.
5. **RQ1 status:** The crossover detection machinery is implemented, **but the RQ1 crossover threshold `ρ*` has NOT been claimed yet**—full multi-demand, multi-capacity-loss CRN sweeps remain an experiment to be executed and analysed.

---

## 3. Independent Resilience Metric Vector (`src/aeroops_sim/resilience.py`)

Never collapsed into an arbitrary weighted score. Computed from paired CRN baseline $D_b(t)$ and disrupted $D_d(t)$ time-bucketed average delay curves over `[obs_start_min, obs_end_min]` with bucket width `Δb`, tolerance `ε`, and sustained hold window `τ`:

Let $e_k = \max(0, D_d(t_k) - D_b(t_k))$ be excess delay in bucket $k$:

1. **Peak Delay Degradation (`ΔD_peak`):**
   $$\Delta D_{\text{peak}} = \max_{t_k \ge t_{\text{onset}}} e_k$$
2. **Time to Recovery (`T_r`):** Elapsed time from `disruption_end_min` to the start of the first window of length $\ge \tau$ (i.e., $\lceil \tau / \Delta b \rceil$ consecutive buckets) where $e_k \le \varepsilon$ throughout. If no such window occurs before `obs_end_min`, returns **`time_to_recovery_min = None`** and **`recovered = False`**.
3. **Integral Delay Loss (`L_int`):** Trapezoidal integral of $e_k$ over $\{t_k \ge t_{\text{onset}}\}$.
4. **Affected-Flight Ratio (`R_aff`):** Fraction of common flights where $D_d(f) - D_b(f) > \varepsilon$.
