import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { aeroopsApi } from "../api/client";
import {
  EmptyState,
  ErrorState,
  LoadingState,
  Panel,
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
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-100">
            Airport Operations Schematic
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Simplified resource topology rendered from persisted scenario configurations.
          </p>
        </div>

        {scenariosQuery.data && scenariosQuery.data.items.length > 0 && (
          <select
            value={activeId}
            onChange={(e) => setSelectedScenarioId(e.target.value)}
            className="rounded-lg border border-slate-700 bg-[#0b1426] px-3 py-1.5 text-xs text-slate-200"
            aria-label="Select scenario"
          >
            {scenariosQuery.data.items.map((s) => (
              <option key={s.scenario_id} value={s.scenario_id}>
                {s.scenario_id} ({s.num_flights} flights)
              </option>
            ))}
          </select>
        )}
      </div>

      <SimulationNotice>
        Schematic simulation model only — NOT real-time airport surveillance, radar, or ATC
        movement control.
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
          <Panel
            title="Runways"
            subtitle={`Airport ID: ${airport.airport_id}`}
            action={<ProvenanceBadge tag="MODEL_ASSUMPTION" />}
            className="lg:col-span-2"
          >
            <div className="space-y-3">
              {airport.runways.map((r) => {
                const hit = disruptions.some((d) =>
                  d.target_resource_ids.includes(r.runway_id) ||
                  d.target_resource_ids.includes("ALL")
                );
                return (
                  <div
                    key={r.runway_id}
                    className={`rounded-lg border p-4 ${
                      hit
                        ? "border-amber-500/40 bg-amber-500/5"
                        : "border-slate-700/80 bg-[#08101f]"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-sm font-semibold text-slate-100">
                        {r.runway_id}
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                          hit
                            ? "bg-amber-500/20 text-amber-300"
                            : "bg-emerald-500/15 text-emerald-300"
                        }`}
                      >
                        {hit ? "DISRUPTION CONFIGURED" : r.mode}
                      </span>
                    </div>
                    <div className="mt-3 flex items-center gap-2">
                      <div className="h-3 flex-1 rounded border border-dashed border-slate-600 bg-slate-900/80" />
                    </div>
                    <div className="mt-2 flex flex-wrap gap-4 text-[11px] text-slate-400">
                      <span>Arrival ROT: {r.rot_arrival_min} min</span>
                      <span>Departure ROT: {r.rot_departure_min} min</span>
                      <span>Headway: {airport.fixed_headway_min} min</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </Panel>

          <Panel
            title="Ground Handling Crew Pool"
            subtitle="Aggregate MVP resource (D4)"
            action={<ProvenanceBadge tag="MODEL_ASSUMPTION" />}
          >
            <div className="text-3xl font-semibold tabular-nums text-cyan-300">
              {airport.crew_pool_capacity}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Concurrent crew units available across active turnaround DAG tasks (deboard, clean,
              refuel, baggage, catering, boarding, pushback).
            </p>
            <div className="mt-4 rounded-lg border border-slate-800 bg-[#08101f] p-3 text-[11px] text-slate-400">
              <div className="font-medium text-slate-300">Turnaround DAG (D5)</div>
              <p className="mt-1 font-mono text-[10px] text-cyan-200">
                Deboard → {"{Clean, Fuel, Bag, Cater}"} → Boarding → Pushback
              </p>
            </div>
          </Panel>

          <Panel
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
                    className={`rounded-lg border p-3 text-center ${
                      closed
                        ? "border-amber-500/40 bg-amber-500/10"
                        : isWide
                        ? "border-cyan-500/30 bg-cyan-500/5"
                        : "border-slate-700/80 bg-[#08101f]"
                    }`}
                  >
                    <div className="font-mono text-xs font-semibold text-slate-100">
                      {st.stand_id}
                    </div>
                    <div className="mt-1 text-[10px] text-slate-400">
                      {st.allowed_classes.join(" / ")}
                    </div>
                  </div>
                );
              })}
            </div>
          </Panel>
        </div>
      )}
    </div>
  );
}
