"""Tests for deterministic RNG streams and keyed CRN stability."""

from aeroops_data.synthetic import default_turnaround_spec
from aeroops_sim.rng import RNGStreamManager
from aeroops_sim.schemas import AircraftClass, TurnaroundTaskName


def test_keyed_subtask_draws_invariant_to_call_order():
    spec = default_turnaround_spec(deterministic=False).tasks[TurnaroundTaskName.BAGGAGE]

    mgr_a = RNGStreamManager(base_seed=12345)
    a1 = mgr_a.sample_task_duration("TAIL-01", "ARR-01", TurnaroundTaskName.BAGGAGE, spec)
    a2 = mgr_a.sample_task_duration("TAIL-02", "ARR-02", TurnaroundTaskName.BAGGAGE, spec)

    mgr_b = RNGStreamManager(base_seed=12345)
    b2 = mgr_b.sample_task_duration("TAIL-02", "ARR-02", TurnaroundTaskName.BAGGAGE, spec)
    b1 = mgr_b.sample_task_duration("TAIL-01", "ARR-01", TurnaroundTaskName.BAGGAGE, spec)

    assert a1 == b1
    assert a2 == b2


def test_keyed_draws_respect_bounds_and_wide_scale():
    spec = default_turnaround_spec(deterministic=False).tasks[TurnaroundTaskName.CLEANING]
    mgr = RNGStreamManager(base_seed=7)
    for i in range(50):
        narrow = mgr.sample_task_duration(
            f"T-{i}", f"F-{i}", TurnaroundTaskName.CLEANING, spec, AircraftClass.NARROW
        )
        wide = mgr.sample_task_duration(
            f"T-{i}", f"F-{i}", TurnaroundTaskName.CLEANING, spec, AircraftClass.WIDE, 1.6
        )
        assert spec.min_duration_min <= narrow <= spec.max_duration_min
        assert spec.min_duration_min * 1.6 <= wide <= spec.max_duration_min * 1.6


def test_different_seeds_produce_different_samples():
    spec = default_turnaround_spec(deterministic=False).tasks[TurnaroundTaskName.BOARDING]
    d1 = RNGStreamManager(1).sample_task_duration("T1", "F1", TurnaroundTaskName.BOARDING, spec)
    d2 = RNGStreamManager(2).sample_task_duration("T1", "F1", TurnaroundTaskName.BOARDING, spec)
    assert d1 != d2
