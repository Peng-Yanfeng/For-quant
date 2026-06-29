"""
量化选股可视化看板 — Plotly Dash 主入口

启动方式:
    cd 项目根目录
    python shijuehua_dashboard/app.py

访问: http://127.0.0.1:8050
"""
import sys
import os
import logging
from pathlib import Path

# 确保项目根目录在 sys.path 中
_PROJECT_ROOT = Path(__file__).parent.parent.resolve()
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

import dash
from dash import html, dcc
import dash_bootstrap_components as dbc

from dash_config import APP_TITLE, APP_PORT, APP_HOST, COLORS


# ==================== 启动时自动检查数据 ====================

def _sync_data_if_needed():
    """如果本地数据库为空，自动下载数据"""
    import sqlite3
    from datetime import datetime

    db_path = _PROJECT_ROOT / "data_store" / "quant.db"
    has_data = False
    if db_path.exists():
        try:
            conn = sqlite3.connect(str(db_path))
            tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            conn.close()
            has_data = bool(tables)
        except Exception:
            has_data = False

    if has_data:
        return

    # 避免 Flask debug 重载时重复同步
    if os.environ.get("_DASH_SYNC_DONE"):
        return
    os.environ["_DASH_SYNC_DONE"] = "1"

    print("\n本地无数据，开始自动下载（仅首次需要）...\n")

    from config.settings import TUSHARE_TOKEN
    if not TUSHARE_TOKEN or TUSHARE_TOKEN == "your_token_here":
        print("✘ 未配置 Tushare Token，请编辑 .env 文件\n")
        return

    from data.pipeline import DataPipeline
    pipeline = DataPipeline()

    def _sync_stock_basic():
        pipeline.sync_stock_basic()

    def _sync_daily():
        pipeline.sync_daily(
            start_date="20240101",
            end_date=datetime.now().strftime("%Y%m%d"),
        )

    def _sync_fina():
        pipeline.sync_financials(start_date="20230101")

    steps = [
        ("[1/3] 股票基本信息", _sync_stock_basic),
        ("[2/3] 日线行情", _sync_daily),
        ("[3/3] 财务数据", _sync_fina),
    ]

    failed_all = True
    for label, fn in steps:
        print(label + "...")
        try:
            fn()
            failed_all = False
        except Exception as e:
            msg = str(e)[:120]
            print(f"  ⚠ {msg}")
            if "权限" in msg or "permission" in msg.lower():
                print("  → 请到 tushare.pro 开通对应接口权限")

    if failed_all:
        print("\n所有接口均无权限，请先开通 Tushare 接口权限后再启动\n")
        return

    print("\n数据同步完成！\n")

    # 清除 data_loader 缓存
    try:
        from shijuehua_dashboard.data_loader import load_daily_data, load_fina_data, load_daily_with_factors
        load_daily_data.cache_clear()
        load_fina_data.cache_clear()
        load_daily_with_factors.cache_clear()
    except Exception:
        pass

    print("\n数据同步完成！\n")


_sync_data_if_needed()

# ==================== 页面导入（放在同步之后，避免空数据时报错） ====================

from pages import yinzi_fenxi, celve_huice, zuhe_toushi, xinhao_jiance
from pages import chaxun, zhangfu, hangye, shaixuan

# ==================== 创建 Dash 应用 ====================

app = dash.Dash(
    __name__,
    title=APP_TITLE,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
)

# ==================== 页面导航 ====================

TABS = [
    {"label": "股票查询", "value": "chaxun"},
    {"label": "涨跌幅榜", "value": "zhangfu"},
    {"label": "行业概览", "value": "hangye"},
    {"label": "条件选股", "value": "shaixuan"},
    {"label": "因子分析", "value": "yinzi_fenxi"},
    {"label": "策略回测", "value": "celve_huice"},
    {"label": "组合透视", "value": "zuhe_toushi"},
    {"label": "信号监测", "value": "xinhao_jiance"},
]

app.layout = html.Div(
    className="app-wrapper",
    children=[
        # ---- 顶部导航栏 ----
        html.Header(
            className="app-header",
            children=[
                html.Div(
                    className="header-content",
                    children=[
                        html.Span("📊", className="header-icon"),
                        html.H1(APP_TITLE, className="header-title"),
                        html.Span("v1.0", className="header-version"),
                    ],
                ),
            ],
        ),

        # ---- Tab 导航 ----
        html.Div(
            className="tabs-container",
            children=dcc.Tabs(
                id="main-tabs",
                value="chaxun",
                children=[
                    dcc.Tab(
                        label=t["label"],
                        value=t["value"],
                        className="custom-tab",
                        selected_className="custom-tab--selected",
                    )
                    for t in TABS
                ],
                colors={"border": "transparent", "primary": COLORS["primary"]},
            ),
        ),

        # ---- 页面内容区 ----
        html.Main(id="page-content", className="main-content"),

        # ---- 底部 ----
        html.Footer(
            className="app-footer",
            children=[
                html.Span("量化选股系统 | 数据来源: Tushare Pro | 仅供研究参考，不构成投资建议"),
            ],
        ),
    ],
)


# ==================== 页面路由 ====================

@app.callback(
    dash.Output("page-content", "children"),
    dash.Input("main-tabs", "value"),
)
def render_page(tab_value):
    page_map = {
        "chaxun": chaxun.get_layout,
        "zhangfu": zhangfu.get_layout,
        "hangye": hangye.get_layout,
        "shaixuan": shaixuan.get_layout,
        "yinzi_fenxi": yinzi_fenxi.get_layout,
        "celve_huice": celve_huice.get_layout,
        "zuhe_toushi": zuhe_toushi.get_layout,
        "xinhao_jiance": xinhao_jiance.get_layout,
    }
    if tab_value in page_map:
        try:
            return page_map[tab_value]()
        except Exception as e:
            import traceback
            traceback.print_exc()
            return html.Div([
                html.H3("页面加载错误", style={"color": "red"}),
                html.P(f"标签: {tab_value}"),
                html.Pre(str(e), style={"background": "#fff0f0", "padding": "10px", "fontSize": "12px"}),
            ])
    return html.Div("页面不存在", className="empty-hint")


# ==================== 启动 ====================

if __name__ == "__main__":
    print(f"\n{'='*50}")
    print(f"  {APP_TITLE}")
    print(f"  访问地址: http://{APP_HOST}:{APP_PORT}")
    print(f"  按 Ctrl+C 停止服务")
    print(f"{'='*50}\n")
    app.run(host=APP_HOST, port=APP_PORT, debug=False)
