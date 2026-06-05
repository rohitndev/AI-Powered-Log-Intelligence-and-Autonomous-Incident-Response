"""JIRA client for auto-created incident tickets.

Creates a structured issue via the JIRA REST API when credentials are present;
otherwise writes the same ticket payload to ``data/output`` as JSON + Markdown
(mock mode) so the autonomous workflow is fully demonstrable offline.
"""
from __future__ import annotations

import json

import requests
from requests.auth import HTTPBasicAuth

from ..common import console, ensure_dir, env


class JiraClient:
    def __init__(self, cfg: dict):
        self.base_url = env("JIRA_BASE_URL")
        self.email = env("JIRA_EMAIL")
        self.token = env("JIRA_API_TOKEN")
        self.project_key = env("JIRA_PROJECT_KEY", "OPS")
        self.output_dir = ensure_dir(cfg["paths"]["output_dir"])
        self.live = all([self.base_url, self.email, self.token])

    def create_issue(self, ticket: dict) -> dict:
        if self.live:
            return self._create_remote(ticket)
        return self._create_local(ticket)

    def _create_remote(self, ticket: dict) -> dict:  # pragma: no cover - network
        url = f"{self.base_url.rstrip('/')}/rest/api/2/issue"
        payload = {
            "fields": {
                "project": {"key": self.project_key},
                "summary": ticket["summary"],
                "description": ticket["description"],
                "issuetype": {"name": "Incident"},
            }
        }
        try:
            resp = requests.post(
                url,
                json=payload,
                auth=HTTPBasicAuth(self.email, self.token),
                timeout=15,
            )
            resp.raise_for_status()
            key = resp.json().get("key")
            console.print(f"[ok]JIRA ticket created: {key}")
            return {"status": "created", "key": key}
        except Exception as exc:
            console.print(f"[warn]JIRA create failed ({exc}); writing local ticket.")
            return self._create_local(ticket)

    def _create_local(self, ticket: dict) -> dict:
        json_path = self.output_dir / "incident_ticket.json"
        md_path = self.output_dir / "incident_ticket.md"
        json_path.write_text(json.dumps(ticket, indent=2, default=str), encoding="utf-8")

        md = (
            f"# [{self.project_key}] {ticket['summary']}\n\n"
            f"**Severity:** {ticket.get('severity', 'N/A')}\n\n"
            f"{ticket['description']}\n"
        )
        md_path.write_text(md, encoding="utf-8")
        console.print(f"[warn]JIRA (mock) ticket written → {md_path}")
        return {"status": "mock", "key": f"{self.project_key}-LOCAL", "path": str(md_path)}
