"""Standalone runbook indexing pipeline.

Run on commit (or via the Airflow ``rag_update`` task) to (re)index the
runbook / post-mortem corpus into the vector store.

    python -m src.runbooks.index_runbooks
"""
from __future__ import annotations

from ..agent.runbook_store import RunbookStore
from ..common import banner, console, load_config


def main() -> None:
    banner("Runbook RAG Indexing")
    cfg = load_config()
    store = RunbookStore(cfg).build()
    console.print(f"[ok]Runbook index ready ({len(store.docs)} documents).")


if __name__ == "__main__":
    main()
