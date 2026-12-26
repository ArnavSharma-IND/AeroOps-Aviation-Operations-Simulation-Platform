# AeroOps — Backend Execution Model

**Document Status:** Phase 6 Implementation Record

---

## 1. Execution Lifecycle

```text
HTTP POST /simulations or /experiments
  -> Validate schema & server bounds (Pydantic + APISettings)
  -> Deduplicate by optional `idempotency_key` (unique DB index)
  -> Persist row with status = QUEUED
  -> Enqueue into BoundedJobExecutor (returns HTTP 202 Accepted)
  -> Background worker transitions status: QUEUED -> RUNNING
     -> Invokes authoritative aeroops_sim.run_simulation() OR run_crn_experiment()
     -> Writes Parquet/JSON artifacts under AEROOPS_ARTIFACT_DIR
     -> Persists ResultRow + transitions status = COMPLETED
     -> On exception: captures message + transitions status = FAILED
```

---

## 2. Bounded In-Process Executor (`src/aeroops_api/executor.py`)

- Backed by `concurrent.futures.ThreadPoolExecutor(max_workers=AEROOPS_MAX_WORKERS)`.
- Enforces `max_pending_jobs` cap under a mutex; excess submissions return **HTTP 429 Too Many Requests**.
- Graceful shutdown inside FastAPI `lifespan` waits for active jobs and disposes the SQLAlchemy engine.
- **Why not Redis/Celery?** For a single-machine modular-monolith research platform, external brokers add operational complexity with zero methodological benefit.

---

## 3. Known Limitations of the Initial Execution Model

1. **In-memory queue:** If the server process crashes or restarts mid-job, queued/running rows remain in `QUEUED`/`RUNNING` state in SQLite without automatic worker recovery.
2. **Single-process GIL:** Python threads share the GIL for pure-Python SimPy steps (though NumPy/OR-Tools/PyArrow release it). For very large multi-hundred-replication research sweeps, use the headless CLI or upgrade to a process-pool/external worker if justified.
3. **No authentication / multi-tenancy:** Appropriate for local research use; **not** hardened for public internet deployment.
4. **No live progress streaming:** Status is polled via `GET /.../status` (SSE/WebSocket streaming deferred).
