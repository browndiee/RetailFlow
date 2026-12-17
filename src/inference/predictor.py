"""Strict next-day inference from an ascending 28-row calendar."""

import csv
from datetime import date, timedelta

from src.features.engineering import HISTORY, features
from src.models.model import predict


def forecast(model, path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file, strict=True)
        if next(rows, None) != ["day", "orders"]:
            raise ValueError("expected header day,orders")
        counts = []
        last = None
        for row in rows:
            if len(counts) >= HISTORY or len(row) != 2:
                raise ValueError("expected exactly 28 rows of day,orders")
            day, value = row
            current = date.fromisoformat(day)
            if day != str(current) or (last and current - last != timedelta(days=1)):
                raise ValueError("days must be consecutive and ascending")
            if not value.isascii() or not value.isdecimal() or int(value) > 10**9:
                raise ValueError("orders must be an integer in [0, 1000000000]")
            counts.append(int(value))
            last = current
    if len(counts) != HISTORY:
        raise ValueError("expected exactly 28 days")
    target = last + timedelta(days=1)
    prediction = predict(model, [features(target, counts)])[0]
    return {"day": str(target), "forecast_orders": prediction, "unit": "orders/day"}
