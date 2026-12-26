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
  EmptyState,
  LoadingState,
  Panel,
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
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-100">
            Resilience Analysis
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Four independent resilience metrics reported separately — never collapsed into an
            arbitrary composite score.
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
                {e.experiment_id}
              </option>
            ))}
          </select>
        )}
      </div>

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
            <Panel
              title="Peak Delay Degradation (ΔD_peak)"
              subtitle="Maximum excess mean delay above paired CRN baseline (min)"
              action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
            >
              <div className="h-60">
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
                    <Bar dataKey="peakDeg" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Panel>

            <Panel
              title="Affected-Flight Ratio (R_aff)"
              subtitle="Percentage of common flights with incremental delay > ε"
              action={<ProvenanceBadge tag="SIMULATION_OUTPUT" />}
            >
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="label" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                    <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 11 }} unit="%" />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0b1426",
                        border: "1px solid #334155",
                        fontSize: 12,
                      }}
                    />
                    <Bar dataKey="affectedPct" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Panel>
          </div>

          <Panel
            title="Per-Replication Resilience Vector"
            subtitle="Unrecovered replications explicitly display 'Not recovered' rather than fabricated numbers"
          >
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Policy</th>
                    <th className="py-2 pr-3">Rep</th>
                    <th className="py-2 pr-3">ΔD_peak (min)</th>
                    <th className="py-2 pr-3">T_r (min)</th>
                    <th className="py-2 pr-3">L_int</th>
                    <th className="py-2">R_aff (%)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 tabular-nums">
                  {reps.map((r) => (
                    <tr key={`${r.policy_name}-${r.replication_idx}`}>
                      <td className="py-2 pr-3 text-slate-200">{r.policy_name}</td>
                      <td className="py-2 pr-3 text-slate-400">#{r.replication_idx}</td>
                      <td className="py-2 pr-3 text-amber-300">
                        {r.peak_delay_degradation_min?.toFixed(2) ?? "—"}
                      </td>
                      <td className="py-2 pr-3 text-slate-200">
                        {r.recovered === false || r.time_to_recovery_min == null
                          ? "Not recovered"
                          : r.time_to_recovery_min.toFixed(1)}
                      </td>
                      <td className="py-2 pr-3 text-slate-300">
                        {r.integral_delay_loss?.toFixed(2) ?? "—"}
                      </td>
                      <td className="py-2 text-cyan-300">
                        {r.affected_flight_ratio != null
                          ? (r.affected_flight_ratio * 100).toFixed(1)
                          : "—"}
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
