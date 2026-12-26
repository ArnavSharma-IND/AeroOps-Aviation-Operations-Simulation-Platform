# AeroOps — Research Problem Formulation

**Document Status:** Phase 2 Specification (reflects approved decisions D1–D8)

---

## 1. Research Problem

Commercial airports operate as constrained, non-stationary queueing networks. Arrivals, parking stand allocations, aircraft turnaround tasks, ground handling crews, and departures share finite resources and are linked sequentially by aircraft tail rotations. Under stressed capacity or bounded disruptions (runway closures, gate outages, or turnaround slowdowns), delays rarely remain isolated: they propagate across shared resources and subsequent flight legs, producing *reactionary (secondary) delays* that can exceed the initial *primary (root) delay*.

The core engineering and research problem addressed by AeroOps is:

> **How can we model, attribute, and compare airport resource-allocation and recovery policies rigorously under stochastic disruptions without confounding policy performance with random-number variance or unfair look-ahead information?**

---

## 2. Motivation

1. **Methodological fairness:** Many ad-hoc airport simulation demos compare an offline optimiser (with perfect knowledge of future delays) against online heuristics (like FCFS), creating *clairvoyance bias*. AeroOps enforces identical online information horizons and Common Random Numbers (CRN).
2. **Decomposition of delay:** Operational totals mask whether delay originates from external/primary causes or internal airport resource contention and tail-rotation cascades. Event-sourced causal DAG attribution separates these mechanisms.
3. **Quantifying resilience without arbitrary magic weights:** Collapsing mean delay, extreme tail delay, and recovery time into a single weighted scalar hides important trade-offs. Bi-objective reporting and a multi-component resilience vector preserve interpretability.

---

## 3. Scope & Non-Goals

### In Scope
- Generic, parameterised single-hub airport archetype (**D1**).
- Single operating day baseline (120–300 flights/day) plus warm-up/cool-down boundaries, and 20–40 flight validation fixtures (**D3**).
- MVP resource set: 1–2 configurable runways, compatible parking stands/gates, aggregate ground handling crew pool (**D4**).
- Simplified turnaround precedence DAG: `Deboard → {Cleaning, Refuelling, Baggage, Catering} → Boarding → Pushback` (**D5**).
- Controlled disruption injection (runway capacity reduction/closure, gate closure, turnaround duration multiplier).
- Comparative evaluation of `FCFS`, `Priority-Based`, `EDF`, and `Constraint-Aware Rolling-Horizon (CP-SAT)` policies under identical online information horizons (**D7**).
- Validation Levels 1 (Verification) and 2 (Face/Structural Validation) (**D8**).

### Out of Scope (Deferred / Explicit Non-Goals)
- Multi-airport en-route network propagation.
- Dedicated sub-pools for fuel trucks, baggage belts, catering trucks, cleaning teams, or maintenance bays (unless experimental evidence later justifies splitting them).
- 2D surface taxiway kinematics or ATC surveillance emulation.
- Claims of real-world empirical validation (Level 3) solely from using real flight schedules as inputs (**D8**).
- Metaheuristics (e.g., GA, SA, RL) unless exact/CP-SAT baselines demonstrate intractable runtime walls.

---

## 4. Research Questions & Falsifiable Hypotheses

All hypotheses below are explicitly **proposed hypotheses to be tested experimentally**—not assumed conclusions.

### RQ1 — Runway Capacity Loss & Delay Propagation Crossover
> *Under increasing runway capacity loss, at what demand-to-capacity ratio does reactionary delay surpass primary delay?*

- **Independent variables:**
  - Runway capacity loss level `δ_r ∈ {0%, 25%, 50%}` (e.g., reduced service rate or temporary runway closure window).
  - Baseline demand-to-capacity utilisation ratio `ρ ∈ {0.60, 0.75, 0.85, 0.95, 1.05}` (achieved by scaling arrival bank density against fixed runway capacity).
- **Dependent variables:**
  - Primary delay share (`D_primary / D_total`) and reactionary delay share (`D_reactionary / D_total`).
  - Crossover utilisation threshold `ρ*` where `D_reactionary > D_primary`.
  - Total accumulated delay and affected-flight ratio.
- **Controlled variables:** Allocation policy fixed to `FCFS` baseline; identical CRN seed sets across `(ρ, δ_r)` grid; fixed stand/crew capacities.
- **Falsifiable Hypothesis H1:** *There exists a critical utilisation threshold `ρ*` (which shifts downward monotonically as runway capacity loss `δ_r` increases) above which reactionary delay exceeds primary delay (`D_reactionary > D_primary`).*
  - **Falsification condition:** Across tested `ρ` and `δ_r` regimes, `D_reactionary / D_total` remains ≤ 0.50 or fails to increase monotonically with `δ_r` under paired CRN tests.

### RQ2 — Comparative Policy Performance Under Identical Information Horizons
> *How do FCFS, Priority-Based, Earliest Deadline First, and constraint-aware rolling-horizon scheduling compare in mean delay, P95 delay, and turnaround performance under identical disruption seeds and information horizons?*

- **Independent variables:**
  - Allocation/sequencing policy `π ∈ {FCFS, Priority, EDF, RollingHorizon_CP_SAT}`.
  - Disruption regime (baseline undisturbed, runway outage, gate outage, turnaround slowdown).
- **Dependent variables (Bi-objective primary, D6):**
  - **Mean flight delay** (minutes).
  - **P95 flight delay** (minutes).
