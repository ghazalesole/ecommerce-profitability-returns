"""Run with python -m pipeline --help from the project root."""

import argparse
import csv
import json
import math
import sqlite3
import sys
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from .ingest import load

HERE = Path(__file__).resolve().parent
SQL = HERE.parent / "sql"
FIXTURE = HERE / "fixture"
REPORTS = ("overview", "status", "monthly", "category", "mature_returns",
           "maturity_audit", "growth_bridge", "validation")
MONEY = set("""sales cost gross_profit aov ordered_value returned_value return_exposure
               pipeline_value merchandise_value sales_change profit_change order_effect
               basket_effect price_mix_effect unit_volume_effect cost_mix_effect""".split())
START, END, AS_OF = map(date.fromisoformat, ("2019-02-01", "2026-07-31", "2026-08-12"))


def verify_baseline(db, counts):
    expected = dict(products=29120, inventory_items=487668, users=100000,
                    distribution_centers=10, orders=124925, order_items=180485)
    if counts != expected:
        raise ValueError("Source counts do not match the six archived tables")
    checks = dict(completed_orders=29807, completed_customers=26350, completed_items=43150,
                  sales=2557327.38, cost=1228544.35, gross_profit=1328783.03, aov=85.80,
                  ordered_value=10191805.08, returned_value=1007096.82, return_exposure=524316.76,
                  pipeline_items=85548, pipeline_value=5081964.96, gross_margin=.5196,
                  item_return_rate=.2828, value_return_rate=.2825, cancellation_rate=.1501)
    row = db.execute("SELECT * FROM overview").fetchone()
    for name, target in checks.items():
        digits = 4 if name.endswith(("_rate", "_margin")) else 2
        if row[name] is None or round(row[name], digits) != target:
            raise ValueError(f"{name} mismatch: {row[name]} vs archived {target}")
    top = db.execute("SELECT category, ROUND(gross_profit, 2) FROM category "
                     "ORDER BY gross_profit DESC LIMIT 2").fetchall()
    if [tuple(r) for r in top] != [("Outerwear & Coats", 174139.80), ("Jeans", 132599.21)]:
        raise ValueError("Top category names or profit do not reconcile")
    if db.execute("SELECT COUNT(*) FROM items").fetchone()[0] != 171447:
        raise ValueError("Reporting row count differs from archived total")


def execute(db, filename):
    db.executescript((SQL / filename).read_text(encoding="utf-8"))


def analyze(db, counts, config, check):
    db.execute("CREATE TABLE config(start TEXT, end TEXT, as_of TEXT, window_days INTEGER)")
    db.execute("INSERT INTO config VALUES (:start, :end, :as_of, :window_days)", config)
    execute(db, "01_grain.sql")
    db.execute("CREATE TABLE audit AS SELECT * FROM validation")
    for table, key, dimension in [
        ("orders", "user_id", "users"),
        ("products", "distribution_center_id", "distribution_centers"),
        ("inventory_items", "product_distribution_center_id", "distribution_centers")
    ]:
        if dimension in counts:
            db.execute(f"""INSERT INTO audit SELECT ?, COUNT(*) FROM {table} s
                          LEFT JOIN {dimension} d ON s.{key} = d.id WHERE d.id IS NULL""",
                       (f"{table}.{key} to {dimension}",))
    bad = [f"{r[0]} ({r[1]})" for r in db.execute("SELECT * FROM audit WHERE violations > 0")]
    if bad:
        raise ValueError("Input reconciliation failed: " + ", ".join(bad))
    execute(db, "02_items.sql")
    total, inside = db.execute("SELECT COUNT(*), SUM(in_period) FROM item_fact").fetchone()
    if total != counts["order_items"] or not inside:
        raise ValueError("Join changed item count or reporting period has no rows")
    for script in ("03_results.sql", "04_mature_returns.sql", "05_growth_bridge.sql"):
        execute(db, script)
    for row in db.execute("SELECT * FROM growth_bridge"):
        for name, amount in (
            ("sales_change", row["order_effect"] + row["basket_effect"] + row["price_mix_effect"]),
            ("profit_change", row["unit_volume_effect"] + row["price_mix_effect"] + row["cost_mix_effect"])
        ):
            if not math.isclose(amount, row[name], abs_tol=1e-6):
                raise ValueError(f"{name} bridge failed to reconcile in {row['month']}")
    if check:
        verify_baseline(db, counts)
    config.update(input_rows=counts, reporting_rows=inside, outside_period=total - inside,
                  archived_check="passed" if check else "not requested")


def render(name, value):
    if isinstance(value, float):
        return f"{value:.2f}".replace("-0.00", "0.00") if name in MONEY else f"{value:.10f}"
    return value


def export(db, folder, config):
    if folder.exists() and any(folder.iterdir()):
        prior = folder / "manifest.json"
        if not prior.is_file() or json.loads(prior.read_text(encoding="utf-8")).get(
                "generator") != config["generator"]:
            raise ValueError("Choose a new or empty output directory")
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder) as tmp:
        for report in REPORTS:
            view = "audit" if report == "validation" else report
            rows = db.execute(f"SELECT * FROM {view}")
            keys = [c[0] for c in rows.description]
            with (Path(tmp) / (report + ".csv")).open("w", encoding="utf-8", newline="") as f:
                out = csv.writer(f)
                out.writerow(keys)
                out.writerows([render(k, v) for k, v in zip(keys, row)] for row in rows)
        manifest = Path(tmp) / "manifest.json"
        manifest.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        for p in Path(tmp).glob("*.csv"):
            p.replace(folder / p.name)
        manifest.replace(folder / manifest.name)


def main(argv=None):
    p = argparse.ArgumentParser(description="Rebuild the profitability and returns extracts")
    choice = p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--csv-dir", type=Path, help="Folder with one CSV per source table")
    choice.add_argument("--sqlite", type=Path, help="Read-only SQLite snapshot")
    choice.add_argument("--fixture", action="store_true", help="Use the invented software test data")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--start", type=date.fromisoformat, default=START)
    p.add_argument("--end", type=date.fromisoformat, default=END)
    p.add_argument("--as-of", type=date.fromisoformat, default=AS_OF)
    p.add_argument("--window-days", type=int, default=30)
    p.add_argument("--check-baseline", action="store_true", help="Require the archived six-table totals")
    args = p.parse_args(argv)
    if not (args.start <= args.end <= args.as_of and args.start.day == 1
            and (args.end + timedelta(days=1)).day == 1 and 1 <= args.window_days <= 365):
        raise ValueError("Supply full calendar months ending by the snapshot day and 1 to 365 follow-up days")
    if args.check_baseline and (args.start, args.end, args.as_of) != (START, END, AS_OF):
        raise ValueError("Archived comparison requires the default dates")
    directory = FIXTURE if args.fixture else args.csv_dir
    source = "sqlite" if args.sqlite else "fixture" if directory.resolve() == FIXTURE else "csv"
    config = dict(generator="thelook-refresh-v1", source=source, start=str(args.start),
                  end=str(args.end), as_of=str(args.as_of), window_days=args.window_days)
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        counts = load(db, directory, args.sqlite)
        analyze(db, counts, config, args.check_baseline)
        export(db, args.out, config)
    label = "INVENTED TEST FIXTURE" if source == "fixture" else source
    print(f"{label} | {config['reporting_rows']} reporting rows | {args.out}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error, csv.Error, OverflowError) as error:
        sys.exit(f"Refresh failed: {error}")
