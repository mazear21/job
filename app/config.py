from __future__ import annotations

from pathlib import Path

import yaml


BASE_DIR = Path(__file__).resolve().parent.parent


def load_config() -> dict:
    cfg_path = BASE_DIR / "config.yaml"
    if not cfg_path.exists():
        raise FileNotFoundError("config.yaml not found. Copy config.example.yaml to config.yaml")
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    return cfg
