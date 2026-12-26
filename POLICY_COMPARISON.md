# AeroOps — Allocation & Sequencing Policy Comparison Spec

**Document Status:** Phase 5 Implementation Record

---

## 1. Multi-Flight Runway Dispatch Architecture

In Phase 5, `AirportDES._runway_dispatcher()` replaced the Phase 4 singleton evaluation hook with a **genuine pending runway request queue**:
- All requests arriving at the same simulation timestamp `t` enter `_pending_runway_reqs` before a zero-time barrier (`env.timeout(0.0)`), ensuring simultaneous flights compete together.
- Whenever at least one compatible, non-closed runway is available at `t`, the dispatcher builds an `OnlineStateSnapshot` and calls `policy.select_runway_request(snapshot, eligible)`.
- Deterministic tie-breaking ensures identical replay under fixed seeds.
- Audit event `RUNWAY_SLOT_ASSIGNED` records `policy` and `queue_size` for every dispatch decision.

---

## 2. Implemented Policies

| Policy | Package | Selection Rule | Requires OR-Tools? |
| --- | --- | --- | --- |
| **`FCFS`** | `aeroops_sim.policies` | `(request_time_min, scheduled_time_min, flight_id)` | No |
| **`Priority`** | `aeroops_sim.policies` | `(priority_rank, request_time_min, scheduled_time_min, flight_id)` (`HIGH → STANDARD → LOW`) | No |
| **`EDF`** | `aeroops_sim.policies` | `(scheduled_time_min, request_time_min, priority_rank, flight_id)` | No |
| **`RollingHorizon_CP_SAT`** | `aeroops_opt.cpsat` | Solves bounded integer CP-SAT sequencing problem over eligible queued requests | Yes (optional extra `opt`) |

---

## 3. Isolated CP-SAT Formulation (`src/aeroops_opt/cpsat.py`)

For eligible queue `E` at epoch `t` (`tick_scale = 10` ticks/min = 0.1 min resolution):
- **Decision variables:** `start_i ∈ [0, H_ticks]`, `tardiness_i ≥ max(0, now_ticks + start_i - deadline_i)`, `max_tardiness ≥ tardiness_i`.
- **Constraints:**
  - Single open runway: `AddNoOverlap` over intervals `[start_i, start_i + sep_ticks)`.
  - Multiple open runways (`m > 1`): optional interval assignment `assign_{i,r} ∈ {0,1}` with `∑_r assign_{i,r} = 1` and per-runway `AddNoOverlap`.
- **Objective:**
  $$\min \sum_{i \in E} \text{tardiness}_i + w_{\max} \cdot \text{max\_tardiness}$$
- **Reproducibility:** `num_search_workers = 1` and explicit `random_seed`.
- **Timeout / Infeasibility Fallback:** Configurable `max_time_in_seconds` (`0.25 s` default). On `INFEASIBLE`, `UNKNOWN`, or timeout, falls back deterministically to `EDFPolicy` and logs `fell_back_to_edf=True` in `solve_history`.

---

## 4. Honest Note on RQ3 (Proactive Slot Resequencing vs. Reactive Dispatching)

- Currently, all four policies execute inside the **online pending-queue dispatcher** (ordering flights that are physically ready/queued at timestamp `t`).
- Full **proactive pre-arrival slot resequencing** (e.g., assigning/re-optimising tentative slots for *approaching/scheduled* flights within `[t, t + H]` before they reach `APPROACH_READY`, including ground-holding or speed-adjustment advisories) is **explicitly noted as deferred** beyond Phase 5 MVP unless required for a dedicated RQ3 experiment run.
