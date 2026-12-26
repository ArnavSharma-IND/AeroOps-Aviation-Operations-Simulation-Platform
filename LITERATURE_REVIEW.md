# AeroOps — Targeted Literature Review

**Document Status:** Phase 3 Deliverable (Evidence-backed; no fabricated citations)

> [!NOTE]
> Every citation below was retrieved and verified against primary publisher records, institutional repositories, or official aviation agency documentation during Phase 3. Any bibliographic detail not confirmed in the retrieved record is marked `[unverified in snippet]` rather than guessed.

---

## 1. Review Scope & Themes

This targeted review grounds AeroOps across seven methodological domains:
1. Discrete-event simulation (DES) in airport operations.
2. Airport runway and gate allocation.
3. Aircraft turnaround modelling and buffer design.
4. Flight delay propagation and reactionary delay.
5. Airport operational resilience and recovery metrics.
6. Scheduling and rolling-horizon optimisation policies.
7. Common Random Numbers (CRN) and simulation experiment design.

---

## 2. Thematic Synthesis

### 2.1 Aircraft Turnaround Modelling & DES
Aircraft ground turnaround is frequently modelled as a precedence-constrained network of parallel and sequential activities whose stochastic durations determine gate occupancy and departure readiness.
- **Wu & Caves (2000, 2004)** established foundational stochastic formulations linking turnaround time, scheduled ground buffers, operational costs, and knock-on delay prevention. Tightening ground buffers increases aircraft utilisation but reduces schedule reliability.
- **San Antonio et al. (2017)** applied simulation to estimate *critical paths* and *survival functions* across individual turnaround sub-processes, demonstrating that the critical path is dynamic under stochastic activity durations rather than statically fixed.
- **Guardo-Martinez et al. (2025)** extended this direction toward robust airline scheduling with turnaround uncertainty via collaborative simulation modelling.

*AeroOps takeaway:* Representing turnaround as a precedence DAG (`Deboard → {Cleaning, Refuelling, Baggage, Catering} → Boarding → Pushback`) with stochastic durations directly captures dynamic critical-path shifts.

### 2.2 Runway Scheduling & Gate Assignment
- **Bennell, Mesgarpour & Potts (2013)** surveyed airport runway scheduling (landings and take-offs), categorising static and dynamic formulations solved via dynamic programming, branch-and-bound, heuristics, and metaheuristics under separation constraints.
- **Dorndorf, Jaehn & Pesch (2012)** reviewed flight gate scheduling with respect to a reference schedule, addressing multi-period assignment, stand/blocking constraints, and deviation minimisation during disruptions.

*AeroOps takeaway:* Because runway and gate decisions are coupled by turnaround occupancy, evaluating simple dispatch heuristics (`FCFS`, `Priority`, `EDF`) against a constraint-aware rolling-horizon CP-SAT policy directly connects these two OR streams.

### 2.3 Flight Delay Propagation & Reactionary Delay
- **Beatty, Hsu, Berry & Rome (1999)** introduced early empirical evaluation of delay propagation ("delay multipliers") across airline schedules, highlighting how an initial delay amplifies downstream through aircraft rotations.
- **Pyrgiotis, Malone & Odoni (2013)** introduced the **Approximate Network Delays (AND)** model, coupling dynamic queueing models at individual airports with a delay propagation engine to quantify ripple effects across airport networks.

*AeroOps takeaway:* Single-airport delay analysis must separate *primary* delay (external/disruption/task overrun) from *reactionary* delay propagated across both **tail rotations** and **shared airport resources** (runways, stands, ground crews).

### 2.4 Airport Operational Resilience
- **Bruneau et al. (2003)** formalised the quantitative **resilience triangle** concept (loss of system performance integrated over the disruption and recovery period), originally for seismic infrastructure and widely adapted to transport systems.
- **Comes, Warnier, Feil & Van de Walle (2020)** applied a multi-triangle resilience framework with simulation modelling specifically to critical airport infrastructure disaster resilience and rapid adaptation.

*AeroOps takeaway:* Operationalising resilience as a **vector** (`ΔD_peak`, `T_r`, `L_int`, `R_aff`) rather than a single arbitrary composite score aligns directly with the resilience-triangle tradition while preserving diagnostic clarity.

### 2.5 Rolling-Horizon Optimisation Policies
Across both runway and gate scheduling literature (building on Dorndorf et al. and Bennell et al.), **rolling-horizon (receding-horizon) optimisation** is used to adapt static plans to dynamic, stochastic disruptions by iteratively solving bounded look-ahead sub-problems.

*AeroOps takeaway:* Comparing rolling-horizon CP-SAT strictly against online heuristics under an **identical online information horizon** (`OnlineStateSnapshot`) avoids the common flaw of comparing clairvoyant offline optimisers with reactive queues.

### 2.6 Simulation Experiment Design & Common Random Numbers (CRN)
- **Law** (*Simulation Modeling and Analysis*) formalises **Common Random Numbers (CRN)** as a foundational variance reduction technique for comparing alternative system configurations. By feeding synchronised pseudo-random streams to competing policies, positive output covariance is induced:
  $$\mathrm{Var}(X - Y) = \mathrm{Var}(X) + \mathrm{Var}(Y) - 2\,\mathrm{Cov}(X, Y)$$
  Synchronisation requires **separate, dedicated RNG streams** per stochastic source so adding/reordering entities does not shift random draws consumed by other subsystems.

*AeroOps takeaway:* Three independent `PCG64` streams (`arrival_rng`, `turnaround_rng`, `disruption_rng`) satisfy Law's synchronisation condition and justify paired statistical tests across policies.

