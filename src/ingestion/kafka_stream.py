"""Optional Kafka transport for the log stream.

In production Filebeat tails logs and publishes to Kafka topics per service;
PySpark Structured Streaming consumes them. This module provides a thin,
dependency-optional wrapper so the same generated events can be pushed
through Kafka when a broker is available (``ingestion.kafka.enabled: true``).
When ``kafka-python`` or the broker is missing the platform transparently
processes the in-memory DataFrame instead.
"""
from __future__ import annotations

import json

import pandas as pd

from ..common import console


def kafka_available() -> bool:
    try:
        import kafka  # noqa: F401
        return True
    except Exception:
        return False


def publish(df: pd.DataFrame, cfg: dict) -> bool:
    """Publish events to per-source Kafka topics. Returns True on success."""
    kafka_cfg = cfg["ingestion"].get("kafka", {})
    if not kafka_cfg.get("enabled") or not kafka_available():
        console.print("[warn]Kafka disabled/unavailable — using in-memory stream.")
        return False

    from kafka import KafkaProducer  # type: ignore

    producer = KafkaProducer(
        bootstrap_servers=kafka_cfg["bootstrap_servers"],
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    prefix = kafka_cfg.get("topic_prefix", "logs")
    for row in df.to_dict(orient="records"):
        row["timestamp"] = str(row["timestamp"])
        producer.send(f"{prefix}.{row['source']}", row)
    producer.flush()
    console.print(f"[ok]Published {len(df)} events to Kafka topics '{prefix}.*'")
    return True
