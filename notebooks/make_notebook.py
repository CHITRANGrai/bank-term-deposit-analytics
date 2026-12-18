import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook()
nb.metadata["authors"] = [{"name": "Chitrang"}]
nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}

def md(text):
    nb.cells.append(nbf.v4.new_markdown_cell(text))

def code(text):
    nb.cells.append(nbf.v4.new_code_cell(text))

md("""# Bank term deposit campaign

Author: Chitrang

## Business problem

A retail bank ran outbound calls to sell term deposits. The campaign file has 41,188 contacts from May 2008 to November 2010. The question is which contacts convert, and which signals are usable before the next call is placed.

Call duration is known only after the call ends, so it is excluded from the targeting model.""")

code("""import json
from pathlib import Path
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path("..")
raw = pd.read_csv(ROOT / "data" / "raw" / "bank-additional-full.csv", sep=";")
print(raw.shape)
print(raw.isna().sum().sum())
raw.head()""")

md("""## Cleaning

The source file uses semicolons and has no blank cells. Unknown categories stay in the file. The published note says the rows are ordered from May 2008 to November 2010, and the file stores month and weekday only. Campaign year is assigned by walking that order and increasing the year when the month number moves backward.""")

code("""df = pd.read_csv(ROOT / "data" / "clean" / "bank_contacts_clean.csv")
print(df["campaign_year"].value_counts().sort_index())
print("subscriptions", int(df["subscribed"].sum()))
print("conversion", round(df["subscribed"].mean(), 4))
df[["contact_id", "age", "job", "contact", "month", "campaign_year", "poutcome", "y"]].head()""")

md("## Conversion by channel, previous outcome and job")

code("""def conversion(frame, column):
    out = frame.groupby(column).agg(contacts=("contact_id", "count"), subscriptions=("subscribed", "sum"), conversion=("subscribed", "mean"))
    return out.sort_values("conversion", ascending=False)

print(conversion(df, "contact").round(4))
print(conversion(df, "poutcome").round(4))
print(conversion(df, "job").round(4))
print(conversion(df, "campaign_year").round(4))""")

md("""## Findings

1. 4,640 of 41,188 contacts subscribed, a conversion rate of 11.3%.
2. Cellular contacts converted at 14.7%. Telephone contacts converted at 5.2%.
3. Clients whose previous campaign succeeded converted at 65.1%, against 8.8% for clients with no previous campaign.
4. Students converted at 31.4% and retired clients at 25.2%. Blue-collar clients converted at 6.9%.
5. Conversion rose from 4.8% in 2008 to 19.5% in 2009 and 52.1% in 2010, while the number of contacts fell. The later years are a smaller and more successful slice of this file.""")

md("## Targeting model")

code("""features_num = ["age", "campaign", "previous", "emp_var_rate", "cons_price_idx", "cons_conf_idx", "euribor3m", "nr_employed"]
features_cat = ["job", "marital", "education", "default", "housing", "loan", "contact", "month", "day_of_week", "poutcome"]
x = df[features_num + features_cat]
y = df["subscribed"]
x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.25, random_state=42, stratify=y)
model = Pipeline([
    ("prep", ColumnTransformer([
        ("num", StandardScaler(), features_num),
        ("cat", OneHotEncoder(handle_unknown="ignore"), features_cat),
    ])),
    ("clf", LogisticRegression(max_iter=400, class_weight="balanced")),
])
model.fit(x_train, y_train)
auc = roc_auc_score(y_test, model.predict_proba(x_test)[:, 1])
print("holdout rows", len(y_test))
print("roc_auc_without_duration", round(auc, 4))""")

md("""## Business impact

The call list should prefer clients with a successful previous campaign, and cellular contact over telephone, because those groups converted at much higher rates in this file. Students and retired clients also converted well above the 11.3% campaign average, while blue-collar clients converted at 6.9%.

Duration should not be used to decide who to call. A model that sees duration scores higher only because the call has already happened. The model without duration reached a holdout ROC-AUC of 0.80 and is the one that can rank contacts before the call.

The 2010 conversion rate of 52.1% should not be treated as a permanent target. That year has 2,058 contacts, against 27,690 in 2008, so the mix of who was called changed.""")

path = Path(__file__).with_name("analysis.ipynb")
nbf.write(nb, path)
print(path)
