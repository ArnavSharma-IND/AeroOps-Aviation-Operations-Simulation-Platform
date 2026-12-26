# AeroOps — Final Research Report

**Title:** *A Discrete-Event Simulation Framework for Airport Resource Allocation, Flight Delay Propagation and Operational Resilience*

**Status:** Phase 8 Complete — Research & Engineering Synthesis (Level 1 Verified · Level 2 Structurally Validated · Level 3 Empirical Deferred)

---

## Abstract

AeroOps is an open, modular, reproducible discrete-event simulation (DES) and decision-support research platform designed to evaluate airport resource-allocation policies under controlled operational disruptions. Built around a headless pure-Python kernel (`SimPy`, `NetworkX`, `NumPy`, `SciPy`, `PyArrow`) decoupled from an isolated optional optimisation layer (`OR-Tools CP-SAT`), a versioned FastAPI/SQLAlchemy/Alembic backend, and a React/TypeScript/Recharts frontend, AeroOps enforces synchronised Common Random Numbers (CRN), fair online information horizons, and critical-path-bounded primary-versus-reactionary delay attribution. Across 600+ executed CRN runs on a generic single-hub airport archetype: (1) reactionary delay surpassed primary delay between 60 and 100 rotations/day (`ρ ∈ (0.222, 0.370)` daily average, conditional on the synthetic model, headway, arrival pattern, and disruption window) and grew monotonically with runway capacity loss (`0%`, `25%`, `50%`); (2) under a 60-minute runway closure (`n = 30` CRN pairs, Holm-Bonferroni `α = 0.05` on Wilcoxon p-values), `Priority` and myopic single-epoch `RollingHorizon_CP_SAT` both performed **significantly worse** than `FCFS` on aggregate mean, P95, and turnaround delay—falsifying **H2a**; original **H2b** (high-priority gain vs. low-priority tail cost) is **not established** because Phase 8 artifacts did not persist per-priority-class subgroup outcomes; and (3) sensitivity sweeps identified aggregate ground crew capacity (below 20 units) as a dominant non-runway bottleneck. True pre-arrival proactive slot resequencing (**RQ3**) and Level 3 empirical validation remain explicitly deferred.

---

## 1. Introduction & Research Problem

Airports are tightly coupled, non-stationary queueing networks where runways, compatible stands/gates, parallel ground-handling turnaround tasks, and crews share finite capacity across linked aircraft tail rotations. Studying how delays propagate and how policies compare requires preventing both stochastic noise confounding and *clairvoyance bias* (comparing offline optimisers against online dispatch heuristics).

## 2. Research Questions

- **RQ1:** Under increasing runway capacity loss (`0%`, `25%`, `50%`), at what demand-to-capacity ratio does reactionary delay surpass primary delay?
- **RQ2:** How do `FCFS`, `Priority`, `EDF`, and `RollingHorizon_CP_SAT` compare on mean/P95 delay and turnaround under identical disruption seeds and information horizons?
- **RQ3:** How does proactive slot resequencing compare with reactive dispatching in restoring baseline operational performance after a bounded disruption?

## 3. Literature Context & Research Gap

Grounded in verified primary studies ([LITERATURE_REVIEW.md](./LITERATURE_REVIEW.md)): Beatty et al. (1999) and Pyrgiotis, Malone & Odoni (2013) on delay propagation; Wu & Caves (2000, 2004), San Antonio et al. (2017), and Guardo-Martinez et al. (2025) on stochastic turnaround/critical paths; Dorndorf, Jaehn & Pesch (2012) and Bennell, Mesgarpour & Potts (2013) on gate and runway scheduling; Bruneau et al. (2003) and Comes et al. (2020) on resilience-triangle quantification; and Law on CRN variance reduction. AeroOps addresses the integrative gap connecting these four siloed traditions inside one reproducible, non-clairvoyant, event-sourced DES benchmark ([RESEARCH_GAP_ANALYSIS.md](./RESEARCH_GAP_ANALYSIS.md)).

## 4. Methodology & System Architecture

- **Headless DES Kernel (`src/aeroops_sim/`):** Process-based SimPy model of 1–2 runways, compatible parking stands (`NARROW`/`WIDE`), aggregate ground crew pool, explicit apron/departure buffers, turnaround DAG (`Deboard → {Clean, Fuel, Bag, Cater} → Board → Pushback`), and immutable event-sourced logging.
- **CRN & Fair Horizons:** Three independent `PCG64` RNG streams (`arrival_rng`, `turnaround_rng`, `disruption_rng`) with SHA-256 entity-keyed subtask/jitter draws; identical `OnlineStateSnapshot` hiding unannounced disruption end times.
- **Critical-Path Attribution:** Backward-pass slack analysis excluding non-critical parallel task waits and bounding `D_primary + D_reactionary ≤ D_actual`.
- **Resilience Vector:** Four independent metrics (`ΔD_peak`, `T_r`, `L_int`, `R_aff`) without arbitrary composite weights.
- **Full Stack:** Isolated `aeroops_opt` (CP-SAT), `aeroops_api` (FastAPI + SQLAlchemy 2.x + Alembic + `BoundedJobExecutor`), and `frontend/` (10-view React 19/TypeScript/Vite/Tailwind/Recharts app).

## 5. Results & Statistical Analysis