---

## 3. Literature Evidence Matrix

| Ref | Publication Details | Method / Approach | Key Findings (Verified Scope) | Limitations Relevant to AeroOps | AeroOps Relevance |
| --- | --- | --- | --- | --- | --- |
| **Beatty et al.** | *Air Traffic Control Quarterly*, 7(4), 259–276. DOI: `10.2514/atcq.7.4.259` | Preliminary empirical evaluation of delay propagation multipliers | Demonstrates how initial schedule delays cascade downstream through airline rotations | Airline-schedule focus; does not model stand/crew-coupled airport DES | Motivates **RQ1** primary vs. reactionary decomposition |
| **Wu & Caves (2000)** | *J. Air Transport Management*, 6(4), 201–208. DOI: `10.1016/S0969-6997(00)00014-4` | Analytical cost & turnaround efficiency modelling | Balances operational, passenger delay, and opportunity costs around ground turnaround | Aggregate cost focus rather than event-level DAG contention | Contextualises turnaround slack trade-offs |
| **Wu & Caves (2004)** | *Transportation Planning and Technology*, 27(1), 47–66. DOI: `10.1080/0308106042000184454` | Stochastic modelling & optimisation of turnaround buffers | Quantifies trade-off between aircraft utilisation and gate-to-gate schedule reliability | Airport-side runway coupling not primary focus | Grounds **D5** turnaround buffer/slack assumptions |
| **Bruneau et al. (2003)** | *Earthquake Spectra*. DOI: `10.1193/1.1623497` | Conceptual/quantitative resilience framework | Defines resilience loss via performance degradation & recovery time integral (resilience triangle) | Domain-general (seismic origin); requires aviation metric mapping | Theoretical basis for `L_int`, `T_r`, and `ΔD_peak` (**D6/RQ3**) |
| **Dorndorf, Jaehn & Pesch (2012)** | *Annals of Operations Research*. DOI: `10.1007/s10479-010-0809-8` | Optimisation/survey of flight gate scheduling | Formulates multi-period gate scheduling with reference-schedule deviation & blocking constraints | Focuses primarily on gates; separate from full stochastic turnaround DAG | Informs stand compatibility & reference-schedule rescheduling |
| **Bennell, Mesgarpour & Potts (2013)** | *Annals of Operations Research* (orig. 4OR 2011 survey). DOI: `10.1007/s10479-012-1268-1` | Comprehensive survey of runway scheduling OR methods | Taxonomises static/dynamic runway sequencing (DP, B&B, heuristics, metaheuristics) | Runway-centric; limited integration with stochastic turnaround/crew pools | Informs runway separation & rolling-horizon scheduling (**RQ2**) |
| **Pyrgiotis, Malone & Odoni (2013)** | *Transportation Research Part C*. DOI: `10.1016/j.trc.2011.05.017` | Approximate Network Delays (AND): analytical/dynamic queueing $M(t)/E_k(t)/1$ + propagation | Captures ripple effects of reactionary delays across major airport networks | Aggregate queueing abstraction; does not track individual turnaround subtasks | Grounds non-stationary banked demand & delay propagation (**RQ1**) |
| **San Antonio et al. (2017)** | *2017 Winter Simulation Conference (WSC)*. DOI: `10.1109/WSC.2017.8248055` | Simulation-based stochastic critical path & survival analysis | Dynamically estimates turnaround critical paths and completion survival functions | Turnaround-isolated; does not couple runway/stand policy competition | Direct precedent for **D5** stochastic turnaround DAG |
| **Comes et al. (2020)** | *J. Management in Engineering*. DOI: `10.1061/(ASCE)ME.1943-5479.0000798` | Resilience triangle framework + simulation model | Models airport infrastructure disaster resilience and rapid adaptation dynamics | Disaster/infrastructure framing rather than daily policy benchmarking | Direct aviation precedent for **RQ3** recovery curves |
| **Guardo-Martinez et al. (2025)** | *Transportation Research Part E*. DOI: `10.1016/j.tre.2025.104440` | Robust scheduling with turnaround under uncertainty (simulation) | Advances collaborative scheduling integrating stochastic turnaround uncertainty | Airline-collaboration scope differs from single-hub policy benchmark | Confirms currency of stochastic turnaround + simulation |
| **Law** | *Simulation Modeling and Analysis* (standard textbook; edition `[unverified in snippet]`) | Simulation methodology & variance reduction theory | Establishes CRN synchronisation rules, separate streams, and paired difference analysis | General methodology (not aviation-specific) | Grounds **D3** CRN RNG stream design & paired tests |

---

## 4. Authoritative Aviation Reference Documents

| Document | Issuing Body | Relevance to AeroOps |
| --- | --- | --- |
| **ICAO Doc 4444 (PANS-ATM)** & **ICAO Doc 10122** | ICAO | Wake Turbulence Group (WTG/RECAT) 7-group separation framework (distance & time-based minima) |
| **A320 Aircraft Characteristics — Airport and Maintenance Planning (AC), Ch. 5** | Airbus | Reference turnaround sub-process mechanics & rates (deplaning/boarding rates, cargo/baggage, catering, refuelling setup) |
| **Reporting Carrier On-Time Performance** | US BTS (TranStats) | Public-domain U.S. domestic flight schedule/actual times, tail numbers, and delay cause fields |

*(Detailed parameter ranges and explicit uncertainty labels are documented in [PARAMETER_CALIBRATION_REPORT.md](./PARAMETER_CALIBRATION_REPORT.md).)*
