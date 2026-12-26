import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { aeroopsApi } from "../api/client";
import {
  ChartContainer,
  DataPanel,
  ECHOID_CHART_TOOLTIP,
  EmptyState,
  LoadingState,
  MetricDisplay,
  PageHeader,
  ProvenanceBadge,
  SimulationNotice,
} from "../components/ui";

export function DelayAnalysisPage() {
  const [selectedSimId, setSelectedSimId] = useState("");

  const simsQuery = useQuery({
    queryKey: ["simulations"],
    queryFn: () => aeroopsApi.listSimulations(0, 50),
  });
  const completedSims = simsQuery.data?.items.filter((s) => s.status === "COMPLETED") ?? [];
  const activeSimId = selectedSimId || completedSims[0]?.simulation_id || "";

  const resultQuery = useQuery({
    queryKey: ["simulation-results", activeSimId],
    queryFn: () => aeroopsApi.getSimulationResults(activeSimId),
    enabled: Boolean(activeSimId),
  });

  const m = resultQuery.data?.summary.metrics;
  const splitData = m
    ? [
        {
          name: activeSimId,
          primary: Number(m.primary_delay_min.toFixed(2)),
          reactionary: Number(m.reactionary_delay_min.toFixed(2)),
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        label="RESEARCH · RQ1"
        title="Delay Analysis"
        description="Critical-path-bounded primary vs. reactionary delay decomposition from completed simulation runs."
        action={
          completedSims.length > 0 ? (
            <select
              value={activeSimId}
              onChange={(e) => setSelectedSimId(e.target.value)}
              className="aero-input w-full max-w-full sm:w-auto sm:min-w-[240px]"
              aria-label="Select completed simulation"
            >
              {completedSims.map((s) => (
                <option key={s.simulation_id} value={s.simulation_id}>
                  {s.simulation_id} ({s.policy_name}, seed {s.seed})
                </option>
              ))}
            </select>
          ) : undefined
        }
      />

      <SimulationNotice />

      {resultQuery.isLoading ? (
        <LoadingState />
      ) : !m ? (
        <EmptyState
          title="No completed simulation selected"
          description="Run and complete a simulation to inspect critical-path-bounded primary vs. reactionary delay attribution."
        />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <MetricDisplay label="Total Delay" value={m.total_delay_min.toFixed(2)} unit="min" />
            <MetricDisplay
              label="Primary Delay"
              value={m.primary_delay_min.toFixed(2)}
              unit="min"
              hint={`${(m.primary_delay_share * 100).toFixed(1)}% OF TOTAL`}
            />
            <MetricDisplay
              label="Reactionary Delay"
              value={m.reactionary_delay_min.toFixed(2)}
              unit="min"
              hint={`${(m.reactionary_delay_share * 100).toFixed(1)}% OF TOTAL`}
            />
            <MetricDisplay
              label="Causal Graph"
              value={`${resultQuery.data?.summary.graph_nodes ?? 0} / ${resultQuery.data?.summary.graph_edges ?? 0}`}
              hint="NODES / EDGES"
            />
          </div>

          <DataPanel
            title="Primary vs. Reactionary Delay Breakdown"
            subtitle="Strictly bounded so primary + reactionary ≤ actual total delay (no double-counting)"
            action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
          >
            <ChartContainer heightClass="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={splitData}>
                  <CartesianGrid strokeDasharray="2 4" stroke="rgba(255,255,255,0.08)" vertical={false} />
                  <XAxis dataKey="name" tick={{ fill: "rgba(255,255,255,0.55)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "rgba(255,255,255,0.14)" }} tickLine={false} />
                  <YAxis tick={{ fill: "rgba(255,255,255,0.45)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={false} tickLine={false} unit="m" />
                  <Tooltip contentStyle={ECHOID_CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                  <Legend wrapperStyle={{ fontSize: 10, fontFamily: "JetBrains Mono" }} />
                  <Bar dataKey="primary" name="Primary Delay (min)" stackId="d" fill="#ffffff" />
                  <Bar
                    dataKey="reactionary"
                    name="Reactionary Delay (min)"
                    stackId="d"
                    fill="rgba(255,255,255,0.42)"
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartContainer>
          </DataPanel>

          <DataPanel
            title="Per-Flight Causal Graph — Backend Contract Gap"
            subtitle="Transparent API disclosure"
          >
            <p className="text-xs font-light leading-relaxed text-[var(--text-dim)]">
              The current Phase 6 <code className="font-mono-tech text-white">/api/v1</code>{" "}
              contract returns summary graph counts (
              <strong className="font-normal text-white">
                {resultQuery.data?.summary.graph_nodes ?? 0}
              </strong>{" "}
              nodes,{" "}
              <strong className="font-normal text-white">
                {resultQuery.data?.summary.graph_edges ?? 0}
              </strong>{" "}
              edges) and bounded delay totals, but does not yet expose raw per-flight graph
              adjacency lists or individual event streams over HTTP. Rather than inventing node-link
              data, the interactive causal DAG view remains deferred.
            </p>
          </DataPanel>
        </>
      )}
    </div>
  );
}
