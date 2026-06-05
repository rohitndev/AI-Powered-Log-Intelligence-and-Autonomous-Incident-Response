#!/usr/bin/env python
"""Command-line entrypoint for the Log Intelligence platform.

Examples
--------
    python run.py                      # full pipeline on synthetic logs
    python run.py --config config/config.yaml
    python run.py --raw data/raw/hdfs.csv   # run on a real Loghub CSV
    python run.py --index-runbooks     # (re)build the runbook RAG index only
"""
from __future__ import annotations

import argparse

from src.common import console
from src.pipeline import run


def main() -> None:
    ap = argparse.ArgumentParser(description="AI-Powered Log Intelligence & "
                                             "Autonomous Incident Response")
    ap.add_argument("--config", default=None, help="Path to config YAML.")
    ap.add_argument("--raw", default=None, help="Path to a real log CSV "
                    "(columns: timestamp, source, level, message).")
    ap.add_argument("--index-runbooks", action="store_true",
                    help="Only (re)build the runbook RAG index, then exit.")
    args = ap.parse_args()

    if args.index_runbooks:
        from src.runbooks.index_runbooks import main as index_main
        index_main()
        return

    summary = run(config_path=args.config, raw_csv=args.raw)
    console.print("\n[ok]Pipeline complete.")
    console.print(
        f"[info]Detected {summary['anomalous_windows']} anomalous windows · "
        f"agent mode: {summary['agent_mode']} · "
        f"MTTD improvement: {summary['metrics']['mttd_improvement_pct']}%"
    )


if __name__ == "__main__":
    main()
