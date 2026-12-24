"""Fast end-to-end checks on invented records only."""

import csv
import io
import json
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path

from pipeline.__main__ import FIXTURE, main, execute


class RefreshTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.base = Path(scratch.name)
        self.src = self.base / "csv"
        self.out = self.base / "reports"
        shutil.copytree(FIXTURE, self.src)

    def run_cli(self, *args, source=None):
        with redirect_stdout(io.StringIO()):
            main([*(source or ["--csv-dir", str(self.src)]), "--out", str(self.out), *args])

    def patch(self, table, before, after):
        file = self.src / (table + ".csv")
        old = file.read_text(encoding="utf-8")
        self.assertIn(before, old)
        file.write_text(old.replace(before, after, 1), encoding="utf-8")

    def rows(self, report):
        with (self.out / (report + ".csv")).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_distinct_orders_and_non_completed_statuses(self):
        self.run_cli(source=["--fixture"])
        meta = json.loads((self.out / "manifest.json").read_text())
        self.assertEqual((meta["source"], meta["reporting_rows"], meta["outside_period"]),
                         ("fixture", 10, 1))
        k = self.rows("overview")[0]
        self.assertEqual([k[x] for x in ("completed_orders", "completed_items", "completed_customers",
                                         "sales", "cost", "gross_profit", "aov")],
                         ["4", "5", "2", "210.00", "95.00", "115.00", "52.50"])
        self.assertEqual(k["pipeline_value"], "100.00")
        self.assertEqual(k["return_exposure"], "60.00")
        self.assertEqual(float(k["ordered_value"]), sum(float(r["merchandise_value"]) for r in self.rows("status")))
        self.assertAlmostEqual(float(k["item_return_rate"]), 2 / 7)
        self.assertAlmostEqual(float(k["value_return_rate"]), 125 / 335)
        self.assertAlmostEqual(float(k["cancellation_rate"]), .1)
        groups = self.rows("category")
        self.assertAlmostEqual(sum(float(r["profit_share"]) for r in groups), 1)
        self.assertEqual(groups[-1]["item_return_rate"], "")

    def test_followup_boundaries_and_leave_one_out(self):
        self.run_cli()
        a, b, c = self.rows("mature_returns")
        self.assertEqual(a["eligible_items"], "4")  # Recent July delivery excluded.
        self.assertEqual(a["returned_within_window"], "1")  # Exactly 30 days.
        self.assertEqual(b["returned_within_window"], "0")  # 31 days.
        self.assertAlmostEqual(float(b["rest_rate"]), .25)
        self.assertEqual(c["return_rate"], "")
        self.assertEqual(a["screen"], "Too few items")
        self.run_cli("--window-days", "31")
        self.assertEqual(self.rows("mature_returns")[1]["returned_within_window"], "1")

    def test_invalid_dates_do_not_count_as_nonreturns(self):
        self.patch("order_items", "2026-06-21", "2026-05-21")
        self.patch("order_items", "2026-05-25", "")
        self.run_cli()
        audit = {r["reason"]: r["items"] for r in self.rows("maturity_audit")}
        self.assertEqual(audit["Invalid delivery"], "1")
        self.assertEqual(audit["Invalid return timestamp"], "1")
        self.assertEqual(audit["Eligible"], "4")

    def test_calendar_gaps_and_two_growth_bridges(self):
        self.run_cli()
        rows = {r["month"]: r for r in self.rows("monthly")}
        self.assertEqual(rows["2026-04"]["sales"], "")
        self.assertEqual(rows["2026-05"]["sales_mom"], "")
        self.assertEqual(rows["2026-06"]["sales"], "0.00")
        self.assertEqual(rows["2026-07"]["sales_mom"], "")
        self.assertAlmostEqual(float(rows["2026-05"]["sales_yoy"]), 2.75)
        bridge = self.rows("growth_bridge")[0]
        self.assertEqual([float(bridge[k]) for k in ("order_effect", "basket_effect", "price_mix_effect",
                                                     "sales_change", "unit_volume_effect", "cost_mix_effect",
                                                     "profit_change")], [40, 40, 30, 110, 40, 0, 70])

    def test_calendar_uses_utc_parent_order_day(self):
        self.patch("orders", "2026-08-01", "2026-08-01T01:00:00+02:00")
        self.run_cli()
        self.assertEqual(self.rows("overview")[0]["sales"], "1210.00")

    def test_round_only_after_aggregation(self):
        self.patch("inventory_items", "1,1,20,1", "1,1,20.004,1")
        self.patch("inventory_items", "2,1,30,1", "2,1,30.004,1")
        self.run_cli()
        self.assertEqual(self.rows("overview")[0]["gross_profit"], "114.99")

    def test_bad_join_does_not_overwrite_reports(self):
        self.run_cli()
        before = (self.out / "overview.csv").read_bytes()
        self.patch("inventory_items", "2,1,30,1", "2,2,30,1")
        with self.assertRaisesRegex(ValueError, "inventory unit"):
            self.run_cli()
        self.assertEqual((self.out / "overview.csv").read_bytes(), before)

    def test_reject_unmatched_customer(self):
        self.patch("users", "5\n", "6\n")
        with self.assertRaisesRegex(ValueError, "user_id"):
            self.run_cli()

    def test_reject_quantity_mismatch(self):
        self.patch("orders", "Complete,2,", "Complete,3,")
        with self.assertRaisesRegex(ValueError, "quantities"):
            self.run_cli()

    def test_reject_duplicate_inventory_match(self):
        self.patch("order_items", "2,2,1,1,2,", "2,2,1,1,1,")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "inventory_item_id"):
            self.run_cli()

    def test_reject_nonfinite_price(self):
        self.patch("order_items", ",60,", ",NaN,")
        with self.assertRaisesRegex(ValueError, "positive finite"):
            self.run_cli()

    def test_reject_archived_claim_and_incomplete_dates(self):
        with self.assertRaisesRegex(ValueError, "six archived tables"):
            self.run_cli("--check-baseline", source=["--fixture"])
        with self.assertRaisesRegex(ValueError, "full calendar months"):
            self.run_cli("--end", "2026-07-30")
        self.assertFalse(self.out.exists())

    def test_screen_threshold_with_equal_group_sizes(self):
        # Directly exercise the SQL edge at 100 in each group and a 2 percentage point gap.
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE config(as_of, window_days);
                INSERT INTO config VALUES ('2026-07-31', 30);
                CREATE TABLE items(category, kept, sent_back, ordered_at, delivered_at, returned_at,
                                   sale_price, cost);
            """)
            for category, n_returns in (("A", 12), ("B", 10)):
                db.executemany("INSERT INTO items VALUES (?, ?, ?, '2026-01-01', '2026-01-04', ?, 20, 15)",
                               ((category, i >= n_returns, i < n_returns,
                                 "2026-01-06" if i < n_returns else None) for i in range(100)))
            execute(db, "04_mature_returns.sql")
            result = dict(db.execute("SELECT category, screen FROM mature_returns"))
            self.assertEqual(result, {"A": "Review", "B": "Monitor"})

    def test_omit_optional_dimensions_and_no_completed_orders(self):
        for table in ("users", "distribution_centers"):
            (self.src / (table + ".csv")).unlink()
        self.run_cli("--start", "2026-06-01", "--end", "2026-06-30")
        kpi = self.rows("overview")[0]
        self.assertEqual(kpi["pipeline_items"], "1")
        self.assertEqual(kpi["completed_orders"], "0")
        for key in ("aov", "gross_margin", "item_return_rate", "value_return_rate"):
            self.assertEqual(kpi[key], "")

    def test_sqlite_read_only_csv_parity_and_repeated_runs(self):
        path = self.base / "snapshot.db"
        with closing(sqlite3.connect(path)) as db:
            for file in self.src.glob("*.csv"):
                with file.open(encoding="utf-8") as f:
                    rows = csv.reader(f)
                    columns = next(rows)
                    db.execute(f"CREATE TABLE {file.stem} ({','.join(columns)})")
                    db.executemany(f"INSERT INTO {file.stem} VALUES ({','.join('?' for _ in columns)})", rows)
            db.commit()
        before = path.read_bytes()
        self.run_cli()
        outputs = {file: file.read_bytes() for file in self.out.glob("*.csv")}
        self.run_cli(source=["--sqlite", str(path)])
        self.assertEqual(before, path.read_bytes())
        self.assertEqual(outputs, {file: file.read_bytes() for file in self.out.glob("*.csv")})


if __name__ == "__main__":
    unittest.main()
