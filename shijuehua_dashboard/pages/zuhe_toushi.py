"""
组合透视页面 - 使用共享可视化模块
"""
import dash
from dash import html, dcc, Input, Output, State, callback, dash_table
import plotly.graph_objs as go

from data_loader import load_daily_with_factors, run_strategy_backtest, get_portfolio_holdings, get_rebalance_history
from strategy.base import StrategyConfig
from dash_config import COLORS
from output.visualization import empty_fig


def _load_and_render(strategy_name="multi_factor", top_n=20):
    try:
        daily_df, _ = load_daily_with_factors()
    except Exception as e:
        return empty_fig(f"数据加载失败: {e}"), _empty_table()

    if daily_df.empty:
        return empty_fig("暂无数据，请先同步数据"), _empty_table()

    config = StrategyConfig(top_n=top_n, rebalance_freq="M")
    try:
        signals, bt_df = run_strategy_backtest(daily_df, strategy_name, config)
    except Exception as e:
        return empty_fig(f"策略运行失败: {e}"), _empty_table()

    if not signals:
        return empty_fig("未生成信号"), _empty_table()

    holdings = get_portfolio_holdings(signals, latest_only=True)
    if holdings.empty:
        return empty_fig("暂无持仓数据"), _empty_table()

    bar_fig = go.Figure(data=[go.Bar(
        x=holdings["ts_code"].tolist(),
        y=(holdings["weight"] * 100).tolist(),
        marker_color=COLORS["primary"],
        text=[f"{w:.2%}" for w in holdings["weight"]],
        textposition="outside",
        hovertemplate="股票: %{x}<br>权重: %{y:.2f}%<extra></extra>",
    )])
    bar_fig.update_layout(template="plotly_white", height=400, margin=dict(l=40, r=40, t=10, b=60), dragmode="pan")
    bar_fig.update_xaxes(title_text="", tickangle=-45)
    bar_fig.update_yaxes(title_text="权重(%)", ticksuffix="%")

    history = get_rebalance_history(signals)
    if history.empty:
        table = _empty_table()
    else:
        table = dash_table.DataTable(
            data=history.to_dict("records"),
            columns=[{"name": c, "id": c} for c in history.columns],
            page_size=15,
            style_table={"overflowX": "auto"},
            style_header={"backgroundColor": "#f0f2f5", "fontWeight": "bold", "border": "1px solid #ddd"},
            style_cell={"padding": "8px 12px", "textAlign": "center", "border": "1px solid #eee", "fontSize": "13px"},
            style_data_conditional=[
                {"if": {"filter_query": '{操作} = "buy"'}, "color": COLORS["positive"], "fontWeight": "bold"},
            ],
        )
    return bar_fig, table


def get_layout() -> html.Div:
    bar_fig, table = _load_and_render()

    return html.Div(
        className="page-container",
        children=[
            html.H2("组合透视", className="page-title"),

            html.Div(className="control-bar", children=[
                html.Label("策略:"),
                dcc.Dropdown(id="pft-strategy-select", options=[
                    {"label": "多因子选股", "value": "multi_factor"},
                    {"label": "动量策略", "value": "momentum"},
                ], value="multi_factor", clearable=False, style={"width": "200px", "marginRight": "20px"}),
                html.Label("持仓数量:"),
                dcc.Input(id="pft-topn-input", type="number", value=20, min=5, max=50, step=5,
                         style={"width": "80px", "marginRight": "20px"}),
                html.Button("刷新", id="pft-refresh-btn", className="run-btn"),
            ]),

            html.Div(className="card", children=[
                html.H3("最新持仓权重分布"),
                dcc.Graph(id="pft-weight-bar", figure=bar_fig, config={"displayModeBar": "hover"}),
            ]),
            html.Div(className="card", children=[
                html.H3("调仓记录"),
                html.Div(id="pft-rebalance-table", children=table),
            ]),
        ],
    )


@callback(
    Output("pft-weight-bar", "figure"),
    Output("pft-rebalance-table", "children"),
    Input("pft-refresh-btn", "n_clicks"),
    State("pft-strategy-select", "value"),
    State("pft-topn-input", "value"),
    prevent_initial_call=True,
)
def refresh_portfolio(n_clicks, strategy_name, top_n):
    if not n_clicks:
        return dash.no_update, dash.no_update
    return _load_and_render(strategy_name, top_n)


def _empty_table():
    return html.P("暂无调仓记录", style={"color": "#999", "textAlign": "center", "padding": "30px"})
