"""RetailFlow command-line interface. Run from the project root."""

import argparse
import csv
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import yaml

from pipeline import load_warehouse
from src.config import load_config
from src.data.loader import ROOT
from src.evaluation.review import load_run, replay, score_test, select
from src.inference.predictor import forecast
from src.training.trainer import prepare, train
from src.utils.evidence import event, read_json, run_path
from src.utils.journal import observed
from src.visualization.plots import report


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage",
        required=True,
        choices=("validate", "prepare", "train", "evaluate", "predict", "report", "lock"),
    )
    parser.add_argument("--experiment", type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--alpha", type=float)
    parser.add_argument("--quick", action="store_true", default=None)
    parser.add_argument("--run-id")
    parser.add_argument("--split", choices=("validation", "test"))
    parser.add_argument("--input", type=Path)
    args = parser.parse_args(argv)
    needs_run = args.stage in ("evaluate", "predict", "report", "lock")
    if needs_run != bool(args.run_id):
        parser.error("provide --run-id only for evaluate, lock, predict and report")
    if (args.stage == "predict") != bool(args.input):
        parser.error("--input is required only for predict")
    if args.split and args.stage != "evaluate":
        parser.error("--split is only valid for evaluate")
    if any(k is not None for k in (args.quick, args.seed, args.alpha)) and args.stage not in (
        "prepare",
        "train",
    ):
        parser.error("training options require prepare or train")
    return args


def execute(args):
    cfg = load_config(args.experiment, quick=args.quick, seed=args.seed, alpha=args.alpha)
    if args.stage == "validate":
        with closing(sqlite3.connect(":memory:")) as db:
            return load_warehouse(db, ROOT / cfg["data_dir"])
    if args.stage == "prepare":
        return prepare(cfg)[0]
    if args.stage == "train":
        run, stats = train(cfg)
        return {
            "run_id": run.name,
            "mode": "quick" if cfg["quick"] else "full",
            "validation": stats["scores"],
            "mae_improvement": stats["mae_improvement"],
        }
    run = run_path(cfg, args.run_id)
    try:
        cfg, model = load_run(run, check_code=args.stage != "report")
        if args.stage == "predict":
            return {"run_id": run.name, **forecast(model, args.input)}
        if args.stage == "lock":
            return select(run, cfg, model)
        if args.stage == "report":
            return report(run)
        if args.split == "test":
            return score_test(run, cfg, model)
        replay(run, cfg, model)
        return read_json(run / "validation/metrics.json")
    except Exception as error:
        if (run / "logs").is_dir():
            event(run, "request_failed", stage=args.stage, error=type(error).__name__)
        raise


def main(argv=None):
    try:
        args = arguments(argv)
        command = ["python", "-m", "src.main", *(sys.argv[1:] if argv is None else argv)]
        result = observed(
            " ".join(command),
            lambda: execute(args),
            lambda x: json.dumps(x, ensure_ascii=False, indent=2),
            args.run_id or "",
        )
        print(json.dumps(result, indent=2, allow_nan=False))
    except (
        ValueError,
        KeyError,
        OSError,
        csv.Error,
        sqlite3.Error,
        yaml.YAMLError,
        OverflowError,
    ) as error:
        print(f"RetailFlow: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
