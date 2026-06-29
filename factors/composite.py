"""
Composite factor computation.
Loads factor config, computes weighted scores, ranks stocks cross-sectionally.
"""

import logging
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd
import yaml

from data.cleaner import zscore_normalize, winsorize_series

logger = logging.getLogger(__name__)

FACTOR_CONFIG_PATH = Path(__file__).parent.parent / "config" / "factor_config.yaml"


def load_factor_config(path: Optional[Path] = None) -> dict:
    """Load factor configuration from YAML."""
    path = path or FACTOR_CONFIG_PATH
    with open(path, "r") as f:
        config = yaml.safe_load(f)
    return config


def compute_factor_scores(
    df: pd.DataFrame,
    config: Optional[dict] = None,
    date_col: str = "trade_date",
) -> pd.DataFrame:
    """
    Compute weighted multi-factor scores.
    The input DataFrame should already have all factor columns.
    Steps:
    1. Winsorize each factor (clip 1% tails)
    2. Z-score normalize cross-sectionally per date
    3. Apply direction (higher is better or lower is better)
    4. Weight and sum
    """
    if config is None:
        config = load_factor_config()

    factors_cfg = config["factors"]
    category_cfg = config.get("categories", {})

    df = df.copy()
    result = pd.DataFrame()
    all_frames = []

    # Group by date for cross-sectional normalization
    for trade_date, group in df.groupby(date_col):
        group = group.copy()
        scores = pd.DataFrame(index=group.index)
        scores[date_col] = trade_date
        scores["ts_code"] = group["ts_code"].values

        category_scores: Dict[str, pd.Series] = {}

        for factor_key, cfg in factors_cfg.items():
            col = factor_key
            if col not in group.columns:
                continue

            raw = group[col].copy()

            # Winsorize
            raw = winsorize_series(raw)

            # Z-score normalize
            mean, std = raw.mean(), raw.std()
            if std and std > 0:
                z = (raw - mean) / std
            else:
                z = pd.Series(0.0, index=raw.index)

            # Apply direction
            z = z * cfg["direction"]

            # Accumulate per category
            cat = cfg["category"]
            if cat not in category_scores:
                category_scores[cat] = pd.Series(0.0, index=z.index)
            category_scores[cat] += z * cfg["weight"]

        # Weight categories
        total_score = pd.Series(0.0, index=scores.index)
        for cat, cat_score in category_scores.items():
            cat_weight = category_cfg.get(cat, 1.0)
            total_score += cat_score * cat_weight

        scores["factor_score"] = total_score.values
        scores["rank"] = scores["factor_score"].rank(ascending=False).fillna(0).astype(int)

        all_frames.append(scores)

    return pd.concat(all_frames, ignore_index=True) if all_frames else pd.DataFrame()


def compute_factor_ic(
    factor_scores: pd.DataFrame,
    future_returns: pd.DataFrame,
    factor_col: str = "factor_score",
    return_col: str = "future_ret",
    date_col: str = "trade_date",
) -> pd.DataFrame:
    """Compute Rank IC (Information Coefficient) between factor scores and future returns."""
    records = []
    for date, group in factor_scores.groupby(date_col):
        ret = future_returns[future_returns[date_col] == date]
        merged = pd.merge(
            group[["ts_code", factor_col]],
            ret[["ts_code", return_col]],
            on="ts_code",
            how="inner",
        )
        if len(merged) < 10:
            continue
        rank_ic = merged[factor_col].rank().corr(merged[return_col].rank())
        records.append({"trade_date": date, "rank_ic": rank_ic})

    ic_df = pd.DataFrame(records)
    if not ic_df.empty:
        ic_df["cumulative_ic"] = ic_df["rank_ic"].cumsum()
        ic_df["ic_ma_20"] = ic_df["rank_ic"].rolling(20).mean()
    return ic_df


def compute_quantile_returns(
    df: pd.DataFrame,
    n_quantiles: int = 10,
    score_col: str = "factor_score",
    return_col: str = "future_ret",
    date_col: str = "trade_date",
) -> pd.DataFrame:
    """Group stocks into quantiles and compute average forward returns per quantile."""
    records = []
    for date, group in df.groupby(date_col):
        group = group.dropna(subset=[score_col, return_col]).copy()
        if len(group) < n_quantiles * 5:
            continue
        group["quantile"] = pd.qcut(
            group[score_col], n_quantiles, labels=False, duplicates="drop"
        ) + 1
        for q in range(1, n_quantiles + 1):
            q_data = group[group["quantile"] == q]
            if q_data.empty:
                continue
            records.append(
                {
                    "trade_date": date,
                    "quantile": q,
                    "mean_return": q_data[return_col].mean(),
                    "n_stocks": len(q_data),
                }
            )

    qret = pd.DataFrame(records)
    if not qret.empty:
        pivot = qret.pivot_table(
            index="trade_date",
            columns="quantile",
            values="mean_return",
            aggfunc="mean",
        )
        pivot["spread"] = pivot.get(n_quantiles, 0) - pivot.get(1, 0)
        return pivot
    return pd.DataFrame()
