"""Deterministic, CRN-safe random number stream management using PCG64."""

from __future__ import annotations

import hashlib

import numpy as np

from aeroops_sim.schemas import AircraftClass, TaskDurationSpec, TurnaroundTaskName


def _stable_uint64(*parts: str | int) -> int:
    """Derive a cross-platform deterministic 64-bit unsigned integer key via SHA-256."""
    joined = "|".join(str(p) for p in parts).encode("utf-8")
    digest = hashlib.sha256(joined).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=False)


class RNGStreamManager:
    """Manages three independent PCG64 streams (arrival, turnaround, disruption).

    Subtask and arrival jitter draws are additionally keyed by entity identifiers
    so that queue reordering under different allocation policies never shifts the
    random variates assigned to other flights (strict Common Random Numbers).
    """

    def __init__(self, base_seed: int) -> None:
        self.base_seed = int(base_seed)
        root = np.random.SeedSequence(self.base_seed)
        arrival_ss, turnaround_ss, disruption_ss = root.spawn(3)
        self._arrival_seed = int(arrival_ss.generate_state(1, dtype=np.uint64)[0])
        self._turnaround_seed = int(turnaround_ss.generate_state(1, dtype=np.uint64)[0])
        self._disruption_seed = int(disruption_ss.generate_state(1, dtype=np.uint64)[0])

        self.arrival_rng = np.random.Generator(np.random.PCG64(arrival_ss))
        self.turnaround_rng = np.random.Generator(np.random.PCG64(turnaround_ss))
        self.disruption_rng = np.random.Generator(np.random.PCG64(disruption_ss))

    def _keyed_generator(self, stream_seed: int, *key_parts: str | int) -> np.random.Generator:
        key = _stable_uint64(stream_seed, *key_parts)
        return np.random.Generator(np.random.PCG64(key))

    def sample_arrival_jitter(
        self,
        tail_id: str,
        flight_id: str,
        sigma_min: float,
        max_jitter_min: float | None = None,
    ) -> float:
        """Sample non-negative exogenous arrival jitter keyed to (tail_id, flight_id)."""
        if sigma_min <= 0.0:
            return 0.0
        gen = self._keyed_generator(self._arrival_seed, tail_id, flight_id, "arrival_jitter")
        draw = float(max(0.0, gen.normal(0.0, sigma_min)))
        if max_jitter_min is not None:
            draw = min(draw, max_jitter_min)
        return draw

    def sample_task_duration(
        self,
        tail_id: str,
        flight_id: str,
        task_name: TurnaroundTaskName,
        spec: TaskDurationSpec,
        aircraft_class: AircraftClass = AircraftClass.NARROW,
        wide_body_scale: float = 1.6,
        expedited_factor: float = 1.0,
    ) -> float:
        """Sample bounded turnaround task duration keyed to (tail_id, flight_id, task_name)."""
        gen = self._keyed_generator(self._turnaround_seed, tail_id, flight_id, task_name.value)
        if spec.distribution == "CONSTANT":
            raw = float(spec.params["value"])
        elif spec.distribution == "TRIANGULAR":
            raw = float(
                gen.triangular(
                    spec.params["left"],
                    spec.params["mode"],
                    spec.params["right"],
                )
            )
        elif spec.distribution == "LOGNORMAL":
            raw = float(gen.lognormal(mean=spec.params["mean"], sigma=spec.params["sigma"]))
        else:
            raise ValueError(f"Unsupported distribution: {spec.distribution}")

        scale = wide_body_scale if aircraft_class == AircraftClass.WIDE else 1.0
        scaled = raw * scale * expedited_factor
        lower = spec.min_duration_min * scale
        upper = spec.max_duration_min * scale
        return float(min(max(scaled, lower), upper))
