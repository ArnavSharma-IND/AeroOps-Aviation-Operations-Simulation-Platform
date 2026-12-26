# AeroOps — Database Schema & Artifact Storage

**Document Status:** Phase 6 Implementation Record (`alembic/versions/0001_initial_schema.py`)

---

## 1. Entity-Relationship Overview

```mermaid
erDiagram
    SCENARIOS ||--o{ SIMULATION_RUNS : "parameterises"
    RESULTS ||--o| SIMULATION_RUNS : "stores output for"
    RESULTS ||--o| EXPERIMENTS : "stores output for"

    SCENARIOS {
        string scenario_id PK
        string scenario_hash
        text description
        int num_flights
        int num_runways
        string provenance_tag
        json config_json
        datetime created_at
    }

    RESULTS {
        string result_id PK
        string result_type
        string owner_id
        string output_tag
        json summary_json
        string artifact_dir
        json artifact_files
        datetime created_at
    }

    SIMULATION_RUNS {
        string simulation_id PK
        string idempotency_key UK
        string scenario_id FK
        string scenario_hash
        string policy_name
        float lookahead_horizon_min
        int seed
        float arrival_jitter_sigma_min
        string status
        text error_message
        string result_id FK
        json provenance_json
        string code_version
        datetime created_at
        datetime started_at
        datetime completed_at
    }

    EXPERIMENTS {
        string experiment_id PK
        string idempotency_key UK
        text description
        string status
        int master_seed
        int num_replications
        json policy_names
        json config_json
        text error_message
        string result_id FK
        string code_version
        datetime created_at
        datetime started_at
        datetime completed_at
    }
```

---

## 2. Design Decisions

- **SQLite default, PostgreSQL-compatible:** Uses portable SQLAlchemy 2.x column types (`String`, `Integer`, `Float`, `Text`, `DateTime(timezone=True)`, `JSON`). No SQLite-only SQL functions.
- **No bloated event logs in DB:** Large raw event logs (`events.parquet`) and CRN replication tables (`replications.parquet`) live on disk under `AEROOPS_ARTIFACT_DIR` with safe path-containment validation (`candidate.is_relative_to(artifact_root)`).
- **Migrations:** Managed reproducibly via **Alembic** (`uv run alembic upgrade head` / `downgrade base`).
