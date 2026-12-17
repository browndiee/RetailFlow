from datetime import date, timedelta

import numpy as np
import pytest

from src.data.preprocessing import fit_scaler
from src.evaluation.metrics import relative_gain, scores
from src.inference.predictor import forecast
from src.models.model import fit, predict


def test_hand_metrics():
    m = scores([1, 3], [2, 3])
    assert m["mae"] == 0.5 and m["rmse"] == pytest.approx(0.5**0.5) and m["r2"] == 0.5
    assert scores([2], [2])["r2"] is None
    assert relative_gain(0, 1) is None
    with pytest.raises(ValueError):
        scores([2], [float("inf")])


def test_batch_and_state():
    x = [[4] * 10, [4] * 10, [7] * 10]
    model = fit(x, [2, 3, 4], fit_scaler(x), 1.0)
    assert np.isfinite(predict(model, x)).all()
    assert predict(model, x[:1]) == pytest.approx(predict(model, x)[:1])
    with pytest.raises(ValueError, match="version"):
        predict(dict(model, version="old"), x)
    with pytest.raises(ValueError):
        predict(model, [[float("nan")] * 10])
    with pytest.raises(ValueError):
        fit(x, [2, float("inf"), 4], fit_scaler(x), 1.0)


@pytest.mark.parametrize(
    "change", ["day,amount", "-2", "1.5", "NaN", "gap", "duplicate", "short", "long"]
)
def test_reject_bad_input(tmp_path, change):
    lines = ["day,orders"] + [f"{date(2024, 1, 1) + timedelta(days=i)},5" for i in range(28)]
    if change == "day,amount":
        lines[0] = change
    elif change == "gap":
        lines[-1] = "2024-01-29,5"
    elif change == "duplicate":
        lines[-1] = lines[-2]
    elif change == "short":
        lines.pop()
    elif change == "long":
        lines.append("2024-01-29,5")
    else:
        lines[1] = "2024-01-01," + change
    path = tmp_path / "bad.csv"
    path.write_text("\n".join(lines))
    with pytest.raises(ValueError):
        forecast({}, path)
