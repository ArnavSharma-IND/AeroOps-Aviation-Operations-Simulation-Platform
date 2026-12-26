import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import {
  EmptyState,
  LoadingState,
  Panel,
  ProvenanceBadge,
  SimulationNotice,
  StatusBadge,
} from "../components/ui";

export function ResultsArchivePage() {
  const [filterText, setFilterText] = useState("");
  const [selectedResultId, setSelectedResultId] = useState<string | null>(null);

  const simsQuery = useQuery({
    queryKey: ["simulations"],
    queryFn: () => aeroopsApi.listSimulations(0, 50),
  });
  const expsQuery = useQuery({
    queryKey: ["experiments"],
    queryFn: () => aeroopsApi.listExperiments(0, 50),
  });

  const detailQuery = useQuery({
    queryKey: ["result-detail", selectedResultId],
    queryFn: () => aeroopsApi.getResult(selectedResultId!, false),
    enabled: Boolean(selectedResultId),
  });

  const records = [
    ...(simsQuery.data?.items.map((s) => ({
      id: s.simulation_id,
      kind: "SIMULATION",
      label: `${s.policy_name} · seed ${s.seed}`,
      status: s.status,
      resultId: s.result_id,
      createdAt: s.created_at,
    })) ?? []),
    ...(expsQuery.data?.items.map((e) => ({
      id: e.experiment_id,
      kind: "EXPERIMENT",
      label: `${e.policy_names.join(", ")} · ${e.num_replications} reps`,
      status: e.status,
      resultId: e.result_id,
      createdAt: e.created_at,
    })) ?? []),
  ]
    .filter(
      (r) =>
        !filterText.trim() ||
        r.id.toLowerCase().includes(filterText.toLowerCase()) ||
        r.label.toLowerCase().includes(filterText.toLowerCase())
    )
    .sort((a, b) => b.createdAt.localeCompare(a.createdAt));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-100">Results Archive</h1>
          <p className="mt-1 text-xs text-slate-400">
            Browse persisted simulation and experiment runs with provenance metadata.
          </p>
        </div>
        <input
          value={filterText}
          onChange={(e) => setFilterText(e.target.value)}
          placeholder="Filter by ID or policy..."
          className="rounded-lg border border-slate-700 bg-[#0b1426] px-3 py-1.5 text-xs text-slate-200"
        />
      </div>

      <SimulationNotice />

      <div className="grid gap-5 lg:grid-cols-3">
        <Panel title="Stored Runs" subtitle={`${records.length} matching item(s)`} className="lg:col-span-2">
          {simsQuery.isLoading || expsQuery.isLoading ? (
            <LoadingState />
          ) : records.length === 0 ? (
            <EmptyState
              title="Archive is empty"
              description="Submitted simulations and CRN experiments will appear here with provenance and result references."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Type</th>
                    <th className="py-2 pr-3">ID</th>
                    <th className="py-2 pr-3">Details</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2">Inspect</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {records.map((r) => (
                    <tr key={`${r.kind}-${r.id}`}>
                      <td className="py-2 pr-3 font-mono text-[10px] text-cyan-300">{r.kind}</td>
                      <td className="py-2 pr-3 font-mono text-slate-200">{r.id}</td>
                      <td className="py-2 pr-3 text-slate-400">{r.label}</td>
                      <td className="py-2 pr-3">
                        <StatusBadge status={r.status} />
                      </td>
                      <td className="py-2">
                        {r.resultId ? (
                          <button
                            type="button"
                            onClick={() => setSelectedResultId(r.resultId)}
                            className="text-cyan-300 hover:underline"
                          >
                            Open
                          </button>
                        ) : (
                          <span className="text-slate-600">—</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>

        <Panel title="Result Provenance & Artifacts" subtitle="Local filesystem paths are intentionally hidden">
          {!selectedResultId ? (
            <p className="text-xs text-slate-500">Select a completed run to inspect its summary.</p>
          ) : detailQuery.isLoading ? (
            <LoadingState label="Fetching result..." />
          ) : detailQuery.data ? (
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-mono text-slate-200">{detailQuery.data.result_id}</span>
                <ProvenanceBadge tag={detailQuery.data.output_tag} />
              </div>
              <div className="text-slate-400">
                Owner: <span className="font-mono text-slate-200">{detailQuery.data.owner_id}</span>
              </div>
              <div>
                <div className="mb-1 text-[11px] uppercase text-slate-400">Artifact Keys</div>
                <ul className="space-y-1 font-mono text-[11px] text-cyan-200">
                  {Object.keys(detailQuery.data.artifact_files).map((k) => (
                    <li key={k}>• {k} ({detailQuery.data!.artifact_files[k]})</li>
                  ))}
                </ul>
              </div>
              <pre className="max-h-72 overflow-auto rounded-lg border border-slate-800 bg-[#060c18] p-3 font-mono text-[10px] text-slate-300">
                {JSON.stringify(detailQuery.data.summary, null, 2)}
              </pre>
            </div>
          ) : null}
        </Panel>
      </div>
    </div>
  );
}
