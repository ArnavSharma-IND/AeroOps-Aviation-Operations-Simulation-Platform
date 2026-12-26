import { useState } from "react";
import { useSearchParams } from "react-router-dom";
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
  LoadingState,
  PageHeader,
  ProvenanceBadge,
  SimulationNotice,
} from "../components/ui";

export function ResiliencePage() {
  const [params] = useSearchParams();
  const [selectedExp, setSelectedExp] = useState(params.get("exp") ?? "");

  const expsQuery = useQuery({
    queryKey: ["experiments"],
    queryFn: () => aeroopsApi.listExperiments(0, 50),
  });
  const completedExps = expsQuery.data?.items.filter((e) => e.status === "COMPLETED") ?? [];
  const activeExpId = selectedExp || completedExps[0]?.experiment_id || "";

  const resultQuery = useQuery({
    queryKey: ["experiment-results-resilience", activeExpId],
    queryFn: () => aeroopsApi.getExperimentResults(activeExpId, true),
    enabled: Boolean(activeExpId),
  });

  const reps = (resultQuery.data?.replications ?? []).filter(
    (r) => r.peak_delay_degradation_min != null
  );

  const chartData = reps.map((r) => ({
    label: `${r.policy_name} r${r.replication_idx}`,
    peakDeg: Number((r.peak_delay_degradation_min ?? 0).toFixed(2)),
    integralLoss: Number((r.integral_delay_loss ?? 0).toFixed(2)),
    affectedPct: Number(((r.affected_flight_ratio ?? 0) * 100).toFixed(1)),
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        label="RESEARCH · RESILIENCE"
        title="Resilience Analysis"
        description="Four independent resilience metrics reported separately — never collapsed into an arbitrary composite score."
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
                  {e.experiment_id}
                </option>
              ))}
            </select>
          ) : undefined
        }
      />

      <SimulationNotice />

      {resultQuery.isLoading ? (
        <LoadingState />
      ) : reps.length === 0 ? (
        <EmptyState
          title="No resilience metrics available"
          description="Submit an experiment with a disruption and resilience config enabled on the Experiments page."
        />
      ) : (
        <>
          <div className="grid gap-5 lg:grid-cols-2">
            <DataPanel
              title="Peak Delay Degradation (ΔD_peak)"
              subtitle="Maximum excess mean delay above paired CRN baseline (min)"
              action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
            >
              <ChartContainer heightClass="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="2 4" stroke="rgba(255,255,255,0.08)" vertical={false} />
                    <XAxis dataKey="label" tick={{ fill: "rgba(255,255,255,0.55)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "rgba(255,255,255,0.14)" }} tickLine={false} />
                    <YAxis tick={{ fill: "rgba(255,255,255,0.45)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={false} tickLine={false} unit="m" />
                    <Tooltip contentStyle={ECHOID_CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                    <Bar dataKey="peakDeg" name="ΔD_peak (min)" fill="#ffffff" />
                  </BarChart>
                </ResponsiveContainer>
              </ChartContainer>
            </DataPanel>

            <DataPanel
              title="Affected-Flight Ratio (R_aff)"
              subtitle="Percentage of common flights with incremental delay > ε"
              action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
            >
              <ChartContainer heightClass="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="2 4" stroke="rgba(255,255,255,0.08)" vertical={false} />
                    <XAxis dataKey="label" tick={{ fill: "rgba(255,255,255,0.55)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "rgba(255,255,255,0.14)" }} tickLine={false} />
                    <YAxis domain={[0, 100]} tick={{ fill: "rgba(255,255,255,0.45)", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={false} tickLine={false} unit="%" />
                    <Tooltip contentStyle={ECHOID_CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                    <Bar dataKey="affectedPct" name="R_aff (%)" fill="rgba(255,255,255,0.62)" />
                  </BarChart>
                </ResponsiveContainer>
              </ChartContainer>
            </DataPanel>
          </div>

          <DataPanel
            title="Per-Replication Resilience Vector"
            subtitle="Unrecovered replications explicitly display 'Not recovered' rather than fabricated numbers"
          >
            <DataTable
              headers={["Policy", "Rep", "ΔD_peak (min)", "T_r (min)", "L_int", "R_aff (%)"]}
            >
              {reps.map((r) => (
                <tr
                  key={`${r.policy_name}-${r.replication_idx}`}
                  className="transition-colors hover:bg-[var(--fill-ghost)]"
                >
                  <td className="py-2.5 pr-4 text-white">{r.policy_name}</td>
                  <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dimmer)]">
                    #{r.replication_idx}
                  </td>
                  <td className="py-2.5 pr-4 tabular-nums text-white">
                    {r.peak_delay_degradation_min?.toFixed(2) ?? "—"}
                  </td>
                  <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dim)]">
                    {r.recovered === false || r.time_to_recovery_min == null
                      ? "Not recovered"
                      : r.time_to_recovery_min.toFixed(1)}
                  </td>
                  <td className="py-2.5 pr-4 tabular-nums text-[var(--text-dim)]">
                    {r.integral_delay_loss?.toFixed(2) ?? "—"}
                  </td>
                  <td className="py-2.5 tabular-nums text-white">
                    {r.affected_flight_ratio != null
                      ? (r.affected_flight_ratio * 100).toFixed(1)
                      : "—"}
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
