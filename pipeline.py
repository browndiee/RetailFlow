"""Build and reconcile the local Olist warehouse with the Python standard library."""

import csv
import json
import shutil
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from report import dashboard
from src.data.loader import ROOT, SOURCES, digest, records, verify
from src.data.validation import SCHEMAS, cents, positive_id

MARTS = (
    "mart_monthly",
    "mart_category",
    "mart_daily",
    "mart_state_month",
    "mart_category_state_month",
)


def ingest(db, folder, name):
    names = SCHEMAS[name].split()
    columns = ",".join(f'"{n}" TEXT' for n in names)
    db.execute(f"CREATE TABLE raw_{name} ({columns})")
    missing = Counter()
    result = db.executemany(
        f"INSERT INTO raw_{name} VALUES ({','.join('?' for _ in names)})",
        records(folder, name, missing),
    )
    return {"rows": result.rowcount, "missing": dict(missing)}


def validate(db):
    checks = {
        "foreign keys": "PRAGMA foreign_key_check",
        "delivered items": "SELECT 1 FROM fact_orders WHERE status='delivered' AND items=0 LIMIT 1",
        "order count": """SELECT 1 WHERE (SELECT count(*) FROM raw_orders) !=
                         (SELECT sum(orders) FROM mart_monthly) OR (SELECT count(*) FROM raw_orders)
                         != (SELECT sum(orders) FROM mart_daily)""",
        "sales": """SELECT 1 WHERE (SELECT sum(sales_cents) FROM mart_monthly)
                    IS NOT (SELECT coalesce(sum(sales_cents),0) FROM mart_category)""",
        "state and month sales": """SELECT 1 FROM mart_state_month LEFT JOIN
            (SELECT month,state,sum(sales_cents) amount FROM mart_category_state_month GROUP BY month,state)
            USING(month,state) WHERE sales_cents != coalesce(amount,0) LIMIT 1""",
        "delivery counts": """SELECT 1 FROM mart_state_month WHERE late>measured OR measured>delivered
                            OR delivered+canceled>orders LIMIT 1""",
        "item count": """SELECT 1 WHERE (SELECT count(*) FROM raw_order_items)
                         != (SELECT sum(items) FROM fact_orders)""",
        "delivered units": """SELECT 1 WHERE
           (SELECT coalesce(sum(items),0) FROM fact_orders WHERE status='delivered')
           != (SELECT coalesce(sum(units),0) FROM mart_category)""",
    }
    for label, query in checks.items():
        if db.execute(query).fetchone():
            raise ValueError(f"Failed check: {label}")
    return list(checks)


def load_warehouse(db, folder):
    snapshot = verify(folder)
    db.execute("PRAGMA foreign_keys=ON")
    db.create_function("cents", 1, cents)
    db.create_function("positive_id", 1, positive_id)
    sources = {name: ingest(db, folder, name) for name in SOURCES}
    db.commit()
    sql = ROOT / "warehouse.sql"
    db.executescript("BEGIN;\n" + sql.read_text(encoding="utf8"))
    checks = validate(db)
    db.commit()
    totals = db.execute("""SELECT sum(orders),sum(delivered),sum(sales_cents),
                         sum(delivered-measured),sum(late) FROM mart_monthly""").fetchone()
    return {
        "snapshot": snapshot,
        "sql_sha256": digest(sql),
        "sources": sources,
        "checks": checks,
        "facts": dict(
            zip(["orders", "delivered", "sales_cents", "missing_delivery_dates", "late"], totals)
        ),
        "carrier_before_purchase": db.execute("""SELECT count(*) FROM raw_orders
            WHERE date(order_delivered_carrier_date) < date(order_purchase_timestamp)""").fetchone()[
            0
        ],
        "marts": {name: db.execute(f"SELECT count(*) FROM {name}").fetchone()[0] for name in MARTS},
    }


def publish(stage, out, names):
    """Prepare replacements together. Roll back earlier files if a later one is locked."""
    previous = stage / "previous"
    previous.mkdir()
    published = []
    try:
        for name in names:
            target = out / name
            if target.exists():
                shutil.copyfile(target, previous / name)
            (stage / name).replace(target)
            published.append(name)
    except OSError:
        for name in reversed(published):
            if (previous / name).exists():
                (previous / name).replace(out / name)
            else:
                (out / name).unlink()
        raise


def build(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out, prefix="build-") as tmp:
        stage = Path(tmp)
        with closing(sqlite3.connect(stage / "retail.sqlite")) as db:
            quality = load_warehouse(db, folder)
            for name in MARTS:
                order = "1,2,3" if name == "mart_category_state_month" else "1,2"
                result = db.execute(f"SELECT * FROM {name} ORDER BY {order}")
                with (stage / f"{name}.csv").open("w", newline="", encoding="utf-8-sig") as file:
                    writer = csv.writer(file)
                    writer.writerow([col[0] for col in result.description])
                    writer.writerows(result)
            (stage / "dashboard.html").write_text(dashboard(db), encoding="utf8")
        (stage / "quality.json").write_text(json.dumps(quality, indent=2), encoding="utf8")
        publish(
            stage,
            out,
            ["retail.sqlite", *(f"{name}.csv" for name in MARTS), "quality.json", "dashboard.html"],
        )
    print(
        "OK",
        quality["facts"]["orders"],
        "orders,",
        len(quality["checks"]),
        "checks,",
        out / "dashboard.html",
    )
    return quality


if __name__ == "__main__":
    from src.utils.journal import observed

    observed(
        "python pipeline.py",
        lambda: build(ROOT / "data", ROOT / "output"),
        lambda data: json.dumps(
            {"facts": data["facts"], "marts": data["marts"], "checks": data["checks"]}
        ),
    )
