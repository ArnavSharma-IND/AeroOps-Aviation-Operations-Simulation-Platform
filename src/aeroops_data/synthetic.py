"""Deterministic synthetic fixture and banked wave-day generator (D1–D5, D11).

All generated schedules carry ProvenanceTag.SYNTHETIC_INPUT.
All unobservable airport/turnaround defaults carry ProvenanceTag.MODEL_ASSUMPTION.
"""

from __future__ import annotations

import numpy as np

from aeroops_sim.schemas import (
    AircraftClass,
    AirportConfig,
    Direction,
    FlightLegRecord,
    PriorityClass,
    Provenance,
    ProvenanceTag,
    RunwayConfig,
    RunwayMode,
    ScenarioConfig,
    SeparationMode,
    StandConfig,
    TaskDurationSpec,
    TurnaroundSpec,
    TurnaroundTaskName,
)


def default_turnaround_spec(deterministic: bool = False) -> TurnaroundSpec:
    """Return Phase 3 calibrated D5 turnaround DAG specification.

    Grounded conceptually in Airbus A320 AC Ch. 5 reference mechanics and explicitly
    labelled MODEL_ASSUMPTION (not certified airline operating procedures).
    """
    if deterministic:
        tasks = {
            TurnaroundTaskName.DEBOARD: TaskDurationSpec(
                distribution="CONSTANT",
                params={"value": 9.0},
                min_duration_min=5.0,
                max_duration_min=20.0,
                crew_units=1,
            ),
            TurnaroundTaskName.CLEANING: TaskDurationSpec(
                distribution="CONSTANT",
                params={"value": 15.0},
                min_duration_min=6.0,
                max_duration_min=45.0,
                crew_units=1,
            ),
            TurnaroundTaskName.REFUELLING: TaskDurationSpec(
                distribution="CONSTANT",
                params={"value": 14.0},
                min_duration_min=6.0,
                max_duration_min=45.0,
                crew_units=1,
            ),
            TurnaroundTaskName.BAGGAGE: TaskDurationSpec(
                distribution="CONSTANT",
                params={"value": 16.0},
                min_duration_min=6.0,
                max_duration_min=45.0,
                crew_units=1,
            ),
            TurnaroundTaskName.CATERING: TaskDurationSpec(
                distribution="CONSTANT",
                params={"value": 12.0},
                min_duration_min=6.0,
                max_duration_min=45.0,
                crew_units=1,
            ),
            TurnaroundTaskName.BOARDING: TaskDurationSpec(
                distribution="CONSTANT",
                params={"value": 15.0},
                min_duration_min=8.0,
                max_duration_min=35.0,
                crew_units=1,
            ),
            TurnaroundTaskName.PUSHBACK: TaskDurationSpec(
                distribution="CONSTANT",
                params={"value": 4.0},
                min_duration_min=2.0,
                max_duration_min=12.0,
                crew_units=1,
            ),
        }
    else:
        tasks = {
            TurnaroundTaskName.DEBOARD: TaskDurationSpec(
                distribution="TRIANGULAR",
                params={"left": 6.0, "mode": 9.0, "right": 14.0},
                min_duration_min=5.0,
                max_duration_min=20.0,
                crew_units=1,
            ),
            TurnaroundTaskName.CLEANING: TaskDurationSpec(
                distribution="TRIANGULAR",
                params={"left": 10.0, "mode": 15.0, "right": 24.0},
                min_duration_min=6.0,
                max_duration_min=45.0,
                crew_units=1,
            ),
            TurnaroundTaskName.REFUELLING: TaskDurationSpec(
                distribution="TRIANGULAR",
                params={"left": 9.0, "mode": 14.0, "right": 22.0},
                min_duration_min=6.0,
                max_duration_min=45.0,
                crew_units=1,
            ),
            TurnaroundTaskName.BAGGAGE: TaskDurationSpec(
                distribution="TRIANGULAR",
                params={"left": 11.0, "mode": 16.0, "right": 26.0},
                min_duration_min=6.0,
                max_duration_min=45.0,
                crew_units=1,
            ),
            TurnaroundTaskName.CATERING: TaskDurationSpec(
                distribution="TRIANGULAR",
                params={"left": 8.0, "mode": 12.0, "right": 20.0},
                min_duration_min=6.0,
                max_duration_min=45.0,
                crew_units=1,
            ),
            TurnaroundTaskName.BOARDING: TaskDurationSpec(
                distribution="TRIANGULAR",
                params={"left": 11.0, "mode": 15.0, "right": 23.0},
                min_duration_min=8.0,
                max_duration_min=35.0,
                crew_units=1,
            ),
            TurnaroundTaskName.PUSHBACK: TaskDurationSpec(
                distribution="TRIANGULAR",
                params={"left": 2.5, "mode": 4.0, "right": 7.0},
                min_duration_min=2.0,
                max_duration_min=12.0,
                crew_units=1,
            ),
        }

    return TurnaroundSpec(
        tasks=tasks,
        wide_body_scale=1.6,
        expedited_factor=1.0,
        slack_trigger_min=0.0,
        provenance=Provenance(
            provenance_tag=ProvenanceTag.MODEL_ASSUMPTION,
            source_ref="Airbus A320 AC Ch.5 guided / PARAMETER_CALIBRATION_REPORT.md",
            notes="Simplified DAG defaults for structural simulation; not certified procedures.",
        ),
    )


