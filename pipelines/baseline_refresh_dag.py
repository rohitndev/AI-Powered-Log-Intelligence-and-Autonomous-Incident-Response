"""Airflow DAG: daily baseline refresh.

Recomputes the statistical + Isolation Forest baselines on the most recent
window of logs so "normal" tracks natural drift in traffic patterns.
Reference DAG — import into an Airflow deployment; not required to run the
core pipeline locally.
"""
from __future__ import annotations

from datetime import datetime, timedelta

try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator
except Exception:  # Airflow is optional for local use.
    DAG = None
    PythonOperator = None


def refresh_baselines():
    from src.common import load_config
    from src.ingestion.log_simulator import generate_logs
    from src.parsing.drain_parser import DrainParser
    from src.features.feature_extractor import FeatureExtractor
    from src.models import StatisticalBaseline, IsolationForestDetector

    cfg = load_config()
    logs, _ = generate_logs(cfg)
    parsed = DrainParser(cfg).parse_frame(logs)
    windows = FeatureExtractor(cfg).build_windows(parsed)
    matrix, _ = FeatureExtractor(cfg).feature_matrix(windows)
    StatisticalBaseline(cfg).fit(windows)
    IsolationForestDetector(cfg).fit(matrix)
    print("Baselines refreshed.")


if DAG is not None:
    default_args = {"owner": "sre", "retries": 1, "retry_delay": timedelta(minutes=5)}
    with DAG(
        dag_id="log_intelligence_baseline_refresh",
        description="Daily statistical + Isolation Forest baseline refresh",
        schedule="@daily",
        start_date=datetime(2024, 11, 1),
        catchup=False,
        default_args=default_args,
        tags=["log-analytics", "anomaly-detection", "mlops"],
    ) as dag:
        PythonOperator(task_id="refresh_baselines", python_callable=refresh_baselines)
