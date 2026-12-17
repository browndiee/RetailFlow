"""Model selection and a one-time holdout gate shared by runs on the same snapshot."""

import math

from src.config import read_yaml, validate_config
from src.data.loader import ROOT, digest
from src.data.splitting import split_dates
from src.evaluation.evaluator import evaluate
from src.training.trainer import load_data, save_scores
from src.utils.evidence import (
    code_version,
    event,
    fingerprint,
    now,
    read_json,
    read_predictions,
    write_json,
)


def load_run(run, check_code=True):
    status = read_json(run / "status.json")
    if status["status"] != "success" or status["run_id"] != run.name:
        raise ValueError("not a completed training run")
    if check_code and status["code_version"] != code_version():
        raise ValueError("code version changed, restore the archived source before scoring")
    for name, sha in read_json(run / "checksums.json").items():
        if digest(run / name) != sha:
            raise ValueError(f"checksum mismatch: {name}")
    cfg = validate_config(read_yaml(run / "config.yaml"))
    return cfg, read_json(run / "models/ridge.json")


def assert_matching(actual, expected):
    if len(actual) != len(expected):
        raise ValueError("inconsistent prediction count")
    for a, b in zip(actual, expected):
        if (
            a.keys() != b.keys()
            or a["day"] != b["day"]
            or any(not math.isclose(a[k], b[k], rel_tol=0, abs_tol=1e-8) for k in a if k != "day")
        ):
            raise ValueError("model reload did not reproduce predictions")


def replay(run, cfg, model):
    manifest, counts = load_data(cfg)
    if manifest != read_json(run / "split.json")["snapshot"]:
        raise ValueError("snapshot changed")
    rows = evaluate(
        model, counts, split_dates(cfg)["validation"], read_json(run / "models/lag7_ridge.json")
    )
    assert_matching(rows, read_predictions(run / "validation/predictions.csv"))
    event(run, "reload_verified", absolute_tolerance=1e-8)
    return counts


def lock_record(run, cfg):
    split = read_json(run / "split.json")
    signature = fingerprint([split["snapshot"]["sha256"]["orders"], split["dates"]["test"]])
    key = {
        "run_id": run.name,
        "split_id": split["split_id"],
        "metric": cfg["metric"],
        "min_improvement": cfg["min_improvement"],
        "sha256": digest(run / "checksums.json"),
        "code_version": read_json(run / "status.json")["code_version"],
    }
    return ROOT / "experiments" / "locks" / f"{signature}.json", key


def select(run, cfg, model):
    if cfg["quick"]:
        raise ValueError("quick runs cannot be locked")
    stats = read_json(run / "validation/metrics.json")
    gain = stats["mae_improvement"]
    if gain is None or gain < cfg["min_improvement"]:
        raise ValueError("validation improvement below the required threshold")
    replay(run, cfg, model)
    path, key = lock_record(run, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, key)
    with (ROOT / "docs/decisions.md").open("a", encoding="utf8") as file:
        file.write(
            f"\n### {run.name} · {now()}\n\n"
            f"Ridge α={cfg['alpha']}, chuẩn hóa Train, MAE giảm {gain:.2%} trên Validation. "
            f"Ngưỡng tối thiểu {cfg['min_improvement']:.2%}. "
            f"Mã chia `{key['split_id']}`. SHA-256 của danh mục cấu hình, mã, bộ chuẩn hóa, "
            f"trọng số và điểm Validation là `{key['sha256']}`. "
            f"[Bản khóa](../experiments/locks/{path.name}).\n"
        )
    event(run, "locked", **key)
    return key


def score_test(run, cfg, model):
    path, key = lock_record(run, cfg)
    if cfg["quick"] or not path.is_file() or read_json(path) != key:
        raise ValueError("test requires the locked full run")
    if (run / "test").exists():
        raise ValueError("test already scored, use report")
    counts = replay(run, cfg, model)
    rows = evaluate(model, counts, split_dates(cfg)["test"])
    return save_scores(run, rows, "test")
