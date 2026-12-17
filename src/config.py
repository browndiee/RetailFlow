"""Flat, typed settings. Reject accidental overrides and paths outside the project."""

from datetime import date, timedelta
from math import isfinite
from pathlib import Path

import yaml

from src.data.loader import ROOT

GROUPS = {
    "base": {
        "seed": int,
        "device": str,
        "data_dir": str,
        "processed_dir": str,
        "runs_dir": str,
        "registry": str,
    },
    "data": dict.fromkeys(("start", "validation_start", "test_start", "end"), str),
    "model": {"model": str, "alpha": float, "history": int},
    "train": {
        "quick": bool,
        "quick_train_days": int,
        "quick_validation_days": int,
        "metric": str,
        "min_improvement": float,
    },
}
TYPES = {key: kind for group in GROUPS.values() for key, kind in group.items()}


def read_yaml(path):
    value = yaml.safe_load(path.read_text(encoding="utf8"))
    if type(value) is not dict:
        raise ValueError(f"expected a YAML mapping in {path.name}")
    return value


def validate_config(cfg):
    if cfg.keys() != TYPES.keys():
        raise ValueError(f"unknown or missing settings: {cfg.keys() ^ TYPES.keys()}")
    for key, kind in TYPES.items():
        if type(cfg[key]) is not kind:
            raise ValueError(f"{key} must be {kind.__name__}")
    for key, allowed in {"model": "ridge", "device": "cpu", "metric": "mae", "history": 28}.items():
        if cfg[key] != allowed:
            raise ValueError(f"{key} must be {allowed}")
    for key in ("data_dir", "processed_dir", "runs_dir", "registry"):
        path = Path(cfg[key])
        if (
            path.is_absolute()
            or path.anchor
            or ".." in path.parts
            or not path.parts
            or not (ROOT / path).resolve().is_relative_to(ROOT)
        ):
            raise ValueError(f"invalid project path: {key}")
    if Path(cfg["registry"]).parts[0] != "experiments" or Path(cfg["registry"]).suffix != ".csv":
        raise ValueError("registry must be a CSV in experiments/")
    if not 0 <= cfg["seed"] < 2**32 or not isfinite(cfg["alpha"]) or cfg["alpha"] <= 0:
        raise ValueError("invalid seed or alpha")
    if not 0 < cfg["min_improvement"] < 1:
        raise ValueError("min_improvement must be between zero and one")
    dates = [date.fromisoformat(cfg[key]) for key in GROUPS["data"]]
    if any(d.isoformat() != cfg[k] for k, d in zip(GROUPS["data"], dates)):
        raise ValueError("expected ISO calendar dates")
    start, val, test, end = dates
    if not start + timedelta(days=cfg["history"]) < val < test <= end:
        raise ValueError("invalid split dates")
    if cfg["quick_train_days"] < 1 or cfg["quick_validation_days"] < 1:
        raise ValueError("quick windows must be positive")
    return cfg


def load_config(experiment=None, **overrides):
    cfg = {}
    for name, spec in GROUPS.items():
        group = read_yaml(ROOT / "configs" / f"{name}.yaml")
        if group.keys() != spec.keys():
            raise ValueError(f"incorrect {name}.yaml keys: {group.keys() ^ spec.keys()}")
        cfg.update(group)
    if experiment:
        cfg.update(read_yaml(experiment))
    cfg.update({k: v for k, v in overrides.items() if v is not None})
    return validate_config(cfg)
