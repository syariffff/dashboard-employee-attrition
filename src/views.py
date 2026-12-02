import pandas as pd
import streamlit as st

from .metrics import group_summary, kpis
from .visualizations import distribution, grouped_status, income_boxes, income_by_group, workforce_mix


def _chart(key, title, caption, figure):
    with st.container(border=True):
        st.markdown(f'#### {title}')
        st.caption(caption)
        if figure is None:
            st.info('No data available for this chart in the current selection.')
        else:
            st.plotly_chart(figure, key=key, width='stretch', theme=None,
                            config={'displayModeBar': False, 'scrollZoom': False})


def _row(*cards, widths=None):
    for col, card in zip(st.columns(widths or len(cards)), cards):
        with col:
            _chart(*card)


def _fmt(value, spec, suffix=''):
    return f'{value:{spec}}{suffix}' if pd.notna(value) else '—'


def _metrics(df, keys):
    data = kpis(df)
    definitions = {
        'total': ('Employees', ',.0f', '', None),
        'active': ('Active employees', ',.0f', '', 'Attrition = No'),
        'left': ('Employees who left', ',.0f', '', 'Attrition = Yes'),
        'rate': ('Attrition rate', '.1f', '%', 'Employees who left as a share of the selection'),
        'age': ('Average age', '.1f', ' yrs', None),
        'income': ('Average monthly income', ',.0f', '', None),
        'median_income': ('Median monthly income', ',.0f', '', None),
        'tenure': ('Average tenure', '.1f', ' yrs', 'Years at the company'),
    }
    status_available = 'Attrition' in df and df['Attrition'].isin(['Yes', 'No']).any()
    for col, key in zip(st.columns(len(keys), gap='small'), keys):
        label, spec, suffix, help_text = definitions[key]
        value = data.get(key)
        if not status_available and key in {'active', 'left', 'rate'}:
            value = None
        with col, st.container(border=True):
            st.metric(label, _fmt(value, spec, suffix), help=help_text)
    return data


def _executive_summary(df, metrics):
    with st.container(border=True):
        st.markdown('#### Executive summary')
        st.caption('Based on employees in the current selection.')
        if df.empty:
            st.info('No employees match the current selection.')
            return
        if 'Attrition' in df and df['Attrition'].notna().any() and pd.notna(metrics.get('rate')):
            st.markdown(f"**{metrics['left']:,.0f} of {metrics['total']:,.0f} employees** left, "
                        f"an observed attrition rate of **{metrics['rate']:.1f}%**.")
        else:
            st.markdown(f"**{metrics['total']:,.0f} employees** are in view. Attrition status is unavailable.")
            return
        if df['Attrition'].nunique() < 2:
            return
        overtime = group_summary(df, 'OverTime').set_index('group')
        if {'Yes', 'No'}.issubset(overtime.index):
            st.markdown(f"Employees with overtime had an observed attrition rate of **{overtime.loc['Yes', 'rate']:.1f}%**, versus **{overtime.loc['No', 'rate']:.1f}%** without overtime.")
        if pd.notna(metrics['tenure']):
            st.markdown(f"Employees averaged **{metrics['tenure']:.1f} years** at the company.")
        if 'Department' in df and df['Department'].notna().any():
            departments = group_summary(df, 'Department').dropna(subset=['rate'])
            if not departments.empty and departments['left'].sum() > 0:
                highest = departments.sort_values(['rate', 'total'], ascending=False).iloc[0]
                st.markdown(f"**{highest['group']}** recorded the highest department attrition rate "
                            f"(**{highest['rate']:.1f}%**, {highest['left']:,} of {highest['total']:,} employees). "
                            'Compare group sizes before interpreting rate differences.')


def overview(df):
    data = _metrics(df, ['total', 'active', 'left', 'rate', 'age', 'income'])
    _row(
        ('overview-mix', 'Workforce status', 'Share of employees who are active or have left.', workforce_mix(df)),
        ('overview-department', 'Workforce by department', 'Employee counts by department and attrition status.',
         grouped_status(df, 'Department', ranked=True, horizontal=True)),
        widths=[1, 2],
    )
    _row(
        ('overview-age', 'Age distribution', 'Employee counts across age bands.',
         distribution(df, 'Age', 'Age (years)', bins=12)),
        ('overview-role', 'Workforce by job role', 'Headcount and departures by role.',
         grouped_status(df, 'JobRole', ranked=True, horizontal=True)),
    )
    _row(
        ('overview-dept-rate', 'Attrition rate by department', 'Compare departure share independently of headcount.', grouped_status(df, 'Department', rate=True, ranked=True, horizontal=True)),
        ('overview-age-rate', 'Attrition rate by age group', 'Cross-sectional age comparison, not a time trend.', grouped_status(df, 'AgeGroup', rate=True)),
        ('overview-gender', 'Attrition rate by gender', 'Departure share and cohort size.', grouped_status(df, 'Gender', rate=True)),
        widths=[2, 1.4, 1],
    )
    _executive_summary(df, data)


