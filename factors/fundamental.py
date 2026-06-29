"""
Fundamental factors from financial statements and daily basic data.
Uses PE, PB, ROE, ROA, growth rates, and other financial metrics.
"""

import logging
from typing import Optional, List

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def compute_value_factors(fina_df: pd.DataFrame) -> pd.DataFrame:
    """Extract value factors from financial indicators: PE, PB, PS, dividend_yield."""
    df = fina_df.copy()
    # Make sure we have the columns
    value_cols = ["pe", "pb", "ps", "dv_ttm"]
    for col in value_cols:
        if col not in df.columns:
            df[col] = np.nan
    # Rename dividend to standard name
    if "dv_ttm" in df.columns:
        df["dividend_yield"] = df["dv_ttm"]
    # Filter extreme values
    for col in ["pe", "pb", "ps"]:
        if col in df.columns:
            df[col] = df[col].clip(0, 1000)
    return df


def compute_profitability_factors(
    fina_df: pd.DataFrame,
    income_df: Optional[pd.DataFrame] = None,
    balance_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Compute profitability factors: ROE, ROA, gross_margin, net_margin."""
    df = fina_df.copy()
    for col in ["roe", "roa", "grossprofit_margin", "netprofit_margin"]:
        if col not in df.columns:
            df[col] = np.nan
    df["gross_margin"] = df.get("grossprofit_margin", np.nan)
    df["net_margin"] = df.get("netprofit_margin", np.nan)
    return df


def compute_growth_factors(
    fina_df: pd.DataFrame,
    periods: int = 4,
) -> pd.DataFrame:
    """Compute year-over-year growth rates for revenue and profit."""
    df = fina_df.sort_values(["ts_code", "end_date"]).copy()

    for metric in ["revenue", "n_income", "total_profit"]:
        if metric not in df.columns:
            df[metric] = np.nan
        col = "revenue_growth" if metric == "revenue" else (
            "profit_growth" if metric == "n_income" else f"{metric}_yoy"
        )
        df[col] = df.groupby("ts_code")[metric].transform(
            lambda x: x.pct_change(periods)
        )
    return df


def compute_leverage_factors(fina_df: pd.DataFrame) -> pd.DataFrame:
    """Compute leverage and liquidity factors."""
    df = fina_df.copy()
    for col in ["debt_to_assets", "current_ratio", "quick_ratio"]:
        if col not in df.columns:
            df[col] = np.nan
    return df


def compute_eps_factors(fina_df: pd.DataFrame) -> pd.DataFrame:
    """Compute EPS-related factors."""
    df = fina_df.copy()
    if "basic_eps" in df.columns:
        df["eps_yoy"] = df.groupby("ts_code")["basic_eps"].transform(
            lambda x: x.pct_change(4)
        )
    return df


def merge_fundamental_to_daily(
    daily_df: pd.DataFrame,
    fina_df: pd.DataFrame,
    daily_basic_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Merge latest known financial data onto daily data using most recent quarter."""
    # Sort and forward-fill financial data to daily level
    fina = fina_df.sort_values(["ts_code", "end_date"]).copy()
    fina["trade_date"] = fina["end_date"]

    daily = daily_df.sort_values(["ts_code", "trade_date"]).copy()

    # Build a mapping: for each trade_date, find the most recent end_date per stock
    # Merge all financial columns (exclude trade_date to avoid conflict)
    fina_cols = [c for c in fina.columns if c not in daily.columns and c != "end_date"]
    if not fina_cols:
        return daily

    # Simple approach: use asof merge
    fina_for_merge = fina[["ts_code", "trade_date"] + fina_cols].drop_duplicates()
    merged = pd.merge_asof(
        daily.sort_values("trade_date"),
        fina_for_merge.sort_values("trade_date"),
        on="trade_date",
        by="ts_code",
        direction="backward",
    )
    return merged


def compute_all_fundamental(
    fina_df: pd.DataFrame,
    income_df: Optional[pd.DataFrame] = None,
    balance_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Compute all fundamental factors at once."""
    df = fina_df.copy()
    df = compute_value_factors(df)
    df = compute_profitability_factors(df, income_df, balance_df)
    df = compute_growth_factors(df)
    df = compute_leverage_factors(df)
    df = compute_eps_factors(df)
    return df
