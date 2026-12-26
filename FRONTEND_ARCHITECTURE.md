# AeroOps — Frontend Architecture

**Document Status:** Phase 7 Implementation Record

---

## 1. Overview

The AeroOps frontend (`frontend/`) is a React 19 + TypeScript + Vite single-page application completely decoupled from the Python `uv` environment. It communicates strictly over HTTP/JSON with the Phase 6 FastAPI `/api/v1` backend and performs **zero** simulation, optimisation, statistical, or CRN logic in the browser.

---

## 2. Directory Structure

```text
frontend/
  package.json              # npm scripts (direct node invocation for Windows '&' path safety)
  vite.config.ts            # Dev proxy (/api -> http://127.0.0.1:8000) + Vitest config
  tsconfig.json             # Strict TypeScript config
  index.html
  src/
    main.tsx
    index.css               # Tailwind CSS v4 + dark midnight-navy aviation theme tokens
    vite-env.d.ts           # Vite client types
    api/
      types.ts              # Exact TS mirrors of /api/v1 OpenAPI contracts
      client.ts             # Central typed fetch client + ApiError + base URL storage
    components/
      Layout.tsx            # Persistent sidebar (10 routes), mobile drawer, top header
      ui.tsx                # Panel, StatCard, StatusBadge, ProvenanceBadge, states
    pages/
      OverviewPage.tsx          # /
      AirportOpsPage.tsx        # /operations
      SimulationsPage.tsx       # /simulations
      ExperimentsPage.tsx       # /experiments
      PolicyComparisonPage.tsx  # /comparison
      DisruptionsPage.tsx       # /disruptions
      DelayAnalysisPage.tsx     # /delays
      ResiliencePage.tsx        # /resilience
      ResultsArchivePage.tsx    # /archive
      SettingsPage.tsx          # /settings
    App.tsx                 # QueryClientProvider + BrowserRouter + 10 routes
    test/
      setup.ts
      App.test.tsx          # 7 Vitest + Testing Library unit/integration tests
```

---

## 3. Design System

- **Foundation:** Dark midnight navy (`#070d1a`), elevated slate panels (`#0b1426`).
- **Semantic Accents:** Cyan (`#22d3ee`) for operational/primary metrics, Amber (`#f59e0b`) for delays/disruptions/warnings, Emerald (`#10b981`) for healthy/completed states, Rose for errors.
- **Persistent Boundary Indicators:** Every analytical view includes a `SimulationNotice` clarifying outputs are `SYNTHETIC_INPUT` / `SIMULATION_OUTPUT`, and the top header shows both `Simulated Data` and live backend connectivity status.
