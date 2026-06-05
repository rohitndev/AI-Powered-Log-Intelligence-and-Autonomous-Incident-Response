"""Shared utilities: configuration loading, logging and small helpers."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.theme import Theme

# Load .env once at import time (no error if the file is absent).
load_dotenv()

# Make console output UTF-8 safe on legacy Windows code pages.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent

_theme = Theme(
    {
        "info": "cyan",
        "ok": "bold green",
        "warn": "yellow",
        "err": "bold red",
        "step": "bold magenta",
        "metric": "bold white",
    }
)
console = Console(theme=_theme, legacy_windows=False)


def load_config(path: str | os.PathLike | None = None) -> dict[str, Any]:
    """Read ``config/config.yaml`` and overlay environment overrides."""
    cfg_path = Path(path) if path else ROOT / "config" / "config.yaml"
    with open(cfg_path, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    # Environment overrides for the cloud provider (keeps secrets out of YAML).
    provider = os.getenv("CLOUD_PROVIDER")
    if provider:
        cfg.setdefault("cloud", {})["provider"] = provider.lower()
    return cfg


def resolve(path: str | os.PathLike) -> Path:
    """Resolve a (possibly relative) path against the project root."""
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def ensure_dir(path: str | os.PathLike) -> Path:
    """Create a directory (and parents) if needed, returning the Path."""
    p = resolve(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def env(key: str, default: str | None = None) -> str | None:
    value = os.getenv(key)
    return value if value not in (None, "") else default


def banner(title: str) -> None:
    console.rule(f"[step]{title}", style="magenta")
