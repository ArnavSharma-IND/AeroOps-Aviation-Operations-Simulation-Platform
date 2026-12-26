"""Headless CLI runner invoking aeroops_sim directly (same kernel as future API)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aeroops_data.synthetic import build_fixture_small, generate_wave_day_scenario
from aeroops_sim.analytics import analyze_run, has_completed_all_flights
from aeroops_sim.engine import run_simulation
from aeroops_sim.experiments import ExperimentConfig, run_crn_experiment
from aeroops_sim.policies import AllocationPolicy, EDFPolicy, FCFSPolicy, PriorityPolicy
from aeroops_sim.resilience import ResilienceConfig
from aeroops_sim.schemas import DisruptionSpec, DisruptionType, ScenarioConfig


def make_policy(name: str, lookahead_horizon_min: float = 60.0, seed: int = 42) -> AllocationPolicy:
    """Instantiate a policy by name; imports OR-Tools lazily only for CP-SAT."""
    if name == "FCFS":
        return FCFSPolicy(lookahead_horizon_min=lookahead_horizon_min)
    if name == "Priority":
        return PriorityPolicy(lookahead_horizon_min=lookahead_horizon_min)
    if name == "EDF":
        return EDFPolicy(lookahead_horizon_min=lookahead_horizon_min)
    if name == "RollingHorizon_CP_SAT":
        from aeroops_opt.cpsat import RollingHorizonCPSATPolicy

        return RollingHorizonCPSATPolicy(
            lookahead_horizon_min=lookahead_horizon_min,
            random_seed=seed,
        )
    raise ValueError(f"Unknown policy name: {name}")


def _load_or_build_scenario(args: argparse.Namespace) -> ScenarioConfig:
    if args.scenario_json:
        raw = Path(args.scenario_json).read_text(encoding="utf-8")
        return ScenarioConfig.model_validate_json(raw)
    if args.preset == "fixture_small":
        return build_fixture_small(seed=args.seed)
    return generate_wave_day_scenario(
        scenario_id=args.preset,
        num_rotations=args.rotations,
        num_runways=args.runways,
        seed=args.seed,
    )


def _cmd_generate(args: argparse.Namespace) -> int:
    scenario = _load_or_build_scenario(args)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(scenario.model_dump_json(indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": "generated",
                "scenario_id": scenario.scenario_id,
                "scenario_hash": scenario.canonical_hash(),
                "flights": len(scenario.flights),
                "output": str(out_path),
            },
            indent=2,
        )
    )
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    scenario = _load_or_build_scenario(args)
    policy = make_policy(args.policy, lookahead_horizon_min=args.horizon, seed=args.seed)
    result = run_simulation(
        scenario=scenario,
        policy=policy,
        seed=args.seed,
        run_id=args.run_id,
        arrival_jitter_sigma_min=args.jitter_sigma,
    )
    analysis = analyze_run(result, scenario)

    if args.events_parquet:
        result.event_log.to_parquet(args.events_parquet)
    if args.summary_json:
        out_path = Path(args.summary_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(
                {
                    "provenance": result.run_provenance.model_dump(mode="json"),
                    "metrics": analysis.metrics.model_dump(mode="json"),
                    "graph_nodes": analysis.graph.number_of_nodes(),
                    "graph_edges": analysis.graph.number_of_edges(),
                    "all_flights_completed": has_completed_all_flights(scenario, result),
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    payload = {
        "run_id": result.run_provenance.run_id,
        "scenario_id": result.run_provenance.scenario_id,
        "scenario_hash": result.run_provenance.scenario_hash,
        "policy": result.run_provenance.policy_name,
        "seed": result.run_provenance.seed,
        "output_tag": result.run_provenance.output_tag.value,
        "all_flights_completed": has_completed_all_flights(scenario, result),
        "events_emitted": len(result.event_log),
        "graph_nodes": analysis.graph.number_of_nodes(),
        "graph_edges": analysis.graph.number_of_edges(),
        "metrics": analysis.metrics.model_dump(mode="json"),
    }
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_experiment(args: argparse.Namespace) -> int:
    base = generate_wave_day_scenario(
        scenario_id="wave_baseline",
        num_rotations=args.rotations,
        num_runways=args.runways,
        seed=args.master_seed,
    )
    scenarios: dict[str, ScenarioConfig] = {"baseline": base}
    res_cfg: ResilienceConfig | None = None

    if args.disruption == "runway_closure":
        dis = DisruptionSpec(
            disruption_id="RWY_DIS_01",
            disruption_type=DisruptionType.RUNWAY_CLOSURE,
            target_resource_ids=("RWY-01",),
            start_time_min=160.0,
            duration_min=60.0,
            severity=1.0,
            description="60-minute closure of RWY-01 during morning bank.",
        )
        scenarios["rwy_closure"] = base.model_copy(
            update={"scenario_id": "wave_rwy_closure", "disruptions": (dis,)}
        )
        res_cfg = ResilienceConfig(
            onset_min=160.0,
            disruption_end_min=220.0,
            obs_start_min=0.0,
            obs_end_min=1080.0,
            bucket_width_min=30.0,
            epsilon_min=2.0,
            hold_window_min=60.0,
        )

    policies = tuple(p.strip() for p in args.policies.split(",") if p.strip())
    exp_cfg = ExperimentConfig(
        experiment_id=args.experiment_id,
        description="CLI CRN experiment batch",
        master_seed=args.master_seed,
        num_replications=args.replications,
        policy_names=policies,
        lookahead_horizon_min=args.horizon,
        arrival_jitter_sigma_min=args.jitter_sigma,
        resilience_config=res_cfg,
    )
    out = run_crn_experiment(
        config=exp_cfg,
        scenarios=scenarios,
        policy_factory=make_policy,
        baseline_scenario_key="baseline",
        output_dir=args.out_dir,
    )
    print(
        json.dumps(
            {
                "experiment_id": out.experiment_id,
                "output_dir": args.out_dir,
                "replications": len(out.replication_seeds),
                "summary": out.summary["groups"],
                "comparisons": [c.model_dump(mode="json") for c in out.comparisons],
            },
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aeroops",
        description="AeroOps headless discrete-event simulation CLI (Phase 5).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_gen = sub.add_parser("generate", help="Generate a deterministic synthetic scenario JSON.")
    p_gen.add_argument("--preset", choices=["fixture_small", "wave_day"], default="fixture_small")
    p_gen.add_argument("--rotations", type=int, default=80)
    p_gen.add_argument("--runways", type=int, choices=[1, 2], default=2)
    p_gen.add_argument("--seed", type=int, default=42)
    p_gen.add_argument("--scenario-json", type=str, default=None)
    p_gen.add_argument("--out", type=str, required=True)
    p_gen.set_defaults(func=_cmd_generate)

    p_run = sub.add_parser("run", help="Run a single headless simulation.")
    p_run.add_argument("--preset", choices=["fixture_small", "wave_day"], default="fixture_small")
    p_run.add_argument(
        "--policy",
        choices=["FCFS", "Priority", "EDF", "RollingHorizon_CP_SAT"],
        default="FCFS",
    )
    p_run.add_argument("--horizon", type=float, default=60.0)
    p_run.add_argument("--rotations", type=int, default=80)
    p_run.add_argument("--runways", type=int, choices=[1, 2], default=2)
    p_run.add_argument("--seed", type=int, default=42)
    p_run.add_argument("--run-id", type=str, default=None)
    p_run.add_argument("--jitter-sigma", type=float, default=0.0)
    p_run.add_argument("--scenario-json", type=str, default=None)
    p_run.add_argument("--events-parquet", type=str, default=None)
    p_run.add_argument("--summary-json", type=str, default=None)
    p_run.set_defaults(func=_cmd_run)

    p_exp = sub.add_parser("experiment", help="Run a reproducible CRN batch experiment.")
    p_exp.add_argument("--experiment-id", type=str, default="cli_exp_01")
    p_exp.add_argument("--policies", type=str, default="FCFS,Priority,EDF")
    p_exp.add_argument("--disruption", choices=["none", "runway_closure"], default="runway_closure")
    p_exp.add_argument("--rotations", type=int, default=60)
    p_exp.add_argument("--runways", type=int, choices=[1, 2], default=1)
    p_exp.add_argument("--replications", type=int, default=5)
    p_exp.add_argument("--master-seed", type=int, default=2026)
    p_exp.add_argument("--horizon", type=float, default=60.0)
    p_exp.add_argument("--jitter-sigma", type=float, default=3.0)
    p_exp.add_argument("--out-dir", type=str, default="outputs/cli_exp_01")
    p_exp.set_defaults(func=_cmd_experiment)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
