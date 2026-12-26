"""Independent 4-component airport operational resilience metrics (D6 / RQ3).

Metrics are reported separately as a vector — never collapsed into an arbitrary weighted score:
1. peak_delay_degradation_min (ΔD_peak)
2. time_to_recovery_min (T_r; None + recovered=False if recovery does not occur in window)
3. integral_delay_loss (L_int; trapezoidal area of excess delay curve)
4. affected_flight_ratio (R_aff; fraction of flights with incremental delay > epsilon_min)
"""

from __future__ import annotations

import math

import numpy as np
from pydantic import BaseModel, ConfigDict

from aeroops_sim.schemas import ProvenanceTag


class ResilienceConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    onset_min: float
    disruption_end_min: float
    obs_start_min: float = 0.0
    obs_end_min: float = 1080.0
    bucket_width_min: float = 30.0
    epsilon_min: float = 2.0
    hold_window_min: float = 60.0


class ResilienceMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)

    peak_delay_degradation_min: float
    time_to_recovery_min: float | None
    recovered: bool
    integral_delay_loss: float
    affected_flight_ratio: float
    onset_min: float
    disruption_end_min: float
    epsilon_min: float
    hold_window_min: float
    bucket_width_min: float
    obs_end_min: float
    output_tag: ProvenanceTag = ProvenanceTag.SIMULATION_OUTPUT


def _bucket_mean_curve(
    flight_times_min: dict[str, float],
    flight_delays_min: dict[str, float],
    edges: np.ndarray,
) -> np.ndarray:
    n_buckets = len(edges) - 1
    sums = np.zeros(n_buckets, dtype=float)
    counts = np.zeros(n_buckets, dtype=float)
    for fid, delay in flight_delays_min.items():
        if fid not in flight_times_min:
            continue
        t = flight_times_min[fid]
        if t < edges[0] or t > edges[-1]:
            continue
        idx = int(np.searchsorted(edges, t, side="right") - 1)
        idx = min(max(idx, 0), n_buckets - 1)
        sums[idx] += delay
        counts[idx] += 1.0
    return np.divide(sums, counts, out=np.zeros(n_buckets, dtype=float), where=counts > 0.0)


def compute_resilience_metrics(
    *,
    flight_scheduled_times_min: dict[str, float],
    baseline_delays_min: dict[str, float],
    disrupted_delays_min: dict[str, float],
    config: ResilienceConfig,
) -> ResilienceMetrics:
    """Compute the 4 independent resilience metrics against a paired CRN baseline."""
    if config.bucket_width_min <= 0.0:
        raise ValueError("bucket_width_min must be > 0.")
    if config.obs_end_min <= config.obs_start_min:
        raise ValueError("obs_end_min must be > obs_start_min.")

    n_buckets = max(
        1,
        math.ceil((config.obs_end_min - config.obs_start_min) / config.bucket_width_min),
    )
    edges = np.linspace(
        config.obs_start_min,
        config.obs_start_min + n_buckets * config.bucket_width_min,
        n_buckets + 1,
    )
    midpoints = 0.5 * (edges[:-1] + edges[1:])

    base_curve = _bucket_mean_curve(flight_scheduled_times_min, baseline_delays_min, edges)
    dis_curve = _bucket_mean_curve(flight_scheduled_times_min, disrupted_delays_min, edges)
    excess = np.maximum(0.0, dis_curve - base_curve)

    # Active observation mask: buckets whose midpoint >= disruption onset.
    onset_mask = midpoints >= config.onset_min
    if np.any(onset_mask):
        peak_deg = float(np.max(excess[onset_mask]))
        integral_loss = float(np.trapezoid(excess[onset_mask], midpoints[onset_mask]))
    else:
        peak_deg = 0.0
        integral_loss = 0.0

    # Time to recovery: first bucket starting >= disruption_end where excess <= epsilon_min
    # continuously for hold_window_min.
    required_buckets = max(1, math.ceil(config.hold_window_min / config.bucket_width_min))
    end_idx = int(np.searchsorted(edges[:-1], config.disruption_end_min, side="left"))

    time_to_recovery: float | None = None
    recovered = False
    for start_i in range(end_idx, n_buckets - required_buckets + 1):
        window = excess[start_i : start_i + required_buckets]
        if np.all(window <= config.epsilon_min + 1e-9):
            time_to_recovery = float(max(0.0, edges[start_i] - config.disruption_end_min))
            recovered = True
            break

    # Affected-flight ratio: share of common flights with incremental delay > epsilon_min.
    common_flights = sorted(set(baseline_delays_min.keys()) & set(disrupted_delays_min.keys()))
    if not common_flights:
        affected_ratio = 0.0
    else:
        affected = sum(
            1
            for fid in common_flights
            if (disrupted_delays_min[fid] - baseline_delays_min[fid]) > config.epsilon_min
        )
        affected_ratio = float(affected / len(common_flights))

    return ResilienceMetrics(
        peak_delay_degradation_min=peak_deg,
        time_to_recovery_min=time_to_recovery,
        recovered=recovered,
        integral_delay_loss=integral_loss,
        affected_flight_ratio=affected_ratio,
        onset_min=config.onset_min,
        disruption_end_min=config.disruption_end_min,
        epsilon_min=config.epsilon_min,
        hold_window_min=config.hold_window_min,
        bucket_width_min=config.bucket_width_min,
        obs_end_min=config.obs_end_min,
    )
