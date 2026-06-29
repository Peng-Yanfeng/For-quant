"""行业概览 - 多时间段 + 日历选择 + 下拉选择行业查看个股详情"""
from dash import html, dcc, Input, Output, State, callback, dash_table, no_update
import plotly.graph_objs as go
import pandas as pd
from data_fetcher import get_industry_summary, get_industry_stocks
from output.visualization import empty_fig
from components.date_picker import render_date_picker

RED, GREEN, BLUE = "#d62728", "#2ca02c", "#1f77b4"
_LOADING = html.Div("加载中...", style={"color": "#999", "textAlign": "center", "padding": 40})

_PERIODS = [
    {"label": "日涨跌幅", "value": "1d"},
    {"label": "周涨跌幅", "value": "5d"},
    {"label": "月涨跌幅", "value": "20d"},
    {"label": "年涨跌幅", "value": "252d"},
    {"label": "5年涨跌幅", "value": "1260d"},
]

_COL_CN = {
    "industry": "行业",
    "stock_count": "股票数量",
    "avg_pct_chg": "平均涨跌幅(%)",
    "total_vol": "总成交量",
}

_STOCK_COL_CN = {
    "ts_code": "代码",
    "name": "名称",
    "close": "收盘价",
    "pct_chg": "涨跌幅(%)",
    "vol": "成交量(手)",
    "amount": "成交额(万元)",
}

_SORT_MODES = [
    {"label": "按股票数量降序", "value": "count_desc"},
    {"label": "按股票数量升序", "value": "count_asc"},
    {"label": "按涨跌幅降序", "value": "pct_desc"},
    {"label": "按涨跌幅升序", "value": "pct_asc"},
]


