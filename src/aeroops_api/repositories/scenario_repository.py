"""Repository for scenario persistence."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from aeroops_api.models.database import ScenarioRow
from aeroops_sim.schemas import ScenarioConfig


class ScenarioRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, scenario_id: str) -> ScenarioRow | None:
        return self.session.get(ScenarioRow, scenario_id)

    def create(self, scenario: ScenarioConfig) -> ScenarioRow:
        row = ScenarioRow(
            scenario_id=scenario.scenario_id,
            scenario_hash=scenario.canonical_hash(),
            description=scenario.description,
            num_flights=len(scenario.flights),
            num_runways=len(scenario.airport.runways),
            provenance_tag=scenario.provenance.provenance_tag.value,
            config_json=scenario.model_dump(mode="json"),
        )
        self.session.add(row)
        self.session.commit()
        self.session.refresh(row)
        return row

    def list(self, *, offset: int = 0, limit: int = 20) -> tuple[list[ScenarioRow], int]:
        total = int(self.session.scalar(select(func.count()).select_from(ScenarioRow)) or 0)
        rows = list(
            self.session.scalars(
                select(ScenarioRow)
                .order_by(ScenarioRow.created_at.desc(), ScenarioRow.scenario_id.asc())
                .offset(offset)
                .limit(limit)
            ).all()
        )
        return rows, total
