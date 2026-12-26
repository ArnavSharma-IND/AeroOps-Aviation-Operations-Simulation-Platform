# AeroOps — Reproducibility Report

**Status:** Verified Exact Replay (Independent Phase 8 Re-run)

---

## 1. Execution Environment

- **OS:** Windows (PowerShell 5.1)
- **Python:** `3.13.3` (pinned in `.python-version`)
- **Python Package Manager:** `uv 0.13.16` (`uv.lock` committed; 43 locked packages with `--extra opt --extra api`)
- **Key Library Versions:** `simpy==4.1.2`, `numpy==2.5.5`, `pandas==3.1.2`, `networkx==3.7`, `pydantic==2.14.4`, `pyarrow==24.0.0`, `scipy==1.18.1`, `ortools==9.15.6755`, `fastapi==0.168.5`, `sqlalchemy==2.1.10`, `alembic==1.20.1`
- **Node.js / npm:** `v24.12.0` / `11.6.2` (`frontend/package-lock.json` committed)

---

## 2. Independent Replay Results (`seed = 999`, `scenario_hash = 8189389402ca2a82b636c0a923f6eb0fc9d7b8f1c2a16e32b5502c4622a581f8`)

| Policy | Exact Match Across Replay | Mean Delay (min) | P95 Delay (min) |
| --- | --- | --- | --- |
| `FCFS` | **true** | 7.421427 | 40.632 |
| `Priority` | **true** | 7.602078 | 46.580085 |
| `EDF` | **true** | 7.442223 | 39.811 |
| `RollingHorizon_CP_SAT` | **true** | 7.459436 | 40.67809 |

---

## 3. Exact Reproduction Commands

```powershell
# Backend & DES
uv sync --extra opt --extra api
uv run ruff check src tests
uv run pytest -v

# Frontend (safe for Windows '&' paths)
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
```
