import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import {
  DataPanel,
  DataTable,
  EmptyState,
  LoadingState,
  PageHeader,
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
    <div className="space-y-6">
      <PageHeader
        label="RESEARCH · DISRUPTIONS"
        title="Disruption Catalogue"
        description="Controlled shock mechanisms supported by the AeroOps discrete-event simulation engine."
        action={
          <Link
            to="/experiments"
            className="font-mono-tech inline-flex border border-[var(--line-strong)] bg-[var(--fill-solid)] px-5 py-2.5 text-[11px] uppercase tracking-[0.2em] text-white transition-colors hover:border-white hover:bg-white hover:text-black"
          >
            Run Disruption Experiment
          </Link>
        }
      />

      <SimulationNotice />

      <div className="grid gap-4 md:grid-cols-2">
        {SUPPORTED_TYPES.map((t) => (
          <DataPanel
            key={t.name}
            title={t.name}
            subtitle={`TARGET · ${t.target}`}
            action={<ProvenanceBadge tag="SYNTHETIC_INPUT" />}
          >
            <p className="text-xs font-light leading-relaxed text-[var(--text-dim)]">{t.desc}</p>
          </DataPanel>
        ))}
      </div>

      <DataPanel title="Registered Scenarios" subtitle="Inspect scenarios carrying disruption configurations">
        {scenariosQuery.isLoading ? (
          <LoadingState />
        ) : scenariosQuery.data && scenariosQuery.data.items.length > 0 ? (
          <DataTable headers={["Scenario ID", "Flights", "Runways", "Provenance"]}>
            {scenariosQuery.data.items.map((s) => (
              <tr key={s.scenario_id} className="transition-colors hover:bg-[var(--fill-ghost)]">
                <td className="py-2.5 pr-4 text-white">{s.scenario_id}</td>
                <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dim)]">
                  {s.num_flights}
                </td>
                <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dim)]">
                  {s.num_runways}
                </td>
                <td className="py-2.5">
                  <ProvenanceBadge tag={s.provenance_tag} />
                </td>
              </tr>
            ))}
          </DataTable>
        ) : (
          <EmptyState
            title="No scenarios registered"
            description="Register a scenario JSON on Simulations or submit a disruption-enabled CRN batch on Experiments."
          />
        )}
      </DataPanel>

      <DataPanel title="Experiment Batches" subtitle="Inspect disruption outcomes in Resilience Analysis">
        {expsQuery.data && expsQuery.data.items.length > 0 ? (
          <p className="text-xs font-light text-[var(--text-dim)]">
            {expsQuery.data.total} experiment(s) recorded. Open{" "}
            <Link to="/resilience" className="text-white underline underline-offset-4">
              Resilience Analysis
            </Link>{" "}
            to inspect paired baseline vs. disrupted metrics.
          </p>
        ) : (
          <p className="font-mono-tech text-[11px] text-[var(--text-dimmer)]">
            No disruption experiments completed yet.
          </p>
        )}
      </DataPanel>
    </div>
  );
}
