"""Synthetic multi-source log generator with realistic pre-failure drift.

The Loghub HDFS / BGL / OpenStack public datasets share the same shape:
a timestamp, a source component and a free-text message. This simulator
produces that shape and — when enabled — injects a degradation that begins
~30 minutes before a simulated outage, exactly the signal the LSTM and
Isolation Forest models are meant to surface ahead of time.

Real datasets (logpai/loghub) can be dropped into ``data/raw`` and loaded
with :func:`load_raw_logs`; the synthetic generator keeps the project
runnable end-to-end with no external download.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

# Healthy message templates per source (the "normal" behaviour baseline).
NORMAL_TEMPLATES = {
    "app_server": [
        "Received request GET /api/v1/orders status=200 latency_ms={n}",
        "Received request POST /api/v1/checkout status=200 latency_ms={n}",
        "User session {id} authenticated successfully",
        "Cache hit for key product:{id}",
        "Background job {id} completed in {n} ms",
    ],
    "hdfs": [
        "BLOCK* NameSystem.allocateBlock blk_{id}",
        "Receiving block blk_{id} src=/10.0.0.{n} dest=/10.0.0.{n}",
        "PacketResponder {n} for block blk_{id} terminating",
        "BLOCK* ask 10.0.0.{n} to replicate blk_{id}",
    ],
    "openstack": [
        "nova.compute.manager instance {id} VM Started spawning",
        "nova.osapi_compute.wsgi.server {n} GET /v2/servers status: 200 len: {n}",
        "neutron.agent.l3.agent Finished a router update for {id}",
        "cinder.volume.manager volume {id} attach completed",
    ],
    "bgl": [
        "RAS KERNEL INFO generating core.{n}",
        "RAS KERNEL INFO {n} ddr errors detected and corrected",
        "RAS KERNEL INFO instruction cache parity error corrected",
        "CMCS reporting node {n} healthy heartbeat",
    ],
}

# Degradation / failure templates that appear as the incident develops.
PRE_FAILURE_TEMPLATES = {
    "app_server": [
        "Received request GET /api/v1/orders status=200 latency_ms={big}",
        "Slow query detected on orders table duration_ms={big}",
        "Connection pool usage high active={n}/50",
    ],
    "hdfs": [
        "Slow BlockReceiver write to disk took {big} ms blk_{id}",
        "WARN DataNode heartbeat delayed by {big} ms",
    ],
    "openstack": [
        "WARNING nova.compute.resource_tracker host memory pressure high",
        "nova.osapi_compute.wsgi.server {n} GET /v2/servers status: 200 len: {big}",
    ],
    "bgl": [
        "RAS KERNEL WARN {n} L3 ECC errors accumulating",
        "RAS KERNEL WARN torus link retraining attempt {n}",
    ],
}

FAILURE_TEMPLATES = {
    "app_server": [
        "Received request GET /api/v1/orders status=500 latency_ms={big}",
        "ERROR Unhandled exception: connection reset by peer",
        "ERROR Database connection pool exhausted",
    ],
    "hdfs": [
        "ERROR DataNode blk_{id} java.io.IOException: Connection refused",
        "FATAL NameSystem failed to replicate blk_{id} under-replicated",
    ],
    "openstack": [
        "ERROR nova.compute.manager instance {id} failed to spawn: TimeoutError",
        "ERROR cinder.volume.manager volume {id} attach failed",
    ],
    "bgl": [
        "RAS KERNEL FATAL machine check interrupt node {n} unrecoverable",
        "RAS KERNEL FATAL kernel panic - not syncing",
    ],
}

# Healthy traffic is overwhelmingly INFO with only occasional WARN/ERROR.
NORMAL_LEVELS = (["INFO"] * 94) + (["WARN"] * 5) + (["ERROR"] * 1)


@dataclass
class LogEvent:
    timestamp: str
    source: str
    level: str
    message: str


@dataclass
class IncidentTruth:
    """Ground truth about the injected incident (used for evaluation)."""
    injected: bool
    pre_failure_start: str | None
    outage_start: str | None


class LogSimulator:
    def __init__(self, cfg: dict):
        ing = cfg["ingestion"]
        self.sources = ing["sources"]
        self.total_minutes = ing["total_minutes"]
        self.epm = ing["events_per_minute"]
        self.inject = ing["inject_incident"]
        self.incident_start = ing["incident_start_minute"]
        self.pre_failure = ing["pre_failure_minutes"]
        self.rng = random.Random(ing.get("seed", 42))
        # The incident is concentrated on one subsystem so the root cause is
        # coherent (mirrors the connection-pool post-mortem in the runbook corpus).
        self.incident_source = (
            "app_server" if "app_server" in self.sources else self.sources[0]
        )

    def _fmt(self, tmpl: str) -> str:
        return tmpl.format(
            n=self.rng.randint(1, 250),
            id=f"{self.rng.randint(10**9, 10**10):d}",
            big=self.rng.randint(1500, 9000),
        )

    def _phase(self, minute: int) -> str:
        if not self.inject:
            return "normal"
        if minute >= self.incident_start:
            return "failure"
        if minute >= self.incident_start - self.pre_failure:
            return "pre_failure"
        return "normal"

    def generate(self) -> tuple[pd.DataFrame, IncidentTruth]:
        start = datetime(2024, 11, 8, 9, 0, 0, tzinfo=timezone.utc)
        events: list[LogEvent] = []

        for minute in range(self.total_minutes):
            phase = self._phase(minute)
            # Volume spikes as the system degrades — a classic rate anomaly.
            scale = {"normal": 1.0, "pre_failure": 1.4, "failure": 2.2}[phase]
            # Natural Gaussian noise around the nominal rate (realistic baseline).
            n_events = max(1, int(self.rng.gauss(self.epm * scale, self.epm * 0.08)))

            for _ in range(n_events):
                source = self.rng.choice(self.sources)
                ts = start + timedelta(minutes=minute, seconds=self.rng.uniform(0, 60))

                # Degradation is concentrated on the incident source; the rest
                # of the fleet keeps behaving normally.
                degrading = source == self.incident_source
                if phase == "failure" and degrading and self.rng.random() < 0.55:
                    tmpl = self.rng.choice(FAILURE_TEMPLATES[source])
                    level = "ERROR"
                elif phase == "pre_failure" and degrading and self.rng.random() < 0.40:
                    tmpl = self.rng.choice(PRE_FAILURE_TEMPLATES[source])
                    level = "WARN"
                else:
                    tmpl = self.rng.choice(NORMAL_TEMPLATES[source])
                    level = self.rng.choice(NORMAL_LEVELS)

                events.append(
                    LogEvent(ts.isoformat(), source, level, self._fmt(tmpl))
                )

        events.sort(key=lambda e: e.timestamp)
        df = pd.DataFrame([asdict(e) for e in events])
        df["timestamp"] = pd.to_datetime(df["timestamp"])

        truth = IncidentTruth(
            injected=self.inject,
            pre_failure_start=(
                (start + timedelta(minutes=self.incident_start - self.pre_failure)).isoformat()
                if self.inject else None
            ),
            outage_start=(
                (start + timedelta(minutes=self.incident_start)).isoformat()
                if self.inject else None
            ),
        )
        return df, truth


def generate_logs(cfg: dict) -> tuple[pd.DataFrame, IncidentTruth]:
    return LogSimulator(cfg).generate()


def load_raw_logs(path: str | Path) -> pd.DataFrame:
    """Load a real Loghub-style CSV (columns: timestamp, source, level, message)."""
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df
