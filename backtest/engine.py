"""
回测引擎
基于策略信号模拟组合运作，计算净值曲线和回撤序列
内置交易成本：佣金、滑点、印花税
"""

import logging
from typing import List, Optional

import numpy as np
import pandas as pd

from strategy.base import StrategyConfig, Signal
from config.settings import (
    COMMISSION_RATE,
    SLIPPAGE_RATE,
    STAMP_TAX,
    INITIAL_CAPITAL,
)

logger = logging.getLogger(__name__)


def run_backtest(
    daily_df: pd.DataFrame,
    signals: List[Signal],
    config: Optional[StrategyConfig] = None,
    initial_capital: float = INITIAL_CAPITAL,
    commission: float = COMMISSION_RATE,
    slippage: float = SLIPPAGE_RATE,
    stamp_tax: float = STAMP_TAX,
) -> pd.DataFrame:
    """根据策略信号运行回测，返回包含净值、回撤的 DataFrame

    交易成本说明：
        - 佣金 (commission):  每次调仓对成交额双向收取
        - 滑点 (slippage):    每次调仓对成交价施加不利偏移
        - 印花税 (stamp_tax): 仅卖出时收取

    Returns:
        DataFrame, columns: trade_date, nav, n_holdings, daily_ret, peak, drawdown
    """
    if not signals:
        logger.warning("无交易信号，回测中止")
        return pd.DataFrame()

    if config is None:
        config = StrategyConfig()

    # 信号转 DataFrame
    sig_df = pd.DataFrame([
        {"trade_date": s.trade_date, "ts_code": s.ts_code, "weight": s.weight,
         "action": s.action}
        for s in signals
    ])
    if sig_df.empty:
        return pd.DataFrame()

    daily = daily_df.copy()
    daily["trade_date_str"] = daily["trade_date"].astype(str)

    # 获取所有交易日
    all_dates = sorted(daily["trade_date_str"].unique())
    if not all_dates:
        return pd.DataFrame()

    rebal_dates = sorted(sig_df["trade_date"].unique())
    if not rebal_dates:
        return pd.DataFrame()

    capital = initial_capital
    records = []
    total_turnover_cost = 0.0

    for i, rdate in enumerate(rebal_dates):
        holdings = sig_df[sig_df["trade_date"] == rdate]
        if holdings.empty:
            continue

        # 确定持仓区间
        next_rdate = rebal_dates[i + 1] if i + 1 < len(rebal_dates) else all_dates[-1]
        period_dates = [d for d in all_dates if rdate <= d < next_rdate]
        if not period_dates:
            period_dates = [rdate]

        hold_codes = holdings["ts_code"].tolist()
        n_stocks = len(hold_codes)
        if n_stocks == 0:
            continue

        # 调仓手续费（仅在首个日期收取）
        if i > 0:
            turnover_rate = 1.0  # 全部调仓的简化假设
            # 佣金 + 滑点
            cost_commission = capital * commission * turnover_rate
            cost_slippage = capital * slippage * turnover_rate
            cost_stamp = capital * stamp_tax * 0.5  # 印花税约一半仓位卖出
            trade_cost = cost_commission + cost_slippage + cost_stamp
            capital -= trade_cost
            total_turnover_cost += trade_cost

        for d in period_dates:
            day_data = daily[daily["trade_date_str"] == d]
            day_data = day_data[day_data["ts_code"].isin(hold_codes)]

            if day_data.empty:
                continue

            # 等权组合日收益率
            if "pct_chg" in day_data.columns:
                avg_ret = day_data["pct_chg"].mean() / 100
            else:
                avg_ret = 0.0

            capital *= (1 + avg_ret)
            records.append({
                "trade_date": d,
                "nav": capital,
                "n_holdings": n_stocks,
            })

    if not records:
        return pd.DataFrame()

    bt_df = pd.DataFrame(records)
    bt_df["trade_date"] = pd.to_datetime(bt_df["trade_date"], format="%Y%m%d")
    bt_df = bt_df.sort_values("trade_date").reset_index(drop=True)

    # 日收益率
    bt_df["daily_ret"] = bt_df["nav"].pct_change()

    # 回撤序列
    bt_df["peak"] = bt_df["nav"].cummax()
    bt_df["drawdown"] = (bt_df["nav"] / bt_df["peak"] - 1) * 100

    logger.info(
        f"回测完成: {len(bt_df)} 个交易日, "
        f"最终净值 {capital:.4f}, "
        f"累计交易成本 {total_turnover_cost:.2f}"
    )

    return bt_df


def compute_benchmark_nav(
    daily_df: pd.DataFrame,
    benchmark_code: str = "000300.SH",
) -> pd.DataFrame:
    """从日线数据中提取基准指数净值曲线（如果有的话），否则返回空"""
    # 日线数据中通常不包含指数，此函数作为接口预留
    # 实际使用时可通过 collector 获取指数数据
    return pd.DataFrame()
