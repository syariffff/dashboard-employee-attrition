"""Turn descriptive cohort differences into investigation priorities."""
import streamlit as st

from src.metrics import group_summary, kpis

DIMENSIONS = (
    ('Department', 'Department', 'Staffing stability may differ across functions.', 'Review exit themes and staffing plans with the department lead.'),
    ('JobRole', 'Job role', 'Role design or compensation may warrant closer review.', 'Benchmark pay and review role expectations and progression.'),
    ('AgeGroup', 'Age group', 'The pattern may reflect differences in tenure or role mix.', 'Compare onboarding and development access across tenure and roles; do not target employees by age.'),
    ('OverTime', 'Overtime', 'Workload distribution may warrant review.', 'Audit overtime by team and pilot a more balanced schedule.'),
    ('JobSatisfaction', 'Job satisfaction', 'The survey pattern may point to engagement concerns.', 'Use confidential listening sessions to validate recurring concerns.'),
    ('YearsAtCompanyGroup', 'Company tenure', 'Support needs may differ by career stage.', 'Review onboarding checkpoints and internal mobility by tenure.'),
)


def findings(df):
    """Rank elevated cohorts by estimated departures above the filtered baseline."""
    baseline = kpis(df)['rate']
    result = []
    if df.Attrition.nunique() < 2:
        return result
    for column, label, implication, action in DIMENSIONS:
        if column not in df:
            continue
        summary = group_summary(df, column)
        known = summary[summary.group.astype(str) != 'Unknown']
        if len(known) < 2:
            continue
        rate = known.rate.max()
        leaders = known[known.rate.eq(rate)].sort_values('total', ascending=False)
        elevated = leaders[leaders.total.ge(20)]
        score = max(0, (rate - baseline) / 100) * elevated.total.sum()
        result.append(dict(label=label, leaders=leaders, rate=rate, implication=implication,
                           action=action, priority=score))
    return sorted(result, key=lambda item: item['priority'], reverse=True)


def render(df):
    items = findings(df)
    baseline = kpis(df)['rate']
    if df.Attrition.nunique() < 2:
        st.info('Both attrition statuses must be present to compare cohorts. Clear the status filter if applied.')
        return
    st.caption(f'Filtered baseline: {baseline:.1f}%. These are descriptive signals, not causes or individual risk scores.')
    if not items:
        st.info('No available dimension has two or more known cohorts in this selection.')
    for item in items:
        with st.container(border=True):
            st.subheader(f"{item['label']} · highest observed rate")
            for row in item['leaders'].itertuples(index=False):
                st.text(f'{row.group}  |  {row.rate:.1f}%  |  {row.left:,} of {row.total:,} left')
                if row.total < 20:
                    st.caption('Small cohort (fewer than 20 records); interpret cautiously.')
            st.markdown(f"**Potential implication:** {item['implication']}")
            st.markdown(f"**Suggested HR action:** {item['action']}")
    if 'MonthlyIncome' in df:
        income = df.groupby('Attrition')['MonthlyIncome'].agg(['count', 'median'])
        if {'Yes', 'No'}.issubset(income.index) and income['count'].min() > 0:
            with st.container(border=True):
                st.subheader('Monthly income · median by status')
                st.write(f"Left: **{income.loc['Yes', 'median']:,.0f}** (n={income.loc['Yes', 'count']:,}) · Stayed: **{income.loc['No', 'median']:,.0f}** (n={income.loc['No', 'count']:,}). Values are in source units.")
                st.markdown('**Suggested HR action:** Compare pay within job role and level before interpreting this unadjusted gap.')
    st.header('Management Action Plan')
    st.caption('Ranked by the number of observed departures above the filtered baseline in leading cohorts with at least 20 records. Cohorts overlap; scores must not be added or read as preventable departures.')
    eligible = [item for item in items if item['priority'] > 0]
    if not eligible:
        st.info('No leading cohort meets the size and above-baseline criteria for prioritization.')
    for number, item in enumerate(eligible, 1):
        st.markdown(f"{number}. **{item['label']}** — {item['action']} ({item['priority']:.1f} departures above baseline)")
