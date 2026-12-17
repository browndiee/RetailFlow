"""Build a portable Import model from reconciled aggregates, without identifiers."""

import base64
import json
import re
import sqlite3
import uuid
import zlib
from contextlib import closing

from src.data.loader import ROOT
from src.utils.evidence import read_json, read_predictions

COUNT = "#,0"
AMOUNT = "#,0.00"
PERCENT = "0.00%"
COLUMNS = {
    "Months": {"Tháng": "string"},
    "States": {"Bang": "string"},
    "Sales": {
        "Tháng": "string",
        "Bang": "string",
        "orders": "int64",
        "canceled": "int64",
        "delivered": "int64",
        "sales_cents": "int64",
        "measured": "int64",
        "late": "int64",
    },
    "Categories": {
        "Tháng": "string",
        "Bang": "string",
        "Danh mục": "string",
        "units": "int64",
        "orders": "int64",
        "sales_cents": "int64",
    },
    "Forecast": {
        "Ngày": "string",
        "Tháng dự báo": "string",
        "Nhóm ngày": "string",
        "orders": "int64",
        "baseline": "double",
        "ridge": "double",
    },
}
MEASURES = {
    "Sales": {
        "Tổng đơn": ("SUM('Sales'[orders])", COUNT),
        "Đã giao": ("SUM('Sales'[delivered])", COUNT),
        "Đã hủy": ("SUM('Sales'[canceled])", COUNT),
        "Doanh số": ("DIVIDE(SUM('Sales'[sales_cents]), 100)", AMOUNT),
        "Giá trị đơn TB": ("DIVIDE([Doanh số], [Đã giao])", AMOUNT),
        "Đủ ngày": ("SUM('Sales'[measured])", COUNT),
        "Giao trễ": ("SUM('Sales'[late])", COUNT),
        "Tỷ lệ trễ": ("DIVIDE([Giao trễ], [Đủ ngày])", PERCENT),
        "Thiếu ngày": ("[Đã giao] - [Đủ ngày]", COUNT),
        "Tỷ lệ hủy": ("DIVIDE([Đã hủy], [Tổng đơn])", PERCENT),
    },
    "Categories": {
        "Doanh số nhóm": ("DIVIDE(SUM('Categories'[sales_cents]), 100)", AMOUNT),
        "Sản phẩm": ("SUM('Categories'[units])", COUNT),
        "Số nhóm": ("DISTINCTCOUNT('Categories'[Danh mục])", COUNT),
        "Đơn trong nhóm": (
            "IF(HASONEVALUE('Categories'[Danh mục]), SUM('Categories'[orders]))",
            COUNT,
        ),
        "Giá TB sản phẩm": ("DIVIDE([Doanh số nhóm], [Sản phẩm])", AMOUNT),
        "Tỷ trọng": (
            "DIVIDE([Doanh số nhóm], CALCULATE([Doanh số nhóm], REMOVEFILTERS('Categories'[Danh mục])))",
            PERCENT,
        ),
    },
    "Forecast": {
        "Thực tế": ("SUM('Forecast'[orders])", COUNT),
        "Cùng thứ tuần trước": ("SUM('Forecast'[baseline])", COUNT),
        "Ridge": ("SUM('Forecast'[ridge])", AMOUNT),
        "Số ngày": ("COUNTROWS('Forecast')", COUNT),
        "MAE Ridge": ("AVERAGEX('Forecast', ABS('Forecast'[ridge] - 'Forecast'[orders]))", AMOUNT),
        "MAE tuần trước": (
            "AVERAGEX('Forecast', ABS('Forecast'[baseline] - 'Forecast'[orders]))",
            AMOUNT,
        ),
        "Giảm MAE": ("DIVIDE([MAE tuần trước] - [MAE Ridge], [MAE tuần trước])", PERCENT),
        "Sai lệch": ("[Ridge] - [Thực tế]", AMOUNT),
    },
}
SOURCE = {
    column: (table, "Column")
    for table, columns in COLUMNS.items()
    for column in columns
    if column in ("Danh mục", "Ngày", "Nhóm ngày", "Tháng dự báo")
}
SOURCE.update({"Tháng": ("Months", "Column"), "Bang": ("States", "Column")})
SOURCE.update({k: (table, "Measure") for table, measures in MEASURES.items() for k in measures})


