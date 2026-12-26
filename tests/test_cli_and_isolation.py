"""CLI end-to-end tests and headless simulation kernel isolation check."""

import ast
import json
from pathlib import Path

from aeroops_cli.main import main as cli_main

FORBIDDEN_IMPORTS = {
    "fastapi",
    "sqlalchemy",
    "starlette",
    "uvicorn",
    "ortools",
    "streamlit",
    "flask",
    "django",
    "aeroops_api",
    "aeroops_web",
}


def test_simulation_kernel_has_no_web_db_or_deferred_imports():
    kernel_dir = Path(__file__).resolve().parents[1] / "src" / "aeroops_sim"
    py_files = sorted(kernel_dir.glob("*.py"))
    assert py_files

    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".", 1)[0]
                    assert top not in FORBIDDEN_IMPORTS, (
                        f"Forbidden import '{top}' in {py_file.name}"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                top = node.module.split(".", 1)[0]
                assert top not in FORBIDDEN_IMPORTS, (
                    f"Forbidden import '{top}' in {py_file.name}"
                )


def test_cli_generate_and_run_roundtrip(tmp_path, capsys):
    scenario_path = tmp_path / "fixture.json"
    parquet_path = tmp_path / "events.parquet"
    summary_path = tmp_path / "summary.json"

    rc_gen = cli_main(
        ["generate", "--preset", "fixture_small", "--seed", "42", "--out", str(scenario_path)]
    )
    assert rc_gen == 0
    assert scenario_path.exists()
    capsys.readouterr()

    rc_run = cli_main(
        [
            "run",
            "--scenario-json",
            str(scenario_path),
            "--seed",
            "42",
            "--run-id",
            "cli-test-01",
            "--events-parquet",
            str(parquet_path),
            "--summary-json",
            str(summary_path),
        ]
    )
    assert rc_run == 0
    out = json.loads(capsys.readouterr().out)
    assert out["run_id"] == "cli-test-01"
    assert out["all_flights_completed"] is True
    assert out["output_tag"] == "SIMULATION_OUTPUT"
    assert parquet_path.exists()
    assert summary_path.exists()
