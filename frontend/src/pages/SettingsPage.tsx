import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { aeroopsApi, getApiBaseUrl, setApiBaseUrl } from "../api/client";
import {
  ActionButton,
  DataPanel,
  GhostButton,
  PageHeader,
  SimulationNotice,
  StatusBadge,
} from "../components/ui";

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
    <div className="space-y-6">
      <PageHeader
        label="DOCUMENTATION · SETTINGS"
        title="Settings"
        description="Backend API endpoint configuration and live health diagnostics."
      />

      <SimulationNotice />

      <div className="grid gap-5 lg:grid-cols-2">
        <DataPanel title="API Connection" subtitle="Default uses Vite dev proxy (/api/v1)">
          <form onSubmit={handleSave} className="space-y-4 text-xs">
            <div>
              <label
                className="font-mono-tech mb-1.5 block text-[10px] uppercase tracking-[0.2em] text-[var(--text-dim)]"
                htmlFor="api-base-url"
              >
                Backend Base URL
              </label>
              <input
                id="api-base-url"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                className="aero-input"
              />
            </div>
            {savedMsg && (
              <p className="font-mono-tech text-[11px] text-white">{savedMsg}</p>
            )}
            <div className="flex flex-wrap gap-2">
              <ActionButton type="submit">Save &amp; Reconnect</ActionButton>
              <GhostButton
                type="button"
                onClick={() => {
                  setApiBaseUrl("");
                  setUrlInput("/api/v1");
                  queryClient.invalidateQueries();
                }}
              >
                Reset Default
              </GhostButton>
            </div>
          </form>
        </DataPanel>

        <DataPanel title="Backend Health Diagnostics">
          {healthQuery.data ? (
            <dl className="divide-y divide-[var(--line)] font-mono-tech text-[11px]">
              <div className="flex items-center justify-between py-2.5">
                <dt className="uppercase tracking-[0.16em] text-[var(--text-dimmer)]">Status</dt>
                <dd>
                  <StatusBadge status={healthQuery.data.status.toUpperCase()} />
                </dd>
              </div>
              <div className="flex items-center justify-between py-2.5">
                <dt className="uppercase tracking-[0.16em] text-[var(--text-dimmer)]">
                  API Version
                </dt>
                <dd className="text-white">{healthQuery.data.api_version}</dd>
              </div>
              <div className="flex items-center justify-between py-2.5">
                <dt className="uppercase tracking-[0.16em] text-[var(--text-dimmer)]">Database</dt>
                <dd className="uppercase text-white">{healthQuery.data.database}</dd>
              </div>
              <div className="flex items-center justify-between py-2.5">
                <dt className="uppercase tracking-[0.16em] text-[var(--text-dimmer)]">
                  Executor Queue
                </dt>
                <dd className="tabular-nums text-white">
                  {healthQuery.data.in_flight_jobs} / {healthQuery.data.max_pending_jobs} (WORKERS:{" "}
                  {healthQuery.data.max_workers})
                </dd>
              </div>
            </dl>
          ) : (
            <p className="font-mono-tech text-[11px] text-[var(--text-dim)]">
              Backend unreachable at {getApiBaseUrl()}.
            </p>
          )}
        </DataPanel>
      </div>
    </div>
  );
}
