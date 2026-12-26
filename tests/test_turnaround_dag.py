"""Integration tests for turnaround DAG precedence and parallel execution."""

from collections import defaultdict

from aeroops_data.synthetic import build_fixture_small
from aeroops_sim.engine import run_simulation
from aeroops_sim.events import EventType
from aeroops_sim.schemas import PARALLEL_GROUND_TASKS, TurnaroundTaskName


def test_turnaround_dag_precedence_and_parallelism():
    scenario = build_fixture_small(seed=42)
    result = run_simulation(scenario)

    starts: dict[str, dict[str, float]] = defaultdict(dict)
    ends: dict[str, dict[str, float]] = defaultdict(dict)

    for ev in result.event_log.events:
        if ev.flight_id is None or ev.task_name is None:
            continue
        if ev.event_type == EventType.TASK_START:
            starts[ev.flight_id][ev.task_name] = ev.sim_time_min
        elif ev.event_type == EventType.TASK_COMPLETE:
            ends[ev.flight_id][ev.task_name] = ev.sim_time_min

    assert len(starts) == 12
    saw_parallel_overlap = False

    for fid in starts:
        assert set(starts[fid].keys()) == {t.value for t in TurnaroundTaskName}
        assert set(ends[fid].keys()) == {t.value for t in TurnaroundTaskName}

        deboard_end = ends[fid][TurnaroundTaskName.DEBOARD.value]
        boarding_start = starts[fid][TurnaroundTaskName.BOARDING.value]
        boarding_end = ends[fid][TurnaroundTaskName.BOARDING.value]
        pushback_start = starts[fid][TurnaroundTaskName.PUSHBACK.value]

        # Precedence invariants.
        for p_task in PARALLEL_GROUND_TASKS:
            assert starts[fid][p_task.value] >= deboard_end - 1e-9
            assert ends[fid][p_task.value] <= boarding_start + 1e-9
        assert pushback_start >= boarding_end - 1e-9

        # Check parallel ground tasks overlap when crew pool permits.
        p_starts = [starts[fid][t.value] for t in PARALLEL_GROUND_TASKS]
        p_ends = [ends[fid][t.value] for t in PARALLEL_GROUND_TASKS]
        if max(p_starts) < min(p_ends):
            saw_parallel_overlap = True

    assert saw_parallel_overlap
