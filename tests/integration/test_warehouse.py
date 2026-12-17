import json
import sqlite3
from contextlib import closing

import pytest

from pipeline import ROOT, build, load_warehouse, publish
from src.data.loader import SOURCES, digest, source
from src.data.validation import SCHEMAS


def test_mismatch_keeps_old_output(tmp_path):
    (tmp_path / "manifest.json").write_bytes((ROOT / "data/manifest.json").read_bytes())
    source(tmp_path, "customers").write_text("bad")
    (tmp_path / "dashboard.html").write_text("old")
    with pytest.raises(ValueError, match="SHA-256"):
        build(tmp_path, tmp_path)
    assert (tmp_path / "dashboard.html").read_text() == "old"


def test_rollback(tmp_path):
    stage = tmp_path / "staging"
    stage.mkdir()
    (stage / "one").write_text("new")
    (tmp_path / "one").write_text("old")
    with pytest.raises(OSError):
        publish(stage, tmp_path, ["one", "absent"])
    assert (tmp_path / "one").read_text() == "old"


def test_aggregate_before_join_and_missing_day(tmp_path):
    a, b, c, d, e, f, g = [k * 32 for k in "abcdef0"]
    rows = {
        "orders": [
            f"{a},{b},delivered,2020-01-01 00:00:00,,,,2020-01-02 00:00:00",
            f"{f},{g},canceled,2020-01-02 00:00:00,,,,",
        ],
        "products": [f"{c},,,,,,,,"],
        "customers": [f"{b},{d},00001,city,SP", f"{g},{d},00001,city,RJ"],
        "sellers": [f"{e},00001,city,BA"],
        "order_items": [
            f"{a},{i},{c},{e},2020-01-02 00:00:00,{v},12.00" for i, v in [(1, 100), (2, 50)]
        ],
    }
    for name in SOURCES:
        source(tmp_path, name).write_text(
            ",".join(SCHEMAS[name].split()) + "\n" + "\n".join(rows[name])
        )
    (tmp_path / "manifest.json").write_text(
        json.dumps({"version": "test", "sha256": {k: digest(source(tmp_path, k)) for k in SOURCES}})
    )
    with closing(sqlite3.connect(":memory:")) as db:
        load_warehouse(db, tmp_path)
        assert db.execute("SELECT * FROM mart_monthly").fetchone() == (
            "2020-01",
            2,
            1,
            1,
            15000,
            0,
            0,
        )
        assert db.execute("SELECT * FROM mart_category").fetchone() == ("unknown", 2, 1, 15000)
        assert db.execute("SELECT state FROM mart_category_state_month").fetchone() == ("SP",)
