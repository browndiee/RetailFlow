"""Small closed-form Ridge model. Portable JSON state, no pickle."""

import numpy as np

from src.data.preprocessing import transform
from src.features.engineering import NAMES

VERSION = "retailflow.ridge/1"


def fit(rows, labels, scaler, alpha, *, lag_only=False):
    x = transform(rows, scaler)
    y = np.asarray(labels, dtype=float)
    if y.shape != (len(x),) or not np.isfinite(y).all() or not np.isfinite(alpha) or alpha <= 0:
        raise ValueError("invalid labels or alpha")
    if lag_only:
        x = x[:, :1]
    bias = float(y.mean())
    weights = np.linalg.solve(x.T @ x + alpha * np.eye(x.shape[1]), x.T @ (y - bias))
    if not np.isfinite(weights).all() or not np.isfinite(bias):
        raise ValueError("nonfinite fit")
    return {
        "version": VERSION,
        "scaler": scaler,
        "alpha": alpha,
        "bias": bias,
        "weights": weights.tolist() + [0.0] * (len(NAMES) - len(weights)),
    }


def predict(model, rows):
    if model["version"] != VERSION:
        raise ValueError("incompatible model version")
    x = transform(rows, model["scaler"])
    weights = np.asarray(model["weights"], dtype=float)
    if weights.shape != (len(NAMES),) or not np.isfinite(weights).all():
        raise ValueError("invalid weights")
    result = x @ weights + model["bias"]
    if result.shape != (len(rows),) or not np.isfinite(result).all():
        raise ValueError("invalid predictions")
    return np.maximum(0, result).tolist()
