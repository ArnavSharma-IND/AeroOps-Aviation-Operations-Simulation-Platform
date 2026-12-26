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
  EmptyState,
  LoadingState,
  Panel,
  ProvenanceBadge,
  SimulationNotice,
  StatCard,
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
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-100">Delay Analysis</h1>
          <p className="mt-1 text-xs text-slate-400">
            Critical-path-bounded primary vs. reactionary delay decomposition from completed runs.
          </p>
        </div>

        {completedSims.length > 0 && (
          <select
            value={activeSimId}
            onChange={(e) => setSelectedSimId(e.target.value)}
            className="rounded-lg border border-slate-700 bg-[#0b1426] px-3 py-1.5 text-xs text-slate-200"
            aria-label="Select completed simulation"
          >
            {completedSims.map((s) => (
              <option key={s.simulation_id} value={s.simulation_id}>
                {s.simulation_id} ({s.policy_name}, seed {s.seed})
              </option>
            ))}
          </select>
        )}
      </div>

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
            <StatCard
              label="Total Delay"
              value={m.total_delay_min.toFixed(2)}
              unit="min"
              accent="slate"
            />
            <StatCard
              label="Primary Delay"
              value={m.primary_delay_min.toFixed(2)}
              unit={`min (${(m.primary_delay_share * 100).toFixed(1)}%)`}
              accent="cyan"
            />
            <StatCard
              label="Reactionary Delay"
              value={m.reactionary_delay_min.toFixed(2)}
              unit={`min (${(m.reactionary_delay_share * 100).toFixed(1)}%)`}
              accent="amber"
            />
            <StatCard
              label="Causal Graph Size"
              value={`${resultQuery.data?.summary.graph_nodes ?? 0} / ${resultQuery.data?.summary.graph_edges ?? 0}`}
              hint="nodes / edges"
              accent="emerald"
            />
          </div>

          <Panel
            title="Primary vs. Reactionary Delay Breakdown"
            subtitle="Strictly bounded so primary + reactionary ≤ actual total delay (no double-counting)"
            action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
          >
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={splitData}>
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
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="primary" name="Primary Delay (min)" stackId="d" fill="#22d3ee" />
                  <Bar
                    dataKey="reactionary"
                    name="Reactionary Delay (min)"
                    stackId="d"
                    fill="#f59e0b"
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>

          <Panel
            title="Per-Flight Causal Graph (Backend Gap Note)"
            subtitle="Honest API contract disclosure"
          >
            <p className="text-xs leading-relaxed text-slate-300">
              The current Phase 6 <code className="font-mono text-cyan-300">/api/v1</code> contract
              returns summary graph counts (
              <strong>{resultQuery.data?.summary.graph_nodes ?? 0}</strong> nodes,{" "}
              <strong>{resultQuery.data?.summary.graph_edges ?? 0}</strong> edges) and bounded delay
              totals, but does <strong>not</strong> yet expose raw per-flight graph adjacency lists
              or individual event streams over HTTP. Rather than fabricating node-link data, the
              interactive causal DAG view is deferred until a dedicated read-only graph endpoint is
              added in a future phase.
            </p>
          </Panel>
        </>
      )}
    </div>
  );
}
