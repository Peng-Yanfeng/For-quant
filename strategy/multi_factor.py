"""
Multi-factor stock selection strategy.
Ranks stocks by composite factor scores and selects top N.
"""

import logging
from typing import Dict, List, Optional

import pandas as pd

from strategy.base import BaseStrategy, StrategyConfig, Signal
from factors.composite import compute_factor_scores, load_factor_config

logger = logging.getLogger(__name__)


class MultiFactorStrategy(BaseStrategy):
    """Multi-factor scoring strategy.

    On each rebalance date:
    1. Compute factor scores for all eligible stocks
    2. Rank by composite score
    3. Select top N equally weighted
    """

    def __init__(
        self,
        config: StrategyConfig,
        factor_config_path: Optional[str] = None,
    ):
        super().__init__(config)
        self.factor_config = load_factor_config(factor_config_path)

    def generate_signals(
        self,
        daily_df: pd.DataFrame,
        fina_df: Optional[pd.DataFrame] = None,
        trade_dates: Optional[List[str]] = None,
        score_df: Optional[pd.DataFrame] = None,
    ) -> List[Signal]:
        """Generate signals using multi-factor scoring."""
        # If no precomputed scores, compute them
        if score_df is None:
            score_df = compute_factor_scores(daily_df, self.factor_config)

        if score_df.empty:
            logger.warning("Empty factor scores, no signals generated")
            return []

        if trade_dates:
            rebal_dates = self.get_rebalance_dates(trade_dates)
        else:
            rebal_dates = sorted(score_df["trade_date"].unique().tolist())

        signals = []
        for date in rebal_dates:
            date_data = score_df[score_df["trade_date"] == date].copy()
            if date_data.empty:
                continue

            if self.config.stock_pool:
                date_data = date_data[date_data["ts_code"].isin(self.config.stock_pool)]

            top = date_data.nlargest(self.config.top_n, "factor_score")

            weight = min(1.0 / self.config.top_n, self.config.max_weight)
            for _, row in top.iterrows():
                signals.append(
                    Signal(
                        ts_code=row["ts_code"],
                        trade_date=date,
                        weight=weight,
                        action="buy",
                        score=row.get("factor_score"),
                    )
                )

        return signals
