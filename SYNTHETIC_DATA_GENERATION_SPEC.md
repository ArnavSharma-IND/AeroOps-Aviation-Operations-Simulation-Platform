# AeroOps — Synthetic Data Generation Specification

**Document Status:** Phase 3 Deliverable (`SYNTHETIC_INPUT` generator specification)

---

## 1. Purpose

The deterministic synthetic generator produces controlled, reproducible scenarios for:
1. **Level 1 verification fixtures** (20–40 flights, compact 4–6 h window).
2. **Baseline single-hub operating days** (120–300 flights/day, banked wave schedule + warm-up/cool-down).
3. **Parametric sweeps for RQ1** (varying demand-to-capacity ratio `ρ ∈ {0.60, 0.75, 0.85, 0.95, 1.05}`).
4. **Unobservable parameters** not available in US BTS data (turnaround subtask durations, aircraft class proxies, priority classes, stand assignments, disruption shocks).

Every output produced by this generator is tagged `SYNTHETIC_INPUT`.

---

## 2. Deterministic RNG Architecture (CRN-Safe)

Using `numpy.random.SeedSequence` + `PCG64`:
- **Schedule Generation Stream** (`schedule_rng`): generates nominal timetable, aircraft class mix, and priority assignments once per scenario.
- **Simulation Execution Streams** (fixed across competing policies for replication `r`):
  1. `arrival_rng`: exogenous boundary arrival jitter / late inbound arrivals.
  2. `turnaround_rng`: subtask duration draws per `(flight_id, task_name)`—indexed deterministically or drawn at flight arrival using a keyed child seed so policy reordering never shifts another flight's random draws!
  3. `disruption_rng`: stochastic disruption timing/severity (when randomised rather than fixed deterministic shock).

> **Key Synchronisation Rule:** Keying subtask RNG draws by `(replication_seed, tail_id, flight_id, task_name)` guarantees strict Common Random Numbers synchronisation even when `Priority`, `EDF`, or `RollingHorizon_CP_SAT` reorder flights in queues.

---

## 3. Schedule & Wave-Bank Generation Algorithm

1. **Operating Window:** Nominal day `[0, 1080]` min (e.g., 06:00–24:00 local) + configurable warm-up/cool-down tail buffer.
2. **Demand Profile (Non-Stationary Banked Arrivals):**
   - Mixture of Gaussian arrival banks (e.g., morning, midday, evening waves) + low uniform inter-bank floor.
   - Total arrival count scaled to achieve target nominal utilisation `ρ` against configured runway service capacity.
3. **Rotation Linking (`tail_id`):**
   - Each inbound arrival pairs with a synthetic outbound departure sharing `tail_id` after `scheduled_turnaround_min = nominal_critical_path_min + slack_buffer_min`.
   - `aircraft_class` assigned by configurable Bernoulli mix (e.g., narrow-body vs. wide-body share).
   - `priority_class` assigned deterministically or via weighted mix (`LOW`, `STANDARD`, `HIGH`), correlating optionally with `WIDE` / connecting flights (documented explicitly as `MODEL_ASSUMPTION`).
4. **Validation Fixture Preset (`fixture_small`):**
   - Fixed 24 flights (12 arrivals + 12 linked departures), 1 runway, 4 compatible stands, 3 aggregate crew units, deterministic turnaround durations—enables hand-verification of Gantt timelines and causal DAG edges.

---

## 4. Turnaround Subtask Duration Sampling

- **Default Distribution:** Shifted log-normal or triangular distribution per subtask, clipped strictly to `[min_duration_min, max_duration_min]` from [PARAMETER_CALIBRATION_REPORT.md](./PARAMETER_CALIBRATION_REPORT.md).
- **Optional Common-Shock Correlation:** To avoid underestimating extreme tails during ground-handling disruptions, a `TURNAROUND_MULTIPLIER` disruption scales all active parallel subtask durations coherently for affected flights/windows.

---

## 5. Disruption Scenario Templates (MVP)

| Template ID | Type | Mechanism | Research Question |
| --- | --- | --- | --- |
| `NONE` | Baseline | No exogenous shock | Reference baseline for `ΔD_peak`, `T_r`, `L_int`, `R_aff` |
| `RWY_CAP_LOSS_25` / `50` | `RUNWAY_CAPACITY_REDUCTION` | Temporarily increases headway / closes 1 of 2 runways for bounded duration | **RQ1, RQ2, RQ3** |
| `STAND_CLOSURE` | `STAND_CLOSURE` | Removes subset of compatible stands from pool for bounded duration | **RQ2** |
| `TURNAROUND_SLOWDOWN` | `TURNAROUND_MULTIPLIER` | Multiplies turnaround task durations (e.g., weather / ground crew slowdown) | **RQ2** |

---

## 6. Reproducibility Checklist

Every generated scenario JSON must pass validation and record:
- `generator_version`, `base_seed`, `scenario_hash` (SHA-256).
- Explicit `provenance_tag: "SYNTHETIC_INPUT"` on generated schedule/disruption blocks.
- Explicit warning banner if exported for visual inspection: *Synthetic scenario — not empirical airport data.*
