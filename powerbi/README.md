# Profitability and returns in Power BI

[**Download project ZIP**](https://github.com/ghazalesole/ecommerce-profitability-returns/archive/refs/heads/main.zip) · [Live browser dashboard](https://ghazalesole.github.io/ecommerce-profitability-returns/) · [DAX checks](QA.dax) · [Case study](../docs/TheLook_Case_Study.pdf)

**Can a $10,000 returns pilot pay for itself?** At a 5% relative reduction and 60% conversion to kept sales, the model shows a $5,730 surplus storewide. Restricting the pilot to Outerwear & Coats and Jeans leaves a $6,200 shortfall. Both scenarios use the full historical period.

To open the report on Windows, extract the ZIP to a short path, open `powerbi/TheLook.pbip` in Power BI Desktop and select **Home → Refresh**. Keep the report and semantic model folders alongside the project file. Power Query loads the embedded tables without credentials or external data connections.

## Report pages

[Executive](#executive) · [Products](#products) · [Returns](#returns) · [Simulator](#simulator) · [Validation](#validation)

These captures show the [Desktop version used for validation](https://github.com/ghazalesole/ecommerce-profitability-returns/tree/f7e17e2776b41142ee7dcb3d9ea41f5eda24d3b6/powerbi). Products and Returns each show a selected category. Click a selected bar again to restore all ten rows.

### Executive

The cards cover 29,807 completed orders from February 2019 through July 2026. The trend and table show the latest 12 complete months. July sales rose 19.11% from June as order volume increased.

![Executive overview showing completed sales, gross profit, margin, average order value, monthly trends and merchandise by order status.](previews/executive.webp)

### Products

Select **Jeans** to see how volume affects profit. Jeans sold 2,910 items at $45.57 gross profit per item. Outerwear & Coats earned $79.19 per item and generated more profit on 2,199 items.

![Jeans selected in the profit ranking. Sales are $284.61K, gross profit is $132.60K, margin is 46.59% and share of store profit is 9.98%.](previews/products.webp)

### Returns

Select **Outerwear & Coats**. Customers returned 889 of 3,088 delivered items. The 28.79% return rate was 0.54 percentage points above all other categories combined. The $72,431 of gross profit associated with returned items measures exposure. Actual recovery and processing costs are unknown.

![Outerwear and Coats selected on the Returns page. Its exposure represents 13.81% of store exposure and its return rate is 28.79% versus 28.25% for other items.](previews/returns.webp)

### Simulator

Change **Scope** while holding the other three inputs fixed. The line shows how the outcome varies with the relative reduction in return exposure. The **After pilot cost** card shows the result at the selected reduction.

![Storewide scenario with a 5% reduction, 60% conversion and a $10,000 cost. The chart crosses break-even at a 3.18% reduction.](previews/simulator.webp)

| At a 5% relative reduction, 60% kept and $10,000 cost | All categories | Outerwear & Coats + Jeans |
|---|---:|---:|
| Historical exposure | $524,316.76 | $126,662.38 |
| Gross benefit | $15,729.50 | $3,799.87 |
| Benefit after pilot cost | +$5,729.50 | −$6,200.13 |
| Required relative reduction | 3.18% | 13.16% |

The model multiplies exposure by the relative reduction and the share converted to kept sales, then subtracts the pilot cost. A positive cost is unreachable at zero conversion. A free pilot breaks even at 0%. These hypothetical amounts span the full reporting window and cannot establish annual savings or realized impact.

## Validation

- **Power BI Desktop.** All four pages populated after refresh. All 12 checks in [QA.dax](QA.dax) returned true, covering financial totals, delivered and returned items, July results, both pilot scopes, zero conversion and zero spend. The screenshots show category filtering and the default simulator settings.
- **Layout revision.** The current project gives long category labels more room, adjusts chart text and table spacing, and hides redundant total rows. The semantic model, DAX and filter definitions are unchanged. The revised layout passed schema and offline checks. The captures above predate those formatting changes.
- **Reproduce the checks.** Run `python powerbi/verify.py` from the repository root. In Desktop, refresh the project, paste [QA.dax](QA.dax) into DAX query view and select **Run**. Expect one row of 12 true values. Use the page selections above to check interactions.

## How the model works

- **Baseline** and **Lifecycle** hold store totals and five order statuses. Rounded status values sum to one cent less than the reported total. The benchmark uses the reported total.
- **Monthly** holds August 2025 through July 2026. Margin is total profit divided by sales. The model displays the supplied growth and return rates for individual months.
- **Merchandise** filters **Product** and **Risk** through two active, one-way category relationships. The profit and return exposure rankings each contain ten categories. Nine overlap. Accessories appears only in the profit list and Shorts only in the exposure list. Store shares use the full portfolio denominator.
- **Return rate gap** compares the selected categories with the other delivered items. The model subtracts selected delivered and returned counts from store totals before computing the comparison rate. The gap is in percentage points.
- **Scope**, **Reduction**, **Conversion** and **Budget** supply independent scenario inputs. **Sensitivity** supplies the chart axis. Months and categories stay separate because the archived tables do not contain monthly category breakdowns.

## Refreshing the source

Refresh reloads the embedded snapshot. For a new snapshot, follow the [data refresh guide](../docs/refresh.md), replace the embedded inputs in Power Query and reconcile the benchmarks and report text. Keep both category rankings and rebuild the category dimension from their union.

The project includes the [report definition](TheLook.Report/) and [semantic model](TheLook.SemanticModel/). See Microsoft's [Power BI project documentation](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) for format details.
