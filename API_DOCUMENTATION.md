# AeroOps — REST API Documentation (`/api/v1`)

**Document Status:** Phase 6 Implementation Record

> All API outputs are experimental discrete-event simulation artifacts (`SIMULATION_OUTPUT`), **not** real-world ATC, surveillance, or operational directives.

---

## 1. Base URL & Running Locally

```powershell
# Run database migrations
uv run alembic upgrade head

# Start local development API server (outside sandbox for browser access)
uv run uvicorn aeroops_api.main:app --reload --port 8000
```

Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

---

## 2. Endpoints

| Method | Path | Success Status | Summary |
| --- | --- | --- | --- |
| `GET` | `/api/v1/health` | `200 OK` | API, DB connectivity, executor queue count, and simulation boundary note |
| `GET` | `/api/v1/scenarios` | `200 OK` | Paginated list of registered scenarios (`offset`, `limit`) |
| `GET` | `/api/v1/scenarios/{scenario_id}` | `200 OK` | Full scenario config & provenance metadata |
| `POST` | `/api/v1/scenarios` | `201 Created` | Validate and register a `ScenarioConfig` (`409` on duplicate ID) |
| `POST` | `/api/v1/simulations` | `202 Accepted` | Submit single DES run (supports `idempotency_key`; `429` if queue full) |
| `GET` | `/api/v1/simulations` | `200 OK` | Paginated list of simulation runs |
| `GET` | `/api/v1/simulations/{simulation_id}` | `200 OK` | Simulation metadata & provenance |
| `GET` | `/api/v1/simulations/{simulation_id}/status` | `200 OK` | Lifecycle state (`QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`) |
| `GET` | `/api/v1/simulations/{simulation_id}/results` | `200 OK` | Summary KPIs + artifact paths (`409` if not completed) |
| `POST` | `/api/v1/experiments` | `202 Accepted` | Submit CRN batch experiment (bounded replications & rotations; supports `idempotency_key`) |
| `GET` | `/api/v1/experiments` | `200 OK` | Paginated list of experiments |
| `GET` | `/api/v1/experiments/{experiment_id}` | `200 OK` | Experiment configuration & metadata |
| `GET` | `/api/v1/experiments/{experiment_id}/status` | `200 OK` | Lifecycle state (`QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`) |
| `GET` | `/api/v1/experiments/{experiment_id}/results` | `200 OK` | Aggregate summary, paired tests, artifact paths; optional `?include_replications=true` |
| `GET` | `/api/v1/results/{result_id}` | `200 OK` | Unified lookup for any simulation or experiment result |

---

## 3. Error Format

All HTTP and unhandled errors return a consistent JSON envelope without stack traces:

```json
{
  "error": "HTTP_ERROR | INTERNAL_SERVER_ERROR",
  "detail": "Human-readable error description",
  "status_code": 404
}
```

---

## 4. Configuration (`AEROOPS_*` Environment Variables)

| Variable | Default | Purpose |
| --- | --- | --- |
| `AEROOPS_DATABASE_URL` | `sqlite:///./outputs/aeroops.db` | SQLAlchemy URL (SQLite default; PostgreSQL compatible) |
| `AEROOPS_ARTIFACT_DIR` | `./outputs/artifacts` | Root directory for Parquet/JSON artifacts (path-contained) |
| `AEROOPS_CORS_ORIGINS` | `["http://localhost:5173", "http://127.0.0.1:5173"]` | Allowed CORS origins |
| `AEROOPS_MAX_WORKERS` | `2` | Bounded background worker threads |
| `AEROOPS_MAX_PENDING_JOBS` | `20` | Hard cap on queued/running jobs before returning `429` |
| `AEROOPS_MAX_REPLICATIONS` | `100` | Server bound on CRN replications per experiment |
| `AEROOPS_MAX_ROTATIONS` | `150` | Server bound on rotations (300 flight legs) per experiment |
