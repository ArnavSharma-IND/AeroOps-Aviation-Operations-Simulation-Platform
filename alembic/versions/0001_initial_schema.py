"""Initial AeroOps persistence schema (scenarios, results, simulation_runs, experiments).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-25
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scenarios",
        sa.Column("scenario_id", sa.String(length=128), primary_key=True),
        sa.Column("scenario_hash", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("num_flights", sa.Integer(), nullable=False),
        sa.Column("num_runways", sa.Integer(), nullable=False),
        sa.Column("provenance_tag", sa.String(length=64), nullable=False),
        sa.Column("config_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scenarios_scenario_hash", "scenarios", ["scenario_hash"])

    op.create_table(
        "results",
        sa.Column("result_id", sa.String(length=128), primary_key=True),
        sa.Column("result_type", sa.String(length=32), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=False),
        sa.Column(
            "output_tag", sa.String(length=64), nullable=False, server_default="SIMULATION_OUTPUT"
        ),
        sa.Column("summary_json", sa.JSON(), nullable=False),
        sa.Column("artifact_dir", sa.String(length=512), nullable=False),
        sa.Column("artifact_files", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_results_result_type", "results", ["result_type"])
    op.create_index("ix_results_owner_id", "results", ["owner_id"])

    op.create_table(
        "simulation_runs",
        sa.Column("simulation_id", sa.String(length=128), primary_key=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column(
            "scenario_id",
            sa.String(length=128),
            sa.ForeignKey("scenarios.scenario_id"),
            nullable=False,
        ),
        sa.Column("scenario_hash", sa.String(length=64), nullable=False),
        sa.Column("policy_name", sa.String(length=64), nullable=False),
        sa.Column("lookahead_horizon_min", sa.Float(), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=False),
        sa.Column("arrival_jitter_sigma_min", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="QUEUED"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "result_id",
            sa.String(length=128),
            sa.ForeignKey("results.result_id"),
            nullable=True,
        ),
        sa.Column("provenance_json", sa.JSON(), nullable=False),
        sa.Column("code_version", sa.String(length=64), nullable=False, server_default="0.1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_simulation_runs_idempotency_key",
        "simulation_runs",
        ["idempotency_key"],
        unique=True,
    )
    op.create_index("ix_simulation_runs_scenario_id", "simulation_runs", ["scenario_id"])
    op.create_index("ix_simulation_runs_policy_name", "simulation_runs", ["policy_name"])

    op.create_table(
        "experiments",
        sa.Column("experiment_id", sa.String(length=128), primary_key=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="QUEUED"),
        sa.Column("master_seed", sa.Integer(), nullable=False),
        sa.Column("num_replications", sa.Integer(), nullable=False),
        sa.Column("policy_names", sa.JSON(), nullable=False),
        sa.Column("config_json", sa.JSON(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "result_id",
            sa.String(length=128),
            sa.ForeignKey("results.result_id"),
            nullable=True,
        ),
        sa.Column("code_version", sa.String(length=64), nullable=False, server_default="0.1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_experiments_idempotency_key", "experiments", ["idempotency_key"], unique=True
    )


def downgrade() -> None:
    op.drop_table("experiments")
    op.drop_table("simulation_runs")
    op.drop_table("results")
    op.drop_table("scenarios")
