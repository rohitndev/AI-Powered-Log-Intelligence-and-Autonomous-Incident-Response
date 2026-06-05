"""Turn parsed log events into per-window feature vectors.

For every fixed-width time window (default 5 minutes) we compute:

* volume / rate features  — total events, error rate, warn rate
* template-frequency vector — counts per Drain3 template (the "shape" of
  activity, used by both Isolation Forest and the LSTM)
* time-delta features      — mean / std inter-arrival time
* sequence matrix          — ordered windows fed to the LSTM as sequences
"""
from __future__ import annotations

import numpy as np
import pandas as pd


class FeatureExtractor:
    def __init__(self, cfg: dict):
        f = cfg["features"]
        self.window = f"{f['window_minutes']}min"
        self.sequence_length = f["sequence_length"]
        self.template_cols: list[int] = []

    def build_windows(self, parsed: pd.DataFrame) -> pd.DataFrame:
        df = parsed.sort_values("timestamp").set_index("timestamp")

        # Template frequency matrix per window.
        freq = (
            df.groupby([pd.Grouper(freq=self.window), "template_id"])
            .size()
            .unstack(fill_value=0)
        )
        self.template_cols = list(freq.columns)
        freq = freq.add_prefix("tpl_")

        # Volume / rate / time-delta features per window.
        def agg(group: pd.DataFrame) -> pd.Series:
            deltas = group.index.to_series().diff().dt.total_seconds().dropna()
            total = len(group)
            return pd.Series(
                {
                    "event_count": total,
                    "error_rate": (group["level"] == "ERROR").mean(),
                    "warn_rate": (group["level"] == "WARN").mean(),
                    "n_unique_templates": group["template_id"].nunique(),
                    "mean_interarrival_s": deltas.mean() if len(deltas) else 0.0,
                    "std_interarrival_s": deltas.std() if len(deltas) > 1 else 0.0,
                }
            )

        base = df.groupby(pd.Grouper(freq=self.window)).apply(agg, include_groups=False)
        features = base.join(freq, how="left").fillna(0.0)
        features.index.name = "window_start"
        return features.reset_index()

    def feature_matrix(self, windows: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
        cols = [c for c in windows.columns if c != "window_start"]
        return windows[cols].to_numpy(dtype=float), cols

    def to_sequences(self, matrix: np.ndarray) -> np.ndarray:
        """Sliding sequences of shape (n, sequence_length, n_features)."""
        n = self.sequence_length
        if len(matrix) <= n:
            return np.empty((0, n, matrix.shape[1]))
        return np.stack([matrix[i : i + n] for i in range(len(matrix) - n)])
