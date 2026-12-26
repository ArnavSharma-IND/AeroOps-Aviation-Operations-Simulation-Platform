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
  ChartContainer,
  DataPanel,
  DataTable,
  ECHOID_CHART_TOOLTIP,
  EmptyState,
  ErrorState,
  LoadingState,
  MetricDisplay,
  PageHeader,
  ProvenanceBadge,
  SimulationNotice,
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
        { name: "RUNWAYS", pct: Number((metrics.runway_utilisation * 100).toFixed(1)) },
        { name: "STANDS", pct: Number((metrics.stand_utilisation * 100).toFixed(1)) },
        { name: "CREW POOL", pct: Number((metrics.crew_utilisation * 100).toFixed(1)) },
      ]
    : [];

  const delayData = metrics
    ? [
        { name: "ARR MEAN", min: Number(metrics.mean_arrival_delay_min.toFixed(2)) },
        { name: "DEP MEAN", min: Number(metrics.mean_departure_delay_min.toFixed(2)) },
        { name: "MEAN", min: Number(metrics.mean_delay_min.toFixed(2)) },
        { name: "P95", min: Number(metrics.p95_delay_min.toFixed(2)) },
        { name: "MAX", min: Number(metrics.max_delay_min.toFixed(2)) },
      ]
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        label="OVERVIEW"
        title="Operations Overview"
        description="Live summary of persisted AeroOps simulation runs and CRN experiments retrieved from /api/v1."
      />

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
            <MetricDisplay
              label="Total Flights"
              value={metrics ? metrics.total_flights : "—"}
              hint={latestCompleted ? latestCompleted.simulation_id : "NO COMPLETED RUN"}
            />
            <MetricDisplay
              label="Completed"
              value={metrics ? metrics.completed_arrivals + metrics.completed_departures : "—"}
              hint={
                metrics
                  ? `${metrics.cancelled_count} CANC · ${metrics.diverted_count} DIV`
                  : undefined
              }
            />
            <MetricDisplay
              label="Mean Delay"
              value={metrics ? metrics.mean_delay_min.toFixed(2) : "—"}
              unit="min"
            />
            <MetricDisplay
              label="P95 Delay"
              value={metrics ? metrics.p95_delay_min.toFixed(2) : "—"}
              unit="min"
            />
            <MetricDisplay
              label="Sim Runs"
              value={simsQuery.data?.total ?? 0}
              hint={`${completedSims} COMPLETED · ${failedSims} FAILED`}
            />
            <MetricDisplay
              label="Experiments"
              value={expsQuery.data?.total ?? 0}
              hint="CRN BATCHES"
            />
          </div>

          {metrics ? (
            <div className="grid gap-5 lg:grid-cols-2">
              <DataPanel
                title="Delay Profile — Latest Completed Run"
                subtitle={`${latestCompleted?.simulation_id} · ${latestCompleted?.policy_name} · SEED ${latestCompleted?.seed}`}
                action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
              >
                <ChartContainer heightClass="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={delayData}>
                      <CartesianGrid strokeDasharray="2 4" stroke="rgba(255,255,255,0.08)" vertical={false} />
                      <XAxis dataKey="name" tick={{ fill: "rgba(255,255,255,0.55)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "rgba(255,255,255,0.14)" }} tickLine={false} />
                      <YAxis tick={{ fill: "rgba(255,255,255,0.45)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={false} tickLine={false} unit="m" />
                      <Tooltip contentStyle={ECHOID_CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                      <Bar dataKey="min" name="Delay (min)" fill="#ffffff" />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartContainer>
              </DataPanel>

              <DataPanel
                title="Resource Utilisation — Latest Completed Run"
                subtitle="Fraction of nominal operating window occupied"
                action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
              >
                <ChartContainer heightClass="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={utilData}>
                      <CartesianGrid strokeDasharray="2 4" stroke="rgba(255,255,255,0.08)" vertical={false} />
                      <XAxis dataKey="name" tick={{ fill: "rgba(255,255,255,0.55)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "rgba(255,255,255,0.14)" }} tickLine={false} />
                      <YAxis domain={[0, 100]} tick={{ fill: "rgba(255,255,255,0.45)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={false} tickLine={false} unit="%" />
                      <Tooltip contentStyle={ECHOID_CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                      <Bar dataKey="pct" name="Utilisation (%)" fill="rgba(255,255,255,0.72)" />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartContainer>
              </DataPanel>
            </div>
          ) : (
            <EmptyState
              title="No completed simulation outputs yet"
              description="Submit a simulation or CRN experiment to populate real delay profiles, resource utilisation, and provenance-tagged metrics."
              action={
                <Link
                  to="/simulations"
                  className="font-mono-tech inline-flex border border-[var(--line-strong)] bg-[var(--fill-solid)] px-5 py-2.5 text-[11px] uppercase tracking-[0.2em] text-white transition-colors hover:border-white hover:bg-white hover:text-black"
                >
                  Launch First Simulation
                </Link>
              }
            />
          )}

          <div className="grid gap-5 lg:grid-cols-2">
            <DataPanel
              title="Recent Simulations"
              subtitle="Latest execution records"
              className="min-w-0"
            >
              {simsQuery.data && simsQuery.data.items.length > 0 ? (
                <DataTable headers={["ID", "Policy", "Seed", "Status"]}>
                  {simsQuery.data.items.slice(0, 6).map((s) => (
                    <tr key={s.simulation_id} className="transition-colors hover:bg-[var(--fill-ghost)]">
                      <td className="py-2.5 pr-4 text-white">{s.simulation_id}</td>
                      <td className="py-2.5 pr-4 text-[var(--text-dim)]">{s.policy_name}</td>
                      <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dimmer)]">{s.seed}</td>
                      <td className="py-2.5">
                        <StatusBadge status={s.status} />
                      </td>
                    </tr>
                  ))}
                </DataTable>
              ) : (
                <p className="font-mono-tech text-[11px] text-[var(--text-dimmer)]">
                  No simulation runs recorded yet.
                </p>
              )}
            </DataPanel>

            <DataPanel
              title="Recent Experiments"
              subtitle="CRN batch runs"
              className="min-w-0"
            >
              {expsQuery.data && expsQuery.data.items.length > 0 ? (
                <DataTable headers={["ID", "Policies", "Reps", "Status"]}>
                  {expsQuery.data.items.slice(0, 6).map((e) => (
                    <tr key={e.experiment_id} className="transition-colors hover:bg-[var(--fill-ghost)]">
                      <td className="py-2.5 pr-4 text-white">{e.experiment_id}</td>
                      <td className="py-2.5 pr-4 text-[var(--text-dim)]">
                        {e.policy_names.join(", ")}
                      </td>
                      <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dimmer)]">
                        {e.num_replications}
                      </td>
                      <td className="py-2.5">
                        <StatusBadge status={e.status} />
                      </td>
                    </tr>
                  ))}
                </DataTable>
              ) : (
                <p className="font-mono-tech text-[11px] text-[var(--text-dimmer)]">
                  No experiments recorded yet.
                </p>
              )}
            </DataPanel>
          </div>
        </>
      )}
    </div>
  );
}
