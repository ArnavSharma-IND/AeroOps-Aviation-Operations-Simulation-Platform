# AeroOps — Frontend API Integration Guide

**Document Status:** Phase 7 Implementation Record

---

## 1. Central Client (`frontend/src/api/client.ts`)

- Default base URL: `/api/v1` (proxied to `http://127.0.0.1:8000` by Vite in dev).
- Overridable at runtime via **Settings** (`localStorage["aeroops_api_base_url"]`) or `VITE_API_BASE_URL`.
- Structured `ApiError` extracts backend `ErrorEnvelope` (`error`, `detail`, `status_code`).
- TanStack Query manages caching, automatic polling while jobs are `QUEUED`/`RUNNING`, and query invalidation after submissions.

---

## 2. Endpoints Consumed (Strictly Existing Phase 6 Routes)

| Method & Path | Frontend Page(s) |
| --- | --- |
| `GET /api/v1/health` | `Layout`, `SettingsPage` |
| `GET /api/v1/scenarios` | `AirportOpsPage`, `SimulationsPage`, `DisruptionsPage` |
| `GET /api/v1/scenarios/{scenario_id}` | `AirportOpsPage` |
| `POST /api/v1/scenarios` | `SimulationsPage` |
| `POST /api/v1/simulations` | `SimulationsPage` |
| `GET /api/v1/simulations` | `OverviewPage`, `SimulationsPage`, `DelayAnalysisPage`, `ResultsArchivePage` |
| `GET /api/v1/simulations/{id}/results` | `OverviewPage`, `DelayAnalysisPage` |
| `POST /api/v1/experiments` | `ExperimentsPage` |
| `GET /api/v1/experiments` | `OverviewPage`, `ExperimentsPage`, `PolicyComparisonPage`, `DisruptionsPage`, `ResiliencePage`, `ResultsArchivePage` |
| `GET /api/v1/experiments/{id}/results` | `PolicyComparisonPage`, `ResiliencePage` |
| `GET /api/v1/results/{result_id}` | `ResultsArchivePage` |

*(No endpoints were invented.)*

---

## 3. Documented Backend Contract Gaps

1. **Per-flight causal graph adjacency & event stream endpoint:** Phase 6 returns graph counts (`graph_nodes`, `graph_edges`) and bounded delay totals, not raw nodes/edges or event lists. `DelayAnalysisPage` displays real primary/reactionary/total metrics and explicitly explains this gap instead of fabricating a DAG.
2. **Server-side synthetic scenario generator endpoint:** `POST /api/v1/scenarios` expects a full `ScenarioConfig` JSON (generated via CLI `aeroops generate`). Adding a convenience generator endpoint is deferred.
3. **Time-bucketed recovery curve arrays:** `ResiliencePage` renders the 4 independent resilience metrics per replication from `replications.parquet`; continuous bucketed curve arrays are not yet exposed over HTTP.
4. **Local artifact file download endpoints:** `ResultsArchivePage` shows artifact keys safely without exposing server filesystem paths.
