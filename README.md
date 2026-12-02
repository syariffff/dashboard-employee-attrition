# People Analytics · Workforce Intelligence

A five-page Streamlit dashboard for HR leaders investigating where departures are concentrated and what to investigate next. This is an independent portfolio project using a public educational dataset, not an official company HR system.

## Run on Windows (PowerShell)

Open PowerShell in the project folder. Install Python 3.11 or newer, then run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If the Python launcher is unavailable, use `python -m venv .venv`. Open http://localhost:8501 if the browser does not open automatically. Keep the original CSV next to `app.py`.

## What the dashboard does

| Page | Business question |
|---|---|
| Executive Overview | What is the workforce size, overall departure share, and distribution across key groups? |
| Attrition Analysis | How do rates and counts differ across department, role, demographics, commute, travel, and overtime? |
| Compensation & Satisfaction | How do monthly income distributions, job level, satisfaction and work-life scores differ by status? |
| Workforce & Tenure | Which tenure, experience, promotion and training cohorts warrant review? |
| HR Insights | Which observed cohorts lead on rate, and what should management investigate first? |

Sidebar filters combine across fields with AND logic and stay in place when navigating. Each page offers filtered employee, KPI and department CSV downloads when applicable. Charts and exports omit direct employee identifiers. The data quality panel shows source dimensions and cleaning operations.

## Data and methods

Source: [IBM HR Analytics Employee Attrition & Performance, public educational distribution](https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset). The supplied local copy has 1,470 rows and 35 columns, with zero missing cells, zero exact duplicate records and 1,470 distinct employee numbers. `EmployeeCount`, `Over18`, and `StandardHours` are constant; `EmployeeNumber` is an identifier.

- **Total**: validated employee records in the selection. **Left**: `Attrition = Yes`. **Active**: total minus left, not a statement about current employment.
- **Attrition rate**: left divided by all validated employees in the same selection or cohort, expressed as a percentage. A single-status selection necessarily yields 0% or 100%.
- **Age, income, and tenure** use available valid values only; income is reported in source units. The KPI export includes median income and mean tenure.
- **Action plan** prioritizes leading cohorts of at least 20 records by observed departures above the filtered baseline. Overlapping signals are not additive and do not estimate preventable departures.

## Findings from the unfiltered file

- **237 of 1,470 left (16.1%)**; 1,233 were marked as retained. Mean age was 36.9 years, mean tenure 7.0 years, and monthly income averaged 6,503 (median 4,919).
- **Sales** had the highest department rate (92/446, 20.6%), while **Research & Development** had the most departures (133/961, 13.8%). **Sales Representatives** led by role (33/83, 39.8%).
- **Overtime**: 127/416 (30.5%) vs. 110/1,054 (10.4%) without overtime, a 20.1 percentage-point difference worth investigating for workload and role mix.
- **Age 18–24** had the highest age-group rate (38/97, 39.2%). Employees with **less than one year at the company** had the highest tenure-group rate (16/44, 36.4%) vs. 20/246 (8.1%) after ten years. Compare onboarding by role and tenure rather than targeting by age.
- **Job satisfaction score 1** had the highest satisfaction-group rate (66/289, 22.8%) vs. 52/459 (11.3%) at score 4. **Job level 1** had the highest job-level rate (143/543, 26.3%). Median monthly income was 3,202 among employees who left and 5,204 among those who stayed; compare pay within job level and role before drawing conclusions.

## Technology and screenshots

Python, Streamlit, Pandas, NumPy, Plotly. The entry point owns shared state and navigation; `src/` separates data validation, filtering, metrics, visualizations, and recommendations.

- Executive Overview — *screenshot placeholder*
- Attrition Analysis — *screenshot placeholder*
- Compensation & Satisfaction — *screenshot placeholder*
- Workforce & Tenure — *screenshot placeholder*
- HR Insights — *screenshot placeholder*

## Limitations and next steps

This historical educational snapshot lacks actual exit dates and an observation window. Cohort comparisons are not monthly trends, time-to-event estimates, or evidence of causation. Small or overlapping groups and differences in role, level, and tenure can distort unadjusted comparisons. No prediction model or inferential tests are used. The filtered CSV still has demographic and employment attributes; a production deployment should restrict access and suppress small cohorts before sharing. Potential extensions include a date-aware HRIS feed with explicit exposure windows, within-role and within-level comparisons, uncertainty intervals, and a PDF executive report.

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
