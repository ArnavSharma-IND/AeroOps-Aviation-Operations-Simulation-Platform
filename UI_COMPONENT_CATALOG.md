# AeroOps — UI Component Catalog

**Document Status:** Phase 7 Implementation Record

---

## Core Shared Components (`frontend/src/components/`)

| Component | File | Purpose |
| --- | --- | --- |
| **`Layout`** | `Layout.tsx` | Persistent responsive sidebar with all 10 routes, mobile drawer, sticky top header, live `/health` pill, and `Simulated Data` badge |
| **`Panel`** | `ui.tsx` | Elevated midnight-navy container with optional title, subtitle, and header action slot |
| **`StatCard`** | `ui.tsx` | Tabular-numeric KPI readout with semantic accent (`cyan`, `amber`, `emerald`, `slate`) and optional unit/hint |
| **`StatusBadge`** | `ui.tsx` | Color-coded badge for `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`, and `OK` states |
| **`ProvenanceBadge`** | `ui.tsx` | Displays the mandatory 5-tier epistemic provenance tag (`REAL_WORLD_DATA`, `SYNTHETIC_INPUT`, `MODEL_ASSUMPTION`, `SIMULATION_OUTPUT`, `VALIDATED_CONCLUSION`) |
| **`SimulationNotice`** | `ui.tsx` | Restrained amber disclosure banner marking simulated/experimental research data |
| **`LoadingState`** | `ui.tsx` | Consistent spinner state during API fetches |
| **`EmptyState`** | `ui.tsx` | Dashed placeholder with optional call-to-action (prevents blank misleading charts) |
| **`ErrorState`** | `ui.tsx` | Structured error callout rendering backend `ErrorEnvelope.detail` |
