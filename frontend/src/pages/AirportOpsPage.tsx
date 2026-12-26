import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import {
  DataPanel,
  EmptyState,
  ErrorState,
  LoadingState,
  MetricDisplay,
  PageHeader,
  ProvenanceBadge,
  SimulationNotice,
} from "../components/ui";

export function AirportOpsPage() {
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>("");

  const scenariosQuery = useQuery({
    queryKey: ["scenarios"],
    queryFn: () => aeroopsApi.listScenarios(0, 50),
  });

  const activeId = selectedScenarioId || scenariosQuery.data?.items[0]?.scenario_id || "";

  const detailQuery = useQuery({
    queryKey: ["scenario-detail", activeId],
    queryFn: () => aeroopsApi.getScenario(activeId),
    enabled: Boolean(activeId),
  });

  const airport = detailQuery.data?.config_json.airport;
  const disruptions = detailQuery.data?.config_json.disruptions ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        label="AIRPORT OPERATIONS"
        title="Airport Operations Schematic"
        description="Simplified resource topology rendered strictly from persisted scenario configurations."
        action={
          scenariosQuery.data && scenariosQuery.data.items.length > 0 ? (
            <select
              value={activeId}
              onChange={(e) => setSelectedScenarioId(e.target.value)}
              className="aero-input w-auto min-w-[220px]"
              aria-label="Select scenario"
            >
              {scenariosQuery.data.items.map((s) => (
                <option key={s.scenario_id} value={s.scenario_id}>
                  {s.scenario_id} ({s.num_flights} flights)
                </option>
              ))}
            </select>
          ) : undefined
        }
      />

      <SimulationNotice>
        SCHEMATIC SIMULATION MODEL ONLY — NOT REAL-TIME AIRPORT SURVEILLANCE, RADAR, OR ATC
        MOVEMENT CONTROL.
      </SimulationNotice>

      {scenariosQuery.isError && <ErrorState message={(scenariosQuery.error as Error).message} />}

      {scenariosQuery.isLoading || detailQuery.isLoading ? (
        <LoadingState />
      ) : !airport ? (
        <EmptyState
          title="No scenarios registered"
          description="Register a scenario on the Simulations page to inspect its runway, stand compatibility, and aggregate ground crew pool topology."
        />
      ) : (
        <div className="grid gap-5 lg:grid-cols-3">
          <DataPanel
            title="Runways"
            subtitle={`AIRPORT ID · ${airport.airport_id}`}
            action={<ProvenanceBadge tag="MODEL_ASSUMPTION" />}
            className="lg:col-span-2"
          >
            <div className="space-y-3">
              {airport.runways.map((r) => {
                const hit = disruptions.some(
                  (d) =>
                    d.target_resource_ids.includes(r.runway_id) ||
                    d.target_resource_ids.includes("ALL")
                );
                return (
                  <div
                    key={r.runway_id}
                    className={`border p-4 ${
                      hit
                        ? "border-white bg-[var(--surface-elevated)]"
                        : "border-[var(--line)] bg-black"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono-tech text-sm font-normal tracking-[0.14em] text-white">
                        {r.runway_id}
                      </span>
                      <span
                        className={`font-mono-tech border px-2 py-0.5 text-[10px] uppercase tracking-[0.16em] ${
                          hit
                            ? "border-white bg-white text-black"
                            : "border-[var(--line)] text-[var(--text-dim)]"
                        }`}
                      >
                        {hit ? "DISRUPTION CONFIGURED" : r.mode}
                      </span>
                    </div>
                    <div className="my-3 h-2.5 w-full border border-dashed border-[var(--line-strong)] bg-[var(--surface)]" />
                    <div className="font-mono-tech flex flex-wrap gap-6 text-[11px] font-light text-[var(--text-dim)]">
                      <span>ARR ROT: {r.rot_arrival_min} MIN</span>
                      <span>DEP ROT: {r.rot_departure_min} MIN</span>
                      <span>HEADWAY: {airport.fixed_headway_min} MIN</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </DataPanel>

          <DataPanel
            title="Ground Handling Crew Pool"
            subtitle="Aggregate MVP resource (D4)"
            action={<ProvenanceBadge tag="MODEL_ASSUMPTION" />}
          >
            <MetricDisplay
              label="Concurrent Crew Units"
              value={airport.crew_pool_capacity}
              unit="units"
            />
            <p className="mt-4 text-xs font-light leading-relaxed text-[var(--text-dim)]">
              Shared pool supporting active turnaround DAG tasks (deboard, clean, refuel, baggage,
              catering, boarding, pushback).
            </p>
            <div className="mt-4 border border-[var(--line)] bg-black p-3.5">
              <div className="font-mono-tech text-[10px] uppercase tracking-[0.18em] text-[var(--text-dimmer)]">
                Turnaround DAG (D5)
              </div>
              <p className="font-mono-tech mt-1.5 text-[10px] font-light text-white">
                DEBOARD → {"{CLEAN, FUEL, BAG, CATER}"} → BOARDING → PUSHBACK
              </p>
            </div>
          </DataPanel>

          <DataPanel
            title="Parking Stands & Gates"
            subtitle={`${airport.stands.length} configured stands with class compatibility`}
            className="lg:col-span-3"
          >
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 md:grid-cols-6">
              {airport.stands.map((st) => {
                const isWide = st.allowed_classes.includes("WIDE");
                const closed = disruptions.some(
                  (d) =>
                    d.disruption_type === "STAND_CLOSURE" &&
                    (d.target_resource_ids.includes(st.stand_id) ||
                      d.target_resource_ids.includes("ALL"))
                );
                return (
                  <div
                    key={st.stand_id}
                    className={`border p-3 text-center transition-colors ${
                      closed
                        ? "border-white bg-[var(--surface-elevated)]"
                        : isWide
                        ? "border-[var(--line-strong)] bg-[var(--fill-ghost)]"
                        : "border-[var(--line)] bg-black"
                    }`}
                  >
                    <div className="font-mono-tech text-xs font-normal tracking-[0.1em] text-white">
                      {st.stand_id}
                    </div>
                    <div className="font-mono-tech mt-1 text-[10px] font-light uppercase tracking-[0.12em] text-[var(--text-dimmer)]">
                      {st.allowed_classes.join(" / ")}
                    </div>
                  </div>
                );
              })}
            </div>
          </DataPanel>
        </div>
      )}
    </div>
  );
}
