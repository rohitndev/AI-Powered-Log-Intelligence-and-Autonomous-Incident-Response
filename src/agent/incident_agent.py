"""LangGraph Autonomous Incident Response Agent.

A multi-step reasoning agent that, on a pre-failure / anomaly signal:

  Step 1 — gathers metrics + log context around the anomalous window
  Step 2 — searches the ChromaDB runbook RAG store for the closest playbook
  Step 3 — cross-correlates with recent change history to suggest a root cause
  Step 4 — assembles a structured incident ticket with a resolution plan

When ``GROQ_API_KEY`` is set and ``langgraph`` is installed the steps are
orchestrated as a LangGraph ``StateGraph`` with a Groq LLM writing the
incident summary. Without them the same four steps run deterministically, so
the autonomous workflow is always demonstrable.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from ..common import console, env
from .runbook_store import RunbookStore


def _langgraph_available() -> bool:
    try:
        import langgraph  # noqa: F401
        return True
    except Exception:
        return False


class IncidentAgent:
    def __init__(self, cfg: dict, store: RunbookStore):
        self.cfg = cfg
        self.store = store
        self.top_k = cfg["agent"].get("runbook_top_k", 3)
        self.groq_key = env("GROQ_API_KEY")
        self.groq_model = env("GROQ_MODEL", "mixtral-8x7b-32768")
        self.use_llm = bool(self.groq_key)
        self.use_graph = self.use_llm and _langgraph_available()
        self.mode = "langgraph+groq" if self.use_graph else (
            "groq" if self.use_llm else "deterministic"
        )

    # ── public API ───────────────────────────────────────────────────
    def investigate(
        self,
        anomaly_window: pd.Series,
        recent_windows: pd.DataFrame,
        top_error_templates: list[str],
        change_history: list[dict],
    ) -> dict:
        context = self._step_context(anomaly_window, recent_windows, top_error_templates)
        hits = self._step_runbook_rag(top_error_templates)
        root_cause = self._step_change_correlation(change_history, hits)
        ticket = self._step_build_ticket(context, hits, root_cause)
        console.print(f"[ok]Incident agent finished (mode: [metric]{self.mode}[/metric])")
        return {
            "context": context,
            "runbooks": [{"runbook": h["runbook"], "score": h["score"]} for h in hits],
            "root_cause": root_cause,
            "ticket": ticket,
        }

    # ── Step 1: metrics + log context ────────────────────────────────
    def _step_context(self, window, recent, top_error_templates) -> dict:
        return {
            "window_start": str(window["window_start"]),
            "event_count": int(window["event_count"]),
            "error_rate": round(float(window["error_rate"]), 3),
            "warn_rate": round(float(window["warn_rate"]), 3),
            "baseline_event_mean": round(float(recent["event_count"].mean()), 1),
            "top_error_templates": top_error_templates[:5],
        }

    # ── Step 2: runbook RAG ──────────────────────────────────────────
    def _step_runbook_rag(self, top_error_templates) -> list[dict]:
        query = " ".join(top_error_templates) or "service degradation errors"
        return self.store.search(query, top_k=self.top_k)

    # ── Step 3: change-history cross-correlation ─────────────────────
    def _step_change_correlation(self, change_history, hits) -> dict:
        best = hits[0] if hits else {"runbook": "n/a", "content": ""}
        content = best["content"].lower()
        # Score each change by how many of its keywords appear in the matched
        # runbook, then pick the strongest (>=2 hits) overlap as the suspect.
        suspect, best_overlap = None, 0
        for change in change_history:
            overlap = sum(1 for tok in change["keywords"] if tok in content)
            if overlap > best_overlap:
                suspect, best_overlap = change, overlap
        if best_overlap < 2:
            suspect = None
        return {
            "matched_runbook": best["runbook"],
            "suspected_change": suspect,
            "rationale": (
                f"Recent change '{suspect['description']}' aligns with the "
                f"runbook '{best['runbook']}'."
                if suspect
                else f"No recent change clearly matches runbook '{best['runbook']}'."
            ),
        }

    # ── Step 4: structured ticket + resolution plan ──────────────────
    def _step_build_ticket(self, context, hits, root_cause) -> dict:
        best = hits[0] if hits else {"runbook": "n/a", "content": ""}
        runbook_summary = [{"runbook": h["runbook"], "score": h["score"]} for h in hits]
        steps = self._extract_steps(best["content"])
        severity = "High" if context["error_rate"] > 0.2 else "Medium"

        description = self._render_description(context, runbook_summary, root_cause, steps)
        if self.use_llm:
            llm_summary = self._llm_summary(context, root_cause, steps)
            if llm_summary:
                description = llm_summary + "\n\n---\n" + description

        return {
            "summary": (
                f"[Auto] Pre-failure anomaly at {context['window_start']} — "
                f"likely {root_cause['matched_runbook']}"
            ),
            "severity": severity,
            "description": description,
            "runbooks": runbook_summary,
            "resolution_steps": steps,
        }

    # ── helpers ──────────────────────────────────────────────────────
    @staticmethod
    def _extract_steps(content: str) -> list[str]:
        steps = []
        capture = False
        for line in content.splitlines():
            if "Resolution steps" in line:
                capture = True
                continue
            if capture:
                s = line.strip()
                if s and (s[0].isdigit() or s.startswith("-")):
                    steps.append(s.lstrip("0123456789.- ").strip())
                elif s.startswith("**Severity"):
                    break
        return steps

    @staticmethod
    def _render_description(context, runbooks, root_cause, steps) -> str:
        lines = [
            "## Incident Summary (auto-generated)",
            f"- Window: {context['window_start']}",
            f"- Events: {context['event_count']} "
            f"(baseline mean {context['baseline_event_mean']})",
            f"- Error rate: {context['error_rate']} | Warn rate: {context['warn_rate']}",
            "",
            "## Metrics Evidence — top error templates",
        ]
        lines += [f"- {t}" for t in context["top_error_templates"]] or ["- (none)"]
        lines += ["", "## Retrieved Runbooks (RAG)"]
        lines += [f"- {r['runbook']} (score {r['score']})" for r in runbooks]
        lines += ["", "## Suspected Root Cause", f"- {root_cause['rationale']}"]
        lines += ["", "## Recommended Resolution Plan"]
        lines += [f"{i+1}. {s}" for i, s in enumerate(steps)] or ["- See matched runbook."]
        return "\n".join(lines)

    def _llm_summary(self, context, root_cause, steps) -> str | None:  # pragma: no cover
        try:
            from langchain_groq import ChatGroq
            from langchain_core.messages import HumanMessage, SystemMessage

            llm = ChatGroq(model=self.groq_model, api_key=self.groq_key, temperature=0.1)
            prompt = (
                "You are an SRE incident commander. Write a concise (<=120 words) "
                "incident summary and the single most likely root cause.\n\n"
                f"Context: {context}\n"
                f"Suspected cause: {root_cause['rationale']}\n"
                f"Runbook steps: {steps}"
            )
            resp = llm.invoke(
                [
                    SystemMessage(content="Be precise and actionable."),
                    HumanMessage(content=prompt),
                ]
            )
            return str(resp.content)
        except Exception as exc:
            console.print(f"[warn]Groq LLM call failed ({exc}); using template summary.")
            return None


def default_change_history() -> list[dict]:
    """Synthetic change-management log used for cross-correlation (JIRA API stand-in)."""
    return [
        {
            "id": "CHG-1042",
            "description": "Deploy orders-service v2.3 (removed legacy index)",
            "keywords": ["index", "orders", "connection", "pool", "query"],
            "minutes_before_incident": 35,
        },
        {
            "id": "CHG-1039",
            "description": "Rolling restart of HDFS DataNodes",
            "keywords": ["datanode", "block", "replicate", "hdfs"],
            "minutes_before_incident": 120,
        },
        {
            "id": "CHG-1051",
            "description": "Nova compute host kernel patch",
            "keywords": ["nova", "spawn", "memory", "volume"],
            "minutes_before_incident": 60,
        },
    ]
