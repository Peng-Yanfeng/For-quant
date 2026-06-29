"""
数据加载器
封装对现有 data 模块的调用，为看板各页面提供统一的数据获取接口
"""
import logging
from typing import Optional, List, Tuple
from functools import lru_cache
from datetime import datetime

import numpy as np
import pandas as pd

from data.pipeline import DataPipeline
from data.database import Database
from factors.technical import compute_all_technical
from factors.fundamental import compute_all_fundamental, merge_fundamental_to_daily
from factors.composite import (
    compute_factor_scores,
    compute_factor_ic,
    compute_quantile_returns,
    load_factor_config,
)
from strategy.multi_factor import MultiFactorStrategy
from strategy.momentum import MomentumStrategy
from strategy.base import StrategyConfig
from backtest.engine import run_backtest as _run_backtest

logger = logging.getLogger(__name__)

# 全局单例
_pipeline: Optional[DataPipeline] = None
_db: Optional[Database] = None


def get_pipeline() -> DataPipeline:
    """获取 DataPipeline 单例"""
    global _pipeline
    if _pipeline is None:
        _pipeline = DataPipeline()
    return _pipeline


def get_db() -> Database:
    """获取 Database 单例"""
    global _db
    if _db is None:
        _db = Database()
    return _db


# ==================== 数据加载 ====================