def get_layout():
    # 日期选择器
    picker_el, DATE_STORE, DATE_PICKER = render_date_picker(prefix="hy-date")

    return html.Div(className="page-container", children=[
        html.H2("行业概览", className="page-title"),

        dcc.Store(id="hy-data"),
        dcc.Store(id="hy-selected-industry"),
        dcc.Store(id="hy-detail-data"),
        DATE_STORE,

        html.Div(className="control-bar", children=[
            html.Label("时间周期:"),
            dcc.Dropdown(
                id="hy-period-select",
                options=_PERIODS,
                value="1d",
                clearable=False,
                style={"width": "160px"},
            ),
            picker_el,
            html.Span("ⓘ 多周期时以此为截止日往前推算",
                      title="选择日涨跌幅时直接展示该日数据；选择周/月/年等周期时，以该日期为截止日向前计算涨跌幅",
                      style={"fontSize": "11px", "color": "#888", "cursor": "help", "marginLeft": "4px", "whiteSpace": "nowrap"}),
            html.Label("选择行业:"),
            dcc.Dropdown(
                id="hy-industry-select",
                placeholder="请选择一个行业查看个股详情...",
                clearable=True,
                style={"width": "340px"},
            ),
        ]),

        html.Div(className="card", children=[
            html.H3("各行业平均涨跌幅"),
            html.P("在顶部「选择行业」下拉框中选取行业即可查看个股详情",
                   style={"color": "#888", "fontSize": "12px", "marginBottom": "8px"}),
            dcc.Graph(id="hy-chart", figure=empty_fig("加载中..."),
                       config={"scrollZoom": True, "displayModeBar": True,
                               "displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}),
        ]),
        html.Div(className="card", children=[
            html.H3("行业明细"),
            dcc.RadioItems(
                id="hy-sort-mode",
                options=_SORT_MODES,
                value="count_desc",
                inline=True,
                labelStyle={"marginRight": "15px", "fontSize": "13px"},
            ),
            html.Div(id="hy-table", children=_LOADING),
        ]),

        # ========== 行业个股详情 ==========
        html.Div(className="card", children=[
            html.H3(id="hy-detail-title", children="请在上方「选择行业」下拉框中选择一个行业"),
            dcc.Graph(id="hy-detail-chart", figure=empty_fig("请选择一个行业"),
                       config={"scrollZoom": True, "displayModeBar": True,
                               "displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}),
        ]),
        html.Div(className="card", children=[
            html.H3("个股明细"),
            html.Div(id="hy-detail-table", children=html.P(
                "请选择一个行业",
                style={"color": "#999", "textAlign": "center", "padding": 20}
            )),
        ]),
    ])


# ============================================================
#  回调 0：日历选择 → 同步到 Store
# ============================================================

@callback(
    Output("hy-date-store", "data"),
    Input("hy-date-picker", "date"),
    prevent_initial_call=True,
)
def sync_date_picker(date_str):
    if date_str is None:
        from datetime import datetime, timedelta
        d = datetime.now()
        while d.weekday() >= 5:
            d -= timedelta(days=1)
        return d.date().isoformat()
    return date_str


# ============================================================
#  回调 1：页面加载 + 周期切换 + 日期切换 → 加载行业汇总数据
# ============================================================

@callback(
    Output("hy-data", "data"),
    Input("hy-period-select", "value"),
    Input("hy-date-store", "data"),
)
def fetch_data(period, trade_date):
    df = get_industry_summary(period, trade_date=trade_date)
    if df is None or df.empty:
        return None
    return df.to_dict("records")


# ============================================================
#  回调 2：周期切换 / 日期切换时 → 清除已选行业
# ============================================================

@callback(
    Output("hy-selected-industry", "data", allow_duplicate=True),
    Output("hy-detail-data", "data", allow_duplicate=True),
    Output("hy-industry-select", "value", allow_duplicate=True),
    Input("hy-period-select", "value"),
    Input("hy-date-store", "data"),
    prevent_initial_call=True,
)
def clear_selection_on_change(period, trade_date):
    return None, None, None


# ============================================================
#  回调 3：hy-data 就绪后 → 填充下拉框选项
# ============================================================

@callback(
    Output("hy-industry-select", "options"),
    Input("hy-data", "data"),
)
def populate_industry_options(records):
    if not records:
        return []
    df = pd.DataFrame(records)
    return [{"label": f"{r['industry']}（{r['stock_count']}只 | {r['avg_pct_chg']:+.2f}%）",
             "value": r["industry"]}
            for _, r in df.iterrows()]


# ============================================================
#  回调 4：下拉框选择行业 → 获取个股数据
# ============================================================

@callback(
    Output("hy-selected-industry", "data", allow_duplicate=True),
    Output("hy-detail-data", "data", allow_duplicate=True),
    Input("hy-industry-select", "value"),
    State("hy-period-select", "value"),
    State("hy-date-store", "data"),
    prevent_initial_call=True,
)
def on_dropdown_change(industry_name, period, trade_date):
    if not industry_name:
        return None, None
    df = get_industry_stocks(industry_name, period or "1d", trade_date=trade_date)
    if df is None or df.empty:
        return industry_name, None
    return industry_name, df.to_dict("records")


# ============================================================
#  回调 4b：点击柱形图 → 自动填入下拉框
#  （与回调 2/4 共享 hy-industry-select.value，需 allow_duplicate）
# ============================================================

@callback(
    Output("hy-industry-select", "value", allow_duplicate=True),
    Input("hy-chart", "clickData"),
    prevent_initial_call=True,
)
def on_chart_bar_click(click_data):
    if click_data is None:
        return no_update
    return click_data["points"][0]["x"]


# ============================================================
#  回调 5：渲染柱形图
# ============================================================

@callback(
    Output("hy-chart", "figure"),
    Input("hy-data", "data"),
    State("hy-period-select", "value"),
)
def render_chart(records, period):
    if not records:
        return empty_fig("暂无数据")

    period_label = {p["value"]: p["label"] for p in _PERIODS}.get(period or "1d", "日涨跌幅")
    df = pd.DataFrame(records)

    fig = go.Figure(data=[go.Bar(
        x=df["industry"].tolist(),
        y=df["avg_pct_chg"].round(2).tolist(),
        marker_color=[RED if v > 0 else GREEN for v in df["avg_pct_chg"]],
        text=[f"{v:+.2f}%" for v in df["avg_pct_chg"]],
        textposition="outside",
        hovertemplate="%{x}<br>" + period_label + ": %{y:.2f}%<br>股票数: %{customdata}只<extra></extra>",
        customdata=df["stock_count"].tolist(),
    )])
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    fig.update_layout(
        template="plotly_white", height=500,
        margin=dict(l=40, r=40, t=30, b=120),
        title=dict(text=f"各行业{period_label}", font=dict(size=16)),
        dragmode="pan",
    )
    fig.update_xaxes(title_text="", tickangle=-45, tickfont=dict(size=10))
    fig.update_yaxes(title_text="涨跌幅(%)", ticksuffix="%")
    return fig


# ============================================================
#  回调 6：渲染行业明细表格
# ============================================================

@callback(
    Output("hy-table", "children"),
    Input("hy-data", "data"),
    Input("hy-sort-mode", "value"),
)
def render_table(records, sort_mode):
    if not records:
        return html.P("暂无数据", style={"color": "#999", "textAlign": "center", "padding": 40})

    df = pd.DataFrame(records)

    if sort_mode == "count_asc":
        df = df.sort_values("stock_count", ascending=True)
    elif sort_mode == "count_desc":
        df = df.sort_values("stock_count", ascending=False)
    elif sort_mode == "pct_asc":
        df = df.sort_values("avg_pct_chg", ascending=True)
    elif sort_mode == "pct_desc":
        df = df.sort_values("avg_pct_chg", ascending=False)

    keep_cols = ["industry", "stock_count", "avg_pct_chg"]
    if "total_vol" in df.columns:
        keep_cols.append("total_vol")
    disp = df[[c for c in keep_cols if c in df.columns]].copy()
    if "avg_pct_chg" in disp.columns:
        disp["avg_pct_chg"] = disp["avg_pct_chg"].round(2)
    disp.rename(columns={k: v for k, v in _COL_CN.items() if k in disp.columns}, inplace=True)

    return dash_table.DataTable(
        data=disp.to_dict("records"),
        columns=[{"name": c, "id": c} for c in disp.columns],
        page_size=20, sort_action="native",
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": BLUE, "color": "white", "fontWeight": "bold",
                      "border": "1px solid #145d8e"},
        style_cell={"padding": "6px 10px", "textAlign": "center", "border": "1px solid #eee", "fontSize": "12px"},
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"},
            {"if": {"column_id": "平均涨跌幅(%)", "filter_query": "{平均涨跌幅(%)} > 0"},
             "color": RED, "fontWeight": "bold"},
            {"if": {"column_id": "平均涨跌幅(%)", "filter_query": "{平均涨跌幅(%)} < 0"},
             "color": GREEN, "fontWeight": "bold"},
        ],
    )


# ============================================================
#  回调 7：行业详情标题
# ============================================================

@callback(
    Output("hy-detail-title", "children"),
    Input("hy-selected-industry", "data"),
    Input("hy-detail-data", "data"),
)
def update_detail_title(industry, records):
    if not industry:
        return "请在上方「选择行业」下拉框中选择一个行业"
    if not records:
        return f"{industry} — 暂无个股数据"
    return f"{industry} — 个股涨跌幅（共 {len(records)} 只）"


# ============================================================
#  回调 8：行业详情柱形图
# ============================================================

@callback(
    Output("hy-detail-chart", "figure"),
    Input("hy-detail-data", "data"),
    State("hy-selected-industry", "data"),
    State("hy-period-select", "value"),
)
def render_detail_chart(records, industry, period):
    if not records or not industry:
        return empty_fig("请选择一个行业")

    df = pd.DataFrame(records)
    period_label = {p["value"]: p["label"] for p in _PERIODS}.get(period or "1d", "日涨跌幅")

    names = df["name"].tolist()
    short_names = [n if len(n) <= 6 else n[:5] + "…" for n in names]

    fig = go.Figure(data=[go.Bar(
        x=df["pct_chg"].round(2).tolist(),
        y=short_names,
        orientation="h",
        marker_color=[RED if v > 0 else GREEN for v in df["pct_chg"]],
        text=[f"{v:+.2f}%" for v in df["pct_chg"]],
        textposition="outside",
        hovertemplate="%{customdata[0]} %{customdata[1]}<br>"
                        + period_label + ": %{text}<br>收盘: %{customdata[2]:.2f}<extra></extra>",
        customdata=df[["ts_code", "name", "close"]].values.tolist(),
    )])
    fig.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)

    chart_height = max(300, len(records) * 28)
    fig.update_layout(
        template="plotly_white", height=chart_height,
        margin=dict(l=10, r=40, t=20, b=40),
        title=dict(text=f"{industry} 个股{period_label}", font=dict(size=14)),
        dragmode="pan",
        yaxis=dict(autorange="reversed"),
    )
    fig.update_xaxes(title_text="涨跌幅(%)", ticksuffix="%")
    fig.update_yaxes(title_text="")
    return fig


# ============================================================
#  回调 9：行业详情个股明细表格
# ============================================================

@callback(
    Output("hy-detail-table", "children"),
    Input("hy-detail-data", "data"),
)
def render_detail_table(records):
    if not records:
        return html.P("请选择一个行业",
                      style={"color": "#999", "textAlign": "center", "padding": 20})

    df = pd.DataFrame(records)
    keep_cols = ["ts_code", "name", "close", "pct_chg", "vol", "amount"]
    disp = df[[c for c in keep_cols if c in df.columns]].copy()

    if "pct_chg" in disp.columns:
        disp["pct_chg"] = disp["pct_chg"].round(2)
    if "close" in disp.columns:
        disp["close"] = disp["close"].round(2)
    if "vol" in disp.columns:
        disp["vol"] = disp["vol"].astype(int)
    if "amount" in disp.columns:
        disp["amount"] = (disp["amount"] / 10).round(2)  # 千元 → 万元

    disp.rename(columns={k: v for k, v in _STOCK_COL_CN.items() if k in disp.columns}, inplace=True)

    return dash_table.DataTable(
        data=disp.to_dict("records"),
        columns=[{"name": c, "id": c} for c in disp.columns],
        page_size=20, sort_action="native",
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": BLUE, "color": "white", "fontWeight": "bold",
                      "border": "1px solid #145d8e"},
        style_cell={"padding": "6px 10px", "textAlign": "center", "border": "1px solid #eee", "fontSize": "12px"},
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"},
            {"if": {"column_id": "涨跌幅(%)", "filter_query": "{涨跌幅(%)} > 0"},
             "color": RED, "fontWeight": "bold"},
            {"if": {"column_id": "涨跌幅(%)", "filter_query": "{涨跌幅(%)} < 0"},
             "color": GREEN, "fontWeight": "bold"},
        ],
    )

