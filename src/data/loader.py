"""Verify the original snapshot and stream its records without changing it."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from .validation import SCHEMAS, validate_row

ROOT = Path(__file__).resolve().parents[2]
SOURCES = tuple(SCHEMAS)


def digest(path):
    with path.open("rb") as file:
        sha = hashlib.sha256()
        for block in iter(lambda: file.read(1024 * 1024), b""):
            sha.update(block)
        return sha.hexdigest()


def source(folder, name):
    return folder / f"olist_{name}_dataset.csv"


def verify(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    if set(manifest["sha256"]) != set(SOURCES) or not manifest["version"]:
        raise ValueError("invalid snapshot manifest")
    for name in SOURCES:
        if digest(source(folder, name)) != manifest["sha256"][name]:
            raise ValueError(f"{name}: SHA-256 mismatch")
    return manifest


def records(folder, name, missing=None):
    path = source(folder, name)
    keys = SCHEMAS[name].split()
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file, strict=True)
        if next(rows, None) != keys:
            raise ValueError(f"{path.name}: unexpected CSV schema, expected {keys}")
        count = 0
        for row in rows:
            try:
                if len(row) != len(keys):
                    raise ValueError(f"expected {len(keys)} columns")
                validate_row(name, row)
            except ValueError as error:
                raise ValueError(f"{path.name}:{rows.line_num}: {error}") from error
            if missing is not None:
                for key, value in zip(keys, row):
                    if not value.strip():
                        missing[key] += 1
            count += 1
            yield row
        if not count:
            raise ValueError(f"{path.name}: no data")


def daily_orders(folder):
    counts = Counter()
    seen = set()
    for row in records(folder, "orders"):
        if row[0] in seen:
            raise ValueError("orders: duplicate order_id")
        seen.add(row[0])
        counts[row[3][:10]] += 1
    return counts
