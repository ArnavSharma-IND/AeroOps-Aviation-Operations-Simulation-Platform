# AeroOps — Parameter Calibration & Uncertainty Report

**Document Status:** Phase 3 Deliverable (No fabricated statistics; explicit uncertainty tags)

> [!IMPORTANT]
> Every default value below is labelled explicitly as **authoritative reference-guided**, **`MODEL_ASSUMPTION`**, or **requires Phase 5 sensitivity sweep**. None of these defaults represent certified safety minima or a specific named real-world airport.

---

## 1. Authoritative Reference Anchors Retrieved in Phase 3

### 1.1 Runway Separation & Wake Turbulence
- **Source:** ICAO Doc 4444 (PANS-ATM) & ICAO Doc 10122 (Wake Turbulence Groups / RECAT 7-group framework).
- **Verified reference points (from Phase 3 retrieval):**
  - Distance-based radar minima vary by leading/trailing wake group (e.g., Group A → B: 4 NM, A → C: 5 NM, A → E: 6 NM, A → G: 8 NM; Group C → D: 3 NM, C → E/F: 3.5 NM, C → G: 5 NM).
  - Non-radar procedural time-based minima typically translate to approximately 2–3 minutes depending on pairing and departure configuration.
- **AeroOps MVP Calibration (`MODEL_ASSUMPTION`):**
  - Default `FIXED` mode: configurable constant headway proxy (e.g., 1.5–2.5 min mixed/arrival spacing depending on capacity scenario; subject to sensitivity sweep in Phase 8).
  - Optional `WTG_PROXY` mode: simplified 2-class matrix (`NARROW`/`WIDE`) derived conservatively from ICAO Doc 4444 time-based separation ranges.
- **Uncertainty:** **High** if interpreted as real-airport ATC separation (real capacity depends on runway geometry, exits, winds, IMC/VMC, and local ANSP rules). **Acceptable** for generic single-hub structural comparison (**D1**).

### 1.2 Aircraft Turnaround Sub-Process Rates
- **Source:** Airbus *A320 Aircraft Characteristics — Airport and Maintenance Planning (AC)*, Chapter 5 (*Terminal Operations*).
- **Verified reference mechanics (narrow-body station baseline):**
  - Deplaning rate: ~20 passengers/min per door (door 1L).
  - Boarding rate: ~12 passengers/min per door (+ ~2 min allowance for last-passenger seating/headcount).
  - Cargo/baggage: door/loader setup +2 min, removal +1.5 min; ULD exchange ~1.5 min/container (3 fwd + 4 aft ref); bulk unload 150 kg/min, load 120 kg/min.
  - Refuelling: connection/positioning +2.5 min (pumping time depends on fuel uplift volume & local regulations).
  - Catering: truck setup +2 min, removal +1.5 min, inter-door drive +2 min, trolley exchange ~1.2 min/FSTE.
  - Cleaning: scheduled into remaining ground window.
- **AeroOps MVP Calibration (`MODEL_ASSUMPTION` + `SYNTHETIC_INPUT`):**
  - Narrow-body illustrative reference critical-path durations (for parameterisation & Phase 4 tests; **not** universal carrier averages):
    - `deboard`: mean ~8–10 min, clipped `[5, 20]` min.
    - Parallel block `{cleaning, refuelling, baggage, catering}`: ~12–22 min representative range, clipped `[6, 45]` min.
    - `boarding`: mean ~14–18 min, clipped `[8, 35]` min.
    - `pushback`: mean ~3–5 min, clipped `[2, 12]` min.
  - Wide-body proxy: configurable scale-up multiplier (e.g., `1.5×–2.0×`) tagged strictly as `MODEL_ASSUMPTION` pending Boeing/Airbus wide-body AC manual check if needed.
- **Uncertainty:** **Medium–High** (load factor, fuel uplift, low-cost vs. full-service carrier model, and international customs significantly shift real turnaround durations).

---

## 2. Unobservable MVP Parameters (`MODEL_ASSUMPTION`)

Because no free public dataset supplies these parameters, AeroOps documents them explicitly as configurable hypotheses tested via sensitivity sweeps:

| Parameter | Role | Initial MVP Range | Sensitivity Sweep Planned? |
| --- | --- | --- | --- |
| `stand_count` | Compatible parking stands (`NARROW`/`WIDE`) | Scaled to peak simultaneous wave occupancy (e.g., 16–32 for 120–300 flights/day) | Yes (Phase 5/8) |
| `crew_pool_capacity` | Aggregate ground handling crew pool | Scaled relative to peak concurrent turnarounds | Yes (Phase 5/8) |
| `rot_arrival_min` / `rot_departure_min` | Runway occupancy time (ROT) | ~0.8–1.2 min (`MODEL_ASSUMPTION`) | Yes |
| `scheduled_slack_min` | Planned turnaround buffer above nominal critical path | 10–25 min (`MODEL_ASSUMPTION`, informed by Wu & Caves 2004 buffer concept) | Yes |
| `epsilon_min` / `hold_window_min` (`ε`, `τ`) | Resilience recovery threshold & sustained hold window | `ε = 2.0–5.0 min`, `τ = 30–60 min` (reported alongside every `T_r` value) | Yes (threshold sensitivity) |
| `lookahead_horizon_min` (`H`) & `decision_cadence_min` (`Δt`) | Online policy horizon for `RollingHorizon_CP_SAT` | `H = 60–120 min`, `Δt = 5–15 min` | Yes (RQ2/RQ3 sensitivity) |

---

## 3. Calibration Limitations & Anti-Fabrication Statement

- Exact quantitative parameters from paywalled proprietary airline/airport datasets are **not** fabricated or claimed here.
- When a US BTS TranStats extract is manually downloaded later, `scheduled_turnaround_min` and `initial_inbound_delay_min` distributions can be calibrated directly from `REAL_WORLD_DATA` (`TAIL_NUM` intervals and `ARR_DELAY`), while internal subtask splits remain `SYNTHETIC_INPUT` / `MODEL_ASSUMPTION`.
