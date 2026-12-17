"""One local event stream for the project, with a searchable offline viewer."""

import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from src.data.loader import ROOT

LOG_DIR = ROOT / "logs"
SECRET = re.compile(r"(?i)\b(password|token|api[_-]?key|secret|bearer|mật khẩu)\s*[:= ]\s*\S+")


def sanitize(text):
    text = str(text).replace(str(ROOT), ".").replace(str(Path.home()), "~")
    return SECRET.sub(r"\1 [redacted]", text)


def rebuild():
    records = []
    path = LOG_DIR / "activity.jsonl"
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip():
                records.append(json.loads(line))
    data = json.dumps(records, ensure_ascii=False).replace("<", r"\u003c")
    template = Path(__file__).with_name("journal.html").read_text(encoding="utf8")
    with tempfile.NamedTemporaryFile("w", dir=LOG_DIR, encoding="utf8", delete=False) as out:
        out.write(template.replace("{{events}}", data))
    Path(out.name).replace(LOG_DIR / "index.html")


def record(kind, title, detail="", status="info", run_id=""):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    entry = {
        "utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "kind": kind,
        "title": sanitize(title),
        "detail": sanitize(detail),
        "status": status,
        "run_id": run_id,
    }
    with (LOG_DIR / "activity.jsonl").open("a", encoding="utf8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")
    rebuild()


def observed(title, action, summary=str, run_id=""):
    start = perf_counter()
    record("command", title, "Bắt đầu", "started", run_id)
    try:
        result = action()
    except Exception as error:
        record(
            "command",
            title,
            f"{type(error).__name__} · {error} · {perf_counter() - start:.3f} s",
            "failed",
            run_id,
        )
        raise
    ref = result.get("run_id", run_id) if isinstance(result, dict) else run_id
    record("command", title, f"{summary(result)}\n{perf_counter() - start:.3f} s", "success", ref)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["prompt", "template", "work", "rebuild"])
    parser.add_argument("--title")
    parser.add_argument(
        "--status", choices=["info", "success", "failed", "retrospective"], default="info"
    )
    args = parser.parse_args()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if args.kind == "rebuild":
        rebuild()
        return
    body = sys.stdin.read().strip()
    if not body:
        parser.error("provide the text on standard input")
    record(
        args.kind,
        args.title
        or {"prompt": "Yêu cầu của bạn", "template": "Prompt mẫu", "work": "Công việc"}[args.kind],
        body,
        args.status,
    )


if __name__ == "__main__":
    main()
