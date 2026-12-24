"""Offline consistency test for the packaged Power BI source. Uses Python 3.10+."""
import csv
from decimal import Decimal
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(table):
    """Read only literal #table rows, never execute M code."""
    source = table["partitions"][0]["source"]
    assert source["type"] == "m"
    expr = [line.strip() for line in source["expression"]]
    names = [c["sourceColumn"] for c in table["columns"]]
    assert re.findall(r'"([^"]+)"', expr[1]) == names
    rows = []
    for row in expr[2:expr.index("}),")]:
        value = row.rstrip(",")
        values = json.loads("[" + value[1:-1] + "]", parse_float=Decimal)
        assert len(names) == len(values), table["name"]
        rows.append(values)
    return rows


def check_extract(data):
    # Column order in the M queries. Rates with a _pct suffix are in 0–100 units.
    mapping = {
        "Baseline": ("overview", "completed_orders completed_customers completed_items "
                     "ordered_value sales cost return_exposure"),
        "Lifecycle": ("status", "status items orders merchandise_value"),
        "Monthly": ("monthly", "month completed_orders sales gross_profit "
                    "item_return_pct mom_pct yoy_pct"),
        "Product": ("products", "category completed_items sales gross_profit item_return_pct"),
        "Risk": ("returns", "category completed_items returned_items returned_value return_exposure"),
    }
    for key, (file, fields) in mapping.items():
        with (ROOT.parent / "data" / f"{file}.csv").open(encoding="utf-8-sig", newline="") as src:
            expected = [
                [r[k] if k in ("status", "month", "category") else Decimal(r[k])
                 for k in fields.split()] for r in csv.DictReader(src)
            ]
        assert expected == data[key], f"{file}.csv and the embedded {key} extract differ"

    names = [r[0] for r in data["Merchandise"]]
    assert len(set(names)) == len(names) == 11
    assert set(names) == {r[0] for r in data["Product"] + data["Risk"]}
    assert len(data["Monthly"]) == 12
    first = data["Baseline"][0]
    assert first[4] - first[5] == Decimal("1328783.03")
    assert first[3] - sum(row[3] for row in data["Lifecycle"]) == Decimal("0.01")
    pair = sum(r[4] for r in data["Risk"] if r[0] in {"Jeans", "Outerwear & Coats"})
    assert pair == Decimal("126662.38")
    for exposure, expected, threshold in (
        (first[6], "5729.50", "3.18"), (pair, "-6200.13", "13.16")
    ):
        net = exposure * Decimal("0.05") * Decimal("0.60") - 10000
        assert net.quantize(Decimal("0.01")) == Decimal(expected)
        required_pct = 100 * Decimal(10000) / (exposure * Decimal("0.60"))
        assert round(required_pct, 2) == Decimal(threshold)


def check_model(model, tables):
    fields = {t: {c["name"] for c in table["columns"]} for t, table in tables.items()}
    measures = {m["name"]: t for t, table in tables.items() for m in table.get("measures", [])}
    assert len(measures) == sum(len(t.get("measures", [])) for t in tables.values())
    for t in tables.values():
        for m in t.get("measures", []):
            # Detect dangling measure and fully qualified column references.
            for tab, field in re.findall(r"(?:'([^']+)')?\[([^\]]+)\]", m["expression"]):
                assert field in (fields[tab] if tab else measures), (m["name"], tab, field)
    rels = model["relationships"]
    assert len(rels) == 2
    assert {(r["fromTable"], r["toTable"]) for r in rels} == {
        ("Product", "Merchandise"), ("Risk", "Merchandise")}
    for r in rels:
        assert r.get("isActive", True) is True
        assert r["crossFilteringBehavior"] == "oneDirection"
        assert (r["fromCardinality"], r["toCardinality"]) == ("many", "one")
        assert r["fromColumn"] == r["toColumn"] == "Category"
        for end in ("from", "to"):
            assert r[end + "Column"] in fields[r[end + "Table"]]
    return fields, measures


def check_report(report, fields, measures, data):
    pages = report / "definition" / "pages"
    order = load(pages / "pages.json")["pageOrder"]
    assert order == ["Executive", "Products", "Returns", "Simulator"]
    all_names = set()
    initial = {}
    for name in order:
        page = load(pages / name / "page.json")
        assert page["name"] == name
        boxes = []
        for p in (pages / name / "visuals").glob("*/visual.json"):
            obj = load(p)
            assert p.parent.name == obj["name"] and obj["name"] not in all_names
            all_names.add(obj["name"])
            pos = obj["position"]
            x, y = pos["x"], pos["y"]
            end_x, end_y = x + pos["width"], y + pos["height"]
            assert 0 <= x < end_x <= page["width"] and 0 <= y < end_y <= page["height"]
            for a, b, c, d in boxes:
                assert x >= c or y >= d or end_x <= a or end_y <= b, p
            boxes.append((x, y, end_x, end_y))
            visual = obj["visual"]
            query = visual.get("query", {})
            selected = []
            for role in query.get("queryState", {}).values():
                for proj in role["projections"]:
                    selected.append(proj["field"])
                    kind, binding = next(iter(proj["field"].items()))
                    table = binding["Expression"]["SourceRef"]["Entity"]
                    prop = binding["Property"]
                    if kind == "Measure":
                        assert measures[prop] == table, (p, prop)
                    else:
                        assert kind == "Column" and prop in fields[table], (p, prop)
            for sort in query.get("sortDefinition", {}).get("sort", []):
                assert sort["field"] in selected, p
            if visual["visualType"] == "slicer":
                f = visual["objects"]["general"][0]["properties"]["filter"]["filter"]
                table = f["From"][0]["Entity"]
                condition = f["Where"][0]["Condition"]["In"]
                value = condition["Values"][0][0]["Literal"]["Value"].strip("'")
                assert value in {row[0] for row in data[table]}
                initial[table] = value
    assert initial == {"Scope": "All categories", "Budget": "$10,000",
                       "Conversion": "60%", "Reduction": "5%"}
    return len(all_names)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable the assertions.")
    project = load(ROOT / "TheLook.pbip")
    report = ROOT / project["artifacts"][0]["report"]["path"]
    reference = load(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
    model_path = (report / reference).resolve()
    assert load(model_path / "definition.pbism")["version"] == "1.0"
    model = load(model_path / "model.bim")["model"]
    tables = {t["name"]: t for t in model["tables"]}
    data = {name: records(t) for name, t in tables.items()}
    check_extract(data)
    fields, measures = check_model(model, tables)
    count = check_report(report, fields, measures, data)
    print(f"Passed offline checks for {len(tables)} tables, {len(measures)} measures, "
          f"4 pages and {count} visual containers. Desktop execution is separate.")


if __name__ == "__main__":
    main()
