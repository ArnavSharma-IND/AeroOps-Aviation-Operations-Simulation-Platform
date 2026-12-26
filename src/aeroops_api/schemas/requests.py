"""Validated REST API request schemas with strict input bounds."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from aeroops_sim.resilience import ResilienceConfig
from aeroops_sim.schemas import DisruptionSpec, ScenarioConfig

PolicyName = Literal["FCFS", "Priority", "EDF", "RollingHorizon_CP_SAT"]


class CreateScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario: ScenarioConfig


class SubmitSimulationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str = Field(min_length=1, max_length=128)
    policy_name: PolicyName = "FCFS"
    lookahead_horizon_min: float = Field(default=60.0, ge=0.0, le=720.0)
    seed: int = Field(default=42, ge=0, le=2_147_483_647)
    arrival_jitter_sigma_min: float = Field(default=0.0, ge=0.0, le=60.0)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)


class SubmitExperimentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str = Field(default="", max_length=500)
    master_seed: int = Field(default=2026, ge=0, le=2_147_483_647)
    num_replications: int = Field(default=5, ge=1, le=100)
    policy_names: list[PolicyName] = Field(
        default_factory=lambda: ["FCFS", "Priority", "EDF"],
        min_length=1,
        max_length=4,
    )
    num_rotations: int = Field(default=40, ge=1, le=150)
    num_runways: Literal[1, 2] = 1
    lookahead_horizon_min: float = Field(default=60.0, ge=0.0, le=720.0)
    arrival_jitter_sigma_min: float = Field(default=3.0, ge=0.0, le=60.0)
    disruptions: list[DisruptionSpec] = Field(default_factory=list, max_length=10)
    resilience_config: ResilienceConfig | None = None
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)
