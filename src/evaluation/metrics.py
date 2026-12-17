"""Regression diagnostics in original order units."""

from math import isfinite, sqrt
from statistics import fmean


def scores(actual, predicted):
    if not actual or len(actual) != len(predicted):
        raise ValueError("expected paired observations")
    if not all(map(isfinite, actual)) or not all(map(isfinite, predicted)):
        raise ValueError("nonfinite observation")
    diff = [p - y for y, p in zip(actual, predicted)]
    mean = fmean(actual)
    total = sum((y - mean) ** 2 for y in actual)
    sse = sum(v**2 for v in diff)
    result = {
        "n": len(diff),
        "mae": fmean(abs(v) for v in diff),
        "rmse": sqrt(sse / len(diff)),
        "bias": fmean(diff),
        "r2": 1 - sse / total if total else None,
    }
    if not total:
        result["r2_reason"] = "constant target"
    return result


def relative_gain(baseline, model):
    return 1 - model / baseline if baseline else None
