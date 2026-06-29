"""股票查询 - 使用原生 Dropdown 实现联想"""
from dash import html, dcc, Input, Output, callback, dash_table
import plotly.graph_objs as go
from data_fetcher import search_stock, get_stock_with_history

BLUE, GREEN, RED = "#1f77b4", "#2ca02c", "#d62728"


def _table(df):
    if df is None or df.empty:
        return html.P("暂无数据", style={"color": "#999", "textAlign": "center", "padding": 30})
    return dash_table.DataTable(
        data=df.to_dict("records"),
        columns=[{"name": c, "id": c} for c in df.columns],
        page_size=10, sort_action="native", filter_action="native",
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": BLUE, "color": "white", "fontWeight": "bold",
                      "border": "1px solid #145d8e"},
        style_cell={"padding": "6px 10px", "textAlign": "center", "border": "1px solid #eee",
                    "fontSize": "12px", "fontFamily": "monospace"},
        style_data_conditional=[{"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"}],
    )


def get_layout():
    return html.Div(className="page-container", children=[
        html.H2("股票查询", className="page-title"),
        html.Div(className="card", children=[
            html.Div(style={"display": "flex", "gap": "10px", "alignItems": "flex-start"}, children=[
                html.Div(style={"flex": 1, "position": "relative"}, children=[
                    dcc.Dropdown(
                        id="cx-dropdown",
                        placeholder="输入代码或名称搜索股票（如 000001 / 平安）",
                        searchable=True,
                        clearable=True,
                        style={"flex": 1},
                    ),
                ]),
                html.Button("清空", id="cx-clear-btn",
                           style={"padding": "8px 16px", "background": "#999", "color": "white",
                                  "border": "none", "borderRadius": "4px", "cursor": "pointer",
                                  "fontSize": "13px"}),
            ]),
            html.Div(id="cx-result", style={"marginTop": "20px"},
                     children=html.P("搜索股票代码或名称，选择后自动加载K线",
                                    style={"color": "#999", "textAlign": "center", "padding": "20px"})),
        ]),
    ])


# ==== 输入搜索 → 更新下拉选项 ====

@callback(
    Output("cx-dropdown", "options"),
    Input("cx-dropdown", "search_value"),
    prevent_initial_call=True,
)
def update_options(search_value):
    if not search_value or len(search_value.strip()) < 1:
        return []
    try:
        stocks = search_stock(search_value.strip())
    except Exception:
        return []
    if stocks.empty:
        return []
    opts = []
    for _, row in stocks.head(15).iterrows():
        code = row["ts_code"]
        name = row["name"]
        is_st = row.get("is_st", False)
        label = f"⚠ {name} {code}" if is_st else f"{name}  {code}"
        opts.append({"label": label, "value": code})
    return opts


# ==== 选中股票 → 加载K线 ====

@callback(
    Output("cx-result", "children"),
    Input("cx-dropdown", "value"),
    prevent_initial_call=True,
)
def on_select(code):
    if not code:
        return html.P("搜索股票代码或名称，选择后自动加载K线",
                      style={"color": "#999", "textAlign": "center", "padding": "20px"})
    try:
        return _render_result(code)
    except Exception as e:
        return html.Div([
            html.H4("加载失败", style={"color": "red"}),
            html.P(str(e), style={"color": "#666", "fontSize": "13px"}),
            html.P("请稍后重试（可能是 Tushare API 限流）", style={"color": "#999", "fontSize": "12px"}),
        ])


# ==== 清空按钮 ====

@callback(
    Output("cx-dropdown", "value"),
    Input("cx-clear-btn", "n_clicks"),
    prevent_initial_call=True,
)
def on_clear(n):
    return None


# ==== 核心渲染 ====

def _render_result(code):
    try:
        stocks = search_stock(code)
    except Exception:
        raise RuntimeError("无法搜索股票，Tushare API 暂时不可用")

    if stocks.empty:
        return html.P(f"未找到「{code}」", style={"color": "#999", "textAlign": "center", "padding": 20})

    exact = stocks[stocks["ts_code"] == code.upper()]
    row = exact.iloc[0] if not exact.empty else stocks.iloc[0]
    code = row["ts_code"]
    name = row["name"]
    is_st = row.get("is_st", False)

    hist = get_stock_with_history(code, days=120)

    fig = go.Figure()
    if not hist.empty:
        fig.add_trace(go.Candlestick(
            x=hist["trade_date"], open=hist["open"], high=hist["high"],
            low=hist["low"], close=hist["close"], name="K线",
            increasing_line_color=RED, decreasing_line_color=GREEN))
        if "vol" in hist.columns:
            fig.add_trace(go.Bar(x=hist["trade_date"], y=hist["vol"], name="成交量",
                                 yaxis="y2", marker_color="rgba(31,119,180,0.3)"))
    fig.update_layout(
        template="plotly_white", height=400, margin=dict(l=40, r=40, t=20, b=30),
        hovermode="x unified", dragmode="pan",
        yaxis=dict(title="价格", domain=[0.3, 1]),
        yaxis2=dict(title="成交量", domain=[0, 0.25], showgrid=False),
        legend=dict(orientation="h", y=1.12),
    )
    fig.update_xaxes(rangeslider_visible=False)

    latest = hist.tail(1).iloc[0] if not hist.empty else {}
    info_items = []
    for k, label in [("close", "收盘"), ("pct_chg", "涨跌幅"), ("vol", "成交量"),
                     ("amount", "成交额"), ("high", "最高"), ("low", "最低"), ("open", "开盘")]:
        if k in hist.columns and latest:
            v = latest[k]
            c = RED if k == "pct_chg" and float(v) > 0 else (
                GREEN if k == "pct_chg" and float(v) < 0 else "#555")
            info_items.append(html.Span(f"{label}: {v}", style={"marginRight": "15px", "fontSize": "13px", "color": c}))

    st_tag = html.Span(" ST", style={"background": "#ff6b6b", "color": "white", "fontSize": "11px",
                                      "padding": "2px 6px", "borderRadius": "3px",
                                      "marginLeft": "10px"}) if is_st else ""

    return html.Div([
        html.H4([f"{name}", st_tag, f"  ({code})"],
                style={"color": RED if is_st else BLUE, "marginBottom": "8px"}),
        html.Div(info_items, style={"marginBottom": "10px"}),
        dcc.Graph(figure=fig, config={"scrollZoom": True, "displayModeBar": True,
                                       "displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}),
        html.Details([
            html.Summary("历史数据表"),
            _table(hist.tail(60).sort_values("trade_date", ascending=False)),
        ]),
    ])
