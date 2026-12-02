import pandas as pd
import plotly.graph_objects as go

from .metrics import group_summary

ACTIVE = '#0c8b83'
LEFT = '#e8783d'
BLUE = '#4878ab'
INK = '#24364b'
MUTED = '#596b80'
GRID = '#e8eef4'


def _layout(fig, height=290, legend=False):
    fig.update_layout(
        template='plotly_white', height=height, showlegend=legend,
        margin=dict(l=8, r=20, t=12, b=8),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter, Arial, sans-serif', size=12, color=MUTED),
        legend=dict(orientation='h', x=0, y=-0.2),
        hoverlabel=dict(bgcolor='white', font_color=INK),
        dragmode=False,
    )
    fig.update_xaxes(automargin=True, gridcolor=GRID, zeroline=False, fixedrange=True)
    fig.update_yaxes(automargin=True, gridcolor=GRID, zeroline=False, fixedrange=True)
    return fig


def _status(df):
    if 'Attrition' not in df:
        return pd.Series(index=df.index, dtype='object')
    return df['Attrition'].astype('string').str.strip().str.lower().map(
        {'no': 'Active', 'yes': 'Left', 'active': 'Active', 'left': 'Left'}
    )


def _pretty(values):
    return values.astype(str).str.replace('_', ' ', regex=False).tolist()


def workforce_mix(df):
    status = _status(df).value_counts()
    total = status.sum()
    if not total:
        return None
    active, left = status.get('Active', 0), status.get('Left', 0)
    fig = go.Figure(go.Pie(
        labels=['Active', 'Left'], values=[active, left], hole=.76, sort=False,
        marker=dict(colors=[ACTIVE, LEFT], line=dict(color='white', width=3)),
        textinfo='none', hovertemplate='%{label}: %{value:,} (%{percent})<extra></extra>',
    ))
    fig.add_annotation(x=.5, y=.52, text=f'<b>{left / total:.1%}</b>', showarrow=False,
                       font=dict(size=30, color=INK))
    fig.add_annotation(x=.5, y=.37, text='Attrition rate', showarrow=False, font=dict(size=11))
    _layout(fig, legend=True)
    fig.update_layout(legend=dict(x=.5, xanchor='center', y=-.06), margin=dict(l=8, r=8, t=8, b=35))
    return fig


def grouped_status(df, column, *, rate=False, ranked=False, horizontal=False):
    if df.empty or column not in df or 'Attrition' not in df:
        return None
    valid = _status(df).notna() & df[column].notna()
    if not valid.any():
        return None
    data = group_summary(df.loc[valid], column)
    if data.empty:
        return None
    if ranked:
        data = data.sort_values('rate' if rate else 'total', ascending=False)
    labels = _pretty(data['group'])
    height = max(290, 29 * len(data) + 38) if horizontal else 290
    if rate:
        custom = data[['left', 'total']].to_numpy()
        text = data['rate'].map(lambda v: f'{v:.1f}%')
        fig = go.Figure(go.Bar(
            x=data['rate'] if horizontal else labels,
            y=labels if horizontal else data['rate'], orientation='h' if horizontal else 'v',
            marker=dict(color=LEFT, cornerradius=4), text=text, textposition='outside', cliponaxis=False,
            customdata=custom,
            hovertemplate='<b>%{'+('y' if horizontal else 'x')+'}</b><br>%{text} attrition<br>%{customdata[0]:,} left / %{customdata[1]:,} employees<extra></extra>',
        ))
        _layout(fig, height)
        limit = max(5, data['rate'].max() * 1.21)
        if horizontal:
            fig.update_xaxes(ticksuffix='%', range=[0, limit])
        else:
            fig.update_yaxes(ticksuffix='%', range=[0, limit])
    else:
        fig = go.Figure()
        for name, key, color in [('Active', 'active', ACTIVE), ('Left', 'left', LEFT)]:
            fig.add_trace(go.Bar(
                name=name, x=data[key] if horizontal else labels, y=labels if horizontal else data[key],
                orientation='h' if horizontal else 'v', marker_color=color, customdata=data['total'],
                hovertemplate=('%{y}: %{x:,}' if horizontal else '%{x}: %{y:,}') +
                ' ' + name.lower() + '<br>%{customdata:,} employees<extra></extra>',
            ))
        _layout(fig, height, legend=True)
        fig.update_layout(barmode='stack', barcornerradius=4)
        (fig.update_xaxes if horizontal else fig.update_yaxes)(rangemode='tozero', tickformat=',d')
    if horizontal:
        fig.update_yaxes(type='category', categoryorder='array', categoryarray=labels, autorange='reversed', showgrid=False)
    else:
        fig.update_xaxes(type='category', categoryorder='array', categoryarray=labels, showgrid=False)
    return fig


