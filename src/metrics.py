"""Dashboard aggregation on cleaned employee rows."""

import pandas as pd

from .data_cleaning import CATEGORY_ORDERS


def group_summary(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Summarize observed groups, with missing labels last."""
    if df.empty or col not in df or "Attrition" not in df:
        return pd.DataFrame({
            "group": pd.Series(dtype="object"), "total": pd.Series(dtype="int64"),
            "left": pd.Series(dtype="int64"), "active": pd.Series(dtype="int64"),
            "rate": pd.Series(dtype="float64"),
        })
    values = df[col]
    order = CATEGORY_ORDERS.get(col, ())
    if isinstance(values.dtype, pd.CategoricalDtype):
        order = values.cat.categories.tolist()
    groups = values.astype(object).where(values.notna(), "Unknown")
    counts = pd.DataFrame({"group": groups, "left": df["Attrition"].eq("Yes").fillna(False)})
    out = counts.groupby("group", sort=False, as_index=False).agg(total=("left", "size"), left=("left", "sum"))
    ranks = {value: i for i, value in enumerate(order)}

    def sort_key(value):
        if value == "Unknown":
            return (3, 0)
        if value in ranks:
            return (0, ranks[value])
        if isinstance(value, (int, float)):
            return (1, value)
        return (2, str(value).casefold())

    out = out.iloc[sorted(range(len(out)), key=lambda i: sort_key(out["group"].iat[i]))].reset_index(drop=True)
    out["left"] = out["left"].astype("int64")
    out["active"] = out["total"] - out["left"]
    out["rate"] = 100 * out["left"] / out["total"]
    return out


def kpis(df: pd.DataFrame) -> dict:
    total = len(df)
    left = int(df["Attrition"].eq("Yes").sum()) if "Attrition" in df else 0

    def numeric(col, method="mean"):
        if col not in df:
            return float("nan")
        values = pd.to_numeric(df[col], errors="coerce").dropna()
        return float(getattr(values, method)()) if not values.empty else float("nan")

    return {
        "total": total, "left": left, "active": total - left,
        "rate": 100 * left / total if total else 0.0,
        "age": numeric("Age"), "income": numeric("MonthlyIncome"),
        "median_income": numeric("MonthlyIncome", "median"),
        "tenure": numeric("YearsAtCompany"),
    }
