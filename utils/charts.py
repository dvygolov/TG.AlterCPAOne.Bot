# by ment0r_tg

import io
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd

from .helpers import format_currency, format_percentage


async def generate_roi_chart(
    dates: List[str],
    roi_values: List[float],
    title: str = "ROI Trend"
) -> io.BytesIO:
    """Генерирует график ROI по дням"""
    
    fig = go.Figure()
    
    colors = ['#10b981' if val >= 0 else '#ef4444' for val in roi_values]
    
    fig.add_trace(go.Scatter(
        x=dates,
        y=roi_values,
        mode='lines+markers',
        name='ROI',
        line=dict(color='#3b82f6', width=3),
        marker=dict(size=8, color=colors),
        fill='tozeroy',
        fillcolor='rgba(59, 130, 246, 0.1)'
    ))
    
    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray",
        annotation_text="Break-even"
    )
    
    fig.update_layout(
        title={
            'text': f'<b>{title}</b>',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'color': '#1f2937'}
        },
        xaxis_title="Дата",
        yaxis_title="ROI (%)",
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(family="Arial", size=12),
        hovermode='x unified',
        height=500,
        margin=dict(l=50, r=50, t=80, b=50)
    )
    
    fig.update_xaxes(
        gridcolor='#e5e7eb',
        gridwidth=1,
        showgrid=True
    )
    
    fig.update_yaxes(
        gridcolor='#e5e7eb',
        gridwidth=1,
        showgrid=True
    )
    
    img_bytes = fig.to_image(format="png", width=1200, height=600, scale=2)
    return io.BytesIO(img_bytes)


async def generate_stats_comparison_chart(
    labels: List[str],
    current_values: List[float],
    previous_values: List[float],
    metric_name: str = "Метрика"
) -> io.BytesIO:
    """Генерирует сравнительный график текущего и предыдущего периода"""
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Текущий период',
        x=labels,
        y=current_values,
        marker_color='#3b82f6',
        text=[f'{v:,.0f}' for v in current_values],
        textposition='outside'
    ))
    
    fig.add_trace(go.Bar(
        name='Предыдущий период',
        x=labels,
        y=previous_values,
        marker_color='#94a3b8',
        text=[f'{v:,.0f}' for v in previous_values],
        textposition='outside'
    ))
    
    fig.update_layout(
        title={
            'text': f'<b>Сравнение: {metric_name}</b>',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'color': '#1f2937'}
        },
        xaxis_title="Период",
        yaxis_title=metric_name,
        barmode='group',
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(family="Arial", size=12),
        height=500,
        margin=dict(l=50, r=50, t=80, b=50),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    img_bytes = fig.to_image(format="png", width=1200, height=600, scale=2)
    return io.BytesIO(img_bytes)


async def generate_metrics_dashboard(
    stats_data: Dict[str, Any],
    period: str = "Последние 7 дней"
) -> io.BytesIO:
    """Генерирует дашборд с ключевыми метриками"""
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Клики', 'Лиды', 'Доход', 'ROI'),
        specs=[[{"type": "indicator"}, {"type": "indicator"}],
               [{"type": "indicator"}, {"type": "indicator"}]]
    )
    
    clicks = stats_data.get('click', 0)
    leads = stats_data.get('cv', 0)
    revenue = stats_data.get('mt', 0)
    roi = stats_data.get('roi', 0)
    
    fig.add_trace(go.Indicator(
        mode="number+delta",
        value=clicks,
        title={"text": "Клики"},
        delta={"reference": clicks * 0.9, "relative": True},
        number={"font": {"size": 40}},
        domain={'x': [0, 1], 'y': [0, 1]}
    ), row=1, col=1)
    
    fig.add_trace(go.Indicator(
        mode="number+delta",
        value=leads,
        title={"text": "Лиды"},
        delta={"reference": leads * 0.9, "relative": True},
        number={"font": {"size": 40}},
        domain={'x': [0, 1], 'y': [0, 1]}
    ), row=1, col=2)
    
    fig.add_trace(go.Indicator(
        mode="number+delta",
        value=revenue,
        title={"text": "Доход"},
        delta={"reference": revenue * 0.9, "relative": True},
        number={"font": {"size": 40}, "valueformat": "$.2f"},
        domain={'x': [0, 1], 'y': [0, 1]}
    ), row=2, col=1)
    
    fig.add_trace(go.Indicator(
        mode="number+delta+gauge",
        value=roi,
        title={"text": "ROI"},
        delta={"reference": roi * 0.9, "relative": True},
        gauge={
            'axis': {'range': [None, 100]},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [0, 50], 'color': "lightgray"},
                {'range': [50, 100], 'color': "gray"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 90
            }
        },
        number={"font": {"size": 40}, "valueformat": ".1f"},
        domain={'x': [0, 1], 'y': [0, 1]}
    ), row=2, col=2)
    
    fig.update_layout(
        title={
            'text': f'<b>Дашборд: {period}</b>',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 24, 'color': '#1f2937'}
        },
        height=800,
        paper_bgcolor='white',
        plot_bgcolor='white'
    )
    
    img_bytes = fig.to_image(format="png", width=1400, height=800, scale=2)
    return io.BytesIO(img_bytes)


async def generate_campaign_performance_chart(
    campaigns: List[Dict[str, Any]],
    metric: str = "roi"
) -> io.BytesIO:
    """Генерирует график производительности кампаний"""
    
    campaign_names = [c.get('domain', f"Campaign {i}")[:20] for i, c in enumerate(campaigns)]
    values = [c.get('stats', {}).get(metric, 0) for c in campaigns]
    
    colors = ['#10b981' if v >= 0 else '#ef4444' for v in values]
    
    fig = go.Figure(data=[
        go.Bar(
            x=campaign_names,
            y=values,
            marker_color=colors,
            text=[f'{v:.1f}%' if metric == 'roi' else f'{v:,.0f}' for v in values],
            textposition='outside',
            hovertemplate='<b>%{x}</b><br>%{y:,.2f}<extra></extra>'
        )
    ])
    
    metric_names = {
        'roi': 'ROI (%)',
        'cr': 'CR (%)',
        'epc': 'EPC ($)',
        'click': 'Клики'
    }
    
    fig.update_layout(
        title={
            'text': f'<b>Производительность кампаний: {metric_names.get(metric, metric)}</b>',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'color': '#1f2937'}
        },
        xaxis_title="Кампании",
        yaxis_title=metric_names.get(metric, metric),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(family="Arial", size=12),
        height=600,
        margin=dict(l=50, r=50, t=80, b=100),
        xaxis=dict(tickangle=-45)
    )
    
    img_bytes = fig.to_image(format="png", width=1400, height=700, scale=2)
    return io.BytesIO(img_bytes)