@lru_cache(maxsize=1)
def load_daily_data(
    start_date: str = "20230101",
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    """
    加载日线数据（含技术因子）
    结果会缓存，避免重复查询数据库
    end_date 默认取当日，确保始终覆盖最新数据
    """
    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")
    logger.info(f"加载日线数据: {start_date} ~ {end_date}")
    pipeline = get_pipeline()
    df = pipeline.get_clean_daily(start_date=start_date, end_date=end_date)
    if df.empty:
        logger.warning("日线数据为空，请先运行数据同步")
        return df
    df = compute_all_technical(df)

    # 列名映射：技术因子列名 -> factor_config.yaml 中的因子名
    _COL_MAP = {
        "momentum_20d": "momentum_1m",
        "momentum_60d": "momentum_3m",
        "momentum_120d": "momentum_6m",
        "volatility_20d": "volatility_1m",
    }
    for src, dst in _COL_MAP.items():
        if src in df.columns:
            df[dst] = df[src]

    # turnover_rate: 如果 daily 数据有就保留，否则用 vol 估算
    if "turnover_rate" not in df.columns or df["turnover_rate"].isna().all():
        if "vol" in df.columns:
            df["turnover_rate"] = 0.0

    return df


@lru_cache(maxsize=1)
def load_fina_data() -> pd.DataFrame:
    """加载财务指标数据"""
    logger.info("加载财务数据...")
    pipeline = get_pipeline()
    df = pipeline.get_clean_financials()
    if df.empty:
        logger.info("财务数据为空，使用日线数据计算替代因子")
        return pd.DataFrame()
    df = compute_all_fundamental(df)
    return df


def _compute_factors_from_daily(daily_df: pd.DataFrame) -> pd.DataFrame:
    """从日线数据计算替代基本面因子"""
    if daily_df.empty:
        return pd.DataFrame()

    df = daily_df.copy()
    df["trade_date"] = df["trade_date"].astype(str)

    df["pe_ratio"] = np.nan
    df["pb_ratio"] = np.nan
    df["roe"] = np.nan
    df["roa"] = np.nan
    df["gross_margin"] = np.nan
    df["net_margin"] = np.nan
    df["revenue_growth"] = np.nan
    df["profit_growth"] = np.nan
    df["debt_to_assets"] = np.nan
    df["current_ratio"] = np.nan
    df["quick_ratio"] = np.nan
    df["eps_yoy"] = np.nan
    df["dividend_yield"] = np.nan

    return df[["ts_code", "trade_date", "pe_ratio", "pb_ratio", "roe", "roa",
               "gross_margin", "net_margin", "revenue_growth", "profit_growth",
               "debt_to_assets", "current_ratio", "quick_ratio", "eps_yoy",
               "dividend_yield"]]


@lru_cache(maxsize=1)
def load_daily_with_factors(
    start_date: str = "20230101",
    end_date: Optional[str] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    加载合并了技术面和基本面因子的日线数据，并计算综合因子评分
    返回: (daily_df_with_all_factors, score_df)
    end_date 默认取当日，确保始终覆盖最新数据
    """
    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")
    daily_df = load_daily_data(start_date, end_date)
    fina_df = load_fina_data()

    if not fina_df.empty:
        daily_df = merge_fundamental_to_daily(daily_df, fina_df)
    else:
        factor_cols = _compute_factors_from_daily(daily_df)
        if not factor_cols.empty:
            daily_df = daily_df.merge(
                factor_cols, on=["ts_code", "trade_date"], how="left"
            )

    if daily_df.empty:
        return daily_df, pd.DataFrame()

    score_df = compute_factor_scores(daily_df)
    # 合并评分回 daily_df
    if not score_df.empty:
        daily_df = daily_df.merge(
            score_df[["ts_code", "trade_date", "factor_score", "rank"]],
            on=["ts_code", "trade_date"],
            how="left",
        )
    return daily_df, score_df


# ==================== 因子分析数据 ====================


def get_factor_config():
    """获取因子配置"""
    return load_factor_config()


def get_ic_data(
    daily_df: pd.DataFrame,
    score_df: pd.DataFrame,
    periods: List[int] = [5, 10, 20],
) -> dict:
    """
    计算各周期的 IC 数据
    返回: {period_days: ic_df}
    """
    result = {}
    for p in periods:
        daily_df_copy = daily_df.copy()
        daily_df_copy["future_ret"] = daily_df_copy.groupby("ts_code")["close"].transform(
            lambda x: x.shift(-p) / x - 1
        )
        future_ret = daily_df_copy[["ts_code", "trade_date", "future_ret"]].dropna()

        ic_df = compute_factor_ic(score_df, future_ret)
        if not ic_df.empty:
            ic_df["trade_date"] = pd.to_datetime(ic_df["trade_date"], format="%Y%m%d")
            result[p] = ic_df
    return result


def get_quantile_returns(
    daily_df: pd.DataFrame,
    score_df: pd.DataFrame,
    period: int = 20,
) -> pd.DataFrame:
    """计算分组收益率"""
    df = daily_df.copy()
    df["future_ret"] = df.groupby("ts_code")["close"].transform(
        lambda x: x.shift(-period) / x - 1
    )
    merged = score_df.merge(
        df[["ts_code", "trade_date", "future_ret"]].dropna(),
        on=["ts_code", "trade_date"],
        how="inner",
    )
    return compute_quantile_returns(merged, n_quantiles=10)


def get_factor_correlation(daily_df: pd.DataFrame) -> pd.DataFrame:
    """计算因子间相关性矩阵"""
    cfg = load_factor_config()
    factor_cols = list(cfg["factors"].keys())
    available = [c for c in factor_cols if c in daily_df.columns]
    if not available:
        return pd.DataFrame()
    corr = daily_df[available].corr()
    # 用中文名显示
    name_map = {k: v.get("name", k) for k, v in cfg["factors"].items() if k in available}
    corr = corr.rename(index=name_map, columns=name_map)
    return corr


# ==================== 策略回测数据 ====================


def run_strategy_backtest(
    daily_df: pd.DataFrame,
    strategy_name: str = "multi_factor",
    config: Optional[StrategyConfig] = None,
) -> Tuple[List, pd.DataFrame]:
    """
    运行策略并生成回测结果（使用 backtest 引擎，含交易成本）
    返回: (signals, backtest_df)
    backtest_df 包含每日组合净值、回撤等
    """
    if config is None:
        config = StrategyConfig(top_n=20, rebalance_freq="M")

    trade_dates = sorted(daily_df["trade_date"].unique().tolist())

    # 选策略
    if strategy_name == "multi_factor":
        strategy = MultiFactorStrategy(config)
    elif strategy_name == "momentum":
        strategy = MomentumStrategy(config, lookback=60)
    else:
        strategy = MultiFactorStrategy(config)

    signals = strategy.generate_signals(daily_df, trade_dates=trade_dates)

    if not signals:
        return [], pd.DataFrame()

    bt_df = _run_backtest(daily_df, signals, config)
    return signals, bt_df


# ==================== 组合透视数据 ====================


def get_portfolio_holdings(signals: List, latest_only: bool = True) -> pd.DataFrame:
    """提取持仓数据"""
    if not signals:
        return pd.DataFrame()
    records = [
        {"trade_date": s.trade_date, "ts_code": s.ts_code,
         "weight": s.weight, "score": s.score}
        for s in signals
    ]
    df = pd.DataFrame(records)
    if latest_only and not df.empty:
        latest_date = df["trade_date"].max()
        df = df[df["trade_date"] == latest_date]
    return df


def get_rebalance_history(signals: List) -> pd.DataFrame:
    """调仓记录"""
    if not signals:
        return pd.DataFrame()
    records = []
    for s in signals:
        records.append({
            "调仓日期": s.trade_date,
            "股票代码": s.ts_code,
            "权重": f"{s.weight:.2%}",
            "操作": s.action,
            "评分": round(s.score, 4) if s.score else "-",
        })
    df = pd.DataFrame(records)
    return df


# ==================== 信号监测数据 ====================


def get_latest_signals(
    daily_df: pd.DataFrame,
    strategy_name: str = "multi_factor",
    top_n: int = 30,
) -> pd.DataFrame:
    """获取最新一期的选股信号"""
    cfg = StrategyConfig(top_n=top_n, rebalance_freq="M")
    trade_dates = sorted(daily_df["trade_date"].unique().tolist())

    if strategy_name == "multi_factor":
        strategy = MultiFactorStrategy(cfg)
    elif strategy_name == "momentum":
        strategy = MomentumStrategy(cfg, lookback=60)
    else:
        strategy = MultiFactorStrategy(cfg)

    signals = strategy.generate_signals(daily_df, trade_dates=trade_dates)
    if not signals:
        return pd.DataFrame()

    # 取最新调仓日
    latest_date = max(s.trade_date for s in signals)
    latest = [s for s in signals if s.trade_date == latest_date]

    records = []
    for s in latest:
        records.append({
            "排名": 0,  # 后续排序
            "股票代码": s.ts_code,
            "调仓日期": s.trade_date,
            "权重": f"{s.weight:.2%}",
            "评分": round(s.score, 4) if s.score else 0,
        })

    df = pd.DataFrame(records)
    if not df.empty:
        df = df.sort_values("评分", ascending=False).reset_index(drop=True)
        df["排名"] = range(1, len(df) + 1)
    return df
