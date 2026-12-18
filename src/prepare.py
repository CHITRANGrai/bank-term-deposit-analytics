"""Clean the UCI bank marketing file and write the portfolio artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
INK = "14221C"
GREEN = "0F6E56"
CREAM = "F4F6F4"


def load_clean() -> pd.DataFrame:
    df = pd.read_csv(RAW, sep=";")
    df.columns = [c.replace(".", "_") for c in df.columns]
    df.insert(0, "contact_id", range(1, len(df) + 1))
    year = 2008
    prev = MONTHS.index(df.loc[0, "month"])
    years = []
    for month in df["month"]:
        idx = MONTHS.index(month)
        if idx < prev:
            year += 1
        years.append(year)
        prev = idx
    df["campaign_year"] = years
    df["subscribed"] = (df["y"] == "yes").astype(int)
    df["previously_contacted"] = (df["pdays"] != 999).astype(int)
    df["duration_min"] = (df["duration"] / 60).round(2)
    return df


def rate(frame: pd.DataFrame) -> float:
    return float(frame["subscribed"].mean()) if len(frame) else 0.0


def build_insights(df: pd.DataFrame) -> dict:
    features_num = ["age", "campaign", "previous", "emp_var_rate", "cons_price_idx", "cons_conf_idx", "euribor3m", "nr_employed"]
    features_cat = ["job", "marital", "education", "default", "housing", "loan", "contact", "month", "day_of_week", "poutcome"]
    x = df[features_num + features_cat]
    y = df["subscribed"]
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.25, random_state=42, stratify=y)
    model = Pipeline(
        [
            (
                "prep",
                ColumnTransformer(
                    [
                        ("num", StandardScaler(), features_num),
                        ("cat", OneHotEncoder(handle_unknown="ignore"), features_cat),
                    ]
                ),
            ),
            ("clf", LogisticRegression(max_iter=400, class_weight="balanced")),
        ]
    )
    model.fit(x_train, y_train)
    auc = float(roc_auc_score(y_test, model.predict_proba(x_test)[:, 1]))
    leak = Pipeline(
        [
            (
                "prep",
                ColumnTransformer(
                    [
                        ("num", StandardScaler(), features_num + ["duration"]),
                        ("cat", OneHotEncoder(handle_unknown="ignore"), features_cat),
                    ]
                ),
            ),
            ("clf", LogisticRegression(max_iter=400, class_weight="balanced")),
        ]
    )
    leak.fit(x_train.assign(duration=df.loc[x_train.index, "duration"]), y_train)
    leak_auc = float(
        roc_auc_score(
            y_test,
            leak.predict_proba(x_test.assign(duration=df.loc[x_test.index, "duration"]))[:, 1],
        )
    )

    by_job = (
        df.groupby("job")
        .agg(contacts=("contact_id", "count"), subscriptions=("subscribed", "sum"), conversion=("subscribed", "mean"))
        .reset_index()
        .sort_values("conversion", ascending=False)
    )
    by_month = (
        df.groupby(["campaign_year", "month"], sort=False)
        .agg(contacts=("contact_id", "count"), subscriptions=("subscribed", "sum"), conversion=("subscribed", "mean"))
        .reset_index()
    )
    by_year = (
        df.groupby("campaign_year")
        .agg(contacts=("contact_id", "count"), subscriptions=("subscribed", "sum"), conversion=("subscribed", "mean"))
        .reset_index()
    )
    by_contact = (
        df.groupby("contact")
        .agg(contacts=("contact_id", "count"), subscriptions=("subscribed", "sum"), conversion=("subscribed", "mean"))
        .reset_index()
    )
    by_outcome = (
        df.groupby("poutcome")
        .agg(contacts=("contact_id", "count"), subscriptions=("subscribed", "sum"), conversion=("subscribed", "mean"))
        .reset_index()
    )
    by_edu = (
        df.groupby("education")
        .agg(contacts=("contact_id", "count"), subscriptions=("subscribed", "sum"), conversion=("subscribed", "mean"))
        .reset_index()
        .sort_values("conversion", ascending=False)
    )

    insights = {
        "rows": int(len(df)),
        "subscriptions": int(df["subscribed"].sum()),
        "conversion": rate(df),
        "median_age": float(df["age"].median()),
        "median_duration_sec": float(df["duration"].median()),
        "cellular_contacts": int((df["contact"] == "cellular").sum()),
        "telephone_contacts": int((df["contact"] == "telephone").sum()),
        "cellular_conversion": rate(df[df["contact"] == "cellular"]),
        "telephone_conversion": rate(df[df["contact"] == "telephone"]),
        "prior_success_contacts": int((df["poutcome"] == "success").sum()),
        "prior_success_conversion": rate(df[df["poutcome"] == "success"]),
        "no_prior_conversion": rate(df[df["poutcome"] == "nonexistent"]),
        "student_conversion": rate(df[df["job"] == "student"]),
        "retired_conversion": rate(df[df["job"] == "retired"]),
        "blue_collar_conversion": rate(df[df["job"] == "blue-collar"]),
        "model_auc_no_duration": auc,
        "model_auc_with_duration": leak_auc,
        "model_holdout_rows": int(len(y_test)),
        "by_job": by_job.to_dict(orient="records"),
        "by_month": by_month.to_dict(orient="records"),
        "by_year": by_year.to_dict(orient="records"),
        "by_contact": by_contact.to_dict(orient="records"),
        "by_outcome": by_outcome.to_dict(orient="records"),
        "by_education": by_edu.to_dict(orient="records"),
        "unknown_counts": {
            col: int((df[col] == "unknown").sum())
            for col in ["job", "marital", "education", "default", "housing", "loan"]
        },
    }
    return insights


def write_dictionary(df: pd.DataFrame) -> None:
    meanings = {
        "contact_id": ("integer", "Row number in file order, starting at 1. The source file is ordered by contact date."),
        "age": ("integer", "Client age in years."),
        "job": ("text", "Client occupation."),
        "marital": ("text", "Marital status. divorced includes widowed."),
        "education": ("text", "Highest education level."),
        "default": ("text", "Whether the client has credit in default."),
        "housing": ("text", "Whether the client has a housing loan."),
        "loan": ("text", "Whether the client has a personal loan."),
        "contact": ("text", "Channel of the last contact: cellular or telephone."),
        "month": ("text", "Month of the last contact."),
        "day_of_week": ("text", "Weekday of the last contact."),
        "duration": ("integer", "Last contact duration in seconds. Known only after the call."),
        "campaign": ("integer", "Contacts made during this campaign for this client, including the last contact."),
        "pdays": ("integer", "Days since the client was last contacted in a previous campaign. 999 means not previously contacted."),
        "previous": ("integer", "Contacts made before this campaign for this client."),
        "poutcome": ("text", "Outcome of the previous campaign."),
        "emp_var_rate": ("number", "Employment variation rate, quarterly indicator."),
        "cons_price_idx": ("number", "Consumer price index, monthly indicator."),
        "cons_conf_idx": ("number", "Consumer confidence index, monthly indicator."),
        "euribor3m": ("number", "Euribor 3-month rate, daily indicator."),
        "nr_employed": ("number", "Number of employees, quarterly indicator."),
        "y": ("text", "Whether the client subscribed a term deposit."),
        "campaign_year": ("integer", "Year assigned from file order and the published window May 2008 to November 2010. The source file has month and weekday only."),
        "subscribed": ("integer", "1 if y is yes, otherwise 0."),
        "previously_contacted": ("integer", "1 if pdays is not 999, otherwise 0."),
        "duration_min": ("number", "Duration in minutes, duration divided by 60."),
    }
    lines = [
        "# Data dictionary",
        "",
        f"Rows: {len(df):,}",
        "Date range: May 2008 to November 2010. The source file stores month and weekday. Year is assigned from file order and that published window.",
        "Missing values: the source file has no blank cells. Unknown categories are kept and counted below.",
        "",
        "| Column | Type | Meaning | Blank cells | Unknown labels |",
        "|---|---|---|---:|---:|",
    ]
    for col in df.columns:
        kind, meaning = meanings[col]
        blanks = int(df[col].isna().sum())
        unknown = int((df[col] == "unknown").sum()) if df[col].dtype == object else 0
        lines.append(f"| {col} | {kind} | {meaning} | {blanks} | {unknown} |")
    (ROOT / "docs" / "data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def style_header(ws, row, cols, fill):
    for col in range(1, cols + 1):
        cell = ws.cell(row, col)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.alignment = Alignment(vertical="center")


def write_excel(df: pd.DataFrame, insights: dict) -> None:
    wb = Workbook()
    wb.properties.creator = "Chitrang"
    wb.properties.lastModifiedBy = "Chitrang"
    wb.properties.title = "Bank term deposit analytics"
    wb.properties.subject = "Prepared by Chitrang"

    cover = wb.active
    cover.title = "Cover"
    cover["A1"] = "Bank term deposit campaign"
    cover["A1"].font = Font(name="Calibri", size=22, bold=True, color=INK)
    cover["A3"] = "Author: Chitrang"
    cover["A4"] = "Use the Dashboard sheet. Year, job and contact dropdowns filter the KPI formulas."
    cover["A5"] = "Pivot tables and slicers are not created by this workbook. Add them in Excel if you want them."
    cover["A7"] = "Sheets"
    cover["A8"] = "Raw Data holds the source columns as an Excel table."
    cover["A9"] = "Cleaned Data adds campaign year, a subscribed flag and duration in minutes."
    cover["A10"] = "Data Dictionary lists every cleaned column."
    cover["A11"] = "Calculations holds the formulas used by the dashboard."
    cover["A12"] = "Dashboard shows conversion KPIs and charts."
    cover.column_dimensions["A"].width = 88

    raw = pd.read_csv(RAW, sep=";")
    raw_ws = wb.create_sheet("Raw Data")
    for r in dataframe_to_rows(raw, index=False, header=True):
        raw_ws.append(r)
    style_header(raw_ws, 1, raw.shape[1], INK)
    raw_ws.auto_filter.ref = f"A1:{get_column_letter(raw.shape[1])}{len(raw) + 1}"
    raw_ws.add_table(
        Table(
            displayName="RawContacts",
            ref=f"A1:{get_column_letter(raw.shape[1])}{len(raw) + 1}",
            tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True),
        )
    )

    clean_cols = [
        "contact_id", "age", "job", "marital", "education", "default", "housing", "loan",
        "contact", "month", "day_of_week", "duration", "campaign", "pdays", "previous",
        "poutcome", "emp_var_rate", "cons_price_idx", "cons_conf_idx", "euribor3m",
        "nr_employed", "y", "campaign_year", "subscribed", "duration_min",
    ]
    clean = df[clean_cols].copy()
    clean_ws = wb.create_sheet("Cleaned Data")
    for r in dataframe_to_rows(clean.drop(columns=["subscribed", "duration_min"]), index=False, header=True):
        clean_ws.append(r)
    clean_ws.cell(1, 24, "subscribed")
    clean_ws.cell(1, 25, "duration_min")
    style_header(clean_ws, 1, 25, GREEN)
    for i in range(2, len(clean) + 2):
        clean_ws.cell(i, 24, f'=IF(V{i}="yes",1,0)')
        clean_ws.cell(i, 25, f"=L{i}/60")
    clean_ws.add_table(
        Table(
            displayName="CleanContacts",
            ref=f"A1:Y{len(clean) + 1}",
            tableStyleInfo=TableStyleInfo(name="TableStyleMedium7", showRowStripes=True),
        )
    )
    clean_ws.conditional_formatting.add(
        f"X2:X{len(clean) + 1}",
        ColorScaleRule(start_type="num", start_value=0, start_color="F4F6F4", end_type="num", end_value=1, end_color="0F6E56"),
    )

    dict_ws = wb.create_sheet("Data Dictionary")
    dict_ws.append(["Column", "Meaning", "Blank cells", "Unknown labels"])
    style_header(dict_ws, 1, 4, INK)
    meanings = {
        "contact_id": "Row number in file order.",
        "age": "Client age in years.",
        "job": "Client occupation.",
        "marital": "Marital status.",
        "education": "Education level.",
        "default": "Credit in default.",
        "housing": "Housing loan.",
        "loan": "Personal loan.",
        "contact": "Contact channel.",
        "month": "Month of last contact.",
        "day_of_week": "Weekday of last contact.",
        "duration": "Last call duration in seconds.",
        "campaign": "Contacts in this campaign.",
        "pdays": "Days since previous contact. 999 means none.",
        "previous": "Contacts before this campaign.",
        "poutcome": "Previous campaign outcome.",
        "emp_var_rate": "Employment variation rate.",
        "cons_price_idx": "Consumer price index.",
        "cons_conf_idx": "Consumer confidence index.",
        "euribor3m": "Euribor 3-month rate.",
        "nr_employed": "Number of employees.",
        "y": "Term deposit subscription.",
        "campaign_year": "Year assigned from file order and the May 2008 to November 2010 window.",
        "subscribed": "Formula: 1 if y is yes.",
        "duration_min": "Formula: duration divided by 60.",
    }
    for col in clean_cols:
        blanks = int(df[col].isna().sum()) if col in df.columns else 0
        unknown = int((df[col] == "unknown").sum()) if col in df.columns and df[col].dtype == object else 0
        dict_ws.append([col, meanings[col], blanks, unknown])
    dict_ws.column_dimensions["A"].width = 22
    dict_ws.column_dimensions["B"].width = 78

    lists = wb.create_sheet("Lists")
    lists["A1"] = "Year"
    lists["B1"] = "Job"
    lists["C1"] = "Contact"
    years = ["All", 2008, 2009, 2010]
    jobs = ["All"] + sorted(df["job"].unique())
    contacts = ["All", "cellular", "telephone"]
    for i, value in enumerate(years, start=2):
        lists.cell(i, 1, value)
    for i, value in enumerate(jobs, start=2):
        lists.cell(i, 2, value)
    for i, value in enumerate(contacts, start=2):
        lists.cell(i, 3, value)
    lists.sheet_state = "hidden"

    calc = wb.create_sheet("Calculations")
    calc["A1"] = "Filter year"
    calc["B1"] = "All"
    calc["A2"] = "Filter job"
    calc["B2"] = "All"
    calc["A3"] = "Filter contact"
    calc["B3"] = "All"
    # Cleaned columns: C job, I contact, W campaign_year, X subscribed
    year_test = 'IF(Dashboard!$B$2="All",CleanContacts[campaign_year],Dashboard!$B$2)'
    job_test = 'IF(Dashboard!$B$3="All",CleanContacts[job],Dashboard!$B$3)'
    contact_test = 'IF(Dashboard!$B$4="All",CleanContacts[contact],Dashboard!$B$4)'
    match = f"(CleanContacts[campaign_year]={year_test})*(CleanContacts[job]={job_test})*(CleanContacts[contact]={contact_test})"
    calc["A5"] = "Contacts"
    calc["B5"] = f"=SUMPRODUCT({match})"
    calc["A6"] = "Subscriptions"
    calc["B6"] = f"=SUMPRODUCT((CleanContacts[subscribed])*{match})"
    calc["A7"] = "Conversion"
    calc["B7"] = "=IF(B5=0,NA(),B6/B5)"
    calc["A8"] = "Cellular conversion"
    calc["B8"] = (
        '=IF(SUMPRODUCT((CleanContacts[contact]="cellular")*(CleanContacts[campaign_year]=IF(Dashboard!$B$2="All",CleanContacts[campaign_year],Dashboard!$B$2))*(CleanContacts[job]=IF(Dashboard!$B$3="All",CleanContacts[job],Dashboard!$B$3)))=0,NA(),'
        'SUMPRODUCT((CleanContacts[subscribed])*(CleanContacts[contact]="cellular")*(CleanContacts[campaign_year]=IF(Dashboard!$B$2="All",CleanContacts[campaign_year],Dashboard!$B$2))*(CleanContacts[job]=IF(Dashboard!$B$3="All",CleanContacts[job],Dashboard!$B$3)))/'
        'SUMPRODUCT((CleanContacts[contact]="cellular")*(CleanContacts[campaign_year]=IF(Dashboard!$B$2="All",CleanContacts[campaign_year],Dashboard!$B$2))*(CleanContacts[job]=IF(Dashboard!$B$3="All",CleanContacts[job],Dashboard!$B$3))))'
    )
    calc["A10"] = "Job"
    calc["B10"] = "Contacts"
    calc["C10"] = "Subscriptions"
    calc["D10"] = "Conversion"
    for i, job in enumerate(sorted(df["job"].unique()), start=11):
        calc.cell(i, 1, job)
        calc.cell(i, 2, f'=SUMPRODUCT((CleanContacts[job]=A{i})*(CleanContacts[campaign_year]=IF(Dashboard!$B$2="All",CleanContacts[campaign_year],Dashboard!$B$2))*(CleanContacts[contact]=IF(Dashboard!$B$4="All",CleanContacts[contact],Dashboard!$B$4)))')
        calc.cell(i, 3, f'=SUMPRODUCT((CleanContacts[subscribed])*(CleanContacts[job]=A{i})*(CleanContacts[campaign_year]=IF(Dashboard!$B$2="All",CleanContacts[campaign_year],Dashboard!$B$2))*(CleanContacts[contact]=IF(Dashboard!$B$4="All",CleanContacts[contact],Dashboard!$B$4)))')
        calc.cell(i, 4, f"=IF(B{i}=0,NA(),C{i}/B{i})")
    calc["A25"] = "Year"
    calc["B25"] = "Contacts"
    calc["C25"] = "Subscriptions"
    calc["D25"] = "Conversion"
    for i, year in enumerate([2008, 2009, 2010], start=26):
        calc.cell(i, 1, year)
        calc.cell(i, 2, f'=SUMPRODUCT((CleanContacts[campaign_year]=A{i})*(CleanContacts[job]=IF(Dashboard!$B$3="All",CleanContacts[job],Dashboard!$B$3))*(CleanContacts[contact]=IF(Dashboard!$B$4="All",CleanContacts[contact],Dashboard!$B$4)))')
        calc.cell(i, 3, f'=SUMPRODUCT((CleanContacts[subscribed])*(CleanContacts[campaign_year]=A{i})*(CleanContacts[job]=IF(Dashboard!$B$3="All",CleanContacts[job],Dashboard!$B$3))*(CleanContacts[contact]=IF(Dashboard!$B$4="All",CleanContacts[contact],Dashboard!$B$4)))')
        calc.cell(i, 4, f"=IF(B{i}=0,NA(),C{i}/B{i})")
    calc["B7"].number_format = "0.0%"
    calc["B8"].number_format = "0.0%"
    for row in range(11, 23):
        calc.cell(row, 4).number_format = "0.0%"
    for row in range(26, 29):
        calc.cell(row, 4).number_format = "0.0%"

    dash = wb.create_sheet("Dashboard", 1)
    dash["A1"] = "Term deposit conversion"
    dash["A1"].font = Font(name="Calibri", size=20, bold=True, color=INK)
    dash["A2"] = "Year"
    dash["B2"] = "All"
    dash["A3"] = "Job"
    dash["B3"] = "All"
    dash["A4"] = "Contact"
    dash["B4"] = "All"
    dash["A6"] = "Contacts"
    dash["B6"] = "=Calculations!B5"
    dash["A7"] = "Subscriptions"
    dash["B7"] = "=Calculations!B6"
    dash["A8"] = "Conversion"
    dash["B8"] = "=Calculations!B7"
    dash["B8"].number_format = "0.0%"
    dash["A9"] = "Cellular conversion"
    dash["B9"] = "=Calculations!B8"
    dash["B9"].number_format = "0.0%"
    for cell in ("A6", "A7", "A8", "A9"):
        dash[cell].font = Font(name="Calibri", bold=True, color=GREEN)
    dash["B6"].font = Font(name="Calibri", size=16, bold=True)
    dash["B7"].font = Font(name="Calibri", size=16, bold=True)
    dash["B8"].font = Font(name="Calibri", size=16, bold=True)
    dash["B9"].font = Font(name="Calibri", size=16, bold=True)
    year_dv = DataValidation(type="list", formula1="=Lists!$A$2:$A$5", allow_blank=False)
    job_dv = DataValidation(type="list", formula1="=Lists!$B$2:$B$14", allow_blank=False)
    contact_dv = DataValidation(type="list", formula1="=Lists!$C$2:$C$4", allow_blank=False)
    dash.add_data_validation(year_dv)
    dash.add_data_validation(job_dv)
    dash.add_data_validation(contact_dv)
    year_dv.add(dash["B2"])
    job_dv.add(dash["B3"])
    contact_dv.add(dash["B4"])
    dash["A11"] = "Conversion by job"
    for i in range(12):
        dash.cell(12 + i, 1, f"=Calculations!A{11 + i}")
        dash.cell(12 + i, 2, f"=Calculations!D{11 + i}")
        dash.cell(12 + i, 2).number_format = "0.0%"
    chart = BarChart()
    chart.title = "Conversion by job"
    chart.y_axis.title = "Conversion"
    data = Reference(dash, min_col=2, min_row=11, max_row=23)
    cats = Reference(dash, min_col=1, min_row=12, max_row=23)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.shape = 4
    chart.style = 10
    dash.add_chart(chart, "D11")
    dash["A26"] = "Conversion by year"
    for i in range(3):
        dash.cell(27 + i, 1, f"=Calculations!A{26 + i}")
        dash.cell(27 + i, 2, f"=Calculations!D{26 + i}")
        dash.cell(27 + i, 2).number_format = "0.0%"
    chart2 = BarChart()
    chart2.title = "Conversion by year"
    data2 = Reference(dash, min_col=2, min_row=26, max_row=29)
    cats2 = Reference(dash, min_col=1, min_row=27, max_row=29)
    chart2.add_data(data2, titles_from_data=True)
    chart2.set_categories(cats2)
    chart2.style = 10
    dash.add_chart(chart2, "D26")
    dash.column_dimensions["A"].width = 24
    dash.column_dimensions["B"].width = 18
    dash.conditional_formatting.add(
        "B12:B23",
        ColorScaleRule(start_type="min", start_color="F4E1C1", mid_type="percentile", mid_value=50, mid_color="F4F6F4", end_type="max", end_color="0F6E56"),
    )
    dash["A32"] = "Built by Chitrang"
    dash.sheet_view.showGridLines = False
    dash.page_setup.orientation = "landscape"
    dash.page_setup.fitToPage = True

    out = ROOT / "excel" / "bank-term-deposit-analytics.xlsx"
    wb.save(out)


def write_powerbi(df: pd.DataFrame) -> None:
    csv_dir = ROOT / "powerbi" / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    fact = df[
        [
            "contact_id", "age", "job", "marital", "education", "contact", "month",
            "day_of_week", "duration", "campaign", "previous", "poutcome", "euribor3m",
            "campaign_year", "subscribed",
        ]
    ].copy()
    fact["month_label"] = fact["month"] + " " + fact["campaign_year"].astype(str)
    fact.to_csv(csv_dir / "fact_contacts.csv", index=False)
    dim_job = pd.DataFrame({"job": sorted(df["job"].unique())})
    dim_job.insert(0, "job_key", range(1, len(dim_job) + 1))
    dim_job.to_csv(csv_dir / "dim_job.csv", index=False)
    dim_edu = pd.DataFrame({"education": sorted(df["education"].unique())})
    dim_edu.insert(0, "education_key", range(1, len(dim_edu) + 1))
    dim_edu.to_csv(csv_dir / "dim_education.csv", index=False)
    dim_contact = pd.DataFrame({"contact": sorted(df["contact"].unique())})
    dim_contact.insert(0, "contact_key", range(1, len(dim_contact) + 1))
    dim_contact.to_csv(csv_dir / "dim_contact.csv", index=False)
    months = (
        df[["campaign_year", "month"]]
        .drop_duplicates()
        .assign(month_num=lambda x: x["month"].map({m: i + 1 for i, m in enumerate(MONTHS)}))
        .sort_values(["campaign_year", "month_num"])
    )
    months.insert(0, "month_key", range(1, len(months) + 1))
    months["month_label"] = months["month"] + " " + months["campaign_year"].astype(str)
    months.to_csv(csv_dir / "dim_month.csv", index=False)
    date_rows = []
    for year in (2008, 2009, 2010):
        for num, month in enumerate(MONTHS, start=1):
            date_rows.append(
                {
                    "date_key": year * 100 + num,
                    "campaign_year": year,
                    "month_num": num,
                    "month": month,
                    "month_label": f"{month} {year}",
                }
            )
    pd.DataFrame(date_rows).to_csv(csv_dir / "dim_date.csv", index=False)

    measures = """# Term deposit measures
