"""
信号监测页面 - 直接渲染版
每次切到此标签页自动加载最新选股推荐
"""
import dash
from dash import html, dcc, Input, Output, State, callback, dash_table
import pandas as pd

from data_loader import load_daily_with_factors, get_latest_signals
from dash_config import COLORS


def _load_and_render(strategy_name="multi_factor", top_n=30):
    """加载数据并渲染表格"""
    try:
        daily_df, _ = load_daily_with_factors()
    except Exception as e:
        return html.P(f"数据加载失败: {e}", className="empty-hint")

    if daily_df.empty:
        return html.P("暂无数据，请先同步数据后再查看", className="empty-hint")

    try:
        sig_df = get_latest_signals(daily_df, strategy_name, top_n)
    except Exception as e:
        return html.P(f"信号生成失败: {e}", className="empty-hint")

    if sig_df.empty:
        return html.P("未生成有效信号", className="empty-hint")

    latest_date = sig_df["调仓日期"].iloc[0] if "调仓日期" in sig_df.columns else ""

    table = dash_table.DataTable(
        data=sig_df.to_dict("records"),
        columns=[{"name": c, "id": c} for c in sig_df.columns],
        page_size=20,
        sort_action="native",
        filter_action="native",
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": "#1f77b4",
            "color": "white",
            "fontWeight": "bold",
            "border": "1px solid #1a5f8a",
        },
        style_cell={
            "padding": "8px 12px",
            "textAlign": "center",
            "border": "1px solid #eee",
            "fontSize": "13px",
        },
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"},
            {"if": {"filter_query": "{排名} <= 5"}, "backgroundColor": "#e8f5e9", "fontWeight": "bold"},
        ],
    )

    return html.Div([
        html.P(f"调仓日期: {latest_date}  |  共 {len(sig_df)} 只推荐", style={"color": "#666", "marginBottom": "10px"}),
        table,
    ])


def get_layout() -> html.Div:
    strategy_label = "多因子选股"
    content = _load_and_render("multi_factor", 30)

    return html.Div(
        className="page-container",
        children=[
            html.H2("信号监测", className="page-title"),

            # 控制栏
            html.Div(
                className="control-bar",
                children=[
                    html.Label("策略:"),
                    dcc.Dropdown(
                        id="sig-strategy-select",
                        options=[
                            {"label": "多因子选股", "value": "multi_factor"},
                            {"label": "动量策略", "value": "momentum"},
                        ],
                        value="multi_factor",
                        clearable=False,
                        style={"width": "200px", "marginRight": "20px"},
                    ),
                    html.Label("推荐数量:"),
                    dcc.Input(
                        id="sig-topn-input",
                        type="number", value=30, min=10, max=100, step=10,
                        style={"width": "80px", "marginRight": "20px"},
                    ),
                    html.Button("刷新", id="sig-refresh-btn", className="run-btn",
                               style={"backgroundColor": "#1f77b4", "color": "white", "border": "none",
                                      "padding": "8px 20px", "borderRadius": "4px", "cursor": "pointer",
                                      "fontSize": "14px"}),
                ],
            ),

            # 信号表格
            html.Div(className="card", children=[
                html.H3(f"最新选股推荐 — {strategy_label}"),
                html.Div(id="sig-table-container", children=content),
            ]),
        ],
    )


# 手动刷新回调
@callback(
    Output("sig-table-container", "children"),
    Input("sig-refresh-btn", "n_clicks"),
    State("sig-strategy-select", "value"),
    State("sig-topn-input", "value"),
    prevent_initial_call=True,
)
def refresh_signals(n_clicks, strategy_name, top_n):
    if not n_clicks:
        return dash.no_update
    return _load_and_render(strategy_name, top_n)
