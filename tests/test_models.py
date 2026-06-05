import numpy as np

from src.ingestion.log_simulator import generate_logs
from src.parsing.drain_parser import DrainParser
from src.features.feature_extractor import FeatureExtractor
from src.models import (
    StatisticalBaseline,
    IsolationForestDetector,
    LSTMSequenceDetector,
    optimize_threshold,
)


def _windows(cfg):
    logs, truth = generate_logs(cfg)
    parsed = DrainParser(cfg).parse_frame(logs)
    fx = FeatureExtractor(cfg)
    windows = fx.build_windows(parsed)
    matrix, _ = fx.feature_matrix(windows)
    return windows, matrix, fx, truth


def test_baseline_and_iforest_flag_incident(cfg):
    windows, matrix, _, _ = _windows(cfg)
    half = len(matrix) // 2

    base = StatisticalBaseline(cfg).fit(windows).score(windows)
    iforest = IsolationForestDetector(cfg).fit(matrix[:half]).score(matrix, windows)

    # The injected incident should trip at least one detector somewhere.
    assert base["baseline_anomaly"].any() or iforest["iforest_anomaly"].any()


def test_lstm_runs_any_backend(cfg):
    windows, matrix, fx, _ = _windows(cfg)
    half = len(matrix) // 2
    lstm = LSTMSequenceDetector(cfg)
    lstm.fit(fx.to_sequences(matrix[:half]))
    scores = lstm.score(fx.to_sequences(matrix), windows["window_start"])
    assert "lstm_score" in scores.columns
    assert lstm.backend in {"lstm", "fallback"}


def test_threshold_optimizer():
    scores = np.array([0.1, 0.2, 0.9, 0.95, 0.15])
    labels = np.array([0, 0, 1, 1, 0])
    res = optimize_threshold(scores, labels)
    assert res["threshold"] <= 0.9
    assert res["f1"] == 1.0
