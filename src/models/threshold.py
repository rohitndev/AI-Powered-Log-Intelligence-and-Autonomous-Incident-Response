"""Threshold optimiser for anomaly scores.

Picks an operating threshold that maximises the F1 score against labelled
windows when ground truth is available, otherwise falls back to a high
percentile of the score distribution. Used for weekly alert tuning to keep
false positives low.
"""
from __future__ import annotations

import numpy as np


def optimize_threshold(
    scores: np.ndarray, labels: np.ndarray | None = None, default_percentile: float = 95.0
) -> dict:
    scores = np.asarray(scores, dtype=float)
    if labels is None or labels.sum() == 0:
        thr = float(np.percentile(scores, default_percentile))
        return {"threshold": thr, "method": "percentile", "f1": None}

    labels = np.asarray(labels).astype(bool)
    candidates = np.unique(scores)
    best = {"threshold": float(candidates[-1]), "method": "f1", "f1": 0.0}
    for thr in candidates:
        pred = scores >= thr
        tp = int((pred & labels).sum())
        fp = int((pred & ~labels).sum())
        fn = int((~pred & labels).sum())
        if tp == 0:
            continue
        precision = tp / (tp + fp)
        recall = tp / (tp + fn)
        f1 = 2 * precision * recall / (precision + recall)
        if f1 > best["f1"]:
            best = {"threshold": float(thr), "method": "f1", "f1": round(f1, 4)}
    return best
