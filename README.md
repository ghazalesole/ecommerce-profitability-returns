# E-commerce profitability & returns

**Ghazale Soleimani** · Independent business analytics project · SQL, Python, Power BI and DAX

[**Explore the live dashboard**](https://ghazalesole.github.io/ecommerce-profitability-returns/) · [Two-page case study](docs/TheLook_Case_Study.pdf) · [Analysis notebook](analysis/TheLook.ipynb) · [Power BI project](powerbi/README.md)

**Should a retailer spend $10,000 to reduce returns on its two most profitable categories?** I would keep Outerwear & Coats and Jeans in the assortment and investigate outerwear returns first. In the illustrative scenario below, these two categories support about **$3,800** in program costs over the full historical period.

[![At a 60% recovery share and $10,000 cost, the break-even reduction in exposure is 3.18% across the store and 13.16% for Outerwear and Jeans. The scenario assumes 5%.](docs/break_even.svg)](https://ghazalesole.github.io/ecommerce-profitability-returns/#simulator)

## What changed and where to look

- **Growth.** January–July gross profit rose from $179,742 in 2025 to $346,705 in 2026. Higher sales at the prior margin added $167,327. A small decline in margin offset $364.
- **Assortment.** Outerwear and Jeans earned $306,739, or 23.08% of completed gross profit. They accounted for 24.16% of gross profit tied to returns. Their combined item return rate was 29.07%, only 0.90 percentage points above the rest of the store.
- **Priority.** An average outerwear return carried $81 of gross profit exposure, compared with $45 for Jeans. Start by checking return reasons and comparing deliveries with the same 30-day follow-up.

## Test the decision

In the [break-even simulator](https://ghazalesole.github.io/ecommerce-profitability-returns/#simulator), switch **Eligible merchandise** from all categories to Outerwear & Coats + Jeans. The default scenario prevents 5% of historical exposure and retains 60% of the prevented amount as gross profit. The program costs $10,000 in either case.

| Eligible scope | Exposure | Profit retained | After program cost |
|---|---:|---:|---:|
| All categories | $524,316.76 | $15,729.50 | +$5,729.50 |
| Outerwear & Coats and Jeans | $126,662.38 | $3,799.87 | −$6,200.13 |

These are hypothetical amounts across February 2019 through July 2026. For an actual pilot, estimate exposure for the eligible audience and duration. If sizing is a common reason for returns, randomly assign shoppers to the existing page or an improved fit guide. Track gross profit per assigned visitor, conversion and 30-day returns.

## Inspect the analysis

| Component | What to review |
|---|---|
| [Data and KPI definitions](data/README.md) | Six archived summary tables, reporting windows and rounding checks |
| [SQL queries](sql/) and [refresh instructions](docs/refresh.md) | Order and item reconciliation, growth drivers and a fixed 30-day return window |
| [Python notebook](analysis/TheLook.ipynb) | Matched-period growth, return rates against all other categories and pilot economics |
| [Power BI source](powerbi/) | Four pages, embedded Power Query inputs, 46 DAX measures and a [validation query](powerbi/QA.dax) |

The [browser dashboard](https://ghazalesole.github.io/ecommerce-profitability-returns/) works without a Power BI account. To inspect the separate Power BI report, [download the repository](https://github.com/ghazalesole/ecommerce-profitability-returns/archive/refs/heads/main.zip), extract it, open `powerbi/TheLook.pbip` in Power BI Desktop and select **Refresh**. The source passed static checks. Desktop rendering and DAX execution still need verification.

### Run locally

From the project root, use Python 3.10+ with SQLite 3.25+. These checks and the dashboard build use the standard library.

```sh
python -m unittest discover -s tests
python analysis/metrics.py
python dashboard/build.py
python powerbi/verify.py
```

Open `docs/index.html` locally to use the dashboard offline.

## Data boundaries

This case uses Google's synthetic TheLook eCommerce dataset. Archived SQL results and an Excel pivot from the August 12, 2026 snapshot supply the figures for 29,807 completed orders. The original transaction files are unavailable. The reconstructed SQL pipeline is tested separately with artificial records. Historical rates may reflect unequal time to return. The figures exclude shipping, marketing, recovery and operating costs. They cannot establish net profit, realized losses or the impact of an intervention.
