"""Isolation Forest for volume / rate anomaly detection.

Operates on the full per-window feature matrix (template-frequency vector +
rate features) to catch volume and rate anomalies against the learned normal
behaviour, complementing the sequence-aware LSTM.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import RobustScaler


class IsolationForestDetector:
    def __init__(self, cfg: dict):
        c = cfg["models"]["isolation_forest"]
        self.scaler = RobustScaler()
        self.model = IsolationForest(
            n_estimators=c.get("n_estimators", 200),
            contamination=c.get("contamination", 0.05),
            random_state=c.get("random_state", 42),
        )

    def fit(self, matrix: np.ndarray) -> "IsolationForestDetector":
        x = self.scaler.fit_transform(matrix)
        self.model.fit(x)
        return self

    def score(self, matrix: np.ndarray, windows: pd.DataFrame) -> pd.DataFrame:
        x = self.scaler.transform(matrix)
        # Higher score == more anomalous (invert sklearn's convention).
        raw = -self.model.score_samples(x)
        flags = self.model.predict(x) == -1
        out = windows[["window_start"]].copy()
        out["iforest_score"] = raw
        out["iforest_anomaly"] = flags
        return out
