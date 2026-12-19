# Term deposit conversion | Power BI

Author: Chitrang

Open [Deposits.pbix](Deposits.pbix) in Power BI Desktop. The data snapshot is embedded. No refresh or sign-in is required to explore it locally.

Outbound campaigns   /   Conversion per contact   /   Campaign years reconstructed from month order.

- **Executive Summary**: filter the four cards and two charts using the three dropdowns. Select a chart mark to cross-filter.
- **Deep Dive**: compare the distributions and use the segment table to inspect the underlying groups.
- **Details**: filter and sort individual records. Filters are local to each page.

## Validation

Saved with Power BI Desktop and reopened as a PBIX. Checked all three page views, the embedded model, and 12 DAX measures against independent aggregations of the analysis records, overall and in each of 4 dimension filters. Filter definitions, DAX queries and expected results are in [checks.json](checks.json). Displayed values can be rounded.

SHA-256: `0aee3ab66c4933ce1b7dd7ce14fccd2f66e9e43241885711e7ca05825282e747`

## Measures and full-sample values

- **Conversion**: `AVERAGE(Activity[Subscription flag])` — 0.112654
- **Contacts**: `COUNTROWS(Activity)` — 41,188
- **Subscriptions**: `SUM(Activity[Subscription flag])` — 4,640
- **Mean call seconds**: `AVERAGE(Activity[Call seconds])` — 258.28501
- **Mean attempts**: `AVERAGE(Activity[Attempts])` — 2.567593
- **Median age**: `MEDIAN(Activity[Age])` — 38
- **Total call seconds**: `SUM(Activity[Call seconds])` — 10,638,243
- **Prior contacts**: `SUM(Activity[Prior calls])` — 7,124
- **Average age**: `AVERAGE(Activity[Age])` — 40.02406
- **Median duration**: `MEDIAN(Activity[Call seconds])` — 180
- **Max attempts**: `MAX(Activity[Attempts])` — 56
- **Occupations**: `DISTINCTCOUNT(Activity[Occupation])` — 12

## Editable project

The [Deposits.pbip](Deposits.pbip) here is the source for this report. The original scaffold one directory up is separate. The csv folder is a snapshot. To refresh on another computer, update the local File.Contents paths in Power Query or the source TMDL tables to that folder, then use Home → Refresh. Rebuilding the repository's original analysis does not overwrite this release.
