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
  ChartContainer,
  DataPanel,
  DataTable,
  ECHOID_CHART_TOOLTIP,
  EmptyState,
  LoadingState,
  PageHeader,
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
    <div className="space-y-6">
      <PageHeader
        label="RESEARCH · RQ2"
        title="Policy Comparison"
        description="Paired CRN comparison across Mean, P95, Max delay, unadjusted 95% Student-t CIs, Cohen's d_z, and Holm-Bonferroni adjusted Wilcoxon p-values."
        action={
          completedExps.length > 0 ? (
            <select
              value={activeExpId}
              onChange={(e) => setSelectedExp(e.target.value)}
              className="aero-input w-auto min-w-[220px]"
              aria-label="Select completed experiment"
            >
              {completedExps.map((e) => (
                <option key={e.experiment_id} value={e.experiment_id}>
                  {e.experiment_id} ({e.num_replications} reps)
                </option>
              ))}
            </select>
          ) : undefined
        }
      />

      <SimulationNotice>
        95% CIs are unadjusted pairwise Student-t intervals. Holm-Bonferroni adjustment is applied
        to Wilcoxon signed-rank p-values only. Statistical significance reflects synthetic CRN
        replications — not real-world empirical superiority.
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
          <DataPanel
            title="Mean, P95 & Max Flight Delay (min)"
            subtitle={`EXPERIMENT · ${activeExpId}`}
            action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
          >
            <ChartContainer heightClass="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="2 4" stroke="rgba(255,255,255,0.08)" vertical={false} />
                  <XAxis dataKey="label" tick={{ fill: "rgba(255,255,255,0.55)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "rgba(255,255,255,0.14)" }} tickLine={false} />
                  <YAxis tick={{ fill: "rgba(255,255,255,0.45)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={false} tickLine={false} unit="m" />
                  <Tooltip contentStyle={ECHOID_CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                  <Legend wrapperStyle={{ fontSize: 10, fontFamily: "JetBrains Mono" }} />
                  <Bar
                    dataKey="meanDelay"
                    name="Mean Delay (min)"
                    fill="#ffffff"
                    isAnimationActive={false}
                  />
                  <Bar
                    dataKey="p95Delay"
                    name="P95 Delay (min)"
                    fill="rgba(255,255,255,0.56)"
                    isAnimationActive={false}
                  />
                  <Bar
                    dataKey="maxDelay"
                    name="Max Delay (min)"
                    fill="rgba(255,255,255,0.28)"
                    isAnimationActive={false}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartContainer>
          </DataPanel>

          <DataPanel
            title="Paired Statistical Comparisons"
            subtitle="Policy A − Policy B · Unadjusted 95% CI · Holm-Bonferroni Wilcoxon p"
          >
            <DataTable
              headers={[
                "Metric",
                "Comparison",
                "Mean Diff",
                "Unadj. 95% CI",
                "Cohen d_z",
                "Holm p",
                "Sig (α=0.05)",
              ]}
            >
              {comparisons.map((c) => (
                <tr
                  key={`${c.metric_name}-${c.policy_a}-${c.policy_b}`}
                  className="transition-colors hover:bg-[var(--fill-ghost)]"
                >
                  <td className="py-2.5 pr-4 text-[var(--text-dim)]">{c.metric_name}</td>
                  <td className="py-2.5 pr-4 text-white">
                    {c.policy_a} vs {c.policy_b}
                  </td>
                  <td className="py-2.5 pr-4 tabular-nums text-white">{c.mean_diff.toFixed(3)}</td>
                  <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dimmer)]">
                    [{c.ci_95_low.toFixed(2)}, {c.ci_95_high.toFixed(2)}]
                  </td>
                  <td
                    className="py-2.5 pr-4 tabular-nums text-[var(--text-dim)]"
                    title={c.zero_variance_note ?? undefined}
                  >
                    {c.cohens_dz != null && Number.isFinite(c.cohens_dz)
                      ? c.cohens_dz.toFixed(2)
                      : "N/A"}
                  </td>
                  <td className="py-2.5 pr-4 tabular-nums text-white">
                    {c.holm_adjusted_pvalue != null ? c.holm_adjusted_pvalue.toFixed(4) : "—"}
                  </td>
                  <td className="py-2.5">
                    <span
                      className={`border px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] ${
                        c.significant_at_alpha
                          ? "border-white bg-white text-black"
                          : "border-[var(--line)] text-[var(--text-dimmer)]"
                      }`}
                    >
                      {c.significant_at_alpha ? "Yes" : "No"}
                    </span>
                  </td>
                </tr>
              ))}
            </DataTable>
          </DataPanel>
        </>
      )}
    </div>
  );
}
