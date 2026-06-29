"""
共享可视化工具
提供各页面复用的图表工具函数和配色常量
"""

import plotly.graph_objs as go

# ---- 通用配色 ----
RED = "#d62728"
GREEN = "#2ca02c"
BLUE = "#1f77b4"
GRAY = "#999"


def empty_fig(msg: str, height: int = 300) -> go.Figure:
    """生成带居中文字的空图表，用于数据缺失时的占位"""
    fig = go.Figure()
    fig.add_annotation(
        text=msg,
        x=0.5, y=0.5,
        xref="paper", yref="paper",
        showarrow=False,
        font=dict(size=16, color=GRAY),
    )
    fig.update_layout(
        template="plotly_white",
        height=height,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )
    return fig


def format_date_str(raw: object) -> str:
    """将日期统一格式化为 YYYY-MM-DD 显示格式"""
    if not raw:
        return ""
    s = str(raw)
    if len(s) == 8:
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    return s
