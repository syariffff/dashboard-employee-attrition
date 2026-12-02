"""Sidebar filter controls for the employee dashboard."""

import pandas as pd
import streamlit as st

from .metrics import group_summary

FILTERS = (
    ("Department", "Department"),
    ("JobRole", "Job role"),
    ("Gender", "Gender"),
    ("Attrition", "Attrition status"),
    ("OverTime", "Overtime"),
    ("BusinessTravel", "Business travel"),
    ("MaritalStatus", "Marital status"),

)


def _reset_filters():
    st.session_state.pop('filter_age_range', None)
    for col, _ in FILTERS:
        st.session_state.pop(f"filter_{col}", None)


def sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Combine selections across filters; a blank selection keeps all values."""
    st.sidebar.header("Filters")
    st.sidebar.button("Reset filters", key="filter_reset", on_click=_reset_filters)
    mask = pd.Series(True, index=df.index)
    if 'Age' in df and df['Age'].notna().any():
        low, high = int(df['Age'].min()), int(df['Age'].max())
        if low < high:
            bounds = st.sidebar.slider('Age range', low, high, (low, high), key='filter_age_range')
            if bounds != (low, high):
                mask &= df['Age'].between(*bounds).fillna(False)
        else:
            st.sidebar.caption(f'Age range: {low} (single observed age)')
    for col, label in FILTERS:
        if col not in df:
            continue
        options = group_summary(df, col)["group"].tolist()
        selected = st.sidebar.multiselect(label, options, key=f"filter_{col}", placeholder="All")
        if selected:
            values = df[col].astype(object).where(df[col].notna(), "Unknown")
            mask &= values.isin(selected)
    return df.loc[mask].copy()