def build_fixture_small(seed: int = 42) -> ScenarioConfig:
    """Compact 24-flight (12 rotations) deterministic validation fixture (D3)."""
    airport = AirportConfig(
        airport_id="SYN-FIXTURE-01",
        runways=(RunwayConfig(runway_id="RWY-01", mode=RunwayMode.MIXED),),
        stands=(
            StandConfig(stand_id="S-N1", allowed_classes=(AircraftClass.NARROW,)),
            StandConfig(stand_id="S-N2", allowed_classes=(AircraftClass.NARROW,)),
            StandConfig(
                stand_id="S-W1",
                allowed_classes=(AircraftClass.NARROW, AircraftClass.WIDE),
            ),
            StandConfig(
                stand_id="S-W2",
                allowed_classes=(AircraftClass.NARROW, AircraftClass.WIDE),
            ),
        ),
        crew_pool_capacity=6,
        separation_mode=SeparationMode.FIXED,
        fixed_headway_min=2.0,
    )

    synth_prov = Provenance(
        provenance_tag=ProvenanceTag.SYNTHETIC_INPUT,
        source_ref="aeroops_data.synthetic.build_fixture_small",
        notes="Deterministic 24-flight Level 1 verification fixture.",
    )

    flights: list[FlightLegRecord] = []
    arrival_times = [10.0, 14.0, 18.0, 22.0, 30.0, 35.0, 48.0, 52.0, 60.0, 64.0, 80.0, 90.0]
    for idx, arr_t in enumerate(arrival_times):
        tail_id = f"TAIL-{idx + 1:03d}"
        arr_id = f"ARR-{idx + 1:03d}"
        dep_id = f"DEP-{idx + 1:03d}"
        ac_class = AircraftClass.WIDE if idx % 4 == 0 else AircraftClass.NARROW
        priority = PriorityClass.HIGH if ac_class == AircraftClass.WIDE else PriorityClass.STANDARD
        nominal_turn = 44.0 * (1.6 if ac_class == AircraftClass.WIDE else 1.0)
        dep_t = arr_t + nominal_turn + 15.0  # 15 min scheduled slack
        initial_delay = 12.0 if idx == 2 else 0.0

        flights.append(
            FlightLegRecord(
                flight_id=arr_id,
                tail_id=tail_id,
                direction=Direction.ARRIVAL,
                origin=f"SPK-{idx % 5 + 1}",
                destination="HUB",
                aircraft_class=ac_class,
                priority_class=priority,
                scheduled_time_min=arr_t,
                linked_flight_id=dep_id,
                initial_inbound_delay_min=initial_delay,
                provenance=synth_prov,
            )
        )
        flights.append(
            FlightLegRecord(
                flight_id=dep_id,
                tail_id=tail_id,
                direction=Direction.DEPARTURE,
                origin="HUB",
                destination=f"SPK-{(idx + 2) % 5 + 1}",
                aircraft_class=ac_class,
                priority_class=priority,
                scheduled_time_min=dep_t,
                linked_flight_id=None,
                initial_inbound_delay_min=0.0,
                provenance=synth_prov,
            )
        )

    return ScenarioConfig(
        scenario_id="fixture_small",
        description="Deterministic 24-flight (12 turnaround rotations) Level 1 test fixture.",
        airport=airport,
        flights=tuple(flights),
        turnaround=default_turnaround_spec(deterministic=True),
        horizon_start_min=0.0,
        horizon_end_min=360.0,
        cooldown_end_min=720.0,
        seed=seed,
        provenance=synth_prov,
    )


