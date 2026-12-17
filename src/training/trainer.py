import random
from datetime import date

import yaml

from src.data.loader import ROOT, daily_orders, digest, verify
from src.data.preprocessing import fit_scaler
from src.data.splitting import calendar, dataset, describe, split_dates
from src.evaluation.evaluator import evaluate, summarize
from src.models.model import fit
from src.utils.evidence import (
    code_version,
    environment,
    event,
    fingerprint,
    index,
    new_id,
    now,
    run_path,
    write_csv,
    write_json,
)


def load_data(cfg):
    folder = ROOT / cfg["data_dir"]
    manifest = verify(folder)
    counts = daily_orders(folder)
    if min(counts) > cfg["start"] or max(counts) < cfg["end"]:
        raise ValueError("date window outside source coverage")
    for d in calendar(date.fromisoformat(cfg["start"]), date.fromisoformat(cfg["end"])):
        counts.setdefault(str(d), 0)
    return manifest, counts


def prepare(cfg, folder=None):
    manifest, counts = load_data(cfg)
    dates = split_dates(cfg)
    x, y = dataset(counts, dates["train"])
    scaler = fit_scaler(x)
    split = {
        "dates": describe(dates),
        "history": cfg["history"],
        "snapshot": manifest,
        "raw_orders": sum(counts.values()),
        "fit_on": "train",
        "window_orders": sum(v for k, v in counts.items() if cfg["start"] <= k <= cfg["end"]),
    }
    split["split_id"] = fingerprint(split)[:16]
    if folder is None:
        folder = ROOT / cfg["processed_dir"] / split["split_id"]
        if folder.exists():
            from src.utils.evidence import read_json

            if (
                read_json(folder / "split.json") != split
                or read_json(folder / "scaler.json") != scaler
            ):
                raise ValueError("inconsistent cached preparation")
            return split, counts, dates, scaler
        folder.mkdir(parents=True)
    write_json(folder / "split.json", split)
    write_json(folder / "scaler.json", scaler)
    write_csv(
        folder / "train.csv", [{"day": str(d), "orders": v} for d, v in zip(dates["train"], y)]
    )
    return split, counts, dates, scaler


def save_scores(run, rows, split):
    folder = run / split
    folder.mkdir(exist_ok=False)
    stats = summarize(rows, split)
    write_csv(folder / "predictions.csv", rows)
    write_json(folder / "metrics.json", stats)
    event(run, "scored", split=split, n=len(rows), mae=stats["scores"]["ridge"]["mae"])
    return stats


def train(cfg, run_id=None):
    run = run_path(cfg, run_id or new_id(cfg))
    run.mkdir(parents=True, exist_ok=False)
    (run / "logs").mkdir()
    row = {
        "run_id": run.name,
        "status": "failed",
        "mode": "quick" if cfg["quick"] else "full",
        "code_version": "",
        "data_version": "",
        "split_id": "",
        "seed": cfg["seed"],
        "metric": "mae",
        "validation_score": "",
        "artifact_path": run.relative_to(ROOT).as_posix(),
        "started_utc": now(),
        "ended_utc": "",
    }
    try:
        event(run, "started", mode=row["mode"])
        (run / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf8")
        write_json(run / "environment.json", environment())
        row["code_version"] = code_version(run / "source.zip")
        random.seed(cfg["seed"])
        split, counts, dates, scaler = prepare(cfg, run)
        row.update(data_version=split["snapshot"]["version"], split_id=split["split_id"])
        event(run, "prepared", split_id=split["split_id"], dates=split["dates"])
        x, y = dataset(counts, dates["train"])
        model = fit(x, y, scaler, cfg["alpha"])
        ablation = fit(x, y, scaler, cfg["alpha"], lag_only=True)
        (run / "models").mkdir()
        write_json(run / "models/ridge.json", model)
        write_json(run / "models/lag7_ridge.json", ablation)
        event(run, "fitted", solver="closed-form ridge", n=len(y), alpha=cfg["alpha"])
        predictions = evaluate(model, counts, dates["validation"], ablation)
        stats = save_scores(run, predictions, "validation")
        hashes = {
            name: digest(run / name)
            for name in (
                "config.yaml",
                "split.json",
                "scaler.json",
                "train.csv",
                "models/ridge.json",
                "models/lag7_ridge.json",
                "validation/metrics.json",
                "validation/predictions.csv",
                "source.zip",
            )
        }
        write_json(run / "checksums.json", hashes)
        row.update(status="success", validation_score=stats["scores"]["ridge"]["mae"])
        return run, stats
    except Exception as error:
        event(run, "failed", error=type(error).__name__, reason=str(error)[:300])
        raise
    finally:
        row["ended_utc"] = now()
        write_json(run / "status.json", row)
        index(ROOT / cfg["registry"], row)
