"""Phase 5 tests: resilience vector, statistics, and reproducible CRN experiments."""

from aeroops_data.synthetic import generate_wave_day_scenario
from aeroops_sim.experiments import ExperimentConfig, run_crn_experiment
from aeroops_sim.policies import EDFPolicy, FCFSPolicy, PriorityPolicy
from aeroops_sim.resilience import ResilienceConfig, compute_resilience_metrics
from aeroops_sim.schemas import DisruptionSpec, DisruptionType
from aeroops_sim.stats import holm_bonferroni, paired_comparison


def _make_policy(name: str, horizon: float, seed: int):
    del seed
    if name == "FCFS":
        return FCFSPolicy(lookahead_horizon_min=horizon)
    if name == "Priority":
        return PriorityPolicy(lookahead_horizon_min=horizon)
    return EDFPolicy(lookahead_horizon_min=horizon)


def test_resilience_metrics_hand_calculable_recovered_fixture():
    # 4 buckets of 30 min: [0,30), [30,60), [60,90), [90,120)
    # Disruption: onset=30, end=60, epsilon=2, hold=30 (1 bucket).
    # Bucket excesses: 0, 10, 0, 0 -> peak=10, recovered immediately at t=60 (T_r=0.0).
    times = {"f1": 10.0, "f2": 40.0, "f3": 70.0, "f4": 100.0}
    base = {"f1": 0.0, "f2": 0.0, "f3": 0.0, "f4": 0.0}
    dis = {"f1": 0.0, "f2": 10.0, "f3": 1.0, "f4": 0.0}

    cfg = ResilienceConfig(
        onset_min=30.0,
        disruption_end_min=60.0,
        obs_start_min=0.0,
        obs_end_min=120.0,
        bucket_width_min=30.0,
        epsilon_min=2.0,
        hold_window_min=30.0,
    )
    res = compute_resilience_metrics(
        flight_scheduled_times_min=times,
        baseline_delays_min=base,
        disrupted_delays_min=dis,
        config=cfg,
    )
    assert abs(res.peak_delay_degradation_min - 10.0) < 1e-9
    assert res.recovered is True
    assert res.time_to_recovery_min == 0.0
    assert abs(res.affected_flight_ratio - 0.25) < 1e-9
    assert res.integral_delay_loss > 0.0


def test_resilience_metrics_unrecovered_returns_none():
    times = {"f1": 40.0, "f2": 70.0, "f3": 100.0}
    base = {"f1": 0.0, "f2": 0.0, "f3": 0.0}
    dis = {"f1": 20.0, "f2": 20.0, "f3": 20.0}
    cfg = ResilienceConfig(
        onset_min=30.0,
        disruption_end_min=60.0,
        obs_start_min=0.0,
        obs_end_min=120.0,
        bucket_width_min=30.0,
        epsilon_min=2.0,
        hold_window_min=30.0,
    )
    res = compute_resilience_metrics(
        flight_scheduled_times_min=times,
        baseline_delays_min=base,
        disrupted_delays_min=dis,
        config=cfg,
    )
    assert res.recovered is False
    assert res.time_to_recovery_min is None
    assert abs(res.affected_flight_ratio - 1.0) < 1e-9


def test_holm_bonferroni_exact_values():
    adj = holm_bonferroni([0.01, 0.04, 0.03])
    # Sorted: 0.01 (*3 = 0.03), 0.03 (*2 = 0.06), 0.04 (*1 = 0.04 -> monotonic max 0.06)
    assert abs(adj[0] - 0.03) < 1e-12
    assert abs(adj[2] - 0.06) < 1e-12
    assert abs(adj[1] - 0.06) < 1e-12


