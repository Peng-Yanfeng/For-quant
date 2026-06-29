"""条件选股"""
from dash import html, dcc, Input, Output, State, callback, dash_table
from data_fetcher import screen_stocks

BLUE = "#1f77b4"


def _table(df, msg=""):
    if df is None or df.empty:
        return html.P(f"暂无符合条件的结果 {msg}", style={"color": "#999", "textAlign": "center", "padding": 30})
    return html.Div([
        html.P(msg, style={"color": "#666", "marginBottom": "8px", "fontSize": "13px"}),
        dash_table.DataTable(
            data=df.to_dict("records"),
            columns=[{"name": c, "id": c} for c in df.columns],
            page_size=15, sort_action="native", filter_action="native",
            style_table={"overflowX": "auto"},
            style_header={"backgroundColor": BLUE, "color": "white", "fontWeight": "bold",
                          "border": "1px solid #145d8e"},
            style_cell={"padding": "6px 10px", "textAlign": "center", "border": "1px solid #eee",
                        "fontSize": "12px", "fontFamily": "monospace"},
            style_data_conditional=[
                {"if": {"row_index": "odd"}, "backgroundColor": "#fafbfc"},
                {"if": {"column_id": "pct_chg", "filter_query": "{pct_chg} > 0"}, "color": "#d62728",
                 "fontWeight": "bold"},
            ],
        ),
    ])


def get_layout():
    return html.Div(className="page-container", children=[
        html.H2("条件选股", className="page-title"),
        html.Div(className="card", children=[
            html.Div(style={"display": "flex", "gap": "10px", "flexWrap": "wrap", "alignItems": "center",
                            "marginBottom": "15px"}, children=[
                html.Label("最低涨幅(%):"), dcc.Input(id="sx-pct-min", type="number", value=0, step=1,
                                                      style={"width": "70px", "marginRight": "10px"}),
                html.Label("最高涨幅(%):"), dcc.Input(id="sx-pct-max", type="number", step=1,
                                                      style={"width": "70px", "marginRight": "10px"}),
                html.Label("连续上涨天数:"), dcc.Input(id="sx-cons-days", type="number", value=0, min=0, max=10, step=1,
                                                   style={"width": "60px", "marginRight": "10px"}),
                html.Button("筛选", id="sx-run",
                           style={"padding": "8px 20px", "background": BLUE, "color": "white",
                                  "border": "none", "borderRadius": "4px", "cursor": "pointer"}),
            ]),
            html.Div(id="sx-result", children=html.P("设置条件后点击筛选", style={"color": "#999", "textAlign": "center"})),
        ]),
    ])


@callback(Output("sx-result", "children"),
          Input("sx-run", "n_clicks"),
          State("sx-pct-min", "value"),
          State("sx-pct-max", "value"),
          State("sx-cons-days", "value"), prevent_initial_call=True)
def do_screen(n, pct_min, pct_max, cons_days):
    df, msg = screen_stocks(
        pct_min=pct_min if pct_min else None,
        pct_max=pct_max if pct_max else None,
        consecutive_days=cons_days if cons_days else None,
    )
    return _table(df, msg)
