# E-commerce profitability & returns

**Ghazale Soleimani** · Business analytics · SQL, Python, Power BI and DAX

[**Live dashboard**](https://ghazalesole.github.io/ecommerce-profitability-returns/) · [Power BI report](powerbi/README.md#report-pages) · [Two-page case study](docs/TheLook_Case_Study.pdf) · [Analysis notebook](analysis/TheLook.ipynb)

**Should a retailer spend $10,000 to reduce returns on its two most profitable categories?** I would defer the pilot. Under the scenario below, Outerwear & Coats and Jeans together could cover only **$3,800** of spending over the entire historical period. I would investigate outerwear returns first.

[![With 60% of avoided exposure retained and a $10,000 cost, break-even requires a 3.18% reduction storewide or 13.16% for Outerwear and Jeans. The scenario assumes 5%.](docs/break_even.svg)](https://ghazalesole.github.io/ecommerce-profitability-returns/#simulator)

## What drives the decision

- **Profit concentration.** Outerwear and Jeans earned $306,739, or 23.08% of completed gross profit. Together they accounted for 24.16% of gross profit tied to returns. Their combined item return rate was 29.07%, only 0.90 percentage points above the rest of the store.
- **Where to investigate.** An average outerwear return carried $81 of gross profit exposure, compared with $45 for Jeans. Check return reasons and compare deliveries with the same 30-day follow-up before changing the assortment.
- **Growth.** January–July gross profit rose from $179,742 in 2025 to $346,705 in 2026. Higher sales at the prior margin added $167,327. A small decline in margin offset $364.

## Test the decision

The [break-even simulator](https://ghazalesole.github.io/ecommerce-profitability-returns/#simulator) opens with **Outerwear & Coats + Jeans** selected. To compare the storewide result, choose **All categories** under **Eligible merchandise**. Both scenarios assume the pilot prevents 5% of historical return exposure, 60% of that amount becomes retained gross profit and the pilot costs $10,000.

| Eligible merchandise | Gross profit tied to returns | Profit retained | After pilot cost |
|---|---:|---:|---:|
| Outerwear & Coats and Jeans | $126,662.38 | $3,799.87 | −$6,200.13 |
| All categories | $524,316.76 | $15,729.50 | +$5,729.50 |

These scenarios cover February 2019 through July 2026. For a real pilot, first estimate exposure for the eligible audience and test period. If sizing is a common reason for returns, randomly assign shoppers to the existing product page or one with an improved fit guide. Track gross profit per assigned visitor, conversion and 30-day returns.

## Power BI report

[View all four pages and filter examples](powerbi/README.md#report-pages) · [Download project ZIP](https://github.com/ghazalesole/ecommerce-profitability-returns/archive/refs/heads/main.zip) · [Review the DAX checks](powerbi/QA.dax)

[![Power BI Executive page with $2.56M in completed sales, $1.33M in gross profit, a 51.96% gross margin and $85.80 average order value.](powerbi/previews/executive.webp)](powerbi/README.md#report-pages)

All 12 DAX checks passed in Power BI Desktop, including both pilot scenarios. To run the report, extract the ZIP, open `powerbi/TheLook.pbip` and select **Home → Refresh**. The [browser dashboard](https://ghazalesole.github.io/ecommerce-profitability-returns/) works without Power BI.

## Inspect the analysis

| Component | What to review |
|---|---|
| [Data and KPI definitions](data/README.md) | Six archived summary tables, reporting windows and rounding checks |
| [SQL queries](sql/) and [refresh instructions](docs/refresh.md) | Order and item reconciliation, growth drivers and a fixed 30-day return window |
| [Python notebook](analysis/TheLook.ipynb) | Matched-period growth, category comparisons and pilot economics |
| [Power BI source](powerbi/) | Embedded Power Query inputs, two category relationships and 46 DAX measures |

### Run locally

From the project root, use Python 3.10+ with SQLite 3.25+. The tests and dashboard build use the standard library.

```sh
python -m unittest discover -s tests
python analysis/metrics.py
python dashboard/build.py
python powerbi/verify.py
```

Open `docs/index.html` to use the dashboard offline.

## Data boundaries

This case uses Google's synthetic TheLook eCommerce dataset. Archived SQL results and an Excel pivot from the August 12, 2026 snapshot supply the figures for 29,807 completed orders. The original transaction files are unavailable. The reconstructed SQL pipeline is tested separately with artificial records. Historical rates may reflect unequal time to return. The figures exclude shipping, marketing, recovery and operating costs. They cannot establish net profit, realized losses or the impact of an intervention.