def test_paired_comparison_handles_zero_and_nonzero_diffs():
    zero_res = paired_comparison(
        [1.0, 2.0, 3.0],
        [1.0, 2.0, 3.0],
        metric_name="m",
        policy_a="A",
        policy_b="B",
    )
    assert zero_res.mean_diff == 0.0
    assert zero_res.cohens_dz is None
    assert zero_res.paired_t_stat is None
    assert zero_res.paired_t_pvalue is None
    assert zero_res.zero_variance_note is not None
    assert zero_res.wilcoxon_pvalue == 1.0

    # Constant nonzero difference has zero variance -> d_z & t-test undefined (not spurious).
    const_res = paired_comparison(
        [1.0, 2.0, 3.0, 4.0, 5.0],
        [3.0, 4.0, 5.0, 6.0, 7.0],
        metric_name="m",
        policy_a="A",
        policy_b="B",
    )
    assert abs(const_res.mean_diff - (-2.0)) < 1e-9
    assert const_res.cohens_dz is None
    assert const_res.paired_t_stat is None
    assert const_res.zero_variance_note is not None

    # Regression: exact IEEE-754 float-noise case from exp-f7c9cc21650b (diffs ~= 0.025).
    a_vals = [1.73507918, 1.58161593, 1.55949683, 1.83452939, 1.49334778]
    b_vals = [1.71007918, 1.55661593, 1.53449683, 1.80952939, 1.46834778]
    reg_res = paired_comparison(
        a_vals,
        b_vals,
        metric_name="disrupted:mean_delay_min",
        policy_a="Priority",
        policy_b="FCFS",
    )
    assert abs(reg_res.mean_diff - 0.025) < 1e-12
    assert reg_res.cohens_dz is None
    assert reg_res.paired_t_stat is None
    assert reg_res.paired_t_pvalue is None
    assert reg_res.wilcoxon_pvalue is not None
    assert abs(reg_res.wilcoxon_pvalue - 0.0625) < 1e-12

    # Non-degenerate paired differences produce finite effect size & t-statistic.
    var_res = paired_comparison(
        [1.0, 2.5, 2.8, 4.2, 5.1],
        [3.0, 4.0, 5.0, 6.0, 7.0],
        metric_name="m_var",
        policy_a="A",
        policy_b="B",
    )
    assert var_res.cohens_dz is not None
    assert var_res.paired_t_stat is not None
    assert var_res.zero_variance_note is None


def test_crn_experiment_runner_deterministic_and_persists_artifacts(tmp_path):
    base = generate_wave_day_scenario(
        scenario_id="exp_base",
        num_rotations=20,
        num_runways=1,
        seed=99,
    )
    dis = DisruptionSpec(
        disruption_id="D1",
        disruption_type=DisruptionType.RUNWAY_CLOSURE,
        target_resource_ids=("RWY-01",),
        start_time_min=160.0,
        duration_min=30.0,
    )
    disrupted = base.model_copy(update={"scenario_id": "exp_dis", "disruptions": (dis,)})
    cfg = ExperimentConfig(
        experiment_id="det_exp",
        master_seed=1234,
        num_replications=3,
        policy_names=("FCFS", "EDF"),
        arrival_jitter_sigma_min=2.0,
        resilience_config=ResilienceConfig(
            onset_min=160.0,
            disruption_end_min=190.0,
            obs_start_min=0.0,
            obs_end_min=1080.0,
            bucket_width_min=30.0,
            epsilon_min=2.0,
            hold_window_min=30.0,
        ),
    )
    out_dir = tmp_path / "exp_out"
    o1 = run_crn_experiment(
        config=cfg,
        scenarios={"baseline": base, "rwy_closure": disrupted},
        policy_factory=_make_policy,
        baseline_scenario_key="baseline",
        output_dir=out_dir,
    )
    o2 = run_crn_experiment(
        config=cfg,
        scenarios={"baseline": base, "rwy_closure": disrupted},
        policy_factory=_make_policy,
        baseline_scenario_key="baseline",
    )

    assert o1.replication_seeds == o2.replication_seeds
    assert o1.replications_df["mean_delay_min"].tolist() == o2.replications_df[
        "mean_delay_min"
    ].tolist()
    assert (out_dir / "config.json").exists()
    assert (out_dir / "summary.json").exists()
    assert (out_dir / "comparisons.json").exists()
    assert (out_dir / "replications.parquet").exists()
