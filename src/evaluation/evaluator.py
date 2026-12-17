from datetime import date
from math import ceil

from src.data.splitting import dataset
from src.models.baseline import seasonal_naive
from src.models.model import predict

from .metrics import relative_gain, scores


def evaluate(model, counts, dates, ablation=None):
    x, y = dataset(counts, dates)
    forecasts = {"baseline": seasonal_naive(x), "ridge": predict(model, x)}
    if ablation is not None:
        forecasts["lag7_ridge"] = predict(ablation, x)
    return [
        {"day": str(day), "orders": y[i], **{k: v[i] for k, v in forecasts.items()}}
        for i, day in enumerate(dates)
    ]


def summarize(rows, split):
    def group(items):
        return {
            key: scores([r["orders"] for r in items], [r[key] for r in items])
            for key in rows[0]
            if key not in ("orders", "day")
        }

    values = group(rows)
    ordered = sorted(rows, key=lambda row: (row["orders"], row["day"]))
    size = ceil(len(rows) / 10)
    groups = {"lowest_10pct": ordered[:size], "highest_10pct": ordered[-size:]}
    for row in rows:
        key = "weekend" if date.fromisoformat(row["day"]).weekday() >= 5 else "weekday"
        groups.setdefault(key, []).append(row)
    gain = relative_gain(values["baseline"]["mae"], values["ridge"]["mae"])
    result = {
        "split": split,
        "unit": "orders/day",
        "aggregation": "equal weight per calendar day",
        "n": len(rows),
        "start": rows[0]["day"],
        "end": rows[-1]["day"],
        "scores": values,
        "mae_improvement": gain,
        "groups": {k: group(v) for k, v in groups.items()},
    }
    if gain is None:
        result["improvement_reason"] = "baseline MAE is zero"
    return result
