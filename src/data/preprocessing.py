import numpy as np

from src.features.engineering import NAMES


def fit_scaler(train):
    values = np.asarray(train, dtype=float)
    if (
        values.ndim != 2
        or values.shape[1] != len(NAMES)
        or not len(values)
        or not np.isfinite(values).all()
    ):
        raise ValueError("invalid training matrix")
    std = values.std(axis=0)
    return {
        "columns": list(NAMES),
        "mean": values.mean(axis=0).tolist(),
        "scale": np.where(std == 0, 1, std).tolist(),
    }


def transform(rows, scaler):
    values = np.asarray(rows, dtype=float)
    if values.ndim != 2 or values.shape[1] != len(NAMES) or scaler["columns"] != NAMES:
        raise ValueError("incompatible feature schema")
    for key in ("mean", "scale"):
        vector = np.asarray(scaler[key], dtype=float)
        if vector.shape != (len(NAMES),) or not np.isfinite(vector).all():
            raise ValueError("invalid scaler")
    if np.any(np.asarray(scaler["scale"]) <= 0) or not np.isfinite(values).all():
        raise ValueError("invalid inputs or scale")
    return (values - scaler["mean"]) / scaler["scale"]
