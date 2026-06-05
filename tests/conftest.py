import pytest

from src.common import load_config


@pytest.fixture(scope="session")
def cfg():
    c = load_config()
    # Smaller, faster run for tests (still enough windows to form LSTM sequences).
    c["ingestion"]["total_minutes"] = 160
    c["models"]["lstm"]["epochs"] = 3
    return c
