"""
策略回测页面 - 使用 risk 模块计算指标
"""
import dash
from dash import html, dcc, Input, Output, State, callback
import plotly.graph_objs as go
import numpy as np
import pandas as pd

from data_loader import load_daily_with_factors, run_strategy_backtest
from strategy.base import StrategyConfig
from dash_config import COLORS
from risk.metrics import compute_metrics as _compute_risk_metrics
from output.visualization import empty_fig


def _run_and_render(strategy_name="multi_factor", top_n=20, freq="M"):
    """运行回测并生成图表"""
    try:
        daily_df, _ = load_daily_with_factors()
    except Exception as e:
        return (_empty_metrics(), empty_fig(f"数据加载失败: {e}"), empty_fig(""))

    if daily_df.empty:
        return (_empty_metrics(), empty_fig("暂无数据，请先同步数据"), empty_fig(""))

    config = StrategyConfig(top_n=top_n, rebalance_freq=freq)
    try:
        signals, bt_df = run_strategy_backtest(daily_df, strategy_name, config)
    except Exception as e:
        return (_empty_metrics(), empty_fig(f"回测失败: {e}"), empty_fig(""))

    if bt_df.empty:
        return (_empty_metrics(), empty_fig("未生成有效回测数据"), empty_fig(""))

    # 绩效指标 — 使用 risk 模块
    metrics_data = _compute_risk_metrics(bt_df["nav"])

    metrics_cards = html.Div([
        html.Div(className="metric-card", children=[
            html.Span(label, className="metric-label"),
            html.Span(v["value"], className="metric-value", style={"color": v["color"]}),
        ]) for label, v in metrics_data.items()
    ])

    # 净值曲线
    nav_fig = go.Figure()
    nav_fig.add_trace(go.Scatter(
        x=bt_df["trade_date"], y=bt_df["nav"], mode="lines", name="策略净值",
        line=dict(color=COLORS["primary"], width=2),
        fill="tozeroy", fillcolor="rgba(31,119,180,0.1)",
        hovertemplate="日期: %{x}<br>净值: %{y:.4f}<extra></extra>",
    ))
    max_dd = bt_df["drawdown"].min()
    dd_point = bt_df[bt_df["drawdown"] == max_dd]
    if not dd_point.empty:
        peak_idx = bt_df["nav"][:dd_point.index[0]].idxmax() if not bt_df.empty else None
        if peak_idx is not None:
            nav_fig.add_vrect(
                x0=bt_df.loc[peak_idx, "trade_date"], x1=dd_point["trade_date"].iloc[0],
                fillcolor="red", opacity=0.1, line_width=0,
                annotation_text=f"最大回撤 {max_dd:.2%}", annotation_position="bottom left",
            )
    nav_fig.update_layout(template="plotly_white", height=400, margin=dict(l=40, r=40, t=10, b=30), hovermode="x unified", dragmode="pan")
    nav_fig.update_xaxes(title_text="日期")
    nav_fig.update_yaxes(title_text="净值")

    # 回撤图
    dd_fig = go.Figure()
    dd_fig.add_trace(go.Scatter(
        x=bt_df["trade_date"], y=bt_df["drawdown"], mode="lines", name="回撤",
        line=dict(color=COLORS["negative"], width=1.5),
        fill="tozeroy", fillcolor="rgba(214,39,40,0.15)",
        hovertemplate="日期: %{x}<br>回撤: %{y:.2f}%<extra></extra>",
    ))
    dd_fig.update_layout(template="plotly_white", height=300, margin=dict(l=40, r=40, t=10, b=30), hovermode="x unified", dragmode="pan")
    dd_fig.update_xaxes(title_text="日期")
    dd_fig.update_yaxes(title_text="回撤(%)", ticksuffix="%")

    return metrics_cards, nav_fig, dd_fig


def get_layout() -> html.Div:
    metrics, nav_fig, dd_fig = _run_and_render()

    return html.Div(
        className="page-container",
        children=[
            html.H2("策略回测", className="page-title"),

            html.Div(className="control-bar", children=[
                html.Label("策略:"),
                dcc.Dropdown(id="bt-strategy-select", options=[
                    {"label": "多因子选股", "value": "multi_factor"},
                    {"label": "动量策略", "value": "momentum"},
                ], value="multi_factor", clearable=False, style={"width": "200px", "marginRight": "20px"}),
                html.Label("持仓数量:"),
                dcc.Input(id="bt-topn-input", type="number", value=20, min=5, max=50, step=5,
                         style={"width": "80px", "marginRight": "20px"}),
                html.Label("调仓频率:"),
                dcc.Dropdown(id="bt-freq-select", options=[
                    {"label": "月度", "value": "M"}, {"label": "周度", "value": "W"},
                ], value="M", clearable=False, style={"width": "120px"}),
                html.Button("重新计算", id="bt-run-btn", className="run-btn"),
            ]),

            html.Div(id="bt-metrics-row", className="metrics-row", children=metrics),
            html.Div(className="card", children=[html.H3("策略净值曲线"), dcc.Graph(id="bt-nav-chart", figure=nav_fig, config={"displayModeBar": "hover"})]),
            html.Div(className="card", children=[html.H3("回撤分析"), dcc.Graph(id="bt-drawdown-chart", figure=dd_fig, config={"displayModeBar": "hover"})]),
        ],
    )


@callback(
    Output("bt-metrics-row", "children"),
    Output("bt-nav-chart", "figure"),
    Output("bt-drawdown-chart", "figure"),
    Input("bt-run-btn", "n_clicks"),
    State("bt-strategy-select", "value"),
    State("bt-topn-input", "value"),
    State("bt-freq-select", "value"),
    prevent_initial_call=True,
)
def refresh_backtest(n_clicks, strategy_name, top_n, freq):
    if not n_clicks:
        return dash.no_update, dash.no_update, dash.no_update
    return _run_and_render(strategy_name, top_n, freq)


def _empty_metrics():
    return html.Div("数据加载中...", className="empty-hint")
