import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { aeroopsApi } from "../api/client";
import {
  EmptyState,
  ErrorState,
  LoadingState,
  Panel,
  ProvenanceBadge,
  SimulationNotice,
  StatCard,
  StatusBadge,
} from "../components/ui";

export function OverviewPage() {
  const simsQuery = useQuery({
    queryKey: ["simulations"],
    queryFn: () => aeroopsApi.listSimulations(0, 20),
  });
  const expsQuery = useQuery({
    queryKey: ["experiments"],
    queryFn: () => aeroopsApi.listExperiments(0, 20),
  });

  const latestCompleted = simsQuery.data?.items.find((s) => s.status === "COMPLETED");
  const latestResultQuery = useQuery({
    queryKey: ["simulation-results", latestCompleted?.simulation_id],
    queryFn: () => aeroopsApi.getSimulationResults(latestCompleted!.simulation_id),
    enabled: Boolean(latestCompleted?.simulation_id),
  });

  const metrics = latestResultQuery.data?.summary.metrics;
  const completedSims = simsQuery.data?.items.filter((s) => s.status === "COMPLETED").length ?? 0;
  const failedSims = simsQuery.data?.items.filter((s) => s.status === "FAILED").length ?? 0;

  const utilData = metrics
    ? [
        { name: "Runways", pct: Number((metrics.runway_utilisation * 100).toFixed(1)) },
        { name: "Stands", pct: Number((metrics.stand_utilisation * 100).toFixed(1)) },
        { name: "Crew Pool", pct: Number((metrics.crew_utilisation * 100).toFixed(1)) },
      ]
    : [];

  const delayData = metrics
    ? [
        { name: "Arrival Mean", min: Number(metrics.mean_arrival_delay_min.toFixed(2)) },
        { name: "Departure Mean", min: Number(metrics.mean_departure_delay_min.toFixed(2)) },
        { name: "Overall Mean", min: Number(metrics.mean_delay_min.toFixed(2)) },
        { name: "P95", min: Number(metrics.p95_delay_min.toFixed(2)) },
        { name: "Max", min: Number(metrics.max_delay_min.toFixed(2)) },
      ]
    : [];

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-100">
          Operations Overview
        </h1>
        <p className="mt-1 text-xs text-slate-400">
          Live summary of persisted AeroOps simulation runs and CRN experiments via{" "}
          <code className="font-mono text-cyan-300">/api/v1</code>.
        </p>
      </div>

      <SimulationNotice />

      {(simsQuery.isError || expsQuery.isError) && (
        <ErrorState
          message={
            (simsQuery.error as Error)?.message ||
            (expsQuery.error as Error)?.message ||
            "Unable to reach AeroOps backend API."
          }
        />
      )}

      {simsQuery.isLoading ? (
        <LoadingState />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-6">
            <StatCard
              label="Total Flights"
              value={metrics ? metrics.total_flights : "—"}
              hint={latestCompleted ? latestCompleted.simulation_id : "No completed run"}
              accent="slate"
            />
            <StatCard
              label="Completed"
              value={metrics ? metrics.completed_arrivals + metrics.completed_departures : "—"}
              hint={metrics ? `${metrics.cancelled_count} canc · ${metrics.diverted_count} div` : undefined}
              accent="emerald"
            />
            <StatCard
              label="Mean Delay"
              value={metrics ? metrics.mean_delay_min.toFixed(2) : "—"}
              unit="min"
              accent="cyan"
            />
            <StatCard
              label="P95 Delay"
              value={metrics ? metrics.p95_delay_min.toFixed(2) : "—"}
              unit="min"
              accent="amber"
            />
            <StatCard
              label="Sim Runs"
              value={simsQuery.data?.total ?? 0}
              hint={`${completedSims} completed · ${failedSims} failed`}
              accent="slate"
            />
            <StatCard
              label="Experiments"
              value={expsQuery.data?.total ?? 0}
              hint="CRN batches"
              accent="cyan"
            />
          </div>

          {metrics ? (
            <div className="grid gap-5 lg:grid-cols-2">
              <Panel
                title="Delay Profile (Latest Completed Run)"
                subtitle={`${latestCompleted?.simulation_id} · ${latestCompleted?.policy_name} · seed ${latestCompleted?.seed}`}
                action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
              >
                <div className="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={delayData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="name" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                      <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} unit="m" />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0b1426",
                          border: "1px solid #334155",
                          fontSize: 12,
                        }}
                      />
                      <Bar dataKey="min" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Panel>

              <Panel
                title="Resource Utilisation (Latest Completed Run)"
                subtitle="Fraction of nominal operating window occupied"
                action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
              >
                <div className="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={utilData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="name" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 11 }} unit="%" />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0b1426",
                          border: "1px solid #334155",
                          fontSize: 12,
                        }}
                      />
                      <Bar dataKey="pct" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Panel>
            </div>
          ) : (
            <EmptyState
              title="No completed simulation outputs yet"
              description="Submit a simulation or CRN experiment to populate real delay profiles, resource utilisation, and provenance-tagged metrics."
              action={
                <Link
                  to="/simulations"
                  className="rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-4 py-2 text-xs font-medium text-cyan-200 hover:bg-cyan-500/25"
                >
                  Launch First Simulation
                </Link>
              }
            />
          )}

          <div className="grid gap-5 lg:grid-cols-2">
            <Panel title="Recent Simulations" subtitle="Latest execution records">
              {simsQuery.data && simsQuery.data.items.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                      <tr>
                        <th className="py-2 pr-3">ID</th>
                        <th className="py-2 pr-3">Policy</th>
                        <th className="py-2 pr-3">Seed</th>
                        <th className="py-2">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {simsQuery.data.items.slice(0, 6).map((s) => (
                        <tr key={s.simulation_id}>
                          <td className="py-2 pr-3 font-mono text-slate-200">{s.simulation_id}</td>
                          <td className="py-2 pr-3 text-slate-300">{s.policy_name}</td>
                          <td className="py-2 pr-3 tabular-nums text-slate-400">{s.seed}</td>
                          <td className="py-2">
                            <StatusBadge status={s.status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-xs text-slate-500">No simulation runs recorded yet.</p>
              )}
            </Panel>

            <Panel title="Recent Experiments" subtitle="CRN batch runs">
              {expsQuery.data && expsQuery.data.items.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                      <tr>
                        <th className="py-2 pr-3">ID</th>
                        <th className="py-2 pr-3">Policies</th>
                        <th className="py-2 pr-3">Reps</th>
                        <th className="py-2">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {expsQuery.data.items.slice(0, 6).map((e) => (
                        <tr key={e.experiment_id}>
                          <td className="py-2 pr-3 font-mono text-slate-200">{e.experiment_id}</td>
                          <td className="py-2 pr-3 text-slate-300">{e.policy_names.join(", ")}</td>
                          <td className="py-2 pr-3 tabular-nums text-slate-400">
                            {e.num_replications}
                          </td>
                          <td className="py-2">
                            <StatusBadge status={e.status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-xs text-slate-500">No experiments recorded yet.</p>
              )}
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}