# Author: Chitrang
# All measures use fact_contacts. Conversion is subscriptions divided by contacts.

Contacts = COUNTROWS ( fact_contacts )
// Number of campaign contacts in the current filter.

Subscriptions = SUM ( fact_contacts[subscribed] )
// Clients who subscribed a term deposit.

Conversion Rate = DIVIDE ( [Subscriptions], [Contacts] )
// Share of contacts that ended in a subscription.

Contacts Prior Year =
CALCULATE ( [Contacts], fact_contacts[campaign_year] = MAX ( fact_contacts[campaign_year] ) - 1 )
// Contacts in the previous campaign year.

Subscriptions Prior Year =
CALCULATE ( [Subscriptions], fact_contacts[campaign_year] = MAX ( fact_contacts[campaign_year] ) - 1 )

Conversion Prior Year = DIVIDE ( [Subscriptions Prior Year], [Contacts Prior Year] )

Conversion YoY = [Conversion Rate] - [Conversion Prior Year]
// Point change in conversion versus the prior campaign year.

Contacts MoM =
VAR CurrentMonth = MAX ( dim_month[month_key] )
RETURN
CALCULATE ( [Contacts], dim_month[month_key] = CurrentMonth - 1 )
// Contacts in the previous month key. Month keys follow campaign order.

