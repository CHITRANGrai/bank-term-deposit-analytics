# Power BI build guide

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
- fact_contacts[month_label] to dim_month[month_label], many to one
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
