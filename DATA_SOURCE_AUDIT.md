# AeroOps — Data Source Audit (US BTS On-Time Performance)

**Document Status:** Phase 3 Deliverable (No dataset downloaded yet; prepared for manual review & approval)

---

## 1. Primary Empirical Backbone: US BTS TranStats

- **Dataset Name:** Reporting Carrier On-Time Performance (1987–present)
- **Publisher:** U.S. Department of Transportation, Bureau of Transportation Statistics (BTS), TranStats
- **Access Portal:** `https://www.transtats.bts.gov/` (manual CSV/ZIP download by year/month)
- **Licensing & Attribution:** U.S. Federal Government public-domain dataset (free to use without copyright restrictions). Cite source, download date, selected year/month range, and filter criteria.
- **Provenance Tag:** `REAL_WORLD_DATA` (for directly observed fields only)

---

## 2. Relevant Fields Audit

Based on official BTS TranStats documentation for Reporting Carrier On-Time Performance:

| Field Name | Type | Description | AeroOps Role |
| --- | --- | --- | --- |
| `FL_DATE` | Date | Flight date | Operating-day selection |
| `OP_UNIQUE_CARRIER` / `OP_CARRIER_FL_NUM` | String / Int | Operating carrier & flight number | Composite flight leg identifier |
| `TAIL_NUM` | String | Aircraft registration (e.g., N-number) | **Critical:** links inbound & outbound legs into physical aircraft rotations |
| `ORIGIN` / `DEST` | String | 3-letter airport IATA code | Filter hub arrivals/departures for single-hub extraction |
| `CRS_DEP_TIME` / `CRS_ARR_TIME` | Numeric (`hhmm`) | Scheduled local departure / arrival time | Baseline schedule timestamps |
| `DEP_TIME` / `ARR_TIME` | Numeric (`hhmm`) | Actual gate pushback / arrival time | Reference actuals (diagnostic / optional Level 3) |
| `DEP_DELAY` / `ARR_DELAY` | Numeric (min) | Actual minus scheduled delay | Diagnostic / boundary late-arrival calibration |
| `WHEELS_OFF` / `WHEELS_ON` | Numeric (`hhmm`) | Actual runway takeoff / landing local time | Runway demand timing & taxi proxy |
| `TAXI_OUT` / `TAXI_IN` | Numeric (min) | Gate-to-wheels-off / wheels-on-to-gate duration | Optional taxi/buffer sanity check |
| `CANCELLED` / `DIVERTED` | Binary (0/1) | Cancellation / diversion flags | Explicit schedule vs. realised ops separation |
| `CARRIER_DELAY` | Numeric (min) | Delay ≥ 15 min due to carrier causes (cleaning, baggage, fueling, crew, maintenance) | Coarse turnaround/carrier disruption reference |
| `LATE_AIRCRAFT_DELAY` | Numeric (min) | Delay ≥ 15 min due to previous leg using same aircraft | Empirical benchmark context for **RQ1** reactionary delay |
| `WEATHER_DELAY` / `NAS_DELAY` / `SECURITY_DELAY` | Numeric (min) | Delay ≥ 15 min due to weather, airspace/airport system, or security | Coarse exogenous shock context |

---

## 3. Flight Rotation Reconstruction Feasibility

- **Feasible:** Filtering a single representative hub airport over a 24-hour period (plus +/- 12h boundary buffer) and grouping by `TAIL_NUM` sorted by `CRS_ARR_TIME` / `CRS_DEP_TIME` reliably reconstructs inbound → outbound turnaround pairs for domestic U.S. mainline/regional flights.
- **Known edge cases to handle explicitly:**
  1. **Missing `TAIL_NUM`:** Primarily occurs on cancelled flights or occasional reporting gaps → flag and log count; do not silently impute.
  2. **Local time formatting (`hhmm`) & midnight rollover:** e.g., `2400` or overnight arrivals crossing date boundaries → normalise to monotonic minutes from scenario start (`sim_time`), using airport timezone.
  3. **Incomplete boundary rotations:** Aircraft arriving before day start or departing after day end → tag as `ORIGINATING` or `TERMINATING` legs rather than forcing artificial turnarounds.
  4. **Unobserved equipment type:** BTS On-Time Performance does **not** directly list aircraft model/wingspan (`NARROW` vs. `WIDE`) → must either be left as a `MODEL_ASSUMPTION` proxy mix or optionally cross-joined with FAA Aircraft Registration data in a later phase.

---

## 4. Critical Gaps (What BTS Does NOT Provide)

| Missing Operational Data | AeroOps Treatment | Provenance Tag |
| --- | --- | --- |
| Runway IDs & separation minima | Parameterised 1–2 runways + configurable headway/WTG matrix | `MODEL_ASSUMPTION` |
| Gate / stand IDs & occupancy logs | Generic compatible stands (`NARROW`/`WIDE`) | `MODEL_ASSUMPTION` |
| Ground handling crew pool sizes/shifts | Aggregate crew pool parameter | `MODEL_ASSUMPTION` |
| Subtask timestamps (deboard, clean, fuel, bag, cater, board) | Parametric DAG durations clipped to `[min, max]` | `SYNTHETIC_INPUT` |
| Micro-level disruption timelines | Controlled disruption injection specs | `SYNTHETIC_INPUT` |

---

## 5. Manual Download Checklist (For User Review Before Phase 4/5)

When ready to ingest an optional empirical backbone extract (not downloaded yet):
1. Visit `https://www.transtats.bts.gov/` → *Aviation* → *Reporting Carrier On-Time Performance*.
2. Select **one single month** (e.g., a non-holiday baseline month) with the fields listed in Section 2.
3. Save the raw CSV locally inside a git-ignored `data/raw/` directory (do not commit raw bulk files to Git).
4. Record the download date, source URL, selected month, airport filter, and SHA-256 hash in a manifest file.

*(Note: AeroOps Phase 4 verification does **not** block on this manual download—it proceeds first using the deterministic synthetic fixture & baseline generator.)*
