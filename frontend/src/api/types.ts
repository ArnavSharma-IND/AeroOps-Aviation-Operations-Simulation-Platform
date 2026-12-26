/** Exact TypeScript mirrors of the Phase 6 FastAPI /api/v1 contract. */

export type ProvenanceTag =
  | "REAL_WORLD_DATA"
  | "SYNTHETIC_INPUT"
  | "MODEL_ASSUMPTION"
  | "SIMULATION_OUTPUT"
  | "VALIDATED_CONCLUSION";

export type PolicyName = "FCFS" | "Priority" | "EDF" | "RollingHorizon_CP_SAT";

export type JobStatus = "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED";

export type DisruptionType =
  | "RUNWAY_CLOSURE"
  | "RUNWAY_CAPACITY_REDUCTION"
  | "STAND_CLOSURE"
  | "TURNAROUND_MULTIPLIER";

export interface ErrorEnvelope {
  error: string;
  detail: string;
  status_code: number;
}

export interface HealthResponse {
  status: string;
  api_version: string;
  database: string;
  in_flight_jobs: number;
  max_workers: number;
  max_pending_jobs: number;
  simulation_boundary: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  offset: number;
  limit: number;
}

export interface ScenarioSummary {
  scenario_id: string;
  scenario_hash: string;
  description: string;
  num_flights: number;
  num_runways: number;
  provenance_tag: ProvenanceTag | string;
  created_at: string;
}

export interface RunwayConfig {
  runway_id: string;
  mode: "MIXED" | "ARRIVAL_ONLY" | "DEPARTURE_ONLY";
  rot_arrival_min: number;
  rot_departure_min: number;
}

export interface StandConfig {
  stand_id: string;
  allowed_classes: Array<"NARROW" | "WIDE">;
  is_contact_gate: boolean;
}

export interface DisruptionSpec {
  disruption_id: string;
  disruption_type: DisruptionType;
  target_resource_ids: string[];
  start_time_min: number;
  duration_min: number;
  severity: number;
  affected_tasks?: string[] | null;
  announced_in_advance?: boolean;
  description?: string;
}

export interface ResilienceConfig {
  onset_min: number;
  disruption_end_min: number;
  obs_start_min: number;
  obs_end_min: number;
  bucket_width_min: number;
  epsilon_min: number;
  hold_window_min: number;
}

export interface ScenarioDetail extends ScenarioSummary {
  config_json: {
    scenario_id: string;
    description?: string;
    airport?: {
      airport_id: string;
      runways: RunwayConfig[];
      stands: StandConfig[];
      crew_pool_capacity: number;
      fixed_headway_min: number;
    };
    flights?: Array<{
      flight_id: string;
      tail_id: string;
      direction: "ARRIVAL" | "DEPARTURE";
      aircraft_class: "NARROW" | "WIDE";
      priority_class: "LOW" | "STANDARD" | "HIGH";
      scheduled_time_min: number;
    }>;
    disruptions?: DisruptionSpec[];
  };
}

export interface SimulationMetrics {
  mean_delay_min: number;
  p95_delay_min: number;
  mean_arrival_delay_min: number;
  mean_departure_delay_min: number;
  median_delay_min: number;
  max_delay_min: number;
  total_delay_min: number;
  primary_delay_min: number;
  reactionary_delay_min: number;
  primary_delay_share: number;
  reactionary_delay_share: number;
  mean_turnaround_min: number;
  otp_15_ratio: number;
  runway_utilisation: number;
  stand_utilisation: number;
  crew_utilisation: number;
  total_flights: number;
  completed_arrivals: number;
  completed_departures: number;
  cancelled_count: number;
  diverted_count: number;
  incomplete_count: number;
  output_tag: ProvenanceTag;
}

