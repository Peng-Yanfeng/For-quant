"""
风险指标计算模块
从净值序列中计算常用绩效指标：累计收益、年化收益、年化波动、夏普/卡玛比率、最大回撤、胜率
"""

import logging
from typing import Dict, Tuple

import numpy as np
import pandas as pd

from config.settings import RISK_FREE_RATE

logger = logging.getLogger(__name__)


def compute_total_return(nav_series: pd.Series) -> float:
    """累计收益率 = (最终净值 / 初始净值) - 1"""
    if len(nav_series) < 2:
        return 0.0
    return nav_series.iloc[-1] / nav_series.iloc[0] - 1


def compute_annualized_return(nav_series: pd.Series, periods_per_year: int = 252) -> float:
    """年化收益率"""
    total = compute_total_return(nav_series)
    n = len(nav_series)
    if n < 2:
        return 0.0
    return (1 + total) ** (periods_per_year / n) - 1


def compute_annualized_volatility(nav_series: pd.Series, periods_per_year: int = 252) -> float:
    """年化波动率 = 日收益率标准差 × sqrt(252)"""
    daily_ret = nav_series.pct_change().dropna()
    if len(daily_ret) < 2:
        return 0.0
    return daily_ret.std() * np.sqrt(periods_per_year)


def compute_sharpe_ratio(
    nav_series: pd.Series,
    risk_free_rate: float = RISK_FREE_RATE,
    periods_per_year: int = 252,
) -> float:
    """夏普比率 = (年化收益 - 无风险利率) / 年化波动"""
    ann_ret = compute_annualized_return(nav_series, periods_per_year)
    ann_vol = compute_annualized_volatility(nav_series, periods_per_year)
    if ann_vol == 0:
        return 0.0
    return (ann_ret - risk_free_rate) / ann_vol


def compute_max_drawdown(nav_series: pd.Series) -> Tuple[float, int, int]:
    """最大回撤及相关信息
    Returns: (max_drawdown_pct, peak_idx, trough_idx)
    """
    peak = nav_series.cummax()
    drawdown = (nav_series / peak - 1) * 100
    max_dd = drawdown.min()
    trough_idx = drawdown.idxmin()
    # 找到回撤起点（峰值位置）
    peak_idx = nav_series[:trough_idx].idxmax() if trough_idx is not None else 0
    return max_dd, peak_idx, trough_idx


def compute_win_rate(nav_series: pd.Series) -> float:
    """日胜率 = 日收益 > 0 的天数占比"""
    daily_ret = nav_series.pct_change().dropna()
    if len(daily_ret) == 0:
        return 0.0
    return (daily_ret > 0).sum() / len(daily_ret)


def compute_calmar_ratio(nav_series: pd.Series, periods_per_year: int = 252) -> float:
    """卡玛比率 = 年化收益 / |最大回撤|"""
    ann_ret = compute_annualized_return(nav_series, periods_per_year)
    max_dd, _, _ = compute_max_drawdown(nav_series)
    if max_dd == 0:
        return 0.0 if ann_ret <= 0 else float("inf")
    return ann_ret / abs(max_dd / 100)


def compute_metrics(
    nav_series: pd.Series,
    risk_free_rate: float = RISK_FREE_RATE,
    periods_per_year: int = 252,
) -> Dict[str, Dict[str, object]]:
    """批量计算所有风险指标

    Returns:
        {
            "累计收益":   {"value": ..., "color": "#2ca02c"},
            "年化收益":   {"value": ..., "color": "#2ca02c"},
            "年化波动":   {"value": ..., "color": "#666"},
            "夏普比率":   {"value": ..., "color": "#2ca02c"},
            "最大回撤":   {"value": ..., "color": "#d62728"},
            "日胜率":     {"value": ..., "color": "#2ca02c"},
            "卡玛比率":   {"value": ..., "color": "#2ca02c"},
        }
    """
    _GREEN, _RED, _GRAY = "#2ca02c", "#d62728", "#666"

    total_ret = compute_total_return(nav_series)
    ann_ret = compute_annualized_return(nav_series, periods_per_year)
    ann_vol = compute_annualized_volatility(nav_series, periods_per_year)
    sharpe = compute_sharpe_ratio(nav_series, risk_free_rate, periods_per_year)
    max_dd, _, _ = compute_max_drawdown(nav_series)
    win_rate = compute_win_rate(nav_series)
    calmar = compute_calmar_ratio(nav_series, periods_per_year)

    return {
        "累计收益": {"value": f"{total_ret:.2%}", "color": _GREEN if total_ret > 0 else _RED},
        "年化收益": {"value": f"{ann_ret:.2%}", "color": _GREEN if ann_ret > 0 else _RED},
        "年化波动": {"value": f"{ann_vol:.2%}", "color": _GRAY},
        "夏普比率": {"value": f"{sharpe:.2f}", "color": _GREEN if sharpe > 0 else _RED},
        "最大回撤": {"value": f"{max_dd:.2%}", "color": _RED},
        "日胜率":   {"value": f"{win_rate:.2%}", "color": _GREEN if win_rate > 0.5 else _RED},
        "卡玛比率": {"value": f"{calmar:.2f}", "color": _GREEN if calmar > 0 else _RED},
    }
