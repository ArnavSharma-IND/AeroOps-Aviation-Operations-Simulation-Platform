import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import type { PolicyName } from "../api/types";
import {
  ErrorState,
  Panel,
  SimulationNotice,
  StatusBadge,
} from "../components/ui";

const POLICIES: PolicyName[] = ["FCFS", "Priority", "EDF", "RollingHorizon_CP_SAT"];

export function SimulationsPage() {
  const queryClient = useQueryClient();
  const [scenarioId, setScenarioId] = useState("");
  const [policy, setPolicy] = useState<PolicyName>("FCFS");
  const [seed, setSeed] = useState(42);
  const [horizon, setHorizon] = useState(60);
  const [jitter, setJitter] = useState(0);
  const [formError, setFormError] = useState<string | null>(null);
  const [jsonInput, setJsonInput] = useState("");
  const [jsonMsg, setJsonMsg] = useState<string | null>(null);

  const scenariosQuery = useQuery({
    queryKey: ["scenarios"],
    queryFn: () => aeroopsApi.listScenarios(0, 50),
  });

  const simsQuery = useQuery({
    queryKey: ["simulations"],
    queryFn: () => aeroopsApi.listSimulations(0, 50),
    refetchInterval: (query) => {
      const hasActive = query.state.data?.items.some(
        (s) => s.status === "QUEUED" || s.status === "RUNNING"
      );
      return hasActive ? 1500 : false;
    },
  });

  const submitMutation = useMutation({
    mutationFn: aeroopsApi.submitSimulation,
    onSuccess: () => {
      setFormError(null);
      queryClient.invalidateQueries({ queryKey: ["simulations"] });
    },
    onError: (err: Error) => setFormError(err.message),
  });

  const registerScenarioMutation = useMutation({
    mutationFn: aeroopsApi.createScenario,
    onSuccess: (created) => {
      setJsonMsg(`Registered scenario '${created.scenario_id}' (${created.num_flights} flights).`);
      setScenarioId(created.scenario_id);
      queryClient.invalidateQueries({ queryKey: ["scenarios"] });
    },
    onError: (err: Error) => setJsonMsg(`Error: ${err.message}`),
  });

  const selectedScenarioId = scenarioId || scenariosQuery.data?.items[0]?.scenario_id || "";

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!selectedScenarioId) {
      setFormError("Register or select a scenario before submitting.");
      return;
    }
    submitMutation.mutate({
      scenario_id: selectedScenarioId,
      policy_name: policy,
      seed: Number(seed),
      lookahead_horizon_min: Number(horizon),
      arrival_jitter_sigma_min: Number(jitter),
    });
  }

  function handleRegisterJson(e: FormEvent) {
    e.preventDefault();
    try {
      const parsed = JSON.parse(jsonInput) as Record<string, unknown>;
      registerScenarioMutation.mutate(parsed);
    } catch {
      setJsonMsg("Error: Invalid JSON payload.");
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-100">
          Simulation Workspace
        </h1>
        <p className="mt-1 text-xs text-slate-400">
          Submit deterministic headless DES runs through{" "}
          <code className="font-mono text-cyan-300">POST /api/v1/simulations</code>.
        </p>
      </div>

      <SimulationNotice />

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="Run Simulation" subtitle="All executions run in the backend DES kernel">
          <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
            <div>
              <label className="mb-1 block text-slate-300" htmlFor="sim-scenario">
                Scenario
              </label>
              <select
                id="sim-scenario"
                value={selectedScenarioId}
                onChange={(e) => setScenarioId(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
              >
                {scenariosQuery.data?.items.length ? (
                  scenariosQuery.data.items.map((s) => (
                    <option key={s.scenario_id} value={s.scenario_id}>
                      {s.scenario_id} ({s.num_flights} flights)
                    </option>
                  ))
                ) : (
                  <option value="">No scenarios registered</option>
                )}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-slate-300" htmlFor="sim-policy">
                  Scheduling Policy
                </label>
                <select
                  id="sim-policy"
                  value={policy}
                  onChange={(e) => setPolicy(e.target.value as PolicyName)}
                  className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
                >
                  {POLICIES.map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-slate-300" htmlFor="sim-seed">
                  Seed
                </label>
                <input
                  id="sim-seed"
                  type="number"
                  min={0}
                  value={seed}
                  onChange={(e) => setSeed(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-slate-300" htmlFor="sim-horizon">
                  Lookahead Horizon (min)
                </label>
                <input
                  id="sim-horizon"
                  type="number"
                  min={0}
                  max={720}
                  value={horizon}
                  onChange={(e) => setHorizon(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 text-slate-100"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-300" htmlFor="sim-jitter">
                  Arrival Jitter σ (min)
                </label>
                <input
                  id="sim-jitter"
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

            {formError && <ErrorState message={formError} />}

            <button
              type="submit"
              disabled={submitMutation.isPending}
              className="w-full rounded-lg border border-cyan-500/40 bg-cyan-500/20 px-4 py-2 font-medium text-cyan-100 hover:bg-cyan-500/30 disabled:opacity-50"
            >
              {submitMutation.isPending ? "Submitting..." : "Submit Simulation"}
            </button>
          </form>
        </Panel>

        <Panel
          title="Register Scenario JSON"
          subtitle="Paste a ScenarioConfig generated via CLI (`aeroops generate`)"
        >
          <form onSubmit={handleRegisterJson} className="space-y-3 text-xs">
            <textarea
              rows={8}
              value={jsonInput}
              onChange={(e) => setJsonInput(e.target.value)}
              placeholder='{"scenario_id": "...", "airport": {...}, "flights": [...], "turnaround": {...}}'
              className="w-full rounded-lg border border-slate-700 bg-[#08101f] p-3 font-mono text-[11px] text-slate-200"
            />
            {jsonMsg && <p className="text-xs text-cyan-200">{jsonMsg}</p>}
            <button
              type="submit"
              disabled={registerScenarioMutation.isPending || !jsonInput.trim()}
              className="rounded-lg border border-slate-600 bg-slate-800 px-4 py-2 font-medium text-slate-200 hover:bg-slate-700 disabled:opacity-50"
            >
              Validate &amp; Register Scenario
            </button>
          </form>
        </Panel>
      </div>

      <Panel title="Simulation Runs" subtitle="Polls automatically while jobs are queued or running">
        {simsQuery.isError && <ErrorState message={(simsQuery.error as Error).message} />}
        {simsQuery.data && simsQuery.data.items.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Simulation ID</th>
                  <th className="py-2 pr-3">Scenario</th>
                  <th className="py-2 pr-3">Policy</th>
                  <th className="py-2 pr-3">Seed</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {simsQuery.data.items.map((s) => (
                  <tr key={s.simulation_id}>
                    <td className="py-2 pr-3 font-mono text-slate-200">{s.simulation_id}</td>
                    <td className="py-2 pr-3 text-slate-300">{s.scenario_id}</td>
                    <td className="py-2 pr-3 text-slate-300">{s.policy_name}</td>
                    <td className="py-2 pr-3 tabular-nums text-slate-400">{s.seed}</td>
                    <td className="py-2 pr-3">
                      <StatusBadge status={s.status} />
                    </td>
                    <td className="py-2">
                      {s.status === "COMPLETED" ? (
                        <Link
                          to={`/archive?type=simulation&id=${encodeURIComponent(s.simulation_id)}`}
                          className="text-cyan-300 hover:underline"
                        >
                          View Results
                        </Link>
                      ) : s.error_message ? (
                        <span className="text-rose-300">{s.error_message}</span>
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
          <p className="text-xs text-slate-500">No simulation runs submitted yet.</p>
        )}
      </Panel>
    </div>
  );
}