def attrition(df):
    _metrics(df, ['left', 'rate', 'active'])
    _row(
        ('attrition-department', 'Attrition by department', 'Departures as a share of each department.',
         grouped_status(df, 'Department', rate=True, ranked=True, horizontal=True)),
        ('attrition-overtime', 'Overtime comparison', 'Attrition rates for employees with and without overtime.',
         grouped_status(df, 'OverTime', rate=True)),
        widths=[2, 1],
    )
    _chart('attrition-role', 'Attrition by job role', 'Ranked by attrition rate. Hover for departures and group size.',
           grouped_status(df, 'JobRole', rate=True, ranked=True, horizontal=True))
    _row(
        ('attrition-age', 'Attrition by age group', 'Share of employees who left in each age group.',
         grouped_status(df, 'AgeGroup', rate=True)),
        ('attrition-distance', 'Attrition by distance from home', 'Compare attrition rates by commute distance band.',
         grouped_status(df, 'DistanceGroup', rate=True)),
    )
    _row(
        ('attrition-gender', 'Attrition by gender', 'Departures as a share of each gender group.',
         grouped_status(df, 'Gender', rate=True)),
        ('attrition-travel', 'Attrition by business travel', 'Departures as a share of each travel frequency group.',
         grouped_status(df, 'BusinessTravel', rate=True)),
    )


    _chart('attrition-marital', 'Attrition by marital status', 'Departures as a share of each marital status group.', grouped_status(df, 'MaritalStatus', rate=True))


def compensation(df):
    _metrics(df, ['income', 'median_income'])
    _row(
        ('pay-distribution', 'Monthly income distribution', 'Number of employees within each monthly income band.',
         distribution(df, 'MonthlyIncome', 'Monthly income', bins=18)),
        ('pay-role', 'Average monthly income by job role', 'Mean income among records with valid income and role.',
         income_by_group(df, 'JobRole')),
    )
    _row(
        ('pay-status', 'Income by attrition status', 'Compare medians and spread. Individual values are not shown.', income_boxes(df)),
        ('pay-level', 'Income by job level', 'Monthly income spread by job level and attrition status.', income_boxes(df, 'JobLevel')),
        widths=[1, 2],
    )


    for fields in [(('JobLevel', 'job level'), ('JobSatisfaction', 'job satisfaction')), (('EnvironmentSatisfaction', 'environment satisfaction'), ('WorkLifeBalance', 'work-life balance'))]:
        _row(*[(f'pay-rate-{field}', f'Attrition by {label}', 'Observed departure share by recorded score or level.', grouped_status(df, field, rate=True)) for field, label in fields])
    if {'MonthlyIncome', 'Attrition'}.issubset(df.columns):
        salary = df.groupby('Attrition')['MonthlyIncome'].agg(['count', 'mean', 'median']).rename(index={'Yes': 'Left', 'No': 'Stayed'})
        if salary['count'].sum():
            st.subheader('Monthly income comparison')
            st.dataframe(salary.rename(columns={'count': 'Valid records', 'mean': 'Mean income', 'median': 'Median income'}).round(2), width='stretch')
            st.caption('Income is in source units. These unadjusted differences may reflect job role, level, or tenure; they do not establish that pay caused departures.')


def tenure(df):
    _metrics(df, ['tenure', 'total'])
    _row(
        ('tenure-distribution', 'Company tenure distribution', 'Employee counts by years at the company.',
         distribution(df, 'YearsAtCompany', 'Years at company', bins=16)),
        ('tenure-rate', 'Attrition by company tenure', 'Share of employees who left within each tenure band.',
         grouped_status(df, 'YearsAtCompanyGroup', rate=True)),
    )
    st.caption('Year bands use completed years: <1, 1–3, 4–6, 7–10, and 11+. These are cohort comparisons, not exit trends.')
    for fields in [
        (('YearsInCurrentRoleGroup', 'years in current role'), ('YearsSinceLastPromotionGroup', 'years since last promotion')),
        (('TotalWorkingYearsGroup', 'total working years'), ('YearsWithCurrManagerGroup', 'years with current manager')),
        (('NumCompaniesWorked', 'number of companies worked'), ('TrainingTimesLastYear', 'training sessions last year')),
    ]:
        _row(*[(f'tenure-{field}', f'Attrition by {label}', 'Departures as a share of each cohort.', grouped_status(df, field, rate=True)) for field, label in fields])
