"""
可复用交易日选择器

用法：
    from components.date_picker import render_date_picker

    # 在 get_layout() 中加入返回的 html 元素
    picker_el, store_id, picker_id = render_date_picker(prefix="my-page")

    # 在 pages 文件中注册回调:
    @callback(
        Output(store_id, "data"),
        Input(picker_id, "date"),
    )
    def _sync(date_str):
        return date_str or ...
"""

from dash import dcc, html
from datetime import datetime, timedelta


def _latest_trading_day():
    d = datetime.now()
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.date()


def render_date_picker(prefix="date"):
    """返回 (html元素, store_id, picker_id)，调用方自己注册回调"""
    today = _latest_trading_day()
    store_id = f"{prefix}-store"
    picker_id = f"{prefix}-picker"

    el = html.Div(style={"display": "flex", "alignItems": "center", "gap": "8px"}, children=[
        html.Label("选择日期:", style={"fontSize": "13px", "fontWeight": "600", "color": "#555"}),
        dcc.DatePickerSingle(
            id=picker_id,
            date=today,
            display_format="YYYY-MM-DD",
            placeholder="选择交易日",
            style={"width": "180px"},
            min_date_allowed=datetime(2020, 1, 1).date(),
            max_date_allowed=datetime.now().date(),
        ),
        dcc.Store(id=store_id, data=today.isoformat()),
    ])

    return el, store_id, picker_id
