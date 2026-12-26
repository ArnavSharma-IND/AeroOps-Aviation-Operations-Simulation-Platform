import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import type { DisruptionType, PolicyName } from "../api/types";
import { ErrorState, Panel, SimulationNotice, StatusBadge } from "../components/ui";

const ALL_POLICIES: PolicyName[] = ["FCFS", "Priority", "EDF", "RollingHorizon_CP_SAT"];

export function ExperimentsPage() {
  const queryClient = useQueryClient();
  const [description, setDescription] = useState("CRN policy comparison batch");
  const [selectedPolicies, setSelectedPolicies] = useState<PolicyName[]>(["FCFS", "Priority", "EDF"]);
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
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-100">
          Experiment Workspace (CRN)
        </h1>
        <p className="mt-1 text-xs text-slate-400">
          Submits paired Common Random Numbers batches via{" "}
          <code className="font-mono text-cyan-300">POST /api/v1/experiments</code>.
        </p>
      </div>

      <SimulationNotice />

      <Panel title="Configure CRN Batch Experiment">
        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          <div className="grid gap-3 md:grid-cols-3">
            <div className="md:col-span-2">
              <label className="mb-1 block text-slate-300" htmlFor="exp-desc">
                Description
              </label>
              <input
                id="exp-desc"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="mb-1 block text-slate-300" htmlFor="exp-seed">
                Master Seed
              </label>
              <input
                id="exp-seed"
                type="number"
                value={masterSeed}
                onChange={(e) => setMasterSeed(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
              />
            </div>
          </div>

          <div>
            <span className="mb-1.5 block text-slate-300">Policies (Paired CRN)</span>
            <div className="flex flex-wrap gap-2">
              {ALL_POLICIES.map((p) => {
                const active = selectedPolicies.includes(p);
                return (
                  <button
                    key={p}
                    type="button"
                    onClick={() => togglePolicy(p)}
                    className={`rounded-lg border px-3 py-1.5 font-medium transition ${
                      active
                        ? "border-cyan-500/40 bg-cyan-500/15 text-cyan-200"
                        : "border-slate-700 bg-[#08101f] text-slate-400 hover:text-slate-200"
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
              <label className="mb-1 block text-slate-300" htmlFor="exp-rot">
                Rotations (×2 flights)
              </label>
              <input
                id="exp-rot"
                type="number"
                min={1}
                max={150}
                value={rotations}
                onChange={(e) => setRotations(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="mb-1 block text-slate-300" htmlFor="exp-rwy">
                Runways
              </label>
              <select
                id="exp-rwy"
                value={runways}
                onChange={(e) => setRunways(Number(e.target.value) as 1 | 2)}
                className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
              >
                <option value={1}>1</option>
                <option value={2}>2</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-slate-300" htmlFor="exp-rep">
                Replications
              </label>
              <input
                id="exp-rep"
                type="number"
                min={1}
                max={100}
                value={replications}
                onChange={(e) => setReplications(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="mb-1 block text-slate-300" htmlFor="exp-jit">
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
                className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
              />
            </div>
          </div>

          <div className="rounded-lg border border-slate-800 bg-[#08101f] p-3.5">
            <label className="flex items-center gap-2 text-slate-200">
              <input
                type="checkbox"
                checked={enableDisruption}
                onChange={(e) => setEnableDisruption(e.target.checked)}
              />
              Include controlled disruption &amp; resilience metrics
            </label>
            {enableDisruption && (
              <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-4">
                <select
                  value={disruptionType}
                  onChange={(e) => setDisruptionType(e.target.value as DisruptionType)}
                  className="rounded-lg border border-slate-700 bg-[#0b1426] px-2.5 py-1.5 text-slate-100"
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
                  className="rounded-lg border border-slate-700 bg-[#0b1426] px-2.5 py-1.5 text-slate-100"
                />
                <input
                  type="number"
                  min={1}
                  value={disDuration}
                  onChange={(e) => setDisDuration(Number(e.target.value))}
                  placeholder="Duration (min)"
                  aria-label="Disruption duration minute"
                  className="rounded-lg border border-slate-700 bg-[#0b1426] px-2.5 py-1.5 text-slate-100"
                />
                <input
                  type="number"
                  min={1}
                  step="0.25"
                  value={disSeverity}
                  onChange={(e) => setDisSeverity(Number(e.target.value))}
                  placeholder="Severity"
                  aria-label="Disruption severity"
                  className="rounded-lg border border-slate-700 bg-[#0b1426] px-2.5 py-1.5 text-slate-100"
                />
              </div>
            )}
          </div>

          {formError && <ErrorState message={formError} />}

          <button
            type="submit"
            disabled={submitMutation.isPending}
            className="rounded-lg border border-cyan-500/40 bg-cyan-500/20 px-5 py-2 font-medium text-cyan-100 hover:bg-cyan-500/30 disabled:opacity-50"
          >
            {submitMutation.isPending ? "Submitting..." : "Submit CRN Experiment"}
          </button>
        </form>
      </Panel>

      <Panel title="Experiment Runs" subtitle="Select a completed experiment in Policy Comparison or Resilience Analysis">
        {expsQuery.data && expsQuery.data.items.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Experiment ID</th>
                  <th className="py-2 pr-3">Policies</th>
                  <th className="py-2 pr-3">Reps</th>
                  <th className="py-2 pr-3">Seed</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2">Links</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {expsQuery.data.items.map((e) => (
                  <tr key={e.experiment_id}>
                    <td className="py-2 pr-3 font-mono text-slate-200">{e.experiment_id}</td>
                    <td className="py-2 pr-3 text-slate-300">{e.policy_names.join(", ")}</td>
                    <td className="py-2 pr-3 tabular-nums text-slate-400">{e.num_replications}</td>
                    <td className="py-2 pr-3 tabular-nums text-slate-400">{e.master_seed}</td>
                    <td className="py-2 pr-3">
                      <StatusBadge status={e.status} />
                    </td>
                    <td className="py-2 space-x-3">
                      {e.status === "COMPLETED" ? (
                        <>
                          <Link
                            to={`/comparison?exp=${encodeURIComponent(e.experiment_id)}`}
                            className="text-cyan-300 hover:underline"
                          >
                            Compare
                          </Link>
                          <Link
                            to={`/resilience?exp=${encodeURIComponent(e.experiment_id)}`}
                            className="text-amber-300 hover:underline"
                          >
                            Resilience
                          </Link>
                        </>
                      ) : e.error_message ? (
                        <span className="text-rose-300">{e.error_message}</span>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-xs text-slate-500">No experiments submitted yet.</p>
        )}
      </Panel>
    </div>
  );
}
