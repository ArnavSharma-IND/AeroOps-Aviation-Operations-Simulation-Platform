import { useState } from "react";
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
    <div className="space-y-6">
      <PageHeader
        label="DOCUMENTATION · ARCHIVE"
        title="Results Archive"
        description="Browse persisted simulation and experiment runs with provenance metadata."
        action={
          <input
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
            placeholder="Filter by ID or policy..."
            className="aero-input w-full max-w-full sm:w-auto sm:min-w-[220px]"
          />
        }
      />

      <SimulationNotice />

      <div className="grid gap-5 lg:grid-cols-3">
        <DataPanel
          title="Stored Runs"
          subtitle={`${records.length} matching item(s)`}
          className="min-w-0 lg:col-span-2"
        >
          {simsQuery.isLoading || expsQuery.isLoading ? (
            <LoadingState />
          ) : records.length === 0 ? (
            <EmptyState
              title="Archive is empty"
              description="Submitted simulations and CRN experiments will appear here with provenance and result references."
            />
          ) : (
            <DataTable headers={["Type", "ID", "Details", "Status", "Inspect"]}>
              {records.map((r) => (
                <tr
                  key={`${r.kind}-${r.id}`}
                  className="transition-colors hover:bg-[var(--fill-ghost)]"
                >
                  <td className="py-2.5 pr-4 text-[10px] tracking-[0.14em] text-[var(--text-dim)]">
                    {r.kind}
                  </td>
                  <td className="py-2.5 pr-4 text-white">{r.id}</td>
                  <td className="py-2.5 pr-4 text-[var(--text-dim)]">{r.label}</td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge status={r.status} />
                  </td>
                  <td className="py-2.5">
                    {r.resultId ? (
                      <button
                        type="button"
                        onClick={() => setSelectedResultId(r.resultId)}
                        className="text-white underline underline-offset-4 hover:text-[var(--text-dim)]"
                      >
                        OPEN
                      </button>
                    ) : (
                      <span className="text-[var(--text-dimmer)]">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </DataTable>
          )}
        </DataPanel>

        <DataPanel
          title="Result Provenance & Artifacts"
          subtitle="Local filesystem paths are intentionally hidden"
          className="min-w-0"
        >
          {!selectedResultId ? (
            <p className="font-mono-tech text-[11px] text-[var(--text-dimmer)]">
              Select a completed run to inspect its summary.
            </p>
          ) : detailQuery.isLoading ? (
            <LoadingState label="Fetching result..." />
          ) : detailQuery.data ? (
            <div className="space-y-4 font-mono-tech text-[11px]">
              <div className="flex items-center justify-between">
                <span className="text-white">{detailQuery.data.result_id}</span>
                <ProvenanceBadge tag={detailQuery.data.output_tag} />
              </div>
              <div className="text-[var(--text-dim)]">
                OWNER: <span className="text-white">{detailQuery.data.owner_id}</span>
              </div>
              <div>
                <div className="mb-1.5 text-[10px] uppercase tracking-[0.18em] text-[var(--text-dimmer)]">
                  Artifact Keys
                </div>
                <ul className="space-y-1 text-[var(--text-dim)]">
                  {Object.keys(detailQuery.data.artifact_files).map((k) => (
                    <li key={k}>
                      · {k} ({detailQuery.data!.artifact_files[k]})
                    </li>
                  ))}
                </ul>
              </div>
              <pre className="max-h-72 overflow-auto border border-[var(--line)] bg-black p-3 text-[10px] text-[var(--text-dim)]">
                {JSON.stringify(detailQuery.data.summary, null, 2)}
              </pre>
            </div>
          ) : null}
        </DataPanel>
      </div>
    </div>
  );
}
