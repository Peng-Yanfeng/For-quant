"""
Sector/industry rotation strategy.
Selects top industries by momentum and picks best stocks within them.
"""

import logging
from typing import List, Optional

import pandas as pd

from strategy.base import BaseStrategy, StrategyConfig, Signal

logger = logging.getLogger(__name__)


class SectorRotationStrategy(BaseStrategy):
    """Sector rotation: pick top industries based on trailing returns,
    then select top stocks within those industries.
    """

    def __init__(self, config: StrategyConfig, lookback: int = 20, top_industries: int = 5):
        super().__init__(config)
        self.lookback = lookback
        self.top_industries = top_industries

    def generate_signals(
        self,
        daily_df: pd.DataFrame,
        fina_df: Optional[pd.DataFrame] = None,
        trade_dates: Optional[List[str]] = None,
    ) -> List[Signal]:
        if "industry" not in daily_df.columns or "close" not in daily_df.columns:
            logger.warning("daily_df must contain 'industry' and 'close' columns")
            return []

        df = daily_df.sort_values(["ts_code", "trade_date"]).copy()
        df["ret"] = df.groupby("ts_code")["close"].pct_change()

        # Compute industry average return
        industry_ret = df.groupby(["trade_date", "industry"])["ret"].mean().reset_index()
        industry_ret.rename(columns={"ret": "ind_ret"}, inplace=True)

        signals = []

        if trade_dates:
            rebal_dates = self.get_rebalance_dates(trade_dates)
        else:
            rebal_dates = sorted(df["trade_date"].unique().tolist())

        for date in rebal_dates:
            ind_data = industry_ret[industry_ret["trade_date"] == date]
            if ind_data.empty:
                continue

            top_inds = ind_data.nlargest(self.top_industries, "ind_ret")["industry"].tolist()

            # Select top stocks within top industries
            date_stocks = df[df["trade_date"] == date].copy()
            date_stocks = date_stocks[date_stocks["industry"].isin(top_inds)]
            if date_stocks.empty:
                continue

            stocks_per_ind = max(1, self.config.top_n // self.top_industries)
            picks = (
                date_stocks.groupby("industry")
                .apply(lambda g: g.nlargest(stocks_per_ind, "ret"))
                .reset_index(drop=True)
            )

            weight = min(1.0 / len(picks), self.config.max_weight) if not picks.empty else 0
            for _, row in picks.iterrows():
                signals.append(
                    Signal(
                        ts_code=row["ts_code"],
                        trade_date=date,
                        weight=weight,
                        action="buy",
                        score=row.get("ret"),
                    )
                )

        return signals
