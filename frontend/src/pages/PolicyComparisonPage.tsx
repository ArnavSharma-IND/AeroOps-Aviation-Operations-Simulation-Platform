import { useState } from "react";
import { useSearchParams } from "react-router-dom";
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
} from "../components/ui";

export function PolicyComparisonPage() {
  const [params] = useSearchParams();
  const [selectedExp, setSelectedExp] = useState(params.get("exp") ?? "");

  const expsQuery = useQuery({
    queryKey: ["experiments"],
    queryFn: () => aeroopsApi.listExperiments(0, 50),
  });
  const completedExps = expsQuery.data?.items.filter((e) => e.status === "COMPLETED") ?? [];
  const activeExpId = selectedExp || completedExps[0]?.experiment_id || "";

  const resultQuery = useQuery({
    queryKey: ["experiment-results", activeExpId],
    queryFn: () => aeroopsApi.getExperimentResults(activeExpId, false),
    enabled: Boolean(activeExpId),
  });

  const groups = resultQuery.data?.summary.summary?.groups ?? [];
  const comparisons = resultQuery.data?.summary.comparisons ?? [];

  const chartData = groups.map((g) => ({
    label: `${g.policy_name} (${g.scenario_key})`,
    meanDelay: Number((g.mean_delay_min_mean ?? 0).toFixed(2)),
    p95Delay: Number((g.p95_delay_min_mean ?? 0).toFixed(2)),
    maxDelay: Number((g.max_delay_min_mean ?? 0).toFixed(2)),
  }));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-100">
            Policy Comparison
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Paired CRN comparison across Mean, P95, Max delay, and Holm-Bonferroni adjusted tests.
          </p>
        </div>

        {completedExps.length > 0 && (
          <select
            value={activeExpId}
            onChange={(e) => setSelectedExp(e.target.value)}
            className="rounded-lg border border-slate-700 bg-[#0b1426] px-3 py-1.5 text-xs text-slate-200"
            aria-label="Select completed experiment"
          >
            {completedExps.map((e) => (
              <option key={e.experiment_id} value={e.experiment_id}>
                {e.experiment_id} ({e.num_replications} reps)
              </option>
            ))}
          </select>
        )}
      </div>

      <SimulationNotice>
        Statistical p-values reflect paired tests across synthetic CRN replications only — they do
        not establish practical significance or real-world empirical superiority.
      </SimulationNotice>

      {resultQuery.isLoading ? (
        <LoadingState />
      ) : !activeExpId || groups.length === 0 ? (
        <EmptyState
          title="No completed experiment selected"
          description="Submit and complete a CRN experiment on the Experiments page to inspect side-by-side policy charts and paired statistics."
        />
      ) : (
        <>
          <Panel
            title="Mean, P95 & Max Flight Delay (min)"
            subtitle={`Experiment: ${activeExpId}`}
            action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
          >
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="label" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                  <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} unit="m" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0b1426",
                      border: "1px solid #334155",
                      fontSize: 12,
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="meanDelay" name="Mean Delay (min)" fill="#22d3ee" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="p95Delay" name="P95 Delay (min)" fill="#f59e0b" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="maxDelay" name="Max Delay (min)" fill="#f43f5e" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>

          <Panel title="Paired Statistical Comparisons" subtitle="Policy A − Policy B with 95% Student-t CI and Holm-Bonferroni adjustment">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Metric</th>
                    <th className="py-2 pr-3">Comparison</th>
                    <th className="py-2 pr-3">Mean Diff</th>
                    <th className="py-2 pr-3">95% CI</th>
                    <th className="py-2 pr-3">Cohen d_z</th>
                    <th className="py-2 pr-3">Holm p</th>
                    <th className="py-2">Sig (α=0.05)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 tabular-nums">
                  {comparisons.map((c) => (
                    <tr key={`${c.metric_name}-${c.policy_a}-${c.policy_b}`}>
                      <td className="py-2 pr-3 font-mono text-slate-300">{c.metric_name}</td>
                      <td className="py-2 pr-3 text-slate-200">
                        {c.policy_a} vs {c.policy_b}
                      </td>
                      <td className="py-2 pr-3 text-slate-200">{c.mean_diff.toFixed(3)}</td>
                      <td className="py-2 pr-3 text-slate-400">
                        [{c.ci_95_low.toFixed(2)}, {c.ci_95_high.toFixed(2)}]
                      </td>
                      <td className="py-2 pr-3 text-slate-400">{c.cohens_dz.toFixed(2)}</td>
                      <td className="py-2 pr-3 text-slate-300">
                        {c.holm_adjusted_pvalue != null ? c.holm_adjusted_pvalue.toFixed(4) : "—"}
                      </td>
                      <td className="py-2">
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                            c.significant_at_alpha
                              ? "bg-emerald-500/15 text-emerald-300"
                              : "bg-slate-800 text-slate-400"
                          }`}
                        >
                          {c.significant_at_alpha ? "Yes" : "No"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </>
      )}
    </div>
  );
}
