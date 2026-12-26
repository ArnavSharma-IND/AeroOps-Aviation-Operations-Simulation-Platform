"""Reproducible CRN batch experiment runner and artifact persistence (Phase 5)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import BaseModel, ConfigDict, Field

from aeroops_sim.analytics import analyze_run
from aeroops_sim.engine import run_simulation
from aeroops_sim.policies import AllocationPolicy
from aeroops_sim.resilience import ResilienceConfig, compute_resilience_metrics
from aeroops_sim.schemas import ProvenanceTag, ScenarioConfig
from aeroops_sim.stats import PairedComparisonResult, holm_bonferroni, paired_comparison


class ExperimentConfig(BaseModel):
    """Configuration for a reproducible CRN batch experiment."""

    model_config = ConfigDict(frozen=True)

    experiment_id: str = Field(min_length=1)
    description: str = ""
    master_seed: int = 2026
    num_replications: int = Field(default=10, ge=1)
    policy_names: tuple[str, ...] = ("FCFS", "Priority", "EDF")
    lookahead_horizon_min: float = 60.0
    arrival_jitter_sigma_min: float = 0.0
    alpha: float = Field(default=0.05, gt=0.0, lt=1.0)
    resilience_config: ResilienceConfig | None = None
    output_tag: ProvenanceTag = ProvenanceTag.SIMULATION_OUTPUT


@dataclass(frozen=True)
class ExperimentOutput:
    experiment_id: str
    replication_seeds: tuple[int, ...]
    replications_df: pd.DataFrame
    summary: dict[str, Any]
    comparisons: tuple[PairedComparisonResult, ...]


def derive_replication_seeds(master_seed: int, num_replications: int) -> tuple[int, ...]:
    """Derive deterministic independent replication seeds from a master seed."""
    ss = np.random.SeedSequence(master_seed)
    children = ss.spawn(num_replications)
    return tuple(int(c.generate_state(1, dtype=np.uint32)[0]) for c in children)


def run_crn_experiment(
    *,
    config: ExperimentConfig,
    scenarios: dict[str, ScenarioConfig],
    policy_factory: Callable[[str, float, int], AllocationPolicy],
    baseline_scenario_key: str | None = None,
    code_version: str = "dev",
    output_dir: str | Path | None = None,
) -> ExperimentOutput:
    """Execute paired CRN batch experiments across scenarios and policies.

    For each replication seed `r`, every `(scenario, policy)` pair receives the
    exact same RNG seed so Common Random Numbers (CRN) alignment holds strictly.
    """
    if not scenarios:
        raise ValueError("At least one scenario must be provided.")
    if baseline_scenario_key is not None and baseline_scenario_key not in scenarios:
        raise ValueError(f"Unknown baseline_scenario_key: {baseline_scenario_key}")

    rep_seeds = derive_replication_seeds(config.master_seed, config.num_replications)
    rows: list[dict[str, Any]] = []

    for rep_idx, rep_seed in enumerate(rep_seeds):
        # Cache baseline per-flight delays per policy for paired resilience calculation.
        baseline_delays_by_policy: dict[str, dict[str, float]] = {}

        ordered_keys = sorted(scenarios.keys())
        if baseline_scenario_key is not None:
            ordered_keys = [baseline_scenario_key] + [
                k for k in ordered_keys if k != baseline_scenario_key
            ]

        for scen_key in ordered_keys:
            scenario = scenarios[scen_key]
            sched_times = {f.flight_id: f.scheduled_time_min for f in scenario.flights}
            for policy_name in config.policy_names:
                policy = policy_factory(policy_name, config.lookahead_horizon_min, rep_seed)
                run_id = f"{config.experiment_id}-{scen_key}-{policy_name}-r{rep_idx:03d}"
                sim_res = run_simulation(
                    scenario=scenario,
                    policy=policy,
                    seed=rep_seed,
                    run_id=run_id,
                    code_version=code_version,
                    arrival_jitter_sigma_min=config.arrival_jitter_sigma_min,
                )
                analysis = analyze_run(sim_res, scenario)
                m = analysis.metrics

                if scen_key == baseline_scenario_key:
                    baseline_delays_by_policy[policy_name] = analysis.per_flight_delay_min

                row: dict[str, Any] = {
                    "experiment_id": config.experiment_id,
                    "scenario_key": scen_key,
                    "scenario_id": scenario.scenario_id,
                    "scenario_hash": scenario.canonical_hash(),
                    "policy_name": policy_name,
                    "lookahead_horizon_min": config.lookahead_horizon_min,
                    "replication_idx": rep_idx,
                    "seed": rep_seed,
                    "run_id": run_id,
                    "mean_delay_min": m.mean_delay_min,
                    "p95_delay_min": m.p95_delay_min,
                    "max_delay_min": m.max_delay_min,
                    "median_delay_min": m.median_delay_min,
                    "total_delay_min": m.total_delay_min,
                    "primary_delay_min": m.primary_delay_min,
                    "reactionary_delay_min": m.reactionary_delay_min,
                    "primary_delay_share": m.primary_delay_share,
                    "reactionary_delay_share": m.reactionary_delay_share,
                    "mean_turnaround_min": m.mean_turnaround_min,
                    "otp_15_ratio": m.otp_15_ratio,
                    "runway_utilisation": m.runway_utilisation,
                    "stand_utilisation": m.stand_utilisation,
                    "crew_utilisation": m.crew_utilisation,
                    "cancelled_count": m.cancelled_count,
                    "diverted_count": m.diverted_count,
                    "incomplete_count": m.incomplete_count,
                    "output_tag": ProvenanceTag.SIMULATION_OUTPUT.value,
                }

                # Compute paired CRN resilience metrics when baseline & resilience config exist.
                if (
                    config.resilience_config is not None
                    and baseline_scenario_key is not None
                    and policy_name in baseline_delays_by_policy
                    and scen_key != baseline_scenario_key
                ):
                    res_m = compute_resilience_metrics(
                        flight_scheduled_times_min=sched_times,
                        baseline_delays_min=baseline_delays_by_policy[policy_name],
                        disrupted_delays_min=analysis.per_flight_delay_min,
                        config=config.resilience_config,
                    )
                    row["peak_delay_degradation_min"] = res_m.peak_delay_degradation_min
                    row["time_to_recovery_min"] = res_m.time_to_recovery_min
                    row["recovered"] = res_m.recovered
                    row["integral_delay_loss"] = res_m.integral_delay_loss
                    row["affected_flight_ratio"] = res_m.affected_flight_ratio

                rows.append(row)

    df = pd.DataFrame(rows)

    # Aggregated summary per (scenario_key, policy_name).
    agg_cols = [
        "mean_delay_min",
        "p95_delay_min",
        "max_delay_min",
        "mean_turnaround_min",
        "primary_delay_share",
        "reactionary_delay_share",
        "runway_utilisation",
        "stand_utilisation",
        "crew_utilisation",
    ]
    for opt_col in ("peak_delay_degradation_min", "integral_delay_loss", "affected_flight_ratio"):
        if opt_col in df.columns:
            agg_cols.append(opt_col)

    summary_groups: list[dict[str, Any]] = []
    for (scen_key, pol_name), grp in df.groupby(["scenario_key", "policy_name"], sort=True):
        entry: dict[str, Any] = {
            "scenario_key": str(scen_key),
            "policy_name": str(pol_name),
            "n_replications": len(grp),
        }
        for col in agg_cols:
            vals = grp[col].dropna().to_numpy(dtype=float)
            entry[f"{col}_mean"] = float(np.mean(vals)) if len(vals) else None
            entry[f"{col}_std"] = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
        summary_groups.append(entry)

    # Paired policy comparisons against the first policy in config.policy_names.
    raw_comparisons: list[PairedComparisonResult] = []
    if len(config.policy_names) >= 2:
        ref_policy = config.policy_names[0]
        for scen_key in sorted(scenarios.keys()):
            sub = df[df["scenario_key"] == scen_key]
            ref_sub = sub[sub["policy_name"] == ref_policy].sort_values("replication_idx")
            for other_policy in config.policy_names[1:]:
                oth_sub = sub[sub["policy_name"] == other_policy].sort_values("replication_idx")
                for metric in ("mean_delay_min", "p95_delay_min", "mean_turnaround_min"):
                    comp = paired_comparison(
                        oth_sub[metric].to_numpy(dtype=float),
                        ref_sub[metric].to_numpy(dtype=float),
                        metric_name=f"{scen_key}:{metric}",
                        policy_a=other_policy,
                        policy_b=ref_policy,
                        alpha=config.alpha,
                    )
                    raw_comparisons.append(comp)

    # Apply Holm-Bonferroni correction across paired Wilcoxon p-values (fallback to t p-value).
    p_vals = [
        (
            c.wilcoxon_pvalue
            if c.wilcoxon_pvalue is not None
            else (c.paired_t_pvalue if c.paired_t_pvalue is not None else 1.0)
        )
        for c in raw_comparisons
    ]
    adj_p = holm_bonferroni(p_vals)
    final_comparisons = tuple(
        c.model_copy(
            update={
                "holm_adjusted_pvalue": adj,
                "significant_at_alpha": bool(adj < config.alpha),
            }
        )
        for c, adj in zip(raw_comparisons, adj_p, strict=True)
    )

    summary = {
        "experiment_id": config.experiment_id,
        "master_seed": config.master_seed,
        "replication_seeds": list(rep_seeds),
        "num_replications": config.num_replications,
        "code_version": code_version,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "output_tag": ProvenanceTag.SIMULATION_OUTPUT.value,
        "groups": summary_groups,
    }

    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "config.json").write_text(config.model_dump_json(indent=2), encoding="utf-8")
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        (out / "comparisons.json").write_text(
            json.dumps([c.model_dump(mode="json") for c in final_comparisons], indent=2),
            encoding="utf-8",
        )
        pq.write_table(pa.Table.from_pandas(df, preserve_index=False), out / "replications.parquet")

    return ExperimentOutput(
        experiment_id=config.experiment_id,
        replication_seeds=rep_seeds,
        replications_df=df,
        summary=summary,
        comparisons=final_comparisons,
    )