Conversion MoM =
VAR PriorContacts = [Contacts MoM]
VAR PriorSubs =
    CALCULATE ( [Subscriptions], dim_month[month_key] = MAX ( dim_month[month_key] ) - 1 )
RETURN
[Conversion Rate] - DIVIDE ( PriorSubs, PriorContacts )

Running Subscriptions =
CALCULATE (
    [Subscriptions],
    FILTER ( ALLSELECTED ( dim_month ), dim_month[month_key] <= MAX ( dim_month[month_key] ) )
)
// Cumulative subscriptions through the selected month.

Share of Subscriptions = DIVIDE ( [Subscriptions], CALCULATE ( [Subscriptions], ALLSELECTED ( fact_contacts ) ) )
// Subscriptions in the current slice as a share of the filtered total.

Job Rank = RANKX ( ALLSELECTED ( dim_job ), [Conversion Rate], , DESC, DENSE )
// Rank of the job by conversion rate.

Moving Average Conversion =
AVERAGEX (
    FILTER (
        ALLSELECTED ( dim_month ),
        dim_month[month_key] <= MAX ( dim_month[month_key] )
            && dim_month[month_key] > MAX ( dim_month[month_key] ) - 3
    ),
    [Conversion Rate]
)
// Three-month moving average of conversion.

