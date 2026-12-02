"""Clean IBM HR attrition data without filling missing values."""

import numpy as np
import pandas as pd

CORE_TEXT = (
    "Attrition", "BusinessTravel", "Department", "EducationField", "Gender",
    "JobRole", "MaritalStatus", "OverTime",
)
YEAR_COLUMNS = (
    "TotalWorkingYears", "YearsAtCompany", "YearsInCurrentRole",
    "YearsSinceLastPromotion", "YearsWithCurrManager",
)
CORE_NUMERIC = (
    "Age", "DistanceFromHome", "Education", "EnvironmentSatisfaction",
    "JobInvolvement", "JobLevel", "JobSatisfaction", "MonthlyIncome",
    "PerformanceRating", "RelationshipSatisfaction", "WorkLifeBalance",
    *YEAR_COLUMNS,
)
OPTIONAL_NUMERIC = (
    "DailyRate", "EmployeeCount", "HourlyRate", "MonthlyRate", "NumCompaniesWorked",
    "PercentSalaryHike", "StandardHours", "StockOptionLevel", "TrainingTimesLastYear",
)
IDENTIFIERS = ("EmployeeNumber",)
ALLOWLIST = set(CORE_TEXT + CORE_NUMERIC + OPTIONAL_NUMERIC + IDENTIFIERS + ("Over18",))
CATEGORY_ORDERS = {
    "AgeGroup": ("18–24", "25–34", "35–44", "45–54", "55+"),
    "DistanceGroup": ("0–5", "6–10", "11–20", "21+"),
    "BusinessTravel": ("Non-Travel", "Travel_Rarely", "Travel_Frequently"),
    **{f"{col}Group": ("<1", "1–3", "4–6", "7–10", "11+") for col in YEAR_COLUMNS},
}


def _band(df, col, name, edges):
    if col in df:
        df[name] = pd.cut(df[col], edges, labels=CATEGORY_ORDERS[name], right=False)


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return an analytics frame and a quality report for the original input."""
    raw = df.replace(r"^\s*$", pd.NA, regex=True)
    duplicates = raw.duplicated()
    constant = [col for col in raw if raw[col].nunique(dropna=True) == 1]
    unknown = [col for col in raw if col not in ALLOWLIST]
    identifiers = [col for col in IDENTIFIERS if col in raw]
    core = set(CORE_TEXT + CORE_NUMERIC)
    dropped = set(unknown + identifiers + [col for col in constant if col not in core])
    id_duplicates = (
        int(raw["EmployeeNumber"].dropna().duplicated().sum())
        if "EmployeeNumber" in raw else 0
    )
    outcome = raw.get("Attrition", pd.Series(pd.NA, index=raw.index, dtype="string"))
    outcome = outcome.astype("string").str.strip().str.lower().map({"yes": "Yes", "no": "No"})
    invalid = outcome.isna()
    result = raw.loc[~duplicates & ~invalid, [col for col in raw if col not in dropped]].copy()
    result["Attrition"] = outcome.loc[~duplicates & ~invalid].astype("string")
    invalid_numeric = {}
    for col in CORE_NUMERIC + OPTIONAL_NUMERIC:
        if col in raw:
            numeric = pd.to_numeric(raw[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
            minimum, maximum = {
                'Age': (18, 120), 'JobLevel': (1, 5), 'JobSatisfaction': (1, 4),
                'EnvironmentSatisfaction': (1, 4), 'WorkLifeBalance': (1, 4),
            }.get(col, (0, np.inf))
            numeric = numeric.where(numeric.between(minimum, maximum))
            if col not in {'MonthlyIncome', 'MonthlyRate', 'DailyRate', 'HourlyRate', 'PercentSalaryHike'}:
                numeric = numeric.where(numeric.mod(1).eq(0))
            count = int((raw[col].notna() & numeric.isna()).sum())
            if count:
                invalid_numeric[col] = count
            if col in result:
                result[col] = numeric.loc[~duplicates & ~invalid]
    for col in (*CORE_TEXT[1:], "Over18"):
        if col in result:
            result[col] = result[col].astype("string").str.strip()
    invalid_categorical = {}
    for col, allowed in {'OverTime': ('Yes', 'No'), 'BusinessTravel': CATEGORY_ORDERS['BusinessTravel']}.items():
        if col in result:
            lookup = {item.lower(): item for item in allowed}
            normalized = result[col].str.lower().map(lookup)
            count = int((result[col].notna() & normalized.isna()).sum())
            if count:
                invalid_categorical[col] = count
            result[col] = normalized
    _band(result, "Age", "AgeGroup", [18, 25, 35, 45, 55, np.inf])
    _band(result, "DistanceFromHome", "DistanceGroup", [0, 6, 11, 21, np.inf])
    for col in YEAR_COLUMNS:
        _band(result, col, f"{col}Group", [0, 1, 4, 7, 11, np.inf])
    quality = {
        "raw_rows": len(df),
        "raw_columns": len(df.columns),
        "clean_rows": len(result),
        "missing_values": int(raw.isna().sum().sum()),
        "missing_by_column": {col: int(n) for col, n in raw.isna().sum().items() if n},
        "duplicate_rows": int(duplicates.sum()),
        "duplicate_employee_numbers": id_duplicates,
        "invalid_outcomes": int(invalid.sum()),
        "invalid_numeric": invalid_numeric,
        "invalid_categorical": invalid_categorical,
        "missing_analytical_fields": sorted((core | {'NumCompaniesWorked', 'TrainingTimesLastYear'}) - set(raw.columns)),
        "cleaning_policy": "Remove exact duplicates and invalid outcome records. Retain missing or invalid attributes as unknown; no imputation. Repeated identifiers are flagged for review, not automatically merged.",
        "constant_columns": constant,
        "identifier_columns": identifiers,
        "unknown_columns": unknown,
        "dropped_columns": [col for col in raw if col in dropped],
    }
    return result.reset_index(drop=True), quality
