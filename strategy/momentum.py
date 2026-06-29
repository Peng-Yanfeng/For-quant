"""
Momentum & mean-reversion strategies.
"""

import logging
from typing import List, Optional

import pandas as pd

from strategy.base import BaseStrategy, StrategyConfig, Signal
from factors.technical import compute_momentum

logger = logging.getLogger(__name__)


class MomentumStrategy(BaseStrategy):
    """Momentum strategy: buy past winners, sell past losers.

    Looks at returns over a lookback period and selects top N.
    """

    def __init__(self, config: StrategyConfig, lookback: int = 60):
        super().__init__(config)
        self.lookback = lookback

    def generate_signals(
        self,
        daily_df: pd.DataFrame,
        fina_df: Optional[pd.DataFrame] = None,
        trade_dates: Optional[List[str]] = None,
    ) -> List[Signal]:
        df = compute_momentum(daily_df, periods=[self.lookback])
        mom_col = f"momentum_{self.lookback}d"

        if mom_col not in df.columns:
            return []

        signals = []

        if trade_dates:
            rebal_dates = self.get_rebalance_dates(trade_dates)
        else:
            rebal_dates = sorted(df["trade_date"].unique().tolist())

        for date in rebal_dates:
            date_data = df[df["trade_date"] == date].dropna(subset=[mom_col]).copy()
            if date_data.empty:
                continue
            if self.config.stock_pool:
                date_data = date_data[date_data["ts_code"].isin(self.config.stock_pool)]

            top = date_data.nlargest(self.config.top_n, mom_col)
            weight = min(1.0 / self.config.top_n, self.config.max_weight)
            for _, row in top.iterrows():
                signals.append(
                    Signal(
                        ts_code=row["ts_code"],
                        trade_date=date,
                        weight=weight,
                        action="buy",
                        score=row[mom_col],
                    )
                )

        return signals


class MeanReversionStrategy(BaseStrategy):
    """Mean-reversion strategy: buy recent losers, sell recent winners.

    Reverses the momentum signal.
    """

    def __init__(self, config: StrategyConfig, lookback: int = 20):
        super().__init__(config)
        self.lookback = lookback

    def generate_signals(
        self,
        daily_df: pd.DataFrame,
        fina_df: Optional[pd.DataFrame] = None,
        trade_dates: Optional[List[str]] = None,
    ) -> List[Signal]:
        df = compute_momentum(daily_df, periods=[self.lookback])
        mom_col = f"momentum_{self.lookback}d"

        if mom_col not in df.columns:
            return []

        signals = []

        if trade_dates:
            rebal_dates = self.get_rebalance_dates(trade_dates)
        else:
            rebal_dates = sorted(df["trade_date"].unique().tolist())

        for date in rebal_dates:
            date_data = df[df["trade_date"] == date].dropna(subset=[mom_col]).copy()
            if date_data.empty:
                continue
            if self.config.stock_pool:
                date_data = date_data[date_data["ts_code"].isin(self.config.stock_pool)]

            # Select bottom N (most oversold)
            bottom = date_data.nsmallest(self.config.top_n, mom_col)
            weight = min(1.0 / self.config.top_n, self.config.max_weight)
            for _, row in bottom.iterrows():
                signals.append(
                    Signal(
                        ts_code=row["ts_code"],
                        trade_date=date,
                        weight=weight,
                        action="buy",
                        score=row[mom_col],
                    )
                )

        return signals