def generate_wave_day_scenario(
    *,
    scenario_id: str = "wave_day_baseline",
    num_rotations: int = 80,
    num_runways: int = 2,
    num_narrow_stands: int = 16,
    num_wide_stands: int = 6,
    crew_pool_capacity: int = 24,
    wide_body_share: float = 0.2,
    scheduled_slack_min: float = 20.0,
    fixed_headway_min: float = 2.0,
    seed: int = 42,
    deterministic_turnaround: bool = False,
) -> ScenarioConfig:
    """Generate a non-stationary banked single-hub operating day (120–300 flights default)."""
    if num_runways not in (1, 2):
        raise ValueError("MVP airport archetype supports 1 or 2 runways (D4).")

    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed)))

    runways = tuple(
        RunwayConfig(runway_id=f"RWY-{i + 1:02d}", mode=RunwayMode.MIXED)
        for i in range(num_runways)
    )
    stands = tuple(
        [
            StandConfig(stand_id=f"S-N{i + 1:02d}", allowed_classes=(AircraftClass.NARROW,))
            for i in range(num_narrow_stands)
        ]
        + [
            StandConfig(
                stand_id=f"S-W{i + 1:02d}",
                allowed_classes=(AircraftClass.NARROW, AircraftClass.WIDE),
            )
            for i in range(num_wide_stands)
        ]
    )

    airport = AirportConfig(
        airport_id="SYN-HUB-01",
        runways=runways,
        stands=stands,
        crew_pool_capacity=crew_pool_capacity,
        separation_mode=SeparationMode.FIXED,
        fixed_headway_min=fixed_headway_min,
    )

    # Three Gaussian arrival banks (morning, midday, evening) across [0, 1080] min.
    bank_centers = (180.0, 540.0, 870.0)
    bank_stds = (75.0, 90.0, 80.0)
    arr_times: list[float] = []
    for _ in range(num_rotations):
        if rng.random() < 0.85:
            b_idx = int(rng.integers(0, len(bank_centers)))
            t = float(rng.normal(bank_centers[b_idx], bank_stds[b_idx]))
        else:
            t = float(rng.uniform(30.0, 980.0))
        arr_times.append(float(np.clip(t, 10.0, 980.0)))
    arr_times.sort()

    synth_prov = Provenance(
        provenance_tag=ProvenanceTag.SYNTHETIC_INPUT,
        source_ref="aeroops_data.synthetic.generate_wave_day_scenario",
        notes=f"Generated with seed={seed}, {num_rotations} rotations ({2 * num_rotations} legs).",
    )

    flights: list[FlightLegRecord] = []
    for idx, arr_t in enumerate(arr_times):
        tail_id = f"TAIL-{idx + 1:04d}"
        arr_id = f"ARR-{idx + 1:04d}"
        dep_id = f"DEP-{idx + 1:04d}"
        is_wide = bool(rng.random() < wide_body_share)
        ac_class = AircraftClass.WIDE if is_wide else AircraftClass.NARROW
        priority = (
            PriorityClass.HIGH
            if is_wide
            else (PriorityClass.LOW if rng.random() < 0.2 else PriorityClass.STANDARD)
        )
        nominal_turn = 44.0 * (1.6 if is_wide else 1.0)
        dep_t = arr_t + nominal_turn + scheduled_slack_min

        flights.append(
            FlightLegRecord(
                flight_id=arr_id,
                tail_id=tail_id,
                direction=Direction.ARRIVAL,
                origin=f"SPK-{int(rng.integers(1, 16)):02d}",
                destination="HUB",
                aircraft_class=ac_class,
                priority_class=priority,
                scheduled_time_min=round(arr_t, 2),
                linked_flight_id=dep_id,
                initial_inbound_delay_min=0.0,
                provenance=synth_prov,
            )
        )
        flights.append(
            FlightLegRecord(
                flight_id=dep_id,
                tail_id=tail_id,
                direction=Direction.DEPARTURE,
                origin="HUB",
                destination=f"SPK-{int(rng.integers(1, 16)):02d}",
                aircraft_class=ac_class,
                priority_class=priority,
                scheduled_time_min=round(dep_t, 2),
                linked_flight_id=None,
                initial_inbound_delay_min=0.0,
                provenance=synth_prov,
            )
        )

    return ScenarioConfig(
        scenario_id=scenario_id,
        description=(
            f"Synthetic single-hub wave day: {num_rotations} rotations "
            f"({2 * num_rotations} flights), {num_runways} runway(s)."
        ),
        airport=airport,
        flights=tuple(flights),
        turnaround=default_turnaround_spec(deterministic=deterministic_turnaround),
        horizon_start_min=0.0,
        horizon_end_min=1080.0,
        cooldown_end_min=1800.0,
        seed=seed,
        provenance=synth_prov,
    )
