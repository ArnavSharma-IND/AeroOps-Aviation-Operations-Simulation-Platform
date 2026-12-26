"""Rolling-horizon OR-Tools CP-SAT runway scheduling policy (isolated from aeroops_sim).

Mathematical formulation per decision epoch `t`:
- Decision variables for each eligible queued request `i in E`:
  - `start_i in [0, H_ticks]`: start time offset from `now_min` in integer ticks
    (`scale = 10` ticks per minute, i.e., 0.1 min resolution).
  - `tardiness_i >= 0`: `max(0, now_ticks + start_i - deadline_i)`
  - `max_tardiness >= tardiness_i` for all `i`.
- Constraints:
  - Disjunctive separation across single-epoch sequence: for every pair `(i, j)` with
    `i < j`, either `start_i + sep_ticks <= start_j` or `start_j + sep_ticks <= start_i`
    (when multiple runways are open simultaneously, `m` parallel runway intervals are
    modelled via boolean assignment `assign_{i,r}` with `sum_r assign_{i,r} == 1`).
- Objective (explicitly bi-objective-aware without hidden data leakage):
  - Minimize `sum(tardiness_i) + max_delay_weight * max_tardiness`.
- Reproducibility:
  - Single-threaded search (`num_search_workers = 1`), explicit `random_seed`.
- Fallback:
  - On `INFEASIBLE`, `UNKNOWN`, or timeout, falls back deterministically to `EDFPolicy`
    and records the event in `self.solve_history`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ortools.sat.python import cp_model

from aeroops_sim.policies import AllocationPolicy, EDFPolicy, OnlineStateSnapshot, QueuedRequest


@dataclass(frozen=True)
class CPSATSolveRecord:
    now_min: float
    num_requests: int
    num_open_runways: int
    status_name: str
    fell_back_to_edf: bool
    chosen_flight_id: str
    objective_value: float | None


class RollingHorizonCPSATPolicy(AllocationPolicy):
    """Constraint-aware rolling-horizon runway sequencer backed by OR-Tools CP-SAT."""

    name = "RollingHorizon_CP_SAT"

    def __init__(
        self,
        *,
        lookahead_horizon_min: float = 60.0,
        time_limit_s: float = 0.25,
        random_seed: int = 42,
        max_delay_weight: int = 1,
        tick_scale: int = 10,
        fallback_policy: AllocationPolicy | None = None,
    ) -> None:
        self.lookahead_horizon_min = lookahead_horizon_min
        self.time_limit_s = float(time_limit_s)
        self.random_seed = int(random_seed) & 0x7FFFFFFF
        self.max_delay_weight = int(max_delay_weight)
        self.tick_scale = int(tick_scale)
        self._fallback = fallback_policy if fallback_policy is not None else EDFPolicy(
            lookahead_horizon_min=lookahead_horizon_min
        )
        self.solve_history: list[CPSATSolveRecord] = []

    def select_runway_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        if len(eligible) == 1:
            return eligible[0]

        n = len(eligible)
        num_rwys = max(1, len(snapshot.available_runway_ids))
        sep_ticks = max(1, math.ceil(snapshot.fixed_headway_min * self.tick_scale))
        horizon_ticks = max(
            sep_ticks * (n + 2),
            math.ceil(self.lookahead_horizon_min * self.tick_scale),
        )
        now_ticks = round(snapshot.now_min * self.tick_scale)

        model = cp_model.CpModel()
        starts: list[cp_model.IntVar] = []
        tardiness_vars: list[cp_model.IntVar] = []
        max_tard = model.new_int_var(0, horizon_ticks + 100_000, "max_tardiness")

        for i, req in enumerate(eligible):
            s = model.new_int_var(0, horizon_ticks, f"start_{i}")
            starts.append(s)
            deadline_ticks = round(req.scheduled_time_min * self.tick_scale)
            # Tardiness >= now + start - deadline
            overdue = now_ticks - deadline_ticks
            t_var = model.new_int_var(0, max(0, overdue) + horizon_ticks, f"tard_{i}")
            model.add(t_var >= overdue + s)
            model.add(max_tard >= t_var)
            tardiness_vars.append(t_var)

        if num_rwys == 1:
            # Single-runway disjunctive separation constraint.
            intervals = [
                model.new_interval_var(starts[i], sep_ticks, starts[i] + sep_ticks, f"iv_{i}")
                for i in range(n)
            ]
            model.add_no_overlap(intervals)
        else:
            # Multi-runway optional intervals: each flight assigned to exactly one open runway.
            per_rwy_intervals: list[list[cp_model.IntervalVar]] = [[] for _ in range(num_rwys)]
            for i in range(n):
                assigned_bools = []
                for r in range(num_rwys):
                    b = model.new_bool_var(f"assign_{i}_{r}")
                    assigned_bools.append(b)
                    iv = model.new_optional_interval_var(
                        starts[i],
                        sep_ticks,
                        starts[i] + sep_ticks,
                        b,
                        f"opt_iv_{i}_{r}",
                    )
                    per_rwy_intervals[r].append(iv)
                model.add(sum(assigned_bools) == 1)
            for r in range(num_rwys):
                model.add_no_overlap(per_rwy_intervals[r])

        model.minimize(sum(tardiness_vars) + self.max_delay_weight * max_tard)

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit_s
        solver.parameters.num_search_workers = 1  # Determinism / reproducibility
        solver.parameters.random_seed = self.random_seed

        status = solver.solve(model)
        status_name = solver.status_name(status)

        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            chosen_idx = min(
                range(n),
                key=lambda i: (
                    solver.value(starts[i]),
                    eligible[i].scheduled_time_min,
                    eligible[i].request_time_min,
                    eligible[i].flight_id,
                ),
            )
            chosen = eligible[chosen_idx]
            self.solve_history.append(
                CPSATSolveRecord(
                    now_min=snapshot.now_min,
                    num_requests=n,
                    num_open_runways=num_rwys,
                    status_name=status_name,
                    fell_back_to_edf=False,
                    chosen_flight_id=chosen.flight_id,
                    objective_value=float(solver.objective_value),
                )
            )
            return chosen

        # Safe deterministic fallback on timeout / unknown / infeasible.
        chosen = self._fallback.select_runway_request(snapshot, eligible)
        self.solve_history.append(
            CPSATSolveRecord(
                now_min=snapshot.now_min,
                num_requests=n,
                num_open_runways=num_rwys,
                status_name=status_name,
                fell_back_to_edf=True,
                chosen_flight_id=chosen.flight_id,
                objective_value=None,
            )
        )
        return chosen

    def select_stand_request(
        self,
        snapshot: OnlineStateSnapshot,
        eligible: tuple[QueuedRequest, ...],
    ) -> QueuedRequest:
        return self._fallback.select_stand_request(snapshot, eligible)