- **Secondary dependent variables:**
  - Maximum flight delay (equity / starvation check).
  - Mean turnaround duration and turnaround slack erosion.
  - Affected-flight ratio and resource utilisation (runway, stand, crew pool).
- **Controlled variables:** Identical CRN streams (`arrival_rng`, `turnaround_rng`, `disruption_rng`), identical look-ahead horizon `H` and decision epoch cadence `Δt`, identical airport capacities.
- **Falsifiable Hypothesis H2a (Efficiency):** *Under moderate-to-high disruption stress, `RollingHorizon_CP_SAT` achieves statistically significantly lower mean flight delay than `FCFS` under identical online information horizons.*
- **Falsifiable Hypothesis H2b (Tail/Equity Trade-off):** *`Priority-Based` scheduling reduces delay for high-priority flights relative to `FCFS` at the cost of higher P95 or maximum delay for low-priority flights (i.e., Pareto trade-off rather than strict dominance).*
  - **Falsification condition:** Paired statistical tests (e.g., Wilcoxon signed-rank or paired t-test with multiple-comparison correction, `α = 0.05`) show no statistically significant difference or opposite ordering across 30–100 CRN replications.

### RQ3 — Proactive Slot Resequencing vs. Reactive Dispatching for Recovery
> *How does proactive slot resequencing compare with reactive dispatching in restoring baseline operational performance after a bounded disruption?*

- **Independent variables:**
  - Recovery strategy: *Reactive dispatching* (local queue ordering at release time) vs. *Proactive slot resequencing* (rolling-horizon re-assignment of runway/stand slots over look-ahead window `H` triggered upon disruption onset).
  - Disruption duration `D_dur` and severity `δ_r`.
- **Dependent variables (Resilience Vector, D6):**
  - **Peak delay degradation (`ΔD_peak`)**: maximum time-bucketed average delay minus undisturbed baseline.
  - **Time to recovery (`T_r`)**: elapsed time from disruption end until rolling window mean delay remains within tolerance `ε` of the baseline for a sustained hold period `τ`.
  - **Integral delay loss (`L_int`)**: area between disrupted and baseline delay curves over the disruption + recovery horizon (resilience triangle area).
  - **Affected-flight ratio (`R_aff`)**: fraction of flights experiencing incremental delay > `ε` relative to baseline.
- **Controlled variables:** Identical pre-disruption state, identical disruption window, identical CRN seeds, identical resource capacities.
- **Falsifiable Hypothesis H3:** *Proactive slot resequencing significantly reduces time to recovery (`T_r`) and integral delay loss (`L_int`) compared to reactive dispatching after a bounded runway disruption, while preserving non-worse peak delay degradation (`ΔD_peak`).*
  - **Falsification condition:** Paired tests across replications show no statistically significant reduction in `T_r` or `L_int`, or demonstrate severe degradation in `ΔD_peak` / P95 tail delay.

---

## 5. Objectives

1. **O1 — Model Fidelity (Appropriate to MVP):** Build a verified, deterministic-seeded SimPy DES model of a generic single-hub airport covering runways, compatible stands, aggregate ground crews, and the turnaround precedence DAG.
2. **O2 — Causal Delay Attribution:** Construct an event-sourced NetworkX dependency DAG separating primary delay from reactionary delay across resource contention and aircraft tail rotations.
3. **O3 — Fair Policy Benchmarking:** Implement `FCFS`, `Priority`, `EDF`, and `RollingHorizon_CP_SAT` under enforced online information horizons with CRN support.
4. **O4 — Resilience Quantification:** Operationalise the 4-component resilience vector (`ΔD_peak`, `T_r`, `L_int`, `R_aff`) and bi-objective Pareto reporting (Mean vs. P95 delay).
5. **O5 — Verification & Structural Validation:** Complete Level 1 (code invariants, queueing sanity checks, determinism) and Level 2 (sensitivity monotonicity, range checks) validation.
6. **O6 — Reproducible Research Tooling:** Provide a CLI experiment runner first, followed by a thin FastAPI service and React/Recharts control-room dashboard that clearly labels all outputs as simulated.

---

## 6. Expected Contributions

1. **Methodological:** A transparent, CRN-controlled, information-horizon-fair benchmark protocol for comparing heuristic vs. rolling-horizon optimisation policies in single-airport DES.
2. **Analytical:** Quantitative characterisation of the primary-to-reactionary delay crossover threshold (`ρ*`) and bi-objective delay/equity Pareto fronts under bounded disruptions.
3. **Engineering:** A reusable, modular-monolith, event-sourced Python DES kernel decoupled from persistence and UI layers, with strict provenance tagging (`REAL_WORLD_DATA` through `VALIDATED_CONCLUSION`).

---

## 7. Key Assumptions & Limitations

- Findings generated on the generic single-hub archetype (**D1**) reflect structural mechanics of the modelled system, **not** certified predictions for any named real-world airport.
- Aggregate ground handling crew pooling (**D4**) may mask sub-resource bottlenecks (e.g., dedicated refuelling truck scarcity); this limitation will be explicitly reported alongside findings.
- Turnaround distributions and unobservable operational capacities are `SYNTHETIC_INPUT` or `MODEL_ASSUMPTION` items even when schedules and tail links originate from public BTS data (**D2**).
- Level 3 empirical validation is **not** claimed unless suitable external reference data and a formal calibration/holdout procedure are subsequently executed (**D8**).
