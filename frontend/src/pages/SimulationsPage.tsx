import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import type { PolicyName } from "../api/types";
import {
  ActionButton,
  DataPanel,
  DataTable,
  ErrorState,
  GhostButton,
  PageHeader,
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
    <div className="space-y-6">
      <PageHeader
        label="SIMULATIONS"
        title="Simulation Workspace"
        description="Submit deterministic headless DES runs through POST /api/v1/simulations."
      />

      <SimulationNotice />

      <div className="grid gap-5 lg:grid-cols-2">
        <DataPanel title="Run Simulation" subtitle="Executes in the backend SimPy DES kernel">
          <form onSubmit={handleSubmit} className="space-y-4 text-xs">
            <div>
              <label
                className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                htmlFor="sim-scenario"
              >
                Scenario
              </label>
              <select
                id="sim-scenario"
                value={selectedScenarioId}
                onChange={(e) => setScenarioId(e.target.value)}
                className="aero-input"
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
                <label
                  className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                  htmlFor="sim-policy"
                >
                  Scheduling Policy
                </label>
                <select
                  id="sim-policy"
                  value={policy}
                  onChange={(e) => setPolicy(e.target.value as PolicyName)}
                  className="aero-input"
                >
                  {POLICIES.map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label
                  className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                  htmlFor="sim-seed"
                >
                  Seed
                </label>
                <input
                  id="sim-seed"
                  type="number"
                  min={0}
                  value={seed}
                  onChange={(e) => setSeed(Number(e.target.value))}
                  className="aero-input"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label
                  className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                  htmlFor="sim-horizon"
                >
                  Lookahead Horizon (min)
                </label>
                <input
                  id="sim-horizon"
                  type="number"
                  min={0}
                  max={720}
                  value={horizon}
                  onChange={(e) => setHorizon(Number(e.target.value))}
                  className="aero-input"
                />
              </div>
              <div>
                <label
                  className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                  htmlFor="sim-jitter"
                >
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
                  className="aero-input"
                />
              </div>
            </div>

            {formError && <ErrorState message={formError} />}

            <ActionButton
              type="submit"
              disabled={submitMutation.isPending}
              className="w-full"
            >
              {submitMutation.isPending ? "Submitting..." : "Submit Simulation"}
            </ActionButton>
          </form>
        </DataPanel>

        <DataPanel
          title="Register Scenario JSON"
          subtitle="Paste a ScenarioConfig generated via CLI (`aeroops generate`)"
        >
          <form onSubmit={handleRegisterJson} className="space-y-3 text-xs">
            <textarea
              rows={9}
              value={jsonInput}
              onChange={(e) => setJsonInput(e.target.value)}
              placeholder='{"scenario_id": "...", "airport": {...}, "flights": [...], "turnaround": {...}}'
              className="aero-input font-mono-tech text-[11px]"
            />
            {jsonMsg && (
              <p className="font-mono-tech text-[11px] text-[var(--text-dim)]">{jsonMsg}</p>
            )}
            <GhostButton
              type="submit"
              disabled={registerScenarioMutation.isPending || !jsonInput.trim()}
            >
              Validate &amp; Register Scenario
            </GhostButton>
          </form>
        </DataPanel>
      </div>

      <DataPanel title="Simulation Runs" subtitle="Polls automatically while jobs are queued or running">
        {simsQuery.isError && <ErrorState message={(simsQuery.error as Error).message} />}
        {simsQuery.data && simsQuery.data.items.length > 0 ? (
          <DataTable headers={["Simulation ID", "Scenario", "Policy", "Seed", "Status", "Action"]}>
            {simsQuery.data.items.map((s) => (
              <tr key={s.simulation_id} className="transition-colors hover:bg-[var(--fill-ghost)]">
                <td className="py-2.5 pr-4 text-white">{s.simulation_id}</td>
                <td className="py-2.5 pr-4 text-[var(--text-dim)]">{s.scenario_id}</td>
                <td className="py-2.5 pr-4 text-[var(--text-dim)]">{s.policy_name}</td>
                <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dimmer)]">{s.seed}</td>
                <td className="py-2.5 pr-4">
                  <StatusBadge status={s.status} />
                </td>
                <td className="py-2.5">
                  {s.status === "COMPLETED" ? (
                    <Link
                      to={`/archive?type=simulation&id=${encodeURIComponent(s.simulation_id)}`}
                      className="text-white underline underline-offset-4 hover:text-[var(--text-dim)]"
                    >
                      VIEW RESULTS
                    </Link>
                  ) : s.error_message ? (
                    <span className="text-[var(--text-dim)]">{s.error_message}</span>
                  ) : (
                    <span className="text-[var(--text-dimmer)]">—</span>
                  )}
                </td>
              </tr>
            ))}
          </DataTable>
        ) : (
          <p className="font-mono-tech text-[11px] text-[var(--text-dimmer)]">
            No simulation runs submitted yet.
          </p>
        )}
      </DataPanel>
    </div>
  );
}
