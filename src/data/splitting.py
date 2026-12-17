"""Chronological target dates, with prior observations available at each forecast."""

from datetime import date, timedelta

from src.features.engineering import sample


def calendar(start, end):
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def split_dates(cfg):
    start, val, test, end = (
        date.fromisoformat(cfg[k]) for k in ("start", "validation_start", "test_start", "end")
    )
    train = calendar(start + timedelta(days=cfg["history"]), val - timedelta(days=1))
    validation = calendar(val, test - timedelta(days=1))
    if cfg["quick"]:
        train = train[-cfg["quick_train_days"] :]
        validation = validation[: cfg["quick_validation_days"]]
    return {"train": train, "validation": validation, "test": calendar(test, end)}


def describe(splits):
    return {k: {"start": str(v[0]), "end": str(v[-1]), "n": len(v)} for k, v in splits.items()}


def dataset(counts, dates):
    return [sample(counts, day) for day in dates], [counts[day.isoformat()] for day in dates]
