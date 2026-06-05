"""Statistical baseline model (PySpark MLlib equivalent in pure Python).

Builds a rolling mean/std baseline of normal log volume and error rate, then
flags windows that deviate by more than ``z_threshold`` standard deviations.
This is the cheap first line of defence before the heavier ML models.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


class StatisticalBaseline:
    def __init__(self, cfg: dict):
        b = cfg["models"]["baseline"]
        self.z_threshold = b.get("z_threshold", 3.0)
        self.metrics = ["event_count", "error_rate"]
        self.stats_: dict[str, tuple[float, float]] = {}

    def fit(self, windows: pd.DataFrame) -> "StatisticalBaseline":
        # Fit on the calm first half — assumed representative of "normal".
        calm = windows.iloc[: max(1, len(windows) // 2)]
        for m in self.metrics:
            self.stats_[m] = (float(calm[m].mean()), float(calm[m].std() or 1.0))
        return self

    def score(self, windows: pd.DataFrame) -> pd.DataFrame:
        out = windows[["window_start"]].copy()
        zmax = np.zeros(len(windows))
        for m in self.metrics:
            mean, std = self.stats_[m]
            z = np.abs((windows[m].to_numpy() - mean) / (std or 1.0))
            out[f"z_{m}"] = z
            zmax = np.maximum(zmax, z)
        out["baseline_score"] = zmax
        out["baseline_anomaly"] = zmax > self.z_threshold
        return out
