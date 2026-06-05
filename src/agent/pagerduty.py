"""PagerDuty alerting for pre-failure warnings and incidents.

Sends Events API v2 alerts when a routing key is configured; otherwise records
the alert locally (mock mode) so the demo always shows the alerting step.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import requests

from ..common import console, ensure_dir, env


class PagerDutyClient:
    ENDPOINT = "https://events.pagerduty.com/v2/enqueue"

    def __init__(self, cfg: dict):
        self.routing_key = env("PAGERDUTY_ROUTING_KEY")
        self.output_dir = ensure_dir(cfg["paths"]["output_dir"])
        self.live = bool(self.routing_key)

    def trigger(self, summary: str, severity: str, source: str, details: dict) -> dict:
        payload = {
            "routing_key": self.routing_key,
            "event_action": "trigger",
            "payload": {
                "summary": summary,
                "severity": severity,
                "source": source,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "custom_details": details,
            },
        }
        if self.live:
            try:
                resp = requests.post(self.ENDPOINT, json=payload, timeout=10)
                resp.raise_for_status()
                console.print(f"[ok]PagerDuty alert sent: {summary}")
                return resp.json()
            except Exception as exc:  # pragma: no cover - network dependent
                console.print(f"[warn]PagerDuty send failed ({exc}); writing local alert.")

        path = self.output_dir / "pagerduty_alert.json"
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        console.print(f"[warn]PagerDuty (mock) alert written → {path}")
        return {"status": "mock", "path": str(path)}
