import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import type { DisruptionType, PolicyName } from "../api/types";
import {
  ActionButton,
  DataPanel,
  DataTable,
  ErrorState,
  PageHeader,
  SimulationNotice,
  StatusBadge,
} from "../components/ui";

const ALL_POLICIES: PolicyName[] = ["FCFS", "Priority", "EDF", "RollingHorizon_CP_SAT"];

export function ExperimentsPage() {
  const queryClient = useQueryClient();
  const [description, setDescription] = useState("CRN policy comparison batch");
  const [selectedPolicies, setSelectedPolicies] = useState<PolicyName[]>([
    "FCFS",
    "Priority",
    "EDF",
  ]);
  const [rotations, setRotations] = useState(40);
  const [runways, setRunways] = useState<1 | 2>(1);
  const [replications, setReplications] = useState(5);
  const [masterSeed, setMasterSeed] = useState(2026);
  const [jitter, setJitter] = useState(3.0);
  const [enableDisruption, setEnableDisruption] = useState(true);
  const [disruptionType, setDisruptionType] = useState<DisruptionType>("RUNWAY_CLOSURE");
  const [disStart, setDisStart] = useState(160);
  const [disDuration, setDisDuration] = useState(60);
  const [disSeverity, setDisSeverity] = useState(2.0);
  const [formError, setFormError] = useState<string | null>(null);

  const expsQuery = useQuery({
    queryKey: ["experiments"],
    queryFn: () => aeroopsApi.listExperiments(0, 50),
    refetchInterval: (query) => {
      const hasActive = query.state.data?.items.some(
        (e) => e.status === "QUEUED" || e.status === "RUNNING"
      );
      return hasActive ? 2000 : false;
    },
  });

  const submitMutation = useMutation({
    mutationFn: aeroopsApi.submitExperiment,
    onSuccess: () => {
      setFormError(null);
      queryClient.invalidateQueries({ queryKey: ["experiments"] });
    },
    onError: (err: Error) => setFormError(err.message),
  });

  function togglePolicy(p: PolicyName) {
    setSelectedPolicies((prev) =>
      prev.includes(p) ? prev.filter((x) => x !== p) : [...prev, p]
    );
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (selectedPolicies.length === 0) {
      setFormError("Select at least one policy.");
      return;
    }
    const target =
      disruptionType === "TURNAROUND_MULTIPLIER"
        ? ["ALL"]
        : disruptionType === "STAND_CLOSURE"
        ? ["S-N01"]
        : ["RWY-01"];

    submitMutation.mutate({
      description,
      master_seed: Number(masterSeed),
      num_replications: Number(replications),
      policy_names: selectedPolicies,
      num_rotations: Number(rotations),
      num_runways: runways,
      lookahead_horizon_min: 60,
      arrival_jitter_sigma_min: Number(jitter),
      disruptions: enableDisruption
        ? [
            {
              disruption_id: `EXP_${disruptionType}`,
              disruption_type: disruptionType,
              target_resource_ids: target,
              start_time_min: Number(disStart),
              duration_min: Number(disDuration),
              severity:
                disruptionType === "RUNWAY_CLOSURE" || disruptionType === "STAND_CLOSURE"
                  ? 1.0
                  : Math.max(1.0, Number(disSeverity)),
            },
          ]
        : [],
      resilience_config: enableDisruption
        ? {
            onset_min: Number(disStart),
            disruption_end_min: Number(disStart) + Number(disDuration),
            obs_start_min: 0,
            obs_end_min: 1080,
            bucket_width_min: 30,
            epsilon_min: 2.0,
            hold_window_min: 60,
          }
        : null,
    });
  }

  return (
    <div className="space-y-6">
      <PageHeader
        label="EXPERIMENTS"
        title="CRN Experiment Workspace"
        description="Submit paired Common Random Numbers batches through POST /api/v1/experiments."
      />

      <SimulationNotice />

      <DataPanel title="Configure CRN Batch Experiment">
        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          <div className="grid gap-3 md:grid-cols-3">
            <div className="md:col-span-2">
              <label
                className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                htmlFor="exp-desc"
              >
                Description
              </label>
              <input
                id="exp-desc"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="aero-input"
              />
            </div>
            <div>
              <label
                className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                htmlFor="exp-seed"
              >
                Master Seed
              </label>
              <input
                id="exp-seed"
                type="number"
                value={masterSeed}
                onChange={(e) => setMasterSeed(Number(e.target.value))}
                className="aero-input"
              />
            </div>
          </div>

          <div>
            <span className="font-mono-tech mb-2 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]">
              Policies (Paired CRN)
            </span>
            <div className="flex flex-wrap gap-2">
              {ALL_POLICIES.map((p) => {
                const active = selectedPolicies.includes(p);
                return (
                  <button
                    key={p}
                    type="button"
                    onClick={() => togglePolicy(p)}
                    className={`font-mono-tech border px-3.5 py-2 text-[11px] uppercase tracking-[0.16em] transition-colors ${
                      active
                        ? "border-white bg-white text-black"
                        : "border-[var(--line)] bg-black text-[var(--text-dim)] hover:border-[var(--line-strong)] hover:text-white"
                    }`}
                  >
                    {p}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <div>
              <label
                className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                htmlFor="exp-rot"
              >
                Rotations (×2 flights)
              </label>
              <input
                id="exp-rot"
                type="number"
                min={1}
                max={150}
                value={rotations}
                onChange={(e) => setRotations(Number(e.target.value))}
                className="aero-input"
              />
            </div>
            <div>
              <label
                className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                htmlFor="exp-rwy"
              >
                Runways
              </label>
              <select
                id="exp-rwy"
                value={runways}
                onChange={(e) => setRunways(Number(e.target.value) as 1 | 2)}
                className="aero-input"
              >
                <option value={1}>1</option>
                <option value={2}>2</option>
              </select>
            </div>
            <div>
              <label
                className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                htmlFor="exp-rep"
              >
                Replications
              </label>
              <input
                id="exp-rep"
                type="number"
                min={1}
                max={100}
                value={replications}
                onChange={(e) => setReplications(Number(e.target.value))}
                className="aero-input"
              />
            </div>
            <div>
              <label
                className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                htmlFor="exp-jit"
              >
                Arrival Jitter σ (min)
              </label>
              <input
                id="exp-jit"
                type="number"
                min={0}
                max={60}
                step="0.5"
                value={jitter}
                onChange={(e) => setJitter(Number(e.target.value))}
                className="aero-input"
              />
            </div>
          </div>

          <div className="border border-[var(--line)] bg-black p-4">
            <label className="font-mono-tech flex items-center gap-2.5 text-[11px] uppercase tracking-[0.16em] text-white">
              <input
                type="checkbox"
                checked={enableDisruption}
                onChange={(e) => setEnableDisruption(e.target.checked)}
                className="accent-white"
              />
              Include controlled disruption &amp; resilience metrics
            </label>
            {enableDisruption && (
              <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-4">
                <select
                  value={disruptionType}
                  onChange={(e) => setDisruptionType(e.target.value as DisruptionType)}
                  className="aero-input"
                  aria-label="Disruption type"
                >
                  <option value="RUNWAY_CLOSURE">RUNWAY_CLOSURE</option>
                  <option value="RUNWAY_CAPACITY_REDUCTION">RUNWAY_CAPACITY_REDUCTION</option>
                  <option value="STAND_CLOSURE">STAND_CLOSURE</option>
                  <option value="TURNAROUND_MULTIPLIER">TURNAROUND_MULTIPLIER</option>
                </select>
                <input
                  type="number"
                  min={0}
                  value={disStart}
                  onChange={(e) => setDisStart(Number(e.target.value))}
                  placeholder="Start (min)"
                  aria-label="Disruption start minute"
                  className="aero-input"
                />
                <input
                  type="number"
                  min={1}
                  value={disDuration}
                  onChange={(e) => setDisDuration(Number(e.target.value))}
                  placeholder="Duration (min)"
                  aria-label="Disruption duration minute"
                  className="aero-input"
                />
                <input
                  type="number"
                  min={1}
                  step="0.25"
                  value={disSeverity}
                  onChange={(e) => setDisSeverity(Number(e.target.value))}
                  placeholder="Severity"
                  aria-label="Disruption severity"
                  className="aero-input"
                />
              </div>
            )}
          </div>

          {formError && <ErrorState message={formError} />}

          <ActionButton type="submit" disabled={submitMutation.isPending}>
            {submitMutation.isPending ? "Submitting..." : "Submit CRN Experiment"}
          </ActionButton>
        </form>
      </DataPanel>

      <DataPanel
        title="Experiment Runs"
        subtitle="Open completed runs in Policy Comparison or Resilience Analysis"
      >
        {expsQuery.data && expsQuery.data.items.length > 0 ? (
          <DataTable headers={["Experiment ID", "Policies", "Reps", "Seed", "Status", "Links"]}>
            {expsQuery.data.items.map((e) => (
              <tr key={e.experiment_id} className="transition-colors hover:bg-[var(--fill-ghost)]">
                <td className="py-2.5 pr-4 text-white">{e.experiment_id}</td>
                <td className="py-2.5 pr-4 text-[var(--text-dim)]">{e.policy_names.join(", ")}</td>
                <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dimmer)]">
                  {e.num_replications}
                </td>
                <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dimmer)]">
                  {e.master_seed}
                </td>
                <td className="py-2.5 pr-4">
                  <StatusBadge status={e.status} />
                </td>
                <td className="space-x-4 py-2.5">
                  {e.status === "COMPLETED" ? (
                    <>
                      <Link
                        to={`/comparison?exp=${encodeURIComponent(e.experiment_id)}`}
                        className="text-white underline underline-offset-4 hover:text-[var(--text-dim)]"
                      >
                        COMPARE
                      </Link>
                      <Link
                        to={`/resilience?exp=${encodeURIComponent(e.experiment_id)}`}
                        className="text-[var(--text-dim)] underline underline-offset-4 hover:text-white"
                      >
                        RESILIENCE
                      </Link>
                    </>
                  ) : e.error_message ? (
                    <span className="text-[var(--text-dim)]">{e.error_message}</span>
                  ) : (
                    <span className="text-[var(--text-dimmer)]">—</span>
                  )}
                </td>
              </tr>
            ))}
          </DataTable>
        ) : (
          <p className="font-mono-tech text-[11px] text-[var(--text-dimmer)]">
            No experiments submitted yet.
          </p>
        )}
      </DataPanel>
    </div>
  );
}
