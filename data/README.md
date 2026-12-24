# Evidence and coverage

These are transcriptions of the independent project's August 2026 results from Google's synthetic TheLook eCommerce dataset. They preserve the displayed precision. The case uses the validated aggregate totals and does not interpolate missing periods. The mockup graphics and the separate course team project are excluded.

## Source register

Original result captures are identified by date and time in the archive. Only aggregate rows are distributed. No individual customer data appears in the case.

| Table | Coverage | Evidence |
|---|---|---|
| [overview.csv](overview.csv) | Full reporting period, one row | Corrected SQL, Aug 13 at 10:08:49 and 10:08:55. Return and open values at 10:11:51 and 10:11:57. Final reconciliation at 10:49:34. Checked against Phase 5 |
| [status.csv](status.csv) | All five statuses | SQL, Aug 13 at 10:10:25. Excel pivot, Aug 14 at 12:11:15 |
| [monthly.csv](monthly.csv) | 12 months, Aug 2025 through Jul 2026 | SQL, Aug 13 at 10:17:17 and 10:17:26. The year-over-year column follows the saved descending row order. Both were reordered to chronological order together |
| [annual.csv](annual.csv) | Calendar years with partial first and last years | Completed-order pivot, Aug 14 at 11:23:26. Coverage boundaries follow the Phase 3 reporting policy |
| [products.csv](products.csv) | Ten highest gross profit categories | SQL, Aug 13 at 10:19:26 and 10:19:38 |
| [returns.csv](returns.csv) | Ten largest amounts of returned profit exposure | SQL, Aug 13 at 10:22:09 |

## Reconciliation policy

The original snapshot dated August 12, 2026 had 922,208 rows across six tables, including 124,925 orders and 180,485 items. Full reporting months use the parent order creation date from February 2019 through July 2026, covering 171,447 items. January 2019 and August 2026 are incomplete. The source snapshots and original SQL files are unavailable in this package. The SQL folder is a reconstruction of the documented business rules.

- Round totals at the end. The initial archived item-rounding result of $1,328,777.55 was superseded by $1,328,783.03, calculated as $2,557,327.38 less $1,228,544.35.
- The five rounded status values sum to $10,191,805.07. The independently reported total is $10,191,805.08. Monthly gross profits for Jan–Jul 2026 sum to $346,705.38. The corresponding pivot reports $346,705.37. Preserve both one-cent differences and use the original overall and year totals.
- The January–July 2025 comparison subtracts the five available August–December 2025 amounts from the full 2025 pivot. The equivalent 2026 comparison takes the partial-year pivot directly. The earlier monthly values underlying the twelve archived year-over-year rates are unavailable for independent verification.
- The category lists cover different subsets of 26 categories. Accessories appears only in the profit list and Shorts only in the exposure list. Never add distinct category order counts to estimate total orders. The rest-of-store benchmark subtracts selected counts from all 60,161 delivered units. It includes categories outside the rankings.
- Amounts are USD. Archive fields ending in `_pct` are percentages on a 0–100 scale. The separate refresh exports supply fractional rates, documented in [refresh instructions](../docs/refresh.md).

## Metric definitions

| Measure | Calculation and limits |
|---|---|
| Completed sales | Sum of item sale prices for Complete items |
| Gross merchandise profit | Completed sales less matched inventory-unit cost. Excludes shipping, marketing, payment processing, tax and overhead |
| Margin | Aggregate gross profit divided by aggregate sales |
| Average order | Completed sales divided by distinct completed orders |
| Item and value return rates | Returned items or dollars divided by Complete plus Returned items or dollars |
| Returned profit exposure | Returned sale price less matched cost. No refund, recovery or restocking cost data are available |
| Pipeline | Shipped plus Processing merchandise at the snapshot. This measure alone cannot establish a fulfillment delay |
| Cancellation rate | Cancelled items divided by all items |
| Change in percentage points | Subtract the unrounded group percentages, then round the result |

The 30-day return analysis in the reconstructed SQL needs delivery and return timestamps. Historical rates here reflect the original statuses and may give recent purchases less opportunity to return.
