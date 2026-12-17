"""Immutable run inputs, append-only events and index."""

import csv
import hashlib
import json
import platform
import re
import sqlite3
import sys
from datetime import UTC, datetime
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import yaml

from src.data.loader import ROOT, digest
from src.utils.journal import record


def now():
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def write_json(path, obj):
    text = json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)
    with path.open("x", encoding="utf8") as file:
        file.write(text + "\n")


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def code_version(archive=None):
    files = sorted((ROOT / "src").rglob("*.py")) + [
        ROOT / name
        for name in (
            "requirements.txt",
            "pipeline.py",
            "warehouse.sql",
            "report.py",
            "src/utils/journal.html",
        )
    ]
    files += sorted((ROOT / "dashboard").glob("*.*"))
    hashes = {p.relative_to(ROOT).as_posix(): digest(p) for p in files}
    if archive:
        with ZipFile(archive, "x", ZIP_DEFLATED) as bundle:
            for name in hashes:
                bundle.write(ROOT / name, name)
            for p in sorted((ROOT / "configs").glob("*.yaml")):
                bundle.write(p, p.relative_to(ROOT).as_posix())
            bundle.write(ROOT / "data/manifest.json", "data/manifest.json")
    return fingerprint(hashes)


def environment():
    return {
        "python": platform.python_version(),
        "os": platform.platform(),
        "cpu": platform.processor(),
        "numpy": np.__version__,
        "PyYAML": yaml.__version__,
        "sqlite": sqlite3.sqlite_version,
        "device": "cpu",
        "command": ["python", "-m", "src.main", *sys.argv[1:]],
    }


def event(run, action, **details):
    record(
        "run",
        action,
        json.dumps(details, ensure_ascii=False, indent=2),
        "failed" if "failed" in action else "info",
        run.name,
    )
    with (run / "logs/events.jsonl").open("a", encoding="utf8") as file:
        file.write(json.dumps({"time": now(), "action": action, **details}, allow_nan=False) + "\n")


def index(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(row))
        if file.tell() == 0:
            writer.writeheader()
        writer.writerow(row)


def new_id(cfg):
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}_ridge_{cfg['seed']}_{uuid4().hex[:8]}"


def run_path(cfg, run_id):
    if not re.fullmatch("[A-Za-z0-9_-]{1,90}", run_id):
        raise ValueError("invalid run ID")
    return ROOT / cfg["runs_dir"] / run_id


def read_predictions(path):
    with path.open(encoding="utf8", newline="") as file:
        return [
            {k: v if k == "day" else float(v) for k, v in row.items()}
            for row in csv.DictReader(file)
        ]
