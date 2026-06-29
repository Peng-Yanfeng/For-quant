"""
因子分析页面 - 使用共享可视化模块
"""
import dash
from dash import html, dcc
import plotly.graph_objs as go
import numpy as np
import pandas as pd

from data_loader import load_daily_with_factors, get_ic_data, get_quantile_returns, get_factor_correlation
from dash_config import COLORS
from output.visualization import empty_fig


def _load_and_render():
    try:
        df, score_df = load_daily_with_factors()
    except Exception:
        df, score_df = pd.DataFrame(), pd.DataFrame()

    # IC 图
    if df.empty or score_df.empty:
        ic_fig = empty_fig("暂无数据，请先同步数据")
        corr_fig = empty_fig("暂无数据")
        q_fig = empty_fig("暂无数据")
    else:
        try:
            ic_data = get_ic_data(df, score_df, periods=[5, 10, 20])
        except Exception:
            ic_data = {}

        ic_fig = go.Figure()
        colors_ic = ["#1f77b4", "#ff7f0e", "#2ca02c"]
        for (p, ic_df), color in zip(ic_data.items(), colors_ic):
            ic_fig.add_trace(go.Scatter(
                x=ic_df["trade_date"], y=ic_df["rank_ic"], mode="lines",
                name=f"{p}日 Rank IC", line=dict(color=color, width=1.5),
                hovertemplate="日期: %{x}<br>IC: %{y:.4f}<extra></extra>",
            ))
            if "cumulative_ic" in ic_df.columns:
                ic_fig.add_trace(go.Scatter(
                    x=ic_df["trade_date"], y=ic_df["cumulative_ic"], mode="lines",
                    name=f"{p}日 累计IC", line=dict(color=color, width=2, dash="dot"),
                    hovertemplate="日期: %{x}<br>累计IC: %{y:.4f}<extra></extra>",
                ))
        ic_fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
        ic_fig.update_layout(template="plotly_white", height=450,
                            margin=dict(l=40, r=40, t=10, b=30), dragmode="pan",
                            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                            hovermode="x unified")
        ic_fig.update_xaxes(title_text="日期")
        ic_fig.update_yaxes(title_text="Rank IC")

        # 相关性热力图
        try:
            corr = get_factor_correlation(df)
        except Exception:
            corr = pd.DataFrame()

        if corr.empty:
            corr_fig = empty_fig("未找到可用的因子列")
        else:
            corr_fig = go.Figure(data=go.Heatmap(
                z=corr.values, x=corr.columns.tolist(), y=corr.index.tolist(),
                colorscale="RdBu_r", zmin=-1, zmax=1,
                text=np.round(corr.values, 2), texttemplate="%{text}", textfont={"size": 10},
                hovertemplate="%{x} vs %{y}<br>相关系数: %{z:.3f}<extra></extra>",
            ))
            corr_fig.update_layout(template="plotly_white", height=500, margin=dict(l=100, r=40, t=10, b=80), dragmode="pan")

        # 分组收益
        try:
            qret = get_quantile_returns(df, score_df, period=20)
        except Exception:
            qret = pd.DataFrame()

        if qret.empty or "spread" not in qret.columns:
            q_fig = empty_fig("分组收益数据不足")
        else:
            latest = qret.dropna(subset=["spread"])
            if latest.empty:
                q_fig = empty_fig("暂无有效的分组收益数据")
            else:
                latest_row = latest.iloc[-1]
                groups = [i for i in range(1, 11) if i in latest_row.index]
                values = [latest_row.get(g, 0) for g in groups]
                colors_bar = [COLORS["negative"] if v < 0 else COLORS["positive"] for v in values]

                q_fig = go.Figure(data=[go.Bar(
                    x=[f"第{g}组" for g in groups], y=values, marker_color=colors_bar,
                    text=[f"{v:.4%}" for v in values], textposition="outside",
                    hovertemplate="分组: 第%{x}组<br>平均收益: %{y:.4%}<extra></extra>",
                )])
                q_fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
                spread_val = latest_row.get("spread", 0)
                q_fig.add_annotation(x=0.5, y=1.05, xref="paper", yref="paper",
                                    text=f"多空收益差(spread): {spread_val:.4%}",
                                    showarrow=False, font=dict(size=13, color=COLORS["primary"]))
                q_fig.update_layout(template="plotly_white", height=400, margin=dict(l=40, r=40, t=40, b=30), dragmode="pan")
                q_fig.update_yaxes(title_text="平均收益率", tickformat=".2%")

    return ic_fig, corr_fig, q_fig


def get_layout() -> html.Div:
    ic_fig, corr_fig, q_fig = _load_and_render()

    return html.Div(
        className="page-container",
        children=[
            html.H2("因子分析", className="page-title"),
            html.Div(className="card", children=[
                html.H3("Rank IC 时序分析"),
                html.P("因子综合评分与未来收益的 Rank IC，反映因子预测能力", className="desc"),
                dcc.Graph(figure=ic_fig, config={"displayModeBar": "hover"}),
            ]),
            html.Div(className="card", children=[
                html.H3("因子相关性矩阵"),
                html.P("各因子之间的 Pearson 相关系数", className="desc"),
                dcc.Graph(figure=corr_fig, config={"displayModeBar": "hover"}),
            ]),
            html.Div(className="card", children=[
                html.H3("分组收益率分布"),
                html.P("按因子评分从高到低分10组，各组平均未来20日收益率", className="desc"),
                dcc.Graph(figure=q_fig, config={"displayModeBar": "hover"}),
            ]),
        ],
    )

