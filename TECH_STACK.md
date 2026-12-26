# AeroOps — Technology Stack Specification

**Document Status:** Phase 2 Specification (No packages installed yet; awaits Phase 3 approval)

---

## 1. Selection Principles

1. **Right tool for research rigour:** Prefer mature, deterministic, well-documented open-source libraries used in academic OR and Python engineering.
2. **Minimal moving parts:** Keep the architecture a modular monolith; avoid distributed brokers, container sprawl, or unnecessary frameworks.
3. **Clear integration boundaries:** Simulation libraries live exclusively inside `aeroops_sim`; web/DB libraries live outside it.

---

## 2. Proposed Stack, Justification & Alternatives

### A. Simulation, Graph Analytics & Optimisation (`aeroops_sim`)

| Layer | Proposed Choice | Justification | Considered Alternatives |
| --- | --- | --- | --- |
| **Language** | Python (3.11+) | Standard ecosystem for DES, OR, data science, and FastAPI; strong typing support | Julia (`SimJulia`/`JuMP` — faster loops, smaller web ecosystem); C++ (high dev cost) |
| **DES Engine** | **SimPy** | Lightweight, readable generator-based DES; full control over custom priority/compatibility resources, hold buffers, and event hooks | `Salabim` (richer built-in animation, less modular headless core); custom heap engine (reinventing wheel) |
| **Numerics & Data** | **NumPy** + **Pandas** | Mature `SeedSequence`/`PCG64` independent RNG streams (critical for CRN); fast tabular KPI & time-bucket aggregation | `Polars` (faster on multi-GB logs, less universal interoperability with SciPy/Statsmodels) |
| **Columnar Storage** | **PyArrow / Parquet** | Compact, typed, schema-preserving storage for immutable event logs and replication tables | CSV (loses types, bloated); JSON-only (slow for large multi-seed batches) |
| **Delay Graph** | **NetworkX** | Clean DAG construction, topological checks, shortest/longest causal path attribution, and centrality analytics at single-airport scale (100s–2,000s nodes) | `igraph` / `graph-tool` (faster at 100k+ nodes, harder Windows setup; overkill here) |
| **Optimisation (Rolling Horizon)** | **Google OR-Tools (CP-SAT)** *(recommended addition)* | Purpose-built for discrete scheduling, disjunctive no-overlap resource constraints, precedence DAGs, and time-capped solving | `SciPy` (`milp` — weaker ergonomics for scheduling); `PuLP` (general MILP wrapper, slower on disjunctive models); metaheuristics (unjustified for MVP) |
| **Statistics** | **SciPy (`scipy.stats`)** | Paired t-test, Wilcoxon signed-rank, confidence intervals, and distribution fitting | `Statsmodels` (add later if regression/ANOVA models are needed) |

### B. Backend & Persistence (`aeroops_api`)

| Layer | Proposed Choice | Justification | Considered Alternatives |
| --- | --- | --- | --- |
| **API Framework** | **FastAPI** | Fast, async-friendly, automatic OpenAPI docs, native Pydantic v2 validation | Flask (less structured typing/validation); Django (heavier than needed for REST-only service) |
| **Validation / Schemas** | **Pydantic v2** | Shared contract between scenario configs, `aeroops_sim`, CLI, and REST API | `dataclasses` alone (weaker runtime validation & JSON schema export) |
| **ORM** | **SQLAlchemy 2.x** | Portable relational metadata layer across SQLite (local default) and PostgreSQL (future scaling) | Raw SQL (more boilerplate for migrations/queries) |
| **Database** | **SQLite** *(MVP default)* / **PostgreSQL** *(optional)* | Zero-setup local research workflow with reliable transactions; upgrade path if multi-user concurrency is ever required | PostgreSQL from day 1 (adds Docker/service overhead with zero MVP benefit) |
| **Background Runs** | Bounded `ThreadPoolExecutor` (`BoundedJobExecutor`) | Lightweight in-process bounded queue (`QUEUED`/`RUNNING`/`COMPLETED`/`FAILED`) with idempotency keys & graceful shutdown inside modular monolith; CLI remains available for heavy multi-core sweeps | Celery + Redis (unjustified microservice/broker overhead for single-machine research) |

### C. Frontend (`aeroops_web`)

| Layer | Proposed Choice | Justification | Considered Alternatives |
| --- | --- | --- | --- |
| **UI Framework** | **React + TypeScript + Vite** | Strong typing, fast dev builds, rich ecosystem for interactive scientific dashboards | Streamlit/Dash (faster prototype, far weaker layout control and interactive control-room UX) |
| **Charting** | **Recharts** (`recharts`) | Clean React-native declarative charts (bar, stacked delay breakdown, utilisation, policy comparisons) selected for Phase 7 implementation | Plotly (larger bundle; optional later if Gantt/violin plots added) |
| **Graph View** | Evaluate Plotly vs. dedicated canvas/SVG graph lib (e.g., Cytoscape.js / React Flow) in Phase 7 | Plotly handles small subgraphs well, but dense 200+ node interactive delay-propagation DAGs benefit from dedicated graph layout/pan/zoom | Decided during Phase 7 spike using real Phase 5 DAG outputs |

### D. Engineering, Quality & Reproducibility

| Layer | Proposed Choice | Justification |
| --- | --- | --- |
| **Testing** | **Pytest** + **HTTPX** | Unit, invariant, determinism, analytical sanity checks, and API integration tests |
| **Linting / Formatting** | **Ruff** | Fast single-tool Python linting and formatting |
| **Version Control** | **Git** / **GitHub** | Track code, docs, and `code_version` hashes recorded in every experiment run |
| **Packaging / Env** | `pyproject.toml` (with `pip` or `uv` — decide in Phase 3) | Reproducible dependency locking |
| **Containerisation** | Docker *(deferred / optional)* | Add only when cross-machine reproducibility or deployment justifies it |

---

## 3. Integration Boundaries

```text
aeroops_sim   ──imports──► simpy, numpy, pandas, networkx, pydantic, scipy, ortools (optional plugin)
aeroops_data  ──imports──► aeroops_sim.schemas, pandas, pyarrow
aeroops_cli   ──imports──► aeroops_sim, aeroops_data, pyarrow
aeroops_api   ──imports──► aeroops_sim, aeroops_data, fastapi, sqlalchemy, uvicorn
aeroops_web   ──talks to─► aeroops_api (HTTP/JSON REST contract only)
```

Strict rule: **no reverse dependencies** (`aeroops_sim` never imports `aeroops_api`, `sqlalchemy`, `fastapi`, or `aeroops_web`).

---

## 4. Open Technical Choices Deferred to Later Phases

- Exact Python package manager (`uv` vs. `pip`/`venv`) — Phase 3.
- Specific dedicated DAG graph visualisation library (if Plotly proves sluggish on full-day propagation graphs) — Phase 7.
- PostgreSQL + Docker enablement — only if multi-user/server deployment is requested.
