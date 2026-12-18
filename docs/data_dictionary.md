# Data dictionary

Rows: 41,188
Date range: May 2008 to November 2010. The source file stores month and weekday. Year is assigned from file order and that published window.
Missing values: the source file has no blank cells. Unknown categories are kept and counted below.

| Column | Type | Meaning | Blank cells | Unknown labels |
|---|---|---|---:|---:|
| contact_id | integer | Row number in file order, starting at 1. The source file is ordered by contact date. | 0 | 0 |
| age | integer | Client age in years. | 0 | 0 |
| job | text | Client occupation. | 0 | 0 |
| marital | text | Marital status. divorced includes widowed. | 0 | 0 |
| education | text | Highest education level. | 0 | 0 |
| default | text | Whether the client has credit in default. | 0 | 0 |
| housing | text | Whether the client has a housing loan. | 0 | 0 |
| loan | text | Whether the client has a personal loan. | 0 | 0 |
| contact | text | Channel of the last contact: cellular or telephone. | 0 | 0 |
| month | text | Month of the last contact. | 0 | 0 |
| day_of_week | text | Weekday of the last contact. | 0 | 0 |
| duration | integer | Last contact duration in seconds. Known only after the call. | 0 | 0 |
| campaign | integer | Contacts made during this campaign for this client, including the last contact. | 0 | 0 |
| pdays | integer | Days since the client was last contacted in a previous campaign. 999 means not previously contacted. | 0 | 0 |
| previous | integer | Contacts made before this campaign for this client. | 0 | 0 |
| poutcome | text | Outcome of the previous campaign. | 0 | 0 |
| emp_var_rate | number | Employment variation rate, quarterly indicator. | 0 | 0 |
| cons_price_idx | number | Consumer price index, monthly indicator. | 0 | 0 |
| cons_conf_idx | number | Consumer confidence index, monthly indicator. | 0 | 0 |
| euribor3m | number | Euribor 3-month rate, daily indicator. | 0 | 0 |
| nr_employed | number | Number of employees, quarterly indicator. | 0 | 0 |
| y | text | Whether the client subscribed a term deposit. | 0 | 0 |
| campaign_year | integer | Year assigned from file order and the published window May 2008 to November 2010. The source file has month and weekday only. | 0 | 0 |
| subscribed | integer | 1 if y is yes, otherwise 0. | 0 | 0 |
| previously_contacted | integer | 1 if pdays is not 999, otherwise 0. | 0 | 0 |
| duration_min | number | Duration in minutes, duration divided by 60. | 0 | 0 |
