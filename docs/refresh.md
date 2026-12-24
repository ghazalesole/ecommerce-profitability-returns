# Refresh the order-level evidence

This reconstruction implements the definitions in the five saved project reviews. The SQL and tests run locally. The historical row files were unavailable during reconstruction, so the archived findings and any new refresh stay separate.

## Try the checks

Use Python 3.10 or later with SQLite 3.25 or later. Run from the project root. Only standard-library modules are needed.

```sh
python -m unittest discover -s tests -p test_pipeline.py
python -m pipeline --fixture --out build/example
```

The bundled fixture has **11 invented items**. One falls outside the reporting window. Two items share a completed order, one return falls exactly at 30 days and one falls a day later. The expected outputs include four distinct completed orders, $210 of completed sales and $115 of gross merchandise profit. These figures exist solely to test code. Keep the example output separate from all case-study figures.

## Refresh from a saved snapshot

Choose one source. The first command requires all six tables and reconciles to the August 12, 2026 archive. The second accepts an ordinary SQLite database, opened read-only.

```sh
python -m pipeline --csv-dir raw --check-baseline --out build/archived-check
python -m pipeline --sqlite raw/thelook.db --out build/refresh
```

For a different snapshot, pass its actual capture date and the first and last days of the complete months of interest. For example, for a hypothetical extract taken September 15, 2026, covering calendar 2025 orders, run the following.

```sh
python -m pipeline --csv-dir raw --start 2025-01-01 --end 2025-12-31 --as-of 2026-09-15 --window-days 30 --out build/2025
```

Use a consistent extract of Google's synthetic `bigquery-public-data.thelook_ecommerce` tables. Later exports may change historical orders and statuses. The as-of argument controls the follow-up cutoff. It cannot reconstruct older statuses from a newer file. The run assumes a full snapshot through the end of its UTC day. For an intraday extraction, inspect borderline deliveries separately.

| Table | Required fields |
|---|---|
| orders | order_id, user_id, status, num_of_item, created_at |
| order_items | id, order_id, user_id, product_id, inventory_item_id, status, sale_price, delivered_at, returned_at |
| inventory_items | id, product_id, cost |
| products | id, category |
| users, optional | id |
| distribution_centers, optional | id. Also supply products.distribution_center_id and inventory_items.product_distribution_center_id |

Use the table names as UTF-8 CSV filenames with a `.csv` extension and a header, or use those names inside SQLite. Extra columns are ignored. IDs are nonnegative integers. Dates and timestamps use ISO format with UTC assumed for zone-free values. Empty delivery and return timestamps are allowed. No customer names or contact information are needed.

## Read the outputs

The default period runs from February 1, 2019 through July 31, 2026, using the parent order's creation time in UTC. Source records remain unchanged. Calculations use unrounded sale price and matched inventory-unit cost in SQLite, with amounts formatted to cents only at export. Rates are fractions. Blank cells indicate an undefined result or a missing calendar month.

| File | What to inspect |
|---|---|
| manifest.json | Source type, dates, row counts, exclusions and archive check status |
| validation.csv | Integrity checks. Invalid keys, joins, quantities, price or cost stop the run before writing reports |
| overview.csv | Completed order and customer counts, sales, cost, profit, margin, average order value and return, cancellation and pipeline measures |
| status.csv | Merchandise value and item counts for each observed status |
| category.csv | Completed profit share, returned exposure share and item and value return rates |
| monthly.csv | A continuous monthly calendar. A missing month stays blank. A recorded month with no completions has zero sales |
| growth_bridge.csv | Dollar changes against the same month a year earlier when both months had completed orders |
| mature_returns.csv | Eligible delivery counts and fixed-window returns for each category versus all others combined |
| maturity_audit.csv | Eligible items and counts by exclusion reason across the full reporting period |

A successful rerun to the same generated directory replaces its reports. Use distinct paths for separate vintages. `--check-baseline` verifies the six source counts, reporting line count, portfolio KPIs and two leading category profits against archived records. It does not attest to byte-level identity or reproduce an original query file.

## Interpret a change

**Portfolio rates.** Return frequency divides returned items by completed plus returned items. The value rate uses their sale prices. Cancellation frequency divides cancelled items by all items. Processing and shipped value is open merchandise. Returned gross-profit exposure is returned sale price less matched merchandise cost. Actual refunds, recovered inventory value, handling costs and operating expenses are unavailable.

**Category review.** A large category can contribute substantial exposure simply because of scale. The separate follow-up analysis uses completed and returned items with valid delivery chronology and a full window after delivery. Returns at or before the deadline count. Later returns remain in the eligible denominator. Review the exclusion counts before trusting comparisons, especially for recent orders. Exposure in this file covers only in-window returns.

Compare each category with all other eligible items. The illustrative screen flags a category for review at a gap of at least two percentage points with at least 100 items in each group. These are adjustable business assumptions in `sql/04_mature_returns.sql`. The screen provides no statistical test. Recheck the ranking across time and product mix before recommending a pilot. A pilot should track 30-day returns and completed gross profit per assigned shopper. Include shoppers with no orders when calculating profit per shopper.

**Growth.** The sales bridge replaces order count, items per order and average realized unit price in sequence. The profit bridge combines the unit volume effect at prior unit profit with the same price and mix effect and the change in average unit cost at current volume. The program reconciles both bridges before rounding. Displayed components may differ by a cent. Product mix affects average price and cost, and the substitution order allocates interactions. Use the decomposition to guide investigation without inferring causation.
