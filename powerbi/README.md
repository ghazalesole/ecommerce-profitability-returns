# Profitability and returns in Power BI

Open **TheLook.pbip** in Power BI Desktop on Windows. Keep both adjacent folders in place. Select **Home → Refresh** to load the tables. The model includes its own Power Query inputs. Opening the project requires no credentials, network connection to the data source or edits to local paths. Use a short extraction path on Windows.

This is a Power BI project in source form. The report uses PBIR and the semantic model uses TMSL. The package has passed static checks. Loading, visual rendering and DAX execution still need a Power BI Desktop check. Save a local PBIX from Desktop if a single-file copy is needed.

## Follow the decision

| Page | Try this | What to check |
|---|---|---|
| Executive | Select July 2026 in the detail table. | The two trend lines show completed sales and gross profit. The four top cards and the status chart retain the full historical window. |
| Products | Select Jeans on the profit chart. | Gross profit is $132,599.21 on sales of $284,607.41. The category margin is 46.59%. |
| Returns | Select Outerwear & Coats on the exposure chart. | Exposure is $72,430.63 and the item rate is 28.79%. Compare the category with every other delivered item before prioritizing it. |
| Simulator | Switch the scope from all categories to Outerwear & Coats + Jeans. | The same assumptions change the outcome after pilot cost from $5,729.50 to −$6,200.13. Check the break-even thresholds below. |

The business question is whether a pilot could plausibly cover its cost. The simulator applies a relative reduction to the selected amount of gross profit associated with returned merchandise. It then assumes some avoided returns convert to sales that customers keep. This is a proportional scenario over the full reporting window. It gives no estimate of actual cash losses, future lift or annual savings.

| At a 5% relative reduction, 60% kept and $10,000 cost | All categories | Outerwear & Coats + Jeans |
|---|---:|---:|
| Historical exposure | $524,316.76 | $126,662.38 |
| Gross benefit | $15,729.50 | $3,799.87 |
| Benefit after pilot cost | $5,729.50 | −$6,200.13 |
| Required relative reduction | 3.18% | 13.16% |

The four dropdowns set scope, reduction (0–20% in 1-point steps), conversion (0–100% in 5-point steps) and pilot cost ($0–20,000 in $500 steps). The line sweeps all reductions using the other three inputs. With zero kept share and positive spend, break-even is unreachable. With zero spend it is 0%.

## How the model works

- **Baseline** and **Lifecycle** hold all-store totals and the five status rows for February 2019 through July 2026. The sum of rounded status values differs from the reported total by one cent. The benchmark uses the reported total.
- **Monthly** contains the twelve available complete months from August 2025 through July 2026. Month labels sort chronologically. The model calculates gross margin as total profit divided by sales. It displays the source growth and return percentages only at a single month.
- **Merchandise** filters **Product** and **Risk** through two active, one-way category relationships. Each list contains ten categories. Nine overlap. Accessories is unique to the profit list and Shorts to the exposure list. A missing ranking means the relevant aggregate is unavailable. Cards start with the displayed ten categories. Store shares use the full portfolio denominator.
- The category comparison subtracts the selected delivered and returned counts from their store totals, then computes the remaining items’ return rate. The gap is expressed in percentage points. Account for differences in return windows and item mix before choosing an intervention.
- **Scope**, **Reduction**, **Conversion** and **Budget** are disconnected assumptions. **Sensitivity** supplies the chart axis. These inputs affect hypothetical outcomes only.

The available tables have different grains. Joining months to categories would invent a breakdown that the saved aggregates cannot support. The independent benchmarks intentionally stay fixed when a month or category is selected.

## Verify and refresh

1. From this folder, run `python verify.py` with Python 3.10 or later. The offline checks compare embedded values with the five source CSVs in the adjacent data folder, look for unresolved report and measure references, test selection defaults and check visual bounds. They also check the default and two-category cases independently.
2. In Desktop, refresh and run the contents of **QA.dax** in DAX query view. Each indicator should return true. Click the four selections above to inspect filters and labels. Desktop may reserialize project metadata when saved, so keep the source copy for comparison.
3. A refresh reloads the embedded historical figures. Running the separate SQL pipeline or editing a CSV does not replace them. For a new snapshot, create a copy, replace the embedded inputs in Power Query and reconcile every fixed benchmark and narrative before release. Use the same date window for all tables. Retain the two category rankings independently, and rebuild the shared category list from their union.

Microsoft documents the [project format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview), [report definitions](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) and [semantic models](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset).
