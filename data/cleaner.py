"""
Data cleaning utilities.
Handles missing values, ST filtering, outlier detection, and normalization.
"""

import logging
import re
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

from config.settings import EXCLUDE_ST, EXCLUDE_NEW_DAYS

logger = logging.getLogger(__name__)


def filter_st_stocks(stock_df: pd.DataFrame, name_col: str = "name") -> pd.DataFrame:
    """Remove ST (Special Treatment) stocks."""
    if not EXCLUDE_ST:
        return stock_df
    mask = ~stock_df[name_col].str.contains("ST", na=False)
    removed = stock_df[~mask]
    if not removed.empty:
        logger.info(f"Filtered {len(removed)} ST stocks")
    return stock_df[mask].copy()


def filter_new_stocks(
    stock_df: pd.DataFrame,
    list_date_col: str = "list_date",
    min_days: int = EXCLUDE_NEW_DAYS,
    ref_date: Optional[str] = None,
) -> pd.DataFrame:
    """Remove stocks listed within the last N days."""
    stock_df = stock_df.copy()
    stock_df[list_date_col] = pd.to_datetime(
        stock_df[list_date_col], format="%Y%m%d", errors="coerce"
    )
    ref = pd.Timestamp(ref_date) if ref_date else pd.Timestamp.today()
    cutoff = ref - pd.Timedelta(days=min_days)
    mask = stock_df[list_date_col] <= cutoff
    removed = stock_df[~mask]
    if not removed.empty:
        logger.info(f"Filtered {len(removed)} stocks listed within {min_days} days")
    return stock_df[mask].copy()


def remove_suspended_stocks(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Remove rows where volume is zero (suspended)."""
    mask = daily_df.get("vol", daily_df.get("volume", pd.Series(0, index=daily_df.index))) > 0
    return daily_df[mask].copy()


def handle_missing(
    df: pd.DataFrame,
    columns: Optional[list] = None,
    method: str = "ffill",
) -> pd.DataFrame:
    """Handle missing values in specified columns."""
    df = df.copy()
    cols = columns or df.select_dtypes(include=[np.number]).columns.tolist()
    for col in cols:
        if col not in df.columns:
            continue
        if method == "ffill":
            df[col] = df[col].ffill()
        elif method == "median":
            df[col] = df[col].fillna(df[col].median())
        elif method == "zero":
            df[col] = df[col].fillna(0)
    return df


def winsorize_series(s: pd.Series, limits: tuple = (0.01, 0.01)) -> pd.Series:
    """Winsorize a series to clip extreme values."""
    lower = s.quantile(limits[0])
    upper = s.quantile(1 - limits[1])
    return s.clip(lower, upper)


def zscore_normalize(df: pd.DataFrame, columns: Optional[list] = None) -> pd.DataFrame:
    """Cross-sectional z-score normalization for each column."""
    df = df.copy()
    cols = columns or df.select_dtypes(include=[np.number]).columns.tolist()
    for col in cols:
        if col not in df.columns:
            continue
        mean, std = df[col].mean(), df[col].std()
        if std is None or std == 0:
            df[col] = 0
        else:
            df[col] = (df[col] - mean) / std
    return df


def rank_normalize(df: pd.DataFrame, columns: Optional[list] = None) -> pd.DataFrame:
    """Convert values to percentile ranks (0-1)."""
    df = df.copy()
    cols = columns or df.select_dtypes(include=[np.number]).columns.tolist()
    for col in cols:
        if col not in df.columns:
            continue
        df[col] = df[col].rank(pct=True)
    return df


def fill_suspended_prices(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Forward-fill prices for suspended days to avoid gaps."""
    daily_df = daily_df.sort_values(["ts_code", "trade_date"]).copy()
    cols = ["open", "high", "low", "close", "pre_close", "pct_chg"]
    for col in cols:
        if col in daily_df.columns:
            daily_df[col] = daily_df.groupby("ts_code")[col].ffill()
    return daily_df


def align_to_trade_dates(
    df: pd.DataFrame,
    trade_cal: pd.DataFrame,
    date_col: str = "trade_date",
) -> pd.DataFrame:
    """Only keep rows that fall on valid trading days."""
    valid_dates = set(trade_cal[trade_cal["is_open"] == "1"]["cal_date"].values)
    mask = df[date_col].astype(str).isin(valid_dates)
    return df[mask].copy()
