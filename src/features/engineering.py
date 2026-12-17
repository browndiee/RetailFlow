"""The target date is known. Its order count is never a feature."""

from datetime import timedelta

NAMES = ["lag7", "lag1", "mean7", "mean28", "mon", "tue", "wed", "thu", "fri", "sat"]
HISTORY = 28


def features(target, history):
    if len(history) != HISTORY:
        raise ValueError("need exactly 28 daily observations")
    return [
        history[-7],
        history[-1],
        sum(history[-7:]) / 7,
        sum(history) / 28,
        *(int(target.weekday() == d) for d in range(6)),
    ]


def sample(counts, day):
    history = [counts[(day - timedelta(days=i)).isoformat()] for i in range(HISTORY, 0, -1)]
    return features(day, history)