def rows_for_model(run):
    from datetime import date

    from src.evaluation.evaluator import summarize
    from src.evaluation.review import load_run, lock_record

    cfg, _ = load_run(run, check_code=False)
    path, key = lock_record(run, cfg)
    if read_json(path) != key:
        raise ValueError("forecast is not the locked run")
    predictions = read_predictions(run / "test/predictions.csv")
    if summarize(predictions, "test") != read_json(run / "test/metrics.json"):
        raise ValueError("test metrics disagree with predictions")
    quality = read_json(ROOT / "output/quality.json")
    if quality["snapshot"] != read_json(run / "split.json")["snapshot"]:
        raise ValueError("warehouse and forecast snapshots differ")
    with closing(
        sqlite3.connect((ROOT / "output/retail.sqlite").as_uri() + "?mode=ro", uri=True)
    ) as db:
        sales = db.execute("SELECT * FROM mart_state_month ORDER BY month,state").fetchall()
        categories = db.execute(
            "SELECT * FROM mart_category_state_month ORDER BY month,state,category"
        ).fetchall()
        actual = dict(db.execute("SELECT * FROM mart_daily"))
    if any(actual.get(r["day"], 0) != r["orders"] for r in predictions):
        raise ValueError("forecast labels disagree with the warehouse")
    if (
        sum(row[5] for row in sales) != sum(row[5] for row in categories)
        or sum(row[5] for row in sales) != quality["facts"]["sales_cents"]
    ):
        raise ValueError("aggregated sales mismatch")
    return {
        "Months": [[v] for v in sorted({r[0] for r in sales})],
        "States": [[v] for v in sorted({r[1] for r in sales})],
        "Sales": sales,
        "Categories": categories,
        "Forecast": [
            [
                r["day"],
                r["day"][:7],
                "Cuối tuần" if date.fromisoformat(r["day"]).weekday() >= 5 else "Ngày thường",
                int(r["orders"]),
                r["baseline"],
                r["ridge"],
            ]
            for r in predictions
        ],
    }


def partition(name, rows):
    # Raw DEFLATE is the representation used by Power Query Compression.Deflate.
    encoded = json.dumps(rows, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    payload = base64.b64encode(zlib.compress(encoded, 9)[2:-4]).decode("ascii")
    chunks = json.dumps(re.findall(".{1,12000}", payload))
    types = {"string": "type text", "int64": "Int64.Type", "double": "type number"}
    cols = json.dumps(list(COLUMNS[name]), ensure_ascii=False)
    pairs = ", ".join('{"' + k + '", ' + types[v] + "}" for k, v in COLUMNS[name].items())
    expression = [
        "let",
        f"    Payload = Text.Combine({chunks}),",
        "    Rows = Json.Document(Binary.Decompress(Binary.FromText(Payload, BinaryEncoding.Base64), Compression.Deflate)),",
        f"    Data = Table.FromRows(Rows, {cols}),",
        "    Typed = Table.TransformColumnTypes(Data, {" + pairs + '}, "en-US")',
        "in",
        "    Typed",
    ]
    return {"name": name, "mode": "import", "source": {"type": "m", "expression": expression}}


def model(run):
    tables = []
    for name, rows in rows_for_model(run).items():
        columns = [
            {
                "name": col,
                "sourceColumn": col,
                "dataType": dtype,
                "summarizeBy": "none",
                "isHidden": dtype != "string"
                or (name in ("Sales", "Categories") and col != "Danh mục"),
            }
            for col, dtype in COLUMNS[name].items()
        ]
        measures = [
            {"name": k, "expression": expr, "formatString": fmt}
            for k, (expr, fmt) in MEASURES.get(name, {}).items()
        ]
        tables.append(
            {
                "name": name,
                "columns": columns,
                "measures": measures,
                "partitions": [partition(name, rows)],
            }
        )
    relations = [
        {
            "name": str(uuid.uuid5(uuid.NAMESPACE_URL, "retailflow/" + fact + "/" + dim)),
            "fromTable": fact,
            "fromColumn": col,
            "toTable": dim,
            "toColumn": col,
            "fromCardinality": "many",
            "toCardinality": "one",
            "crossFilteringBehavior": "oneDirection",
        }
        for fact in ("Sales", "Categories")
        for dim, col in (("Months", "Tháng"), ("States", "Bang"))
    ]
    return {
        "name": "RetailFlow",
        "compatibilityLevel": 1600,
        "model": {
            "culture": "vi-VN",
            "sourceQueryCulture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables": tables,
            "relationships": relations,
            "annotations": [
                {"name": "RetailFlow_Run", "value": run.name},
                {
                    "name": "RetailFlow_Source",
                    "value": "Brazilian E-Commerce Public Dataset by Olist · CC BY-NC-SA 4.0 · aggregated",
                },
            ],
        },
    }
