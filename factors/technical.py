"""
Technical factors from daily price/volume data.
Includes momentum, volatility, liquidity, and classic indicators.
"""

import logging
from typing import Optional, List

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def compute_momentum(
    daily_df: pd.DataFrame,
    periods: List[int] = [5, 10, 20, 60, 120],
    price_col: str = "close",
) -> pd.DataFrame:
    """Compute multi-period momentum (price return over N days)."""
    df = daily_df.sort_values(["ts_code", "trade_date"]).copy()
    for p in periods:
        col = f"momentum_{p}d"
        df[col] = df.groupby("ts_code")[price_col].transform(
            lambda x: x.pct_change(p)
        )
    return df


def compute_volatility(
    daily_df: pd.DataFrame,
    periods: List[int] = [5, 20, 60],
    price_col: str = "close",
) -> pd.DataFrame:
    """Compute rolling volatility (std of daily returns)."""
    df = daily_df.sort_values(["ts_code", "trade_date"]).copy()
    df["ret_1d"] = df.groupby("ts_code")[price_col].pct_change()
    for p in periods:
        col = f"volatility_{p}d"
        df[col] = df.groupby("ts_code")["ret_1d"].transform(
            lambda x: x.rolling(p).std()
        )
    return df


def compute_turnover(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Compute average turnover rate over multiple windows."""
    df = daily_df.copy()
    if "turnover_rate" not in df.columns:
        if "amount" in df.columns and "total_mv" in df.columns:
            df["turnover_rate"] = df["amount"] / df["total_mv"]
        else:
            logger.warning("No turnover_rate or amount/total_mv available, skipping")
            return df
    for p in [5, 20]:
        col = f"avg_turnover_{p}d"
        df[col] = df.groupby("ts_code")["turnover_rate"].transform(
            lambda x: x.rolling(p).mean()
        )
    return df


def compute_ma_deviation(
    daily_df: pd.DataFrame,
    periods: List[int] = [5, 20, 60],
    price_col: str = "close",
) -> pd.DataFrame:
    """Compute price deviation from moving averages."""
    df = daily_df.copy()
    for p in periods:
        ma = df.groupby("ts_code")[price_col].transform(lambda x: x.rolling(p).mean())
        col = f"ma_{p}_deviation"
        df[col] = (df[price_col] - ma) / ma
    return df


def compute_rsi(
    daily_df: pd.DataFrame,
    period: int = 14,
    price_col: str = "close",
) -> pd.DataFrame:
    """Compute RSI (Relative Strength Index)."""
    df = daily_df.sort_values(["ts_code", "trade_date"]).copy()
    delta = df.groupby("ts_code")[price_col].diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    avg_gain = gain.groupby(df["ts_code"]).transform(
        lambda x: x.ewm(span=period, adjust=False).mean()
    )
    avg_loss = loss.groupby(df["ts_code"]).transform(
        lambda x: x.ewm(span=period, adjust=False).mean()
    )
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi"] = 100 - (100 / (1 + rs))
    return df


def compute_macd(
    daily_df: pd.DataFrame,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    price_col: str = "close",
) -> pd.DataFrame:
    """Compute MACD indicator per stock."""
    df = daily_df.sort_values(["ts_code", "trade_date"]).copy()

    # EMA fast
    df["_ema_fast"] = df.groupby("ts_code")[price_col].transform(
        lambda x: x.ewm(span=fast, adjust=False).mean()
    )
    # EMA slow
    df["_ema_slow"] = df.groupby("ts_code")[price_col].transform(
        lambda x: x.ewm(span=slow, adjust=False).mean()
    )
    df["macd_dif"] = df["_ema_fast"] - df["_ema_slow"]
    df["macd_dea"] = df.groupby("ts_code")["macd_dif"].transform(
        lambda x: x.ewm(span=signal, adjust=False).mean()
    )
    df["macd_bar"] = 2 * (df["macd_dif"] - df["macd_dea"])
    df.drop(columns=["_ema_fast", "_ema_slow"], inplace=True)
    return df


def compute_volume_ratio(
    daily_df: pd.DataFrame,
    period: int = 5,
    vol_col: str = "vol",
) -> pd.DataFrame:
    """Compute volume ratio vs moving average."""
    df = daily_df.copy()
    avg_vol = df.groupby("ts_code")[vol_col].transform(
        lambda x: x.rolling(period).mean()
    )
    df["volume_ratio"] = df[vol_col] / avg_vol.replace(0, np.nan)
    return df


def compute_max_drawdown(
    daily_df: pd.DataFrame,
    period: int = 20,
    price_col: str = "close",
) -> pd.DataFrame:
    """Compute rolling max drawdown."""
    df = daily_df.sort_values(["ts_code", "trade_date"]).copy()

    def _mdd(series):
        rolling_max = series.rolling(period, min_periods=1).max()
        drawdown = series / rolling_max - 1
        return drawdown

    df["max_drawdown_20d"] = df.groupby("ts_code")[price_col].transform(_mdd)
    return df


def compute_all_technical(
    daily_df: pd.DataFrame,
    price_col: str = "close",
    vol_col: str = "vol",
) -> pd.DataFrame:
    """Compute all technical factors at once."""
    df = daily_df.copy()
    df = compute_momentum(df, price_col=price_col)
    df = compute_volatility(df, price_col=price_col)
    df = compute_turnover(df)
    df = compute_ma_deviation(df, price_col=price_col)
    df = compute_rsi(df, price_col=price_col)
    df = compute_macd(df, price_col=price_col)
    df = compute_volume_ratio(df, vol_col=vol_col)
    df = compute_max_drawdown(df, price_col=price_col)
    return df
