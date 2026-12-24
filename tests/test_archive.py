"""Checks for archived results, independent of the pipeline's artificial test rows."""
import unittest
from decimal import Decimal as D
from analysis.metrics import tables, matching_periods, compare, calculate, evaluate, ROOT
from dashboard.build import render

class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tables()
        cls.o = cls.t["overview"][0]
        cls.states = {r["status"]:r for r in cls.t["status"]}

    def test_reported_totals(self):
        o = self.o
        self.assertEqual(o["sales"] - o["cost"],o["gross_profit"])
        self.assertEqual(round(o["gross_profit"]/o["sales"]*100,2),o["gross_margin_pct"])
        self.assertEqual(round(o["sales"]/o["completed_orders"],2),o["aov"])
        for name in ["sales","gross_profit"]:
            self.assertEqual(sum(r[name] for r in self.t["annual"]),o[name])

    def test_status_bridge(self):
        s, o = self.states,self.o
        self.assertEqual(set(s),{"Complete","Shipped","Processing","Cancelled","Returned"})
        self.assertEqual(sum(r["items"] for r in s.values()),171447)
        self.assertEqual(o["ordered_value"]-sum(r["merchandise_value"] for r in s.values()),D(".01"))
        self.assertEqual(s["Complete"]["orders"],o["completed_orders"])
        self.assertEqual(s["Complete"]["items"],o["completed_items"])
        self.assertEqual(s["Complete"]["merchandise_value"],o["sales"])
        self.assertEqual(s["Returned"]["merchandise_value"],o["returned_value"])
        for field,key in [("items","pipeline_items"),("merchandise_value","pipeline_value")]:
            self.assertEqual(sum(s[name][field] for name in ["Shipped","Processing"]),o[key])

    def test_rates_use_correct_denominators(self):
        for field,metric in [("items","item_return_pct"),("merchandise_value","value_return_pct")]:
            back=self.states["Returned"][field]
            self.assertEqual(round(100*back/(back+self.states["Complete"][field]),2),self.o[metric])
        self.assertEqual(round(100*self.states['Cancelled']['items']/171447,2),self.o["cancellation_pct"])

    def test_latest_months(self):
        rows = self.t["monthly"]
        self.assertEqual([r["month"] for r in rows],
                         [f"2025-{m:02}" for m in range(8,13)]+[f"2026-{m:02}" for m in range(1,8)])
        for i,row in enumerate(rows):
            self.assertEqual(round(100*row['gross_profit']/row['sales'],2), row["gross_margin_pct"])
            if i:
                self.assertEqual(round(100*(row["sales"]/rows[i-1]["sales"]-1),2),row["mom_pct"])
        ytd = self.t["annual"][-1]
        self.assertEqual(ytd["sales"],sum(r["sales"] for r in rows[-7:]))
        self.assertEqual(sum(r["gross_profit"] for r in rows[-7:])-ytd["gross_profit"],D(".01"))

    def test_growth_reconciles(self):
        result = matching_periods(self.t)
        self.assertEqual(result["prior"]["gross_profit"],D("179742.38"))
        self.assertEqual(round(result["sales_effect"]+result["margin_effect"],2),
                         result["current"]["gross_profit"]-result["prior"]["gross_profit"])
        self.assertEqual(round(result["margin_effect"],2),D("-363.57"))

    def test_independent_rankings(self):
        p = {r["category"]:r for r in self.t["products"]}
        r = {r["category"]:r for r in self.t["returns"]}
        self.assertEqual(set(p)-set(r),{"Accessories"})
        self.assertEqual(set(r)-set(p),{"Shorts"})
        self.assertEqual(len(set(p)&set(r)),9)
        for k,x in p.items():
            self.assertEqual(round(100*x["gross_profit"]/x["sales"],2),x["gross_margin_pct"])
            if k in r:
                self.assertEqual(x["completed_items"],r[k]["completed_items"])
                self.assertEqual(x["item_return_pct"],r[k]["item_return_pct"])
        for k,x in r.items():
            self.assertEqual(round(100*compare(self.t,[k])["rate"],2),x["item_return_pct"])
        for d,k in [(p,"gross_profit"),(r,"return_exposure")]:
            vals = [v[k] for v in d.values()]
            self.assertEqual(vals,sorted(vals,reverse=True))

    def test_portfolio_denominator(self):
        pair=compare(self.t,["Outerwear & Coats","Jeans"])
        self.assertEqual(pair["delivered"],7203)
        self.assertEqual(pair["other_delivered"],52958)
        self.assertEqual(pair["returned"],2094)
        self.assertEqual(pair["other_returned"],14917)
        self.assertEqual(round(pair["gap_pp"],2),D("0.90"))
        with self.assertRaises(ValueError):
            compare(self.t,["Accessories"])

    def test_scope_switch(self):
        a = calculate()
        for name,net,cut in [("store_case","5729.50","3.18"),("pair_case","-6200.13","13.16")]:
            self.assertEqual(round(a[name]["after_cost"],2),D(net))
            self.assertEqual(round(a[name]["breakeven"]*100,2),D(cut))

    def test_limits(self):
        for v in [D("-0.01"),D("1.01")]:
            with self.assertRaises(ValueError):
                evaluate(D("100"),reduction=v)
        self.assertIsNone(evaluate(D("100"),kept=0)["breakeven"])
        self.assertEqual(evaluate(D("100"),kept=0,cost=0)["breakeven"],0)
        self.assertEqual(evaluate(D("100"),reduction=0)["after_cost"],-10000)

    def test_embedded_data_is_current(self):
        self.assertEqual(render(),(ROOT/"docs/index.html").read_text(encoding="utf8"))

if __name__ == "__main__":
    unittest.main()
