"""Airflow DAG: weekly LSTM retrain + runbook re-index.

Retrains the LSTM sequence model on the latest log sequences and re-indexes
the runbook RAG store so newly added runbooks/post-mortems are searchable.
Reference DAG — import into an Airflow deployment.
"""
from __future__ import annotations

from datetime import datetime, timedelta

try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator
except Exception:
    DAG = None
    PythonOperator = None


def retrain_lstm():
    from src.common import load_config
    from src.ingestion.log_simulator import generate_logs
    from src.parsing.drain_parser import DrainParser
    from src.features.feature_extractor import FeatureExtractor
    from src.models import LSTMSequenceDetector

    cfg = load_config()
    logs, _ = generate_logs(cfg)
    parsed = DrainParser(cfg).parse_frame(logs)
    fx = FeatureExtractor(cfg)
    windows = fx.build_windows(parsed)
    matrix, _ = fx.feature_matrix(windows)
    LSTMSequenceDetector(cfg).fit(fx.to_sequences(matrix))
    print("LSTM retrained.")


def reindex_runbooks():
    from src.common import load_config
    from src.agent.runbook_store import RunbookStore

    RunbookStore(load_config()).build()
    print("Runbook RAG re-indexed.")


if DAG is not None:
    default_args = {"owner": "mlops", "retries": 1, "retry_delay": timedelta(minutes=10)}
    with DAG(
        dag_id="log_intelligence_weekly_retrain",
        description="Weekly LSTM retrain and runbook RAG re-index",
        schedule="@weekly",
        start_date=datetime(2024, 11, 1),
        catchup=False,
        default_args=default_args,
        tags=["lstm", "mlops", "rag"],
    ) as dag:
        t1 = PythonOperator(task_id="retrain_lstm", python_callable=retrain_lstm)
        t2 = PythonOperator(task_id="reindex_runbooks", python_callable=reindex_runbooks)
        t1 >> t2