export interface SimulationRun {
  simulation_id: string;
  scenario_id: string;
  scenario_hash: string;
  policy_name: PolicyName | string;
  lookahead_horizon_min: number;
  seed: number;
  arrival_jitter_sigma_min: number;
  status: JobStatus;
  error_message: string | null;
  result_id: string | null;
  provenance_json: Record<string, unknown>;
  code_version: string;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  deduplicated?: boolean;
}

export interface ExperimentRun {
  experiment_id: string;
  description: string;
  status: JobStatus;
  master_seed: number;
  num_replications: number;
  policy_names: string[];
  error_message: string | null;
  result_id: string | null;
  code_version: string;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  deduplicated?: boolean;
}

export interface JobStatusResponse {
  id: string;
  status: JobStatus;
  error_message: string | null;
  result_id: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface PairedComparison {
  metric_name: string;
  policy_a: string;
  policy_b: string;
  n_pairs: number;
  mean_a: number;
  mean_b: number;
  mean_diff: number;
  ci_95_low: number;
  ci_95_high: number;
  cohens_dz: number | null;
  paired_t_stat: number | null;
  paired_t_pvalue: number | null;
  wilcoxon_stat: number | null;
  wilcoxon_pvalue: number | null;
  holm_adjusted_pvalue: number | null;
  significant_at_alpha: boolean | null;
  zero_variance_note?: string | null;
  alpha: number;
}

export interface ExperimentSummaryGroup {
  scenario_key: string;
  policy_name: string;
  n_replications: number;
  mean_delay_min_mean: number | null;
  mean_delay_min_std: number;
  p95_delay_min_mean: number | null;
  p95_delay_min_std: number;
  max_delay_min_mean: number | null;
  mean_turnaround_min_mean: number | null;
  primary_delay_share_mean: number | null;
  reactionary_delay_share_mean: number | null;
  runway_utilisation_mean: number | null;
  stand_utilisation_mean: number | null;
  crew_utilisation_mean: number | null;
  peak_delay_degradation_min_mean?: number | null;
  integral_delay_loss_mean?: number | null;
  affected_flight_ratio_mean?: number | null;
}

export interface ReplicationRow {
  scenario_key: string;
  policy_name: string;
  replication_idx: number;
  seed: number;
  mean_delay_min: number;
  p95_delay_min: number;
  max_delay_min: number;
  mean_turnaround_min: number;
  primary_delay_share: number;
  reactionary_delay_share: number;
  runway_utilisation: number;
  stand_utilisation: number;
  crew_utilisation: number;
  peak_delay_degradation_min?: number | null;
  time_to_recovery_min?: number | null;
  recovered?: boolean | null;
  integral_delay_loss?: number | null;
  affected_flight_ratio?: number | null;
}

export interface ResultResponse {
  result_id: string;
  result_type: "SIMULATION" | "EXPERIMENT" | string;
  owner_id: string;
  output_tag: ProvenanceTag | string;
  summary: {
    metrics?: SimulationMetrics;
    graph_nodes?: number;
    graph_edges?: number;
    events_emitted?: number;
    all_flights_completed?: boolean;
    summary?: {
      experiment_id: string;
      master_seed: number;
      num_replications: number;
      groups: ExperimentSummaryGroup[];
    };
    comparisons?: PairedComparison[];
    replication_count?: number;
  };
  artifact_files: Record<string, string>;
  created_at: string;
  replications?: ReplicationRow[] | null;
}

export interface SubmitSimulationPayload {
  scenario_id: string;
  policy_name: PolicyName;
  lookahead_horizon_min: number;
  seed: number;
  arrival_jitter_sigma_min: number;
  idempotency_key?: string;
}

export interface SubmitExperimentPayload {
  description: string;
  master_seed: number;
  num_replications: number;
  policy_names: PolicyName[];
  num_rotations: number;
  num_runways: 1 | 2;
  lookahead_horizon_min: number;
  arrival_jitter_sigma_min: number;
  disruptions: DisruptionSpec[];
  resilience_config: ResilienceConfig | null;
  idempotency_key?: string;
}
