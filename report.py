"""Bundle only aggregated marts, CSS and JavaScript in one offline HTML file."""

import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "dashboard"


def dashboard(db):
    data = {
        "sales": db.execute("SELECT * FROM mart_state_month ORDER BY month, state").fetchall(),
        "categories": db.execute(
            "SELECT * FROM mart_category_state_month ORDER BY month, state, category"
        ).fetchall(),
    }
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("<", r"\u003c")
    page = (ASSETS / "index.html").read_text(encoding="utf8")
    for file in ("style.css", "app.js"):
        page = page.replace("{{" + file + "}}", (ASSETS / file).read_text(encoding="utf8"))
    return page.replace("{{data}}", payload)
