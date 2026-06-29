"""涨跌幅榜 - 日涨跌幅 Top100 + 数据日期标注 + 匹配统计 + 日历选择"""
import logging
from datetime import datetime, timedelta
from dash import html, dcc, Input, Output, callback, dash_table
import pandas as pd
from data_fetcher import get_gainers
from components.date_picker import render_date_picker
from output.visualization import format_date_str as _format_date

logger = logging.getLogger(__name__)

BLUE = "#1f77b4"
UNMATCHED_BLUE = "#1f77b4"
LOADING = html.Div("加载中...", style={"color": "#999", "textAlign": "center", "padding": 40})


def _count_stats(df):
    if "name" not in df.columns:
        return {"total": len(df), "matched": 0, "unmatched": len(df)}
    total = len(df)
    unmatched = (df["name"] == "未匹配名称").sum()
    return {"total": total, "matched": total - unmatched, "unmatched": unmatched}


def _table(df, date_label):
    if df is None or df.empty:
        return html.P("暂无数据", style={"color": "#999", "textAlign": "center", "padding": 30})

    stats = _count_stats(df)

    disp = df.drop(columns=["trade_date"], errors="ignore").copy()
    col_map = {
        "ts_code": "代码", "name": "名称", "industry": "行业",
        "close": "收盘价", "pct_chg": "涨跌幅(%)",
        "vol": "成交量(手)", "amount": "成交额",
    }
    disp.rename(columns={k: v for k, v in col_map.items() if k in disp.columns}, inplace=True)
    if "涨跌幅(%)" in disp.columns:
        disp["涨跌幅(%)"] = disp["涨跌幅(%)"].round(2)

    stat_text = f"数据日期: {date_label} ｜ 日涨跌幅"
    if stats["unmatched"] > 0:
        stat_text += f" ｜ 已匹配: {stats['matched']} ｜ 未匹配: {stats['unmatched']}"

    return html.Div([
        html.P(stat_text,
               style={"color": "#666", "fontSize": "12px", "marginBottom": "8px"}),
        dash_table.DataTable(
            data=disp.to_dict("records"),
            columns=[{"name": c, "id": c} for c in disp.columns],
            page_size=20, sort_action="native",
            style_table={"overflowX": "auto"},
            style_header={"backgroundColor": BLUE, "color": "white", "fontWeight": "bold",
                          "border": "1px solid #145d8e"},
            style_cell={"padding": "6px 10px", "textAlign": "center", "border": "1px solid #eee",
                        "fontSize": "12px", "fontFamily": "monospace"},
            style_data_conditional=[
                {"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"},
                {"if": {"column_id": "涨跌幅(%)", "filter_query": "{涨跌幅(%)} > 0"},
                 "color": "#d62728", "fontWeight": "bold"},
                {"if": {"column_id": "涨跌幅(%)", "filter_query": "{涨跌幅(%)} < 0"},
                 "color": "#2ca02c", "fontWeight": "bold"},
                {"if": {"column_id": "名称", "filter_query": "{名称} contains '未匹配'"},
                 "color": UNMATCHED_BLUE, "fontStyle": "italic"},
                {"if": {"column_id": "行业", "filter_query": "{行业} contains '未匹配'"},
                 "color": UNMATCHED_BLUE, "fontStyle": "italic"},
            ],
        ),
    ])


def get_layout():
    # 日历组件
    picker_el, DATE_STORE, DATE_PICKER = render_date_picker(prefix="zf-date")

    return html.Div(className="page-container", children=[
        html.H2("涨跌幅榜", className="page-title"),

        dcc.Store(id="zf-gainers-data"),
        dcc.Store(id="zf-losers-data"),
        dcc.Store(id="zf-trade-date"),

        # 控制栏：日历选择 + 刷新按钮
        html.Div(className="control-bar", children=[
            picker_el,
            html.Button("刷新数据", id="zf-refresh",
                       style={"padding": "8px 20px", "background": BLUE, "color": "white",
                              "border": "none", "borderRadius": "4px", "cursor": "pointer",
                              "marginLeft": "16px"}),
        ]),

        html.Div(style={"display": "flex", "gap": "20px"}, children=[
            html.Div(style={"flex": 1}, children=[
                html.Div(className="card", children=[
                    html.H3("涨幅榜 Top100", style={"color": "#d62728"}),
                    html.Div(id="zf-gainers", children=LOADING),
                ]),
            ]),
            html.Div(style={"flex": 1}, children=[
                html.Div(className="card", children=[
                    html.H3("跌幅榜 Top100", style={"color": "#2ca02c"}),
                    html.Div(id="zf-losers", children=LOADING),
                ]),
            ]),
        ]),
    ])


# ===== 日历组件回调 =====

@callback(
    Output("zf-date-store", "data"),
    Input("zf-date-picker", "date"),
    prevent_initial_call=True,
)
def sync_date_picker(date_str):
    """同步日历选择到 Store"""
    if date_str is None:
        d = datetime.now()
        while d.weekday() >= 5:
            d -= timedelta(days=1)
        return d.date().isoformat()
    return date_str


# ===== 加载数据 =====

@callback(
    Output("zf-gainers-data", "data"),
    Output("zf-losers-data", "data"),
    Output("zf-trade-date", "data"),
    Input("zf-date-store", "data"),
    Input("zf-refresh", "n_clicks"),
)
def fetch_data(selected_date, _):
    """根据选择的日期加载涨跌幅数据"""
    g, l, trade_date = get_gainers(100, trade_date=selected_date)

    # 如果选中日期无数据（非交易日），尝试自动往前找
    if (g is None or g.empty) and selected_date:
        logger.info(f"No data for {selected_date}, trying previous days...")
        dt = datetime.fromisoformat(selected_date)
        for offset in range(1, 6):
            try_dt = dt - timedelta(days=offset)
            if try_dt.weekday() >= 5:
                continue
            try_str = try_dt.strftime("%Y-%m-%d")
            g, l, trade_date = get_gainers(100, trade_date=try_str)
            if g is not None and not g.empty:
                logger.info(f"Fell back to {try_str}")
                break

    if g is None or g.empty:
        return None, None, ""
    return g.to_dict("records"), l.to_dict("records"), trade_date


# ===== 渲染表格 =====

@callback(
    Output("zf-gainers", "children"),
    Output("zf-losers", "children"),
    Input("zf-gainers-data", "data"),
    Input("zf-losers-data", "data"),
    Input("zf-trade-date", "data"),
)
def render_tables(g_data, l_data, trade_date):
    if not g_data or not l_data:
        no = html.P("暂无数据", style={"color": "#999", "textAlign": "center", "padding": 30})
        return no, no
    date_label = _format_date(trade_date)
    g_df = pd.DataFrame(g_data)
    l_df = pd.DataFrame(l_data)
    return _table(g_df, date_label), _table(l_df, date_label)
