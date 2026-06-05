from src.ingestion.log_simulator import generate_logs
from src.parsing.drain_parser import DrainParser
from src.features.feature_extractor import FeatureExtractor


def test_feature_windows_and_sequences(cfg):
    logs, _ = generate_logs(cfg)
    parsed = DrainParser(cfg).parse_frame(logs)
    fx = FeatureExtractor(cfg)
    windows = fx.build_windows(parsed)

    assert "event_count" in windows.columns
    assert "error_rate" in windows.columns
    assert len(windows) > fx.sequence_length

    matrix, cols = fx.feature_matrix(windows)
    assert matrix.shape[0] == len(windows)
    assert matrix.shape[1] == len(cols)

    seqs = fx.to_sequences(matrix)
    assert seqs.ndim == 3
    assert seqs.shape[1] == fx.sequence_length
