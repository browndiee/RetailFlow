"""Create offline SVGs and Markdown only from recorded predictions and train labels."""

from html import escape
from math import ceil
from statistics import fmean, median

import numpy as np

from src.evaluation.evaluator import summarize
from src.utils.evidence import read_json, read_predictions


def figure(title, subtitle, xlabel, ylabel, limit, content):
    horizontal = ""
    for i in range(5):
        y = 318 - i * 57
        horizontal += (
            f'<path d="M74 {y}H922" stroke="#dfe8ec"/>'
            f'<text x="61" y="{y + 5}" text-anchor="end">{limit * i / 4:g}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="408" viewBox="0 0 960 408">
<title>{escape(title)}</title>
<rect width="960" height="408" fill="#fff" rx="16"/>
<g font-family="Segoe UI,Arial,sans-serif" fill="#44586a" font-size="13">
<text x="28" y="32" fill="#10283d" font-size="20" font-weight="bold">{escape(title)}</text>
<text x="28" y="56">{escape(subtitle)}</text>
<text x="30" y="81">{ylabel}</text>{horizontal}{content}
<text x="498" y="388" text-anchor="middle">{xlabel}</text></g></svg>"""


def histogram(values, title, subtitle, xlabel):
    freq, edges = np.histogram(values, bins=10)
    limit = 4 * ceil(max(freq) / 4)
    shapes = ""
    for i, count in enumerate(freq):
        height = count * 228 / limit
        x = 74 + 84.8 * i
        color = "#c06b44" if edges[i + 1] <= 0 else "#07816d"
        shapes += (
            f'<rect x="{x + 2}" y="{318 - height}" width="81" height="{height}" rx="3" fill="{color}"/>'
            f'<text x="{x + 42}" y="{312 - height}" text-anchor="middle">{count}</text>'
        )
    for i, edge in enumerate(edges):
        shapes += f'<text x="{74 + 84.8 * i}" y="342" text-anchor="middle">{edge:.1f}</text>'
    return figure(title, subtitle, xlabel, "Số ngày", limit, shapes)


def series(rows, subtitle):
    keys = [
        ("baseline", "Cùng thứ tuần trước", "#b45b2b"),
        ("ridge", "Ridge", "#008975"),
        ("orders", "Thực tế", "#1e3355"),
    ]
    limit = 40 * ceil(max(r[k] for r in rows for k, _, _ in keys) / 40) or 40
    shapes = ""
    for i, (key, label, color) in enumerate(keys):
        pts = " ".join(
            f"{74 + 848 * j / max(len(rows) - 1, 1):.2f},{318 - 228 * r[key] / limit:.2f}"
            for j, r in enumerate(rows)
        )
        shapes += (
            f'<polyline fill="none" stroke="{color}" stroke-width="2.1" points="{pts}"/>'
            f'<text x="{530 + i * 160}" y="78" fill="{color}" font-weight="bold">{label}</text>'
        )
    for i in sorted({round(j * (len(rows) - 1) / 6) for j in range(7)}):
        shapes += (
            f'<text x="{74 + 848 * i / max(len(rows) - 1, 1)}" y="343" text-anchor="middle">'
            f"{rows[i]['day']}</text>"
        )
    return figure("Số đơn đặt mỗi ngày", subtitle, "Ngày dự báo", "Đơn", limit, shapes)


def keep(path, text):
    if path.exists():
        if path.read_text(encoding="utf8") != text:
            raise ValueError(f"existing report differs: {path.name}")
    else:
        with path.open("x", encoding="utf8") as file:
            file.write(text)


def report(run):
    figures = run / "figures"
    figures.mkdir(exist_ok=True)
    train = [r["orders"] for r in read_predictions(run / "train.csv")]
    keep(
        figures / "train.svg",
        histogram(
            train, "Phân bố đơn đặt trên Train", f"{run.name} · Train · n={len(train)}", "Đơn/ngày"
        ),
    )
    text = (
        f"# RetailFlow · {run.name}\n\nTrain có {len(train)} ngày, trung bình {fmean(train):.2f}, "
        f"trung vị {median(train):g}, thấp nhất {min(train):g}, cao nhất {max(train):g} đơn/ngày.\n\n"
        "![Phân bố Train](figures/train.svg)\n"
    )
    result = {}
    for split in ("validation", "test"):
        folder = run / split
        if not folder.is_dir():
            continue
        rows = read_predictions(folder / "predictions.csv")
        stats = summarize(rows, split)
        if stats != read_json(folder / "metrics.json"):
            raise ValueError(f"{split} metrics disagree with predictions")
        subtitle = f"{run.name} · {split} · n={len(rows)}"
        residuals = [r["ridge"] - r["orders"] for r in rows]
        keep(figures / f"{split}.svg", series(rows, subtitle))
        keep(
            figures / f"{split}_errors.svg",
            histogram(residuals, "Sai số Ridge", subtitle, "Dự báo trừ thực tế (đơn/ngày)"),
        )
        result[split] = stats["scores"]
        text_split = (
            text
            + f"\n## {split.title()} · {stats['start']} → {stats['end']} · {len(rows)} ngày\n\n"
            "| Mô hình | MAE | RMSE | R² |\n|---|---:|---:|---:|\n"
        )
        for name, s in stats["scores"].items():
            r2 = f"{s['r2']:.4f}" if s["r2"] is not None else s["r2_reason"]
            text_split += f"| {name} | {s['mae']:.2f} | {s['rmse']:.2f} | {r2} |\n"
        worst = max(rows, key=lambda r: abs(r["ridge"] - r["orders"]))
        gain = stats["mae_improvement"]
        direction = f"{gain:.2%}" if gain is not None else "không xác định (MAE mốc bằng 0)"
        text_split += (
            f"\nMức giảm MAE so với cùng thứ tuần trước là {direction}. "
            f"Sai số tuyệt đối Ridge lớn nhất vào {worst['day']}, "
            f"dự báo {worst['ridge']:.2f} so với {worst['orders']:g} đơn.\n\n"
            f"![Dự báo](../figures/{split}.svg)\n\n"
            f"![Sai số](../figures/{split}_errors.svg)\n"
        )
        keep(
            folder / "report.md",
            text_split.replace("(figures/train.svg)", "(../figures/train.svg)"),
        )
    return {"run_id": run.name, "reports": [f"{s}/report.md" for s in result], "scores": result}
