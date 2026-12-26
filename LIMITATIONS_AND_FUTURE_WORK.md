# AeroOps — Limitations, Validity Assessment & Future Work

---

## 1. Formal Validity Assessment

| Validity Dimension | Assessment | Key Threat / Mitigation |
| --- | --- | --- |
| **Internal Validity** | **Strong** | Verified via 42 pytest invariants, G/D/1 analytical check, deadlock tests, non-clairvoyant snapshots, and exact CRN replay. Phase 8 caught & fixed OR-Tools signed-int32 seed bug. |
| **Construct Validity** | **Moderate** | Critical-path-bounded attribution and 4-component resilience vector align cleanly with operational concepts. However, aggregate crew pooling and simplified fixed headway approximate real operations coarsely. |
| **External Validity** | **Limited (Explicit)** | Generic single-hub archetype (`SYNTHETIC_INPUT`) is **not** empirically calibrated against a named airport's ground-truth turnaround/ATC event logs (Level 3 deferred). |
| **Statistical Conclusion Validity** | **Strong (within model)** | 30 paired CRN replications per cell, Student-t CIs, Cohen's `d_z`, paired t-test + Wilcoxon, and Holm-Bonferroni correction across comparisons. |

---

## 2. Explicit Scope & Operational Limitations

1. **No empirical Level 3 validation:** Real-world US BTS On-Time Performance ingestion remains optional/deferred; no claims are made for named airports.
2. **RQ3 pre-arrival proactive slot resequencing deferred:** Current policies dispatch queued ready requests; true pre-arrival slot control/ground-holding before `APPROACH_READY` requires a dedicated scheduling layer.
3. **Myopic CP-SAT formulation:** Single-epoch queueing CP-SAT without downstream tail-rotation penalties or lookahead arrival forecasts underperformed `FCFS`/`EDF` under severe closure — demonstrating the need for rotation-aware rolling-horizon formulations.
4. **Aggregate ground handling crew pool:** Masks sub-resource bottlenecks (fuel trucks, baggage belts, catering, maintenance bays).
5. **Backend & deployment limits:** In-memory `BoundedJobExecutor` loses active queue state on crash/restart; no authentication or TLS (local research use only).
6. **Frontend API gaps:** Raw per-flight causal DAG adjacency arrays and continuous bucketed recovery curve endpoints are deferred. *(Note: live interactive Chrome CDP acceptance testing against concurrent FastAPI + Vite servers was subsequently completed at commit `202d396` with 0 console/network errors.)*

---

## 3. Prioritised Future Work

1. **Rotation-aware CP-SAT** incorporating downstream departure slack and announced arrival windows to re-test **H2a**.
2. **True pre-arrival proactive slot resequencing & ground-holding** to rigorously test **RQ3**.
3. **Manual US BTS On-Time Performance extract** for schedule/tail-rotation empirical backbone & Level 3 distribution checks.
4. **Read-only graph & recovery-curve REST endpoints** powering interactive DAG and recovery-curve charts in the React frontend.
5. **Optional resource disaggregation** (separate fuel, baggage, catering, cleaning pools) guided by the crew-pool bottleneck finding.
