from datetime import date, timedelta

import numpy as np
import pytest

from src.config import load_config
from src.data.loader import daily_orders, records, source
from src.data.preprocessing import fit_scaler, transform
from src.data.splitting import dataset, split_dates
from src.data.validation import SCHEMAS, cents, positive_id, validate_row
from src.features.engineering import features, sample


@pytest.mark.parametrize("bad", ["NaN", "-1", "1.234", "Infinity", "", "1e5"])
def test_cents_fail(bad):
    with pytest.raises(ValueError):
        cents(bad)


def test_schema_and_order_key(tmp_path):
    path = source(tmp_path, "orders")
    path.write_text("order_id\n1\n")
    with pytest.raises(ValueError, match="schema"):
        list(records(tmp_path, "orders"))
    row = "0" * 32 + "," + "1" * 32 + ",created,2018-01-01 08:15:02,,,,\n"
    path.write_text(",".join(SCHEMAS["orders"].split()) + "\n" + row * 2)
    with pytest.raises(ValueError, match="duplicate"):
        daily_orders(tmp_path)
    with pytest.raises(ValueError):
        validate_row("orders", row.replace("01-01", "02-31").split(","))
    with pytest.raises(ValueError):
        positive_id("0")


@pytest.mark.parametrize(
    "values",
    [
        {"seed": False},
        {"quick": "yes"},
        {"metric": "mse"},
        {"oops": 0},
        {"alpha": -1.0},
        {"alpha": float("nan")},
        {"start": "2018-03-02"},
        {"registry": "data/x.csv"},
        {"data_dir": "../data"},
        {"history": 7},
    ],
)
def test_config(values):
    with pytest.raises(ValueError):
        load_config(**values)


def test_precedence(tmp_path):
    path = tmp_path / "experiment.yaml"
    path.write_text("alpha: 3.0\nseed: 9\n")
    cfg = load_config(path, alpha=2.0)
    assert cfg["alpha"] == 2.0 and cfg["seed"] == 9


def test_split_and_feature_availability():
    cfg = load_config()
    splits = split_dates(cfg)
    train, val, test = splits.values()
    assert [len(train), len(val), len(test)] == [396, 92, 61]
    assert max(train) < min(val) <= max(val) < min(test)
    assert splits == split_dates(cfg)
    quick = split_dates(load_config(quick=True))
    assert quick["train"] == train[-90:] and quick["validation"] == val[:14]
    d = date(2024, 1, 29)
    counts = {str(d - timedelta(days=i)): 29 - i for i in range(1, 29)}
    x = sample(counts, d)
    assert x == [22, 28, 25, 14.5, 1, 0, 0, 0, 0, 0]
    counts[str(d)] = 100000
    assert x == sample(counts, d) == features(d, list(range(1, 29)))


def test_fit_only_train():
    splits = split_dates(load_config())
    days = splits["train"]
    start = days[0] - timedelta(days=28)
    counts = {str(start + timedelta(days=i)): i for i in range(580)}
    scaler = fit_scaler(dataset(counts, days)[0])
    for d in splits["test"] + splits["validation"]:
        counts[str(d)] *= 99
    assert scaler == fit_scaler(dataset(counts, days)[0])
    matrix = [[0] * 10, [2] * 10]
    np.testing.assert_allclose(transform(matrix, fit_scaler(matrix)), [[-1] * 10, [1] * 10])