Full verbatim tables appear in [EXPERIMENTAL_RESULTS.md](./EXPERIMENTAL_RESULTS.md) and [STATISTICAL_ANALYSIS_REPORT.md](./STATISTICAL_ANALYSIS_REPORT.md):
- **RQ1 (360 runs):** Within this synthetic single-hub model, fixed `2.0 min` headway, Gaussian arrival-bank pattern, and `[120, 300] min` capacity-reduction window, crossover occurred between 60 (`27.2% → 45.2%` reactionary share) and 100 rotations (`53.4% → 86.8%`). At 180 rotations and 50% capacity loss, mean delay reached `33.49 min` (P95 `124.10 min`, `97.6%` reactionary). **H1 supported conditionally within the tested synthetic configuration (not a universal airport congestion threshold).**
- **RQ2 (240 runs, `2,046` CP-SAT solves, `0` fallbacks):** Undisturbed baseline showed no significant differences vs. `FCFS` (all Holm-adjusted Wilcoxon `p ≥ 0.221`). Under 60-min runway closure, `EDF` was statistically indistinguishable from `FCFS` (`-0.084 min`, Holm `p = 0.204`), `Priority` was significantly worse on **aggregate** metrics (`+0.746 min` mean, `+8.429 min` P95, `+1.747 min` turnaround, Holm `p ≤ 5.59e-8`), and myopic `RollingHorizon_CP_SAT` was significantly worse (`+0.595 min` mean, `+9.067 min` P95, `+1.004 min` turnaround, Holm `p ≤ 4.41e-6`). **H2a falsified under myopic formulation; original H2b (high-priority benefit vs. low-priority tail cost) is NOT ESTABLISHED** due to absence of per-priority-class subgroup outcomes in the persisted Phase 8 artifacts.
- **RQ3:** Deferred (`PARTIALLY COMPLETED`) — reactive online queue resilience measured (`30/30` recovered across policies; `T_r ≈ 145–150 min`), but true pre-arrival proactive slot resequencing is not yet implemented.
- **Sensitivity:** Crew pool tightening (`20 → 12`) raised mean delay `3.6×` (`6.53 → 23.69 min`); narrow stands (`8–24`) were non-binding (`6.15 min`).

## 6. Validity, Limitations & Future Work

See [LIMITATIONS_AND_FUTURE_WORK.md](./LIMITATIONS_AND_FUTURE_WORK.md). AeroOps demonstrates reproducible structural mechanisms of coupled queueing networks under synthetic assumptions—it does **not** demonstrate certified aviation safety, ATC capability, or empirically validated real-airport predictions.

## 7. Conclusion

AeroOps delivers an end-to-end, reproducible, full-stack aviation operations simulation platform that prioritises experimental fairness and honest negative-result reporting over flashy but fragile claims. The single most actionable research finding is that **a myopic single-epoch CP-SAT dispatcher can degrade system-wide tail delay compared to simple `FCFS`/`EDF`**, motivating rotation-aware rolling-horizon and pre-arrival slot-resequencing extensions.

## References

1. Beatty, R., Hsu, R., Berry, L., & Rome, J. *Preliminary evaluation of flight delay propagation through an airline schedule.* Air Traffic Control Quarterly, 7(4), 259–276. DOI: `10.2514/atcq.7.4.259`
2. Wu, C.-L., & Caves, R. E. (2000). *Aircraft operational costs and turnaround efficiency at airports.* Journal of Air Transport Management, 6(4), 201–208. DOI: `10.1016/S0969-6997(00)00014-4`
3. Wu, C.-L., & Caves, R. E. (2004). *Modelling and optimization of aircraft turnaround time at an airport.* Transportation Planning and Technology, 27(1), 47–66. DOI: `10.1080/0308106042000184454`
4. Bruneau, M., et al. (2003). *A Framework to Quantitatively Assess and Enhance the Seismic Resilience of Communities.* Earthquake Spectra. DOI: `10.1193/1.1623497`
5. Dorndorf, U., Jaehn, F., & Pesch, E. (2012). *Flight gate scheduling with respect to a reference schedule.* Annals of Operations Research. DOI: `10.1007/s10479-010-0809-8`
6. Bennell, J. A., Mesgarpour, M., & Potts, C. N. (2013). *Airport runway scheduling.* Annals of Operations Research. DOI: `10.1007/s10479-012-1268-1`
7. Pyrgiotis, N., Malone, K. M., & Odoni, A. R. (2013). *Modelling delay propagation within an airport network.* Transportation Research Part C. DOI: `10.1016/j.trc.2011.05.017`
8. San Antonio, A., et al. (2017). *Using simulation to estimate critical paths and survival functions in aircraft turnaround processes.* 2017 Winter Simulation Conference (WSC). DOI: `10.1109/WSC.2017.8248055`
9. Comes, T., Warnier, M., Feil, W., & Van de Walle, B. (2020). *Critical Airport Infrastructure Disaster Resilience: A Framework and Simulation Model for Rapid Adaptation.* Journal of Management in Engineering. DOI: `10.1061/(ASCE)ME.1943-5479.0000798`
10. Guardo-Martinez, E., et al. (2025). *Robust airline scheduling with turnaround under uncertainty: Towards collaborative airline scheduling.* Transportation Research Part E. DOI: `10.1016/j.tre.2025.104440`
11. Law, A. M. *Simulation Modeling and Analysis* (CRN methodology).
12. ICAO Doc 4444 (PANS-ATM) & ICAO Doc 10122 (Wake Turbulence Groups / RECAT).
13. Airbus *A320 Aircraft Characteristics — Airport and Maintenance Planning (AC)*, Ch. 5.
14. U.S. BTS TranStats *Reporting Carrier On-Time Performance* (public-domain data dictionary).