Cellular Conversion =
CALCULATE ( [Conversion Rate], fact_contacts[contact] = "cellular" )

Prior Success Conversion =
CALCULATE ( [Conversion Rate], fact_contacts[poutcome] = "success" )
"""
    (ROOT / "powerbi" / "measures.dax").write_text(measures, encoding="utf-8")
    theme = {
        "name": "Chitrang Bank",
        "dataColors": ["#0F6E56", "#B45309", "#1D4E89", "#7C3AED", "#BE123C", "#0F766E"],
        "background": "#F4F6F4",
        "foreground": "#14221C",
        "tableAccent": "#0F6E56",
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "fontSize": 14, "color": "#14221C"},
            "label": {"fontFace": "Segoe UI", "fontSize": 10, "color": "#14221C"},
        },
    }
    (ROOT / "powerbi" / "theme.json").write_text(json.dumps(theme, indent=2), encoding="utf-8")

    project = ROOT / "powerbi" / "BankTermDeposit.pbip"
    project.write_text(
        json.dumps(
            {
                "version": "1.0",
                "artifacts": [{"report": {"path": "BankTermDeposit.Report"}}],
                "settings": {},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    report = ROOT / "powerbi" / "BankTermDeposit.Report"
    model = ROOT / "powerbi" / "BankTermDeposit.SemanticModel"
    (report / "definition" / "pages").mkdir(parents=True, exist_ok=True)
    (model / "definition" / "tables").mkdir(parents=True, exist_ok=True)
    (report / "definition.pbir").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                "version": "4.0",
                "datasetReference": {"byPath": {"path": "../BankTermDeposit.SemanticModel"}},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (model / "definition.pbism").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                "version": "4.0",
                "settings": {},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (model / "definition" / "database.tmdl").write_text(
        "database\n\tcompatibilityLevel: 1567\n\n\tmodel Model\n\t\tculture: en-US\n\t\tdefaultPowerBIDataSourceVersion: powerBI_V3\n",
        encoding="utf-8",
    )
    (model / "definition" / "model.tmdl").write_text(
        "\n".join(
            [
                "model Model",
                "\tculture: en-US",
                "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
                "\tsourceQueryCulture: en-US",
                "",
                "ref table fact_contacts",
                "ref table dim_job",
                "ref table dim_education",
                "ref table dim_contact",
                "ref table dim_month",
                "ref table dim_date",
                "",
            ]
        ),
        encoding="utf-8",
    )

    def table_tmdl(name: str, columns: list[tuple[str, str]], csv_name: str) -> str:
        lines = [f"table {name}", ""]
        for col, dtype in columns:
            lines += [f"\tcolumn {col}", f"\t\tdataType: {dtype}", f"\t\tsourceColumn: {col}", ""]
        path = str(csv_dir / csv_name).replace("\\", "\\\\")
        lines += [
            f"\tpartition {name} = m",
            "\t\tmode: import",
            "\t\tsource =",
            "\t\t\tlet",
            f'\t\t\t\tSource = Csv.Document(File.Contents("{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            "\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])",
            "\t\t\tin",
            "\t\t\t\tPromoted",
            "",
        ]
        return "\n".join(lines)

    (model / "definition" / "tables" / "fact_contacts.tmdl").write_text(
        table_tmdl(
            "fact_contacts",
            [
                ("contact_id", "int64"),
                ("age", "int64"),
                ("job", "string"),
                ("marital", "string"),
                ("education", "string"),
                ("contact", "string"),
                ("month", "string"),
                ("day_of_week", "string"),
                ("duration", "int64"),
                ("campaign", "int64"),
                ("previous", "int64"),
                ("poutcome", "string"),
                ("euribor3m", "double"),
                ("campaign_year", "int64"),
                ("subscribed", "int64"),
            ],
            "fact_contacts.csv",
        )
        + "\n\tmeasure Contacts = COUNTROWS(fact_contacts)\n\tmeasure Subscriptions = SUM(fact_contacts[subscribed])\n\tmeasure 'Conversion Rate' = DIVIDE([Subscriptions], [Contacts])\n",
        encoding="utf-8",
    )
    (model / "definition" / "tables" / "dim_job.tmdl").write_text(
        table_tmdl("dim_job", [("job_key", "int64"), ("job", "string")], "dim_job.csv"),
        encoding="utf-8",
    )
    (model / "definition" / "tables" / "dim_education.tmdl").write_text(
        table_tmdl("dim_education", [("education_key", "int64"), ("education", "string")], "dim_education.csv"),
        encoding="utf-8",
    )
    (model / "definition" / "tables" / "dim_contact.tmdl").write_text(
        table_tmdl("dim_contact", [("contact_key", "int64"), ("contact", "string")], "dim_contact.csv"),
        encoding="utf-8",
    )
    (model / "definition" / "tables" / "dim_month.tmdl").write_text(
        table_tmdl(
            "dim_month",
            [("month_key", "int64"), ("campaign_year", "int64"), ("month", "string"), ("month_num", "int64"), ("month_label", "string")],
            "dim_month.csv",
        ),
        encoding="utf-8",
    )
    (model / "definition" / "tables" / "dim_date.tmdl").write_text(
        table_tmdl(
            "dim_date",
            [("date_key", "int64"), ("campaign_year", "int64"), ("month_num", "int64"), ("month", "string"), ("month_label", "string")],
            "dim_date.csv",
        ),
        encoding="utf-8",
    )
    (model / "definition" / "relationships.tmdl").write_text(
        "\n".join(
            [
                "relationship job",
                "\tfromColumn: fact_contacts.job",
                "\ttoColumn: dim_job.job",
                "",
                "relationship education",
                "\tfromColumn: fact_contacts.education",
                "\ttoColumn: dim_education.education",
                "",
                "relationship contact",
                "\tfromColumn: fact_contacts.contact",
                "\ttoColumn: dim_contact.contact",
                "",
                "relationship month",
                "\tfromColumn: fact_contacts.month",
                "\ttoColumn: dim_month.month",
                "",
            ]
        ),
        encoding="utf-8",
    )
    pages = report / "definition" / "pages"
    (pages / "pages.json").write_text(
        json.dumps({"pageOrder": ["executive", "deepdive", "details"], "activePageName": "executive"}, indent=2),
        encoding="utf-8",
    )
    for name, display in (
        ("executive", "Executive Summary"),
        ("deepdive", "Deep Dive"),
        ("details", "Details"),
    ):
        page_dir = pages / name
        page_dir.mkdir(exist_ok=True)
        (page_dir / "page.json").write_text(
            json.dumps(
                {
                    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json",
                    "name": name,
                    "displayName": display,
                    "displayOption": "FitToPage",
                    "height": 720,
                    "width": 1280,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    (report / "definition" / "version.json").write_text(json.dumps({"version": "2.0.0"}, indent=2), encoding="utf-8")
    (report / "definition" / "report.json").write_text(
        json.dumps({"themeCollection": {"baseTheme": {"name": "CY24SU10"}}}, indent=2),
        encoding="utf-8",
    )
    guide = """# Power BI build guide

