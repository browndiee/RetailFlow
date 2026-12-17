"""Create an editable four-page Power BI Project from the current warehouse and held-out run."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

from scripts.powerbi_model import SOURCE, model
from src.config import load_config
from src.data.loader import ROOT
from src.utils.evidence import run_path
from src.utils.journal import observed

BASE = "https://developer.microsoft.com/json-schemas/fabric/"
REPORT = "item/report/definition/"
DARK = "#142E44"
TEAL = "#087866"
BLUE = "#3A68BA"
ORANGE = "#BC592F"


def save(path, obj, schema=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if schema:
        obj = {"$schema": BASE + schema + "/schema.json", **obj}
    with path.open("x", encoding="utf8") as file:
        json.dump(obj, file, indent=2, ensure_ascii=False, allow_nan=False)
        file.write("\n")


def uid(text):
    return sha256(text.encode()).hexdigest()[:20]


def literal(value):
    if type(value) is bool:
        value = str(value).lower()
    elif type(value) is int:
        value = str(value) + "D"
    else:
        value = "'" + value.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": value}}}


def color(value):
    return {"solid": {"color": literal(value)}}


def properties(**values):
    return [{"properties": values}]


def field(column):
    entity, kind = SOURCE[column]
    return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}}


def projection(column):
    return {
        "field": field(column),
        "queryRef": SOURCE[column][0] + "." + column,
        "nativeQueryRef": column,
    }


class Page:
    def __init__(self, root, number, title, note, filters):
        self.name = uid(title)
        self.folder = root / "pages" / self.name
        self.count = 0
        save(
            self.folder / "page.json",
            {
                "name": self.name,
                "displayName": f"{number:02}   {title}",
                "width": 1360,
                "height": 800,
                "displayOption": "FitToPage",
                "objects": {
                    "background": properties(color=color("#F2F6F8"), transparency=literal(0))
                },
            },
            REPORT + "page/2.0.0",
        )

        def paragraph(text, size, tone, weight):
            return {
                "textRuns": [
                    {
                        "value": text,
                        "textStyle": {
                            "fontFamily": "Segoe UI",
                            "fontSize": f"{size}pt",
                            "fontWeight": weight,
                            "color": tone,
                        },
                    }
                ]
            }

        lines = [
            paragraph(
                f"RETAILFLOW     /     OLIST BRASIL     •     {number:02}     {title.upper()}",
                17,
                DARK,
                "bold",
            ),
            paragraph(note, 10, "#45657A", "normal"),
        ]
        self.draw("textbox", (24, 12, 862, 78), objects={"general": properties(paragraphs=lines)})
        for i, dim in enumerate(filters):
            self.draw(
                "slicer",
                (900 + i * 226, 14, 210, 70),
                roles={"Values": [dim]},
                objects={"data": properties(mode=literal("Dropdown"))},
                sync=dim if dim in ("Tháng", "Bang") else None,
            )

    def draw(self, kind, pos, title=None, roles=None, sort=None, objects=None, sync=None):
        self.count += 1
        name = uid(self.name + str(self.count))
        x, y, w, h = pos
        visual = {"visualType": kind, "drillFilterOtherVisuals": True}
        if roles:
            query = {
                "queryState": {
                    k: {"projections": [projection(col) for col in cols]}
                    for k, cols in roles.items()
                }
            }
            if sort:
                query["sortDefinition"] = {
                    "sort": [{"field": field(sort[0]), "direction": sort[1]}]
                }
            visual["query"] = query
        if sync:
            visual["syncGroup"] = {
                "groupName": "RetailFlow " + sync,
                "fieldChanges": True,
                "filterChanges": True,
            }
        if objects:
            visual["objects"] = objects
        if kind != "textbox":
            frame = {
                "background": properties(
                    show=literal(True), color=color("#FFFFFF"), transparency=literal(0)
                ),
                "border": properties(
                    show=literal(True), color=color("#DAE4E9"), radius=literal(12)
                ),
            }
            if title:
                frame["title"] = properties(
                    show=literal(True),
                    text=literal(title),
                    fontColor=color(DARK),
                    fontSize=literal(12),
                    bold=literal(True),
                    alignment=literal("center" if kind == "card" else "left"),
                )
            visual["visualContainerObjects"] = frame
        save(
            self.folder / "visuals" / name / "visual.json",
            {
                "name": name,
                "position": {
                    "x": x,
                    "y": y,
                    "width": w,
                    "height": h,
                    "z": self.count * 100,
                    "tabOrder": self.count,
                },
                "visual": visual,
            },
            REPORT + "visualContainer/2.2.0",
        )

    def cards(self, measures):
        for i, (measure, title) in enumerate(measures):
            self.draw(
                "card",
                (24 + i * 332, 100, 316, 112),
                title,
                {"Values": [measure]},
                objects={
                    "categoryLabels": properties(show=literal(False)),
                    "labels": properties(
                        color=color([TEAL, BLUE, DARK, ORANGE][i]),
                        fontSize=literal(23),
                        labelDisplayUnits=literal(0),
                    ),
                },
            )

    def chart(self, side, kind, title, axis, measures, *, rank=False, tone=TEAL):
        pos = (24, 230, 792, 314) if side == 0 else (832, 230, 504, 314)
        objects = (
            {"dataPoint": properties(defaultColor=color(tone))}
            if len(measures) == 1
            else {"legend": properties(show=literal(True), position=literal("Top"))}
        )
        self.draw(
            kind,
            pos,
            title,
            {"Category": [axis], "Y": measures},
            (measures[0], "Descending") if rank else (axis, "Ascending"),
            objects,
        )

    def table(self, title, cols, sort):
        self.draw(
            "tableEx",
            (24, 560, 1312, 216),
            title,
            {"Values": cols},
            (sort, "Descending"),
            objects={
                "columnHeaders": properties(fontColor=color(TEAL), fontSize=literal(11)),
                "values": properties(fontSize=literal(11)),
            },
        )


def pages(root, run):
    filters = ["Tháng", "Bang"]
    overview = Page(
        root,
        1,
        "Tổng quan kinh doanh",
        "Doanh số hàng đã giao  •  Không gồm phí vận chuyển  •  Tháng đặt hàng và bang khách hàng",
        filters,
    )
    overview.cards(
        [
            ("Doanh số", "Doanh số · BRL"),
            ("Tổng đơn", "Tổng đơn hàng"),
            ("Giá trị đơn TB", "Giá trị đơn TB · BRL"),
            ("Tỷ lệ trễ", "Tỷ lệ giao trễ"),
        ]
    )
    overview.chart(0, "clusteredColumnChart", "Doanh số theo tháng · BRL", "Tháng", ["Doanh số"])
    overview.chart(
        1,
        "clusteredBarChart",
        "Doanh số theo bang · BRL",
        "Bang",
        ["Doanh số"],
        rank=True,
        tone=BLUE,
    )
    overview.table(
        "Số liệu theo tháng đặt hàng",
        ["Tháng", "Tổng đơn", "Đã giao", "Đã hủy", "Doanh số", "Giá trị đơn TB", "Tỷ lệ trễ"],
        "Tháng",
    )

    delivery = Page(
        root,
        2,
        "Chất lượng giao hàng",
        "Đơn trễ có ngày nhận sau ngày hẹn  •  Mẫu số chỉ gồm đơn đã giao có đủ hai ngày",
        filters,
    )
    delivery.cards(
        [
            ("Đã giao", "Đã giao"),
            ("Đủ ngày", "Đủ ngày để đo"),
            ("Giao trễ", "Đơn giao trễ"),
            ("Tỷ lệ trễ", "Tỷ lệ giao trễ"),
        ]
    )
    delivery.chart(0, "lineChart", "Tỷ lệ trễ theo tháng", "Tháng", ["Tỷ lệ trễ"], tone=ORANGE)
    delivery.chart(
        1,
        "clusteredBarChart",
        "Số đơn giao trễ theo bang",
        "Bang",
        ["Giao trễ"],
        rank=True,
        tone=ORANGE,
    )
    delivery.table(
        "Xem cùng số đơn đủ ngày khi so sánh các bang",
        [
            "Bang",
            "Đã giao",
            "Đủ ngày",
            "Thiếu ngày",
            "Giao trễ",
            "Tỷ lệ trễ",
            "Đã hủy",
            "Tỷ lệ hủy",
        ],
        "Giao trễ",
    )

    categories = Page(
        root,
        3,
        "Danh mục sản phẩm",
        "Theo sản phẩm đã giao  •  Chọn một nhóm trên biểu đồ để xem xu hướng  •  Tên gốc tiếng Bồ Đào Nha",
        filters,
    )
    categories.cards(
        [
            ("Doanh số nhóm", "Doanh số · BRL"),
            ("Sản phẩm", "Sản phẩm đã giao"),
            ("Số nhóm", "Số nhóm hàng"),
            ("Giá TB sản phẩm", "Giá TB sản phẩm · BRL"),
        ]
    )
    categories.chart(
        0, "clusteredBarChart", "Doanh số theo nhóm · BRL", "Danh mục", ["Doanh số nhóm"], rank=True
    )
    categories.chart(
        1, "lineChart", "Doanh số theo tháng · BRL", "Tháng", ["Doanh số nhóm"], tone=BLUE
    )
    categories.table(
        "Một đơn có thể thuộc nhiều nhóm, không cộng số đơn giữa các nhóm",
        ["Danh mục", "Doanh số nhóm", "Tỷ trọng", "Sản phẩm", "Đơn trong nhóm", "Giá TB sản phẩm"],
        "Doanh số nhóm",
    )

    forecast = Page(
        root,
        4,
        "Dự báo đơn ngày kế tiếp",
        f"Test toàn Brazil  •  {run.name}  •  MAE tính theo đơn/ngày",
        ["Tháng dự báo", "Nhóm ngày"],
    )
    forecast.cards(
        [
            ("Số ngày", "Số ngày đánh giá"),
            ("MAE tuần trước", "MAE cùng thứ tuần trước"),
            ("MAE Ridge", "MAE Ridge"),
            ("Giảm MAE", "Mức giảm MAE"),
        ]
    )
    forecast.chart(
        0,
        "lineChart",
        "Đơn đặt mỗi ngày · Test",
        "Ngày",
        ["Thực tế", "Ridge", "Cùng thứ tuần trước"],
    )
    forecast.chart(
        1,
        "clusteredColumnChart",
        "MAE theo nhóm ngày",
        "Nhóm ngày",
        ["MAE Ridge", "MAE tuần trước"],
    )
    forecast.table(
        "Sai lệch = Ridge trừ thực tế  •  Giá trị âm là dự báo thiếu",
        ["Ngày", "Nhóm ngày", "Thực tế", "Ridge", "Cùng thứ tuần trước", "Sai lệch", "MAE Ridge"],
        "MAE Ridge",
    )
    names = [p.name for p in (overview, delivery, categories, forecast)]
    save(
        root / "pages/pages.json",
        {"pageOrder": names, "activePageName": names[0]},
        REPORT + "pagesMetadata/1.0.0",
    )


def build(folder, run):
    data = model(run)
    folder.mkdir(parents=True, exist_ok=False)
    semantic = folder / "RetailFlow.SemanticModel"
    report = folder / "RetailFlow.Report"
    save(
        folder / "RetailFlow.pbip",
        {
            "version": "1.0",
            "artifacts": [{"report": {"path": report.name}}],
            "settings": {"enableAutoRecovery": True},
        },
        "pbip/pbipProperties/1.0.0",
    )
    save(
        semantic / "definition.pbism",
        {"version": "1.0", "settings": {}},
        "item/semanticModel/definitionProperties/1.0.0",
    )
    save(semantic / "model.bim", data)
    save(
        report / "definition.pbir",
        {"version": "4.0", "datasetReference": {"byPath": {"path": "../" + semantic.name}}},
        "item/report/definitionProperties/2.0.0",
    )
    root = report / "definition"
    save(root / "version.json", {"version": "2.0.0"}, REPORT + "versionMetadata/1.0.0")
    save(root / "report.json", {"themeCollection": {}}, REPORT + "report/2.0.0")
    pages(root, run)
    return {
        "run_id": run.name,
        "project": str(folder / "RetailFlow.pbip"),
        "pages": 4,
        "visuals": len(list(root.rglob("visual.json"))),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", type=Path, default=ROOT / "powerbi")
    args = parser.parse_args()
    run = run_path(load_config(), args.run_id)
    print(
        observed(
            "python -m scripts.build_powerbi " + " ".join(sys.argv[1:]),
            lambda: build(args.out, run),
            run_id=run.name,
        )
    )
