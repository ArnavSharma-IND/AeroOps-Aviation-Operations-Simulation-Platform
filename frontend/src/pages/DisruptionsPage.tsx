import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import {
  EmptyState,
  LoadingState,
  Panel,
  ProvenanceBadge,
  SimulationNotice,
} from "../components/ui";

const SUPPORTED_TYPES = [
  {
    name: "RUNWAY_CLOSURE",
    target: "Runway ID(s) or ALL",
    desc: "Removes target runway from the eligible pool for [start, start + duration).",
  },
  {
    name: "RUNWAY_CAPACITY_REDUCTION",
    target: "Runway ID(s) or ALL",
    desc: "Multiplies minimum separation headway by severity ≥ 1.0 during disruption window.",
  },
  {
    name: "STAND_CLOSURE",
    target: "Stand ID(s) or ALL",
    desc: "Closes target stand(s); engine reassigns compatible available stands automatically.",
  },
  {
    name: "TURNAROUND_MULTIPLIER",
    target: "ALL + optional affected_tasks",
    desc: "Scales sampled durations of active targeted turnaround DAG subtasks by severity ≥ 1.0.",
  },
];

export function DisruptionsPage() {
  const scenariosQuery = useQuery({
    queryKey: ["scenarios"],
    queryFn: () => aeroopsApi.listScenarios(0, 50),
  });

  const expsQuery = useQuery({
    queryKey: ["experiments"],
    queryFn: () => aeroopsApi.listExperiments(0, 50),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-100">
            Disruption Catalogue &amp; Analysis
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Controlled shock mechanisms supported by the AeroOps DES engine.
          </p>
        </div>
        <Link
          to="/experiments"
          className="rounded-lg border border-amber-500/40 bg-amber-500/15 px-3.5 py-2 text-xs font-medium text-amber-200 hover:bg-amber-500/25"
        >
          Run Disruption Experiment
        </Link>
      </div>

      <SimulationNotice />

      <div className="grid gap-4 md:grid-cols-2">
        {SUPPORTED_TYPES.map((t) => (
          <Panel key={t.name} title={t.name} subtitle={`Target: ${t.target}`} action={<ProvenanceBadge tag="SYNTHETIC_INPUT" />}>
            <p className="text-xs leading-relaxed text-slate-300">{t.desc}</p>
          </Panel>
        ))}
      </div>

      <Panel title="Registered Scenarios" subtitle="Inspect disruptions configured inside scenario payloads">
        {scenariosQuery.isLoading ? (
          <LoadingState />
        ) : scenariosQuery.data && scenariosQuery.data.items.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Scenario ID</th>
                  <th className="py-2 pr-3">Flights</th>
                  <th className="py-2 pr-3">Runways</th>
                  <th className="py-2">Provenance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {scenariosQuery.data.items.map((s) => (
                  <tr key={s.scenario_id}>
                    <td className="py-2 pr-3 font-mono text-slate-200">{s.scenario_id}</td>
                    <td className="py-2 pr-3 tabular-nums text-slate-300">{s.num_flights}</td>
                    <td className="py-2 pr-3 tabular-nums text-slate-300">{s.num_runways}</td>
                    <td className="py-2">
                      <ProvenanceBadge tag={s.provenance_tag} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            title="No scenarios registered"
            description="Register a scenario JSON on Simulations or submit a disruption-enabled CRN batch on Experiments."
          />
        )}
      </Panel>

      <Panel title="Experiment Batches" subtitle="View disruption impact in Policy Comparison or Resilience Analysis">
        {expsQuery.data && expsQuery.data.items.length > 0 ? (
          <p className="text-xs text-slate-300">
            {expsQuery.data.total} experiment(s) recorded. Open{" "}
            <Link to="/resilience" className="text-cyan-300 hover:underline">
              Resilience Analysis
            </Link>{" "}
            to inspect paired baseline vs. disrupted impacts.
          </p>
        ) : (
          <p className="text-xs text-slate-500">No disruption experiments completed yet.</p>
        )}
      </Panel>
    </div>
  );
}
