import pandas as pd

from src.agent.runbook_store import RunbookStore
from src.agent.incident_agent import IncidentAgent, default_change_history


def test_runbook_rag_retrieval(cfg):
    store = RunbookStore(cfg).build()
    hits = store.search("connection pool exhausted slow query orders", top_k=2)
    assert hits
    # The DB connection-pool runbook should be the top match.
    assert any("connection_pool" in h["runbook"] for h in hits)


def test_agent_builds_ticket(cfg):
    store = RunbookStore(cfg).build()
    agent = IncidentAgent(cfg, store)

    window = pd.Series(
        {
            "window_start": pd.Timestamp("2024-11-08T11:30:00Z"),
            "event_count": 220,
            "error_rate": 0.35,
            "warn_rate": 0.20,
        }
    )
    recent = pd.DataFrame({"event_count": [40, 45, 50, 60, 90, 150, 220]})
    result = agent.investigate(
        anomaly_window=window,
        recent_windows=recent,
        top_error_templates=["ERROR Database connection pool exhausted"],
        change_history=default_change_history(),
    )
    ticket = result["ticket"]
    assert ticket["summary"].startswith("[Auto]")
    assert ticket["severity"] == "High"
    assert ticket["resolution_steps"]
    assert "Resolution Plan" in ticket["description"]