Author: Chitrang

This package is generated and NOT verified. Power BI Desktop was not available when the files were written. Open `BankTermDeposit.pbip` in Power BI Desktop and save a `.pbix` yourself. No `.pbix` file is included.

The semantic model points at CSV files with absolute paths under this machine. If you move the folder, update the File.Contents paths in the TMDL partitions, or import the CSVs from `powerbi/csv` by hand.

## Import

1. Open Power BI Desktop.
2. Get data, Text/CSV, and load every file in `powerbi/csv`.
3. Or open the `.pbip` and refresh.

## Relationships

- fact_contacts[job] to dim_job[job], many to one
- fact_contacts[education] to dim_education[education], many to one
- fact_contacts[contact] to dim_contact[contact], many to one
- fact_contacts[month] to dim_month[month], many to one
- fact_contacts[campaign_year] to dim_date[campaign_year], many to one

## Measures

Paste each measure from `measures.dax` into the model. Format Conversion Rate, Conversion YoY, Conversion MoM and Share of Subscriptions as percentages.

## Executive Summary

- Cards: Contacts, Subscriptions, Conversion Rate, Conversion YoY
- Bar chart: dim_job[job] and Conversion Rate
- Column chart: dim_month[month_label] and Conversion Rate
- Slicers: campaign year, contact, job
- Bookmark: clear slicers

