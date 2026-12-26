# AeroOps — Research Gap Analysis

**Document Status:** Phase 3 Deliverable (Grounded in [LITERATURE_REVIEW.md](./LITERATURE_REVIEW.md))

---

## 1. Existing Research Landscape

Across the reviewed literature, four strong—but frequently **siloed**—traditions exist:

1. **Macro-scale queueing & delay propagation** (e.g., Beatty et al., 1999; Pyrgiotis, Malone & Odoni, 2013): Captures network-level ripple effects efficiently using aggregate queues ($M(t)/E_k(t)/1$) and schedule multipliers, but abstracts away internal turnaround DAG precedence and stand/crew contention.
2. **Turnaround-focused stochastic simulation** (e.g., Wu & Caves, 2000/2004; San Antonio et al., 2017; Guardo-Martinez et al., 2025): Models subtask uncertainty, dynamic critical paths, and ground buffers in detail, but typically isolates turnaround from competing runway/stand allocation policies under shared disruptions.
3. **Subproblem scheduling & optimisation** (e.g., Dorndorf, Jaehn & Pesch, 2012 for gates; Bennell, Mesgarpour & Potts, 2013 for runways): Develops strong exact, heuristic, and rolling-horizon algorithms, often evaluated on static or single-resource benchmarks rather than coupled airside-to-turnaround DES environments with explicit tail-rotation propagation.
4. **Infrastructure resilience simulation** (e.g., Bruneau et al., 2003; Comes et al., 2020): Operationalises resilience triangles and recovery curves for major disruptions, typically without comparing fine-grained dispatch vs. rolling-horizon slot-resequencing policies on matched Common Random Numbers (CRN) streams.

---

## 2. Defensible Research Gap

Within the reviewed literature, **a practical and methodological gap remains at the intersection of these four streams**:

> **There is a lack of lightweight, open, reproducible single-airport DES benchmarks that simultaneously (a) couple runways, compatible stands, aggregate ground crews, and a stochastic turnaround DAG, (b) enforce identical online information horizons and synchronised CRN streams across heuristic and rolling-horizon CP-SAT policies, and (c) report event-sourced primary-vs-reactionary delay attribution alongside bi-objective (Mean vs. P95) and vector resilience metrics.**

### Important Qualification (No Overclaiming)
AeroOps does **not** claim that nobody has simulated airports, studied delay propagation, or used rolling-horizon optimisation. Rather, its defensible contribution is **integrative and methodological**: combining verified DES mechanics, causal event-sourced attribution, fair-horizon CRN policy benchmarking, and multi-dimensional resilience reporting in a transparent, extensible, open-source research platform.

---

## 3. Mapping the Gap to AeroOps RQs

| Research Question | Existing Literature Baseline | AeroOps Specific Contribution |
| --- | --- | --- |
| **RQ1 (Crossover `ρ*`)** | Delay multipliers & network AND model (Beatty et al.; Pyrgiotis et al.) | Event-level causal DAG separation of primary vs. reactionary delay under controlled runway capacity loss `δ_r` and coupled stand/turnaround contention |
| **RQ2 (Fair Policy Benchmark)** | Separate runway & gate surveys (Bennell et al.; Dorndorf et al.) + turnaround studies (San Antonio et al.) | Head-to-head comparison of `FCFS`, `Priority`, `EDF`, and `RollingHorizon_CP_SAT` on **identical CRN streams and identical online look-ahead horizons**, reporting **Mean vs. P95** Pareto trade-offs (no hidden arbitrary weights) |
| **RQ3 (Recovery Resilience)** | Resilience triangle theory (Bruneau et al.; Comes et al.) | Quantitative comparison of proactive slot resequencing vs. reactive dispatching using the 4-component vector `(ΔD_peak, T_r, L_int, R_aff)` |

---

## 4. What Would Strengthen Novelty Further (Post-MVP Options)
- Level 3 empirical comparison against held-out US BTS On-Time Performance delay distributions (if data availability & calibration justify it).
- Disaggregating the aggregate ground crew pool into dedicated fuel/baggage/catering/maintenance pools *only if* MVP sensitivity analysis shows hidden sub-resource bottlenecks.
