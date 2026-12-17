"""Use isolated fake orders, including for one-time Test and failure scenarios."""

import csv
import json
import shutil
import subprocess
import sys
from datetime import date, timedelta

import pytest

from src.data.loader import ROOT, SOURCES, digest, source
from src.data.validation import SCHEMAS
from src.utils.evidence import run_path


def project(tmp):
    for name in ("src", "configs", "dashboard"):
        shutil.copytree(ROOT / name, tmp / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("pipeline.py", "warehouse.sql", "report.py", "requirements.txt"):
        shutil.copyfile(ROOT / name, tmp / name)
    (tmp / "docs").mkdir()
    folder = tmp / "data"
    folder.mkdir()
    for k in SOURCES:
        source(folder, k).write_text(",".join(SCHEMAS[k].split()) + "\n")
    with source(folder, "orders").open("a") as file:
        i = 0
        for day in range(70):
            for _ in range(1 + day):
                i += 1
                file.write(
                    f"{i:032x},{i:032x},created,{date(2017, 1, 1) + timedelta(days=day)} 12:00:00,,,,\n"
                )
    (folder / "manifest.json").write_text(
        json.dumps({"version": "smoke", "sha256": {k: digest(source(folder, k)) for k in SOURCES}})
    )
    (tmp / "configs/data.yaml").write_text(
        'start: "2017-01-01"\nvalidation_start: "2017-02-20"\ntest_start: "2017-03-02"\nend: "2017-03-11"\n'
    )


def test_cli(tmp_path):
    project(tmp_path)

    def call(stage, *args, fail=False):
        result = subprocess.run(
            [sys.executable, "-m", "src.main", "--stage", stage, *args],
            check=False,
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=25,
        )
        if fail:
            assert result.returncode != 0
            return result.stderr
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    call("prepare")
    quick = call("train", "--quick")["run_id"]
    run = call("train", "--alpha", "0.01")["run_id"]
    assert run != quick
    path = tmp_path / "artifacts/runs" / run
    assert not (path / "test").exists()
    assert "quick" in call("lock", "--run-id", quick, fail=True)
    assert "locked" in call("evaluate", "--run-id", run, "--split", "test", fail=True)
    assert call("evaluate", "--run-id", run)["n"] == 10
    (tmp_path / "sample.csv").write_text(
        "day,orders\n" + "".join(f"2017-01-{i:02d},{i}\n" for i in range(1, 29))
    )
    assert call("predict", "--run-id", run, "--input", "sample.csv")["day"] == "2017-01-29"
    call("lock", "--run-id", run)
    assert call("evaluate", "--run-id", run, "--split", "test")["n"] == 10
    assert "already scored" in call("evaluate", "--run-id", run, "--split", "test", fail=True)
    assert len(call("report", "--run-id", run)["reports"]) == 2
    assert (tmp_path / "logs/index.html").exists()
    (path / "models/ridge.json").write_text("{}")
    assert "checksum" in call("evaluate", "--run-id", run, fail=True)
    source(tmp_path / "data", "orders").write_text("invalid")
    assert "SHA-256" in call("train", fail=True)
    with (tmp_path / "experiments/registry.csv").open() as file:
        history = list(csv.DictReader(file))
    assert [r["status"] for r in history] == ["success", "success", "failed"]
    assert history[-1]["validation_score"] == ""
    assert not (tmp_path / history[-1]["artifact_path"] / "validation").exists()


def test_refuse_duplicate_id(tmp_path, monkeypatch):
    from src.training import trainer

    monkeypatch.setattr(trainer, "run_path", lambda cfg, run_id: tmp_path / run_id)
    (tmp_path / "same").mkdir()
    with pytest.raises(FileExistsError):
        trainer.train({}, "same")
    with pytest.raises(ValueError):
        run_path({}, "../bad")