def distribution(df, column, label, *, bins=15):
    if column not in df:
        return None
    values = pd.to_numeric(df[column], errors='coerce').dropna()
    if values.empty:
        return None
    counts, edges = pd.cut(values, bins=bins, retbins=True)
    frequencies = counts.value_counts(sort=False)
    midpoint = (edges[1:] + edges[:-1]) / 2
    fig = go.Figure(go.Bar(
        x=midpoint, y=frequencies.to_numpy(), width=(edges[1:] - edges[:-1]) * .9,
        marker=dict(color=BLUE, cornerradius=4), customdata=list(zip(edges[:-1], edges[1:])),
        hovertemplate=('%{customdata[0]:,.0f}–%{customdata[1]:,.0f}<br>%{y:,} employees<extra></extra>'),
    ))
    _layout(fig)
    fig.update_xaxes(title=label, tickformat='~s', showgrid=False)
    fig.update_yaxes(title='Employees', rangemode='tozero', tickformat=',d')
    return fig


def income_by_group(df, column, statistic='mean'):
    if not {'MonthlyIncome', column}.issubset(df.columns):
        return None
    frame = df[[column, 'MonthlyIncome']].copy()
    frame['MonthlyIncome'] = pd.to_numeric(frame['MonthlyIncome'], errors='coerce')
    frame = frame.dropna()
    if frame.empty:
        return None
    data = frame.groupby(column, observed=True)['MonthlyIncome'].agg([statistic, 'size']).sort_values(statistic, ascending=False)
    fig = go.Figure(go.Bar(
        x=data[statistic], y=_pretty(data.index), orientation='h', customdata=data['size'],
        marker=dict(color=BLUE, cornerradius=4), text=data[statistic].map(lambda v: f'{v:,.0f}'),
        textposition='outside', cliponaxis=False,
        hovertemplate='<b>%{y}</b><br>%{x:,.0f}<br>%{customdata:,} employees<extra></extra>',
    ))
    _layout(fig, max(260, 55 + 29 * len(data)))
    fig.update_xaxes(title='Monthly income (source units)', range=[0, max(1, data[statistic].max() * 1.24)], tickformat='~s')
    fig.update_yaxes(autorange='reversed', showgrid=False)
    return fig


def income_boxes(df, column=None):
    if 'MonthlyIncome' not in df or (column and column not in df):
        return None
    income = pd.to_numeric(df['MonthlyIncome'], errors='coerce')
    status = _status(df)
    fig = go.Figure()
    for name, color in [('Active', ACTIVE), ('Left', LEFT)]:
        valid = income.notna() & status.eq(name)
        if column:
            valid &= df[column].notna()
        if not valid.any():
            continue
        grouping = _pretty(df.loc[valid, column]) if column else [name] * int(valid.sum())
        series = pd.Series(income[valid].to_numpy(), index=grouping, dtype=float)
        stats = []
        for label, values in series.groupby(level=0, sort=True):
            q1, median, q3 = values.quantile([.25, .5, .75])
            spread = (q3 - q1) * 1.5
            inside = values.between(q1 - spread, q3 + spread)
            stats.append((label, q1, median, q3, values[inside].min(), values[inside].max()))
        labels, q1, median, q3, lower, upper = zip(*stats)
        fig.add_trace(go.Box(
            name=name, x=labels, q1=q1, median=median, q3=q3, lowerfence=lower,
            upperfence=upper, marker_color=color, boxpoints=False, hoveron='boxes',
        ))
    if not fig.data:
        return None
    _layout(fig, legend=bool(column))
    fig.update_layout(boxmode='group')
    fig.update_xaxes(showgrid=False, type='category', categoryorder='category ascending')
    fig.update_yaxes(title='Monthly income', tickformat='~s')
    return fig
