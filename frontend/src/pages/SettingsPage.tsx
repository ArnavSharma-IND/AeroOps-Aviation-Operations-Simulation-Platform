import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { aeroopsApi, getApiBaseUrl, setApiBaseUrl } from "../api/client";
import { Panel, SimulationNotice, StatusBadge } from "../components/ui";

export function SettingsPage() {
  const queryClient = useQueryClient();
  const [urlInput, setUrlInput] = useState(getApiBaseUrl());
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: aeroopsApi.health,
  });

  function handleSave(e: FormEvent) {
    e.preventDefault();
    setApiBaseUrl(urlInput);
    setSavedMsg(`Saved API base URL: ${getApiBaseUrl()}`);
    queryClient.invalidateQueries();
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-slate-100">Settings</h1>
        <p className="mt-1 text-xs text-slate-400">
          Backend API endpoint configuration and research boundary disclosure.
        </p>
      </div>

      <SimulationNotice />

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="API Connection" subtitle="Default uses Vite dev proxy (/api/v1)">
          <form onSubmit={handleSave} className="space-y-3 text-xs">
            <label className="block text-slate-300" htmlFor="api-base-url">
              Backend Base URL
            </label>
            <input
              id="api-base-url"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-[#08101f] px-3 py-2 font-mono text-slate-100"
            />
            {savedMsg && <p className="text-emerald-300">{savedMsg}</p>}
            <div className="flex gap-2">
              <button
                type="submit"
                className="rounded-lg border border-cyan-500/40 bg-cyan-500/20 px-4 py-2 font-medium text-cyan-100 hover:bg-cyan-500/30"
              >
                Save &amp; Reconnect
              </button>
              <button
                type="button"
                onClick={() => {
                  setApiBaseUrl("");
                  setUrlInput("/api/v1");
                  queryClient.invalidateQueries();
                }}
                className="rounded-lg border border-slate-700 bg-slate-800 px-4 py-2 text-slate-300 hover:bg-slate-700"
              >
                Reset Default
              </button>
            </div>
          </form>
        </Panel>

        <Panel title="Backend Health Diagnostics">
          {healthQuery.data ? (
            <dl className="space-y-2 text-xs">
              <div className="flex justify-between">
                <dt className="text-slate-400">Status</dt>
                <dd>
                  <StatusBadge status={healthQuery.data.status.toUpperCase()} />
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-400">API Version</dt>
                <dd className="font-mono text-slate-200">{healthQuery.data.api_version}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-400">Database</dt>
                <dd className="text-emerald-300">{healthQuery.data.database}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-400">Executor Queue</dt>
                <dd className="tabular-nums text-slate-200">
                  {healthQuery.data.in_flight_jobs} / {healthQuery.data.max_pending_jobs} (workers:{" "}
                  {healthQuery.data.max_workers})
                </dd>
              </div>
            </dl>
          ) : (
            <p className="text-xs text-rose-300">Backend unreachable at {getApiBaseUrl()}.</p>
          )}
        </Panel>
      </div>
    </div>
  );
}
