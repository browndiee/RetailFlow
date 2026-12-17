"""Inspect portable Power Query data and PBIR wiring without a Power BI installation."""

import base64
import itertools
import json
import math
import sqlite3
import zlib
from contextlib import closing

import pytest

from src.data.loader import ROOT
from src.utils.evidence import read_json

FOLDER = ROOT / "powerbi"
REPORT = FOLDER / "RetailFlow.Report/definition"
MODEL = read_json(FOLDER / "RetailFlow.SemanticModel/model.bim")["model"]


def embedded(table):
    expression = table["partitions"][0]["source"]["expression"]
    line = next(s for s in expression if "Text.Combine" in s)
    parts = json.loads(line.split("Text.Combine(")[1].split(")")[0])
    data = base64.b64decode("".join(parts))
    return json.loads(zlib.decompress(data, -15))


def test_portable_data():
    tables = {t["name"]: embedded(t) for t in MODEL["tables"]}
    assert len(tables) == 5
    assert len(tables["Sales"]) == 565
    assert len(tables["Categories"]) == 11672
    assert len(tables["Months"]) == 25 and len(tables["States"]) == 27
    assert sum(r[2] for r in tables["Sales"]) == 99441
    for t in ("Sales", "Categories"):
        assert sum(r[5] for r in tables[t]) == 1322149811
        assert all([r[0]] in tables["Months"] and [r[1]] in tables["States"] for r in tables[t])
    march = [r[2:] for r in tables["Sales"] if r[:2] == ["2018-03", "SP"]]
    assert march == [[3037, 19, 2971, 37703434, 2971, 280]]
    data = tables["Forecast"]
    assert len(data) == 61 and len({r[0] for r in data}) == 61
    assert sum(abs(r[3] - r[5]) for r in data) / len(data) == pytest.approx(26.69369451686)
    assert sum(abs(r[3] - r[4]) for r in data) / len(data) == pytest.approx(46.45901639344)
    assert all(math.isfinite(n) for row in data for n in row[3:])
    assert len(MODEL["relationships"]) == 4


def test_wiring_and_layout():
    report = FOLDER / read_json(FOLDER / "RetailFlow.pbip")["artifacts"][0]["report"]["path"]
    relative = read_json(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
    assert (report / relative / "model.bim").is_file()
    roles = {
        (t["name"], kind, field["name"])
        for t in MODEL["tables"]
        for kind, key in (("Column", "columns"), ("Measure", "measures"))
        for field in t[key]
        if not field.get("isHidden")
    }
    page_ids = read_json(REPORT / "pages/pages.json")["pageOrder"]
    assert len(set(page_ids)) == 4
    for page_id in page_ids:
        path = REPORT / "pages" / page_id
        page = read_json(path / "page.json")
        assert page["name"] == page_id
        boxes = []
        for file in path.glob("visuals/*/visual.json"):
            item = read_json(file)
            assert item["name"] == file.parent.name
            box = item["position"]
            x, y = box["x"], box["y"]
            right, bottom = x + box["width"], y + box["height"]
            assert 0 <= x < right <= page["width"] and 0 <= y < bottom <= page["height"]
            boxes.append((x, y, right, bottom))
            query = item["visual"].get("query", {})
            for role in query.get("queryState", {}).values():
                for col in role["projections"]:
                    kind, expr = next(iter(col["field"].items()))
                    table = expr["Expression"]["SourceRef"]["Entity"]
                    assert (table, kind, expr["Property"]) in roles
        assert len(boxes) == 10
        for a, b in itertools.combinations(boxes, 2):
            assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]


def test_against_sql_when_built(tmp_path):
    from pipeline import load_warehouse

    path = ROOT / "output/retail.sqlite"
    uri = path.as_uri() + "?mode=ro" if path.exists() else ":memory:"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        if not path.exists():
            load_warehouse(db, ROOT / "data")
        for name, mart in [
            ("Sales", "mart_state_month"),
            ("Categories", "mart_category_state_month"),
        ]:
            rows = embedded(next(t for t in MODEL["tables"] if t["name"] == name))
            assert rows == [list(row) for row in db.execute(f"SELECT * FROM {mart} ORDER BY 1,2,3")]
