"""Drain3 log template miner.

Drain3 is an unsupervised streaming log parser that turns unstructured log
messages into a small set of structured templates (e.g. ``Received request
GET /api/v1/orders status=<*> latency_ms=<*>``). It is the same family of
algorithm used in production at large-scale operators and is the backbone of
the "unstructured → structured" step in the pipeline.
"""
from __future__ import annotations

import pandas as pd
from drain3 import TemplateMiner
from drain3.template_miner_config import TemplateMinerConfig


class DrainParser:
    def __init__(self, cfg: dict):
        p = cfg["parsing"]
        config = TemplateMinerConfig()
        config.drain_sim_th = p.get("sim_threshold", 0.4)
        config.drain_depth = p.get("depth", 4)
        config.drain_max_children = p.get("max_children", 100)
        config.drain_max_clusters = p.get("max_clusters", 1024)
        config.profiling_enabled = False
        self.miner = TemplateMiner(config=config)

    def parse_message(self, message: str) -> dict:
        result = self.miner.add_log_message(message)
        return {
            "template_id": result["cluster_id"],
            "template": result["template_mined"],
        }

    def parse_frame(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add ``template_id`` and ``template`` columns to a log DataFrame."""
        ids, templates = [], []
        for msg in df["message"].astype(str):
            r = self.parse_message(msg)
            ids.append(r["template_id"])
            templates.append(r["template"])
        out = df.copy()
        out["template_id"] = ids
        out["template"] = templates
        return out

    def template_catalog(self) -> pd.DataFrame:
        """Return the mined templates with their occurrence counts."""
        rows = [
            {
                "template_id": c.cluster_id,
                "size": c.size,
                "template": c.get_template(),
            }
            for c in self.miner.drain.clusters
        ]
        return pd.DataFrame(rows).sort_values("size", ascending=False).reset_index(drop=True)