## Deep Dive

- Matrix: dim_job[job], dim_education[education], Contacts, Subscriptions, Conversion Rate, Job Rank
- Line chart: dim_month[month_label], Conversion Rate, Moving Average Conversion
- Tooltip page: contacts, subscriptions, conversion for the hovered job

## Details

- Table: contact_id, age, job, education, contact, month, campaign_year, duration, poutcome, subscribed
- Slicers: poutcome, marital, housing
"""
    (ROOT / "powerbi" / "BUILD_GUIDE.md").write_text(guide, encoding="utf-8")


def write_dashboard_json(df: pd.DataFrame, insights: dict) -> None:
    keep = [
        "contact_id", "age", "job", "marital", "education", "contact", "month",
        "day_of_week", "duration", "campaign", "poutcome", "campaign_year", "subscribed",
    ]
    records = df[keep].to_dict(orient="records")
    payload = {"rows": records, "insights": {
        "conversion": insights["conversion"],
        "cellular_conversion": insights["cellular_conversion"],
        "telephone_conversion": insights["telephone_conversion"],
        "prior_success_conversion": insights["prior_success_conversion"],
        "student_conversion": insights["student_conversion"],
        "retired_conversion": insights["retired_conversion"],
        "blue_collar_conversion": insights["blue_collar_conversion"],
        "model_auc_no_duration": insights["model_auc_no_duration"],
        "subscriptions": insights["subscriptions"],
        "rows": insights["rows"],
    }}
    (ROOT / "dashboard" / "data" / "contacts.json").write_text(json.dumps(payload), encoding="utf-8")


def main() -> None:
    df = load_clean()
    clean_path = ROOT / "data" / "clean" / "bank_contacts_clean.csv"
    df.to_csv(clean_path, index=False)
    insights = build_insights(df)
    (ROOT / "docs" / "insights.json").write_text(json.dumps(insights, indent=2), encoding="utf-8")
    write_dictionary(df)
    write_excel(df, insights)
    write_powerbi(df)
    write_dashboard_json(df, insights)
    print("rows", len(df))
    print("conversion", round(insights["conversion"], 4))
    print("auc", round(insights["model_auc_no_duration"], 4))
    print("leak_auc", round(insights["model_auc_with_duration"], 4))
    print(insights["by_year"])


if __name__ == "__main__":
    main()
