"""Safe artifact resolution and result retrieval service."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from aeroops_api.config import APISettings
from aeroops_api.models.database import ResultRow


class UnsafeArtifactPathError(PermissionError):
    """Raised if an artifact path escapes the configured artifact root."""


class ResultService:
    def __init__(self, settings: APISettings) -> None:
        self.artifact_root = settings.artifact_dir.resolve()

    def _safe_resolve(self, relative_dir: str, filename: str) -> Path:
        candidate = (self.artifact_root / relative_dir / filename).resolve()
        if not candidate.is_relative_to(self.artifact_root):
            raise UnsafeArtifactPathError("Artifact path outside configured root.")
        return candidate

    def build_result_payload(
        self,
        row: ResultRow,
        *,
        include_replications: bool = False,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "result_id": row.result_id,
            "result_type": row.result_type,
            "owner_id": row.owner_id,
            "output_tag": row.output_tag,
            "summary": row.summary_json,
            "artifact_files": row.artifact_files,
            "created_at": row.created_at,
        }
        if include_replications and "replications_parquet" in row.artifact_files:
            pq_path = self._safe_resolve(
                row.artifact_dir, row.artifact_files["replications_parquet"]
            )
            if pq_path.exists():
                df = pd.read_parquet(pq_path)
                payload["replications"] = df.to_dict(orient="records")
        return payload
