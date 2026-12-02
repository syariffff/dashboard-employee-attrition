"""Streamlit entry point and shared dashboard shell."""
from pathlib import Path

import pandas as pd
import streamlit as st

from src import insights, views
from src.data_loader import load
from src.filters import sidebar_filters
from src.metrics import group_summary, kpis

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'HR-Employee-Attrition-Dataset.csv'
PAGES = {
    'Executive Overview': ('01', 'A workforce snapshot and the cohorts behind employee departures.', views.overview),
    'Attrition Analysis': ('02', 'Compare departures and retained employees across workforce cohorts.', views.attrition),
    'Compensation & Satisfaction': ('03', 'Explore pay, job level, satisfaction, and work-life balance.', views.compensation),
    'Workforce & Tenure': ('04', 'Examine company tenure, career progression, and employee experience.', views.tenure),
    'HR Insights': ('05', 'Translate observed cohort differences into a management action plan.', insights.render),
}


def csv_bytes(df):
    """Export values without letting text cells evaluate as spreadsheet formulas."""
    def safe(value):
        if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
            return "'" + value
        return value
    return df.map(safe).to_csv(index=False).encode('utf-8-sig')


def exports(df):
    with st.expander('Export current selection'):
        a, b, c = st.columns(3)
        a.download_button('Filtered data · CSV', csv_bytes(df), 'filtered-workforce.csv', 'text/csv')
        b.download_button('KPI report · CSV', csv_bytes(pd.DataFrame([kpis(df)])), 'workforce-kpis.csv', 'text/csv')
        if 'Department' in df:
            c.download_button('Department summary · CSV', csv_bytes(group_summary(df, 'Department')), 'department-attrition.csv', 'text/csv')
        else:
            c.caption('Department field unavailable.')


def main():
    st.set_page_config(page_title='People Analytics | Workforce Intelligence', page_icon='◈', layout='wide')
    st.html(ROOT / 'assets' / 'custom.css')
    with st.sidebar:
        st.markdown('<div class="brand"><span class="brand-icon">◈</span><div>People Analytics<small>WORKFORCE INTELLIGENCE</small></div></div>', unsafe_allow_html=True)
        st.markdown('<div class="nav-label">WORKSPACE</div>', unsafe_allow_html=True)
        page = st.radio('Dashboard page', list(PAGES), label_visibility='collapsed')
    try:
        df, quality = load(DATA)
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        st.error(f'Unable to load the workforce dataset: {exc}')
        st.stop()
    selected = sidebar_filters(df)
    with st.sidebar.expander('Dataset information'):
        st.caption('IBM HR Analytics · public educational sample')
        st.write(f'{len(df):,} usable records · {df.shape[1]} analysis fields, including derived cohorts')
        st.caption('See the data quality panel for source dimensions and cleaning operations.')
    number, description, render = PAGES[page]
    st.markdown(f'<div class="eyebrow"><span></span> PEOPLE INTELLIGENCE &nbsp; / &nbsp; REPORT {number}</div>', unsafe_allow_html=True)
    st.title(page)
    st.markdown(f'<div class="page-intro">{description}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="scope"><span>● &nbsp; WORKFORCE SNAPSHOT</span> <b>{len(selected):,} of {len(df):,} usable records</b></div>', unsafe_allow_html=True)
    if selected.empty:
        st.warning('No records match this selection. Broaden or reset the filters. If the source has no usable records, see the data quality panel below.')
    else:
        if selected.Attrition.nunique() == 1:
            st.caption('Only one status is present in this view. The departures share is necessarily 0% or 100%; use both statuses for meaningful comparisons.')
        render(selected)
        exports(selected)
    with st.expander('Data quality & methodology'):
        st.markdown('**Source:** IBM HR Analytics Employee Attrition & Performance, a public educational sample. It is relatively small and historical, not representative of a current company workforce.')
        st.markdown('**Method:** Departures divided by all validated employee records in the selected cohort. No exit dates are available, so age and tenure comparisons are not trends over time. Group differences do not establish causation.')
        for label, value in quality.items():
            st.write(f'**{label.replace("_", " ").capitalize()}**', value)
    st.markdown('<div class="footer">PEOPLE ANALYTICS / INDEPENDENT PORTFOLIO PROJECT</div>', unsafe_allow_html=True)


if __name__ == '__main__':
    main()
