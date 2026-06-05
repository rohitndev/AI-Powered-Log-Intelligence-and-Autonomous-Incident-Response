"""Compressed Parquet log archive with pluggable cloud back-ends.

Writes the structured (Drain3-parsed) logs and feature windows as Snappy
Parquet — the indexed, compressed archive layer. The destination is chosen by
``cloud.provider`` (or the ``CLOUD_PROVIDER`` env var):

* ``local`` — write under ``data/output`` (default; always works offline)
* ``aws``   — additionally upload to ``s3://$AWS_S3_BUCKET`` via boto3
* ``gcp``   — additionally upload to ``gs://$GCS_BUCKET`` via google-cloud-storage

If a cloud SDK or credentials are missing the platform logs a warning and keeps
the local copy, so the pipeline never breaks because of cloud configuration.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..common import console, ensure_dir, env


class ArchiveStore:
    def __init__(self, cfg: dict):
        self.provider = cfg.get("cloud", {}).get("provider", "local").lower()
        self.output_dir = ensure_dir(cfg["paths"]["output_dir"])

    def write(self, df: pd.DataFrame, name: str) -> dict:
        local_path = self.output_dir / f"{name}.parquet"
        try:
            df.to_parquet(local_path, index=False)
        except Exception:
            # pyarrow/fastparquet not available — fall back to CSV so we still archive.
            local_path = self.output_dir / f"{name}.csv"
            df.to_csv(local_path, index=False)
        result = {"provider": self.provider, "local_path": str(local_path), "uri": None}

        if self.provider == "aws":
            result["uri"] = self._upload_s3(local_path)
        elif self.provider == "gcp":
            result["uri"] = self._upload_gcs(local_path)

        msg = f"Archived '{name}' → {local_path}"
        if result["uri"]:
            msg += f"  (cloud: {result['uri']})"
        console.print(f"[ok]{msg}")
        return result

    # ── AWS S3 ───────────────────────────────────────────────────────
    def _upload_s3(self, path: Path) -> str | None:
        bucket = env("AWS_S3_BUCKET")
        if not bucket:
            console.print("[warn]AWS provider set but AWS_S3_BUCKET missing — local only.")
            return None
        try:
            import boto3

            key = f"log-intelligence/{path.name}"
            client = boto3.client("s3", region_name=env("AWS_REGION"))
            client.upload_file(str(path), bucket, key)
            return f"s3://{bucket}/{key}"
        except Exception as exc:  # pragma: no cover - network/creds dependent
            console.print(f"[warn]S3 upload failed ({exc}); kept local copy.")
            return None

    # ── Google Cloud Storage ─────────────────────────────────────────
    def _upload_gcs(self, path: Path) -> str | None:
        bucket_name = env("GCS_BUCKET")
        if not bucket_name:
            console.print("[warn]GCP provider set but GCS_BUCKET missing — local only.")
            return None
        try:
            from google.cloud import storage  # type: ignore

            client = storage.Client()
            blob = client.bucket(bucket_name).blob(f"log-intelligence/{path.name}")
            blob.upload_from_filename(str(path))
            return f"gs://{bucket_name}/log-intelligence/{path.name}"
        except Exception as exc:  # pragma: no cover - network/creds dependent
            console.print(f"[warn]GCS upload failed ({exc}); kept local copy.")
            return None
