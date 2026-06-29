"""
Abstract base class for trading strategies.
All strategies must implement generate_signals().
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import pandas as pd


@dataclass
class Signal:
    """A trading signal for a specific stock on a specific date."""
    ts_code: str
    trade_date: str
    weight: float = 0.0       # target portfolio weight (0~1)
    action: str = "hold"       # buy, sell, hold
    score: Optional[float] = None  # ranking score


@dataclass
class StrategyConfig:
    """Configuration for a strategy."""
    top_n: int = 20
    max_weight: float = 0.10
    min_weight: float = 0.01
    rebalance_freq: str = "M"   # M=monthly, W=weekly, D=daily
    stock_pool: Optional[List[str]] = None  # explicit stock list or None for all


class BaseStrategy(ABC):
    """Abstract strategy class."""

    def __init__(self, config: StrategyConfig):
        self.config = config

    @abstractmethod
    def generate_signals(
        self,
        daily_df: pd.DataFrame,
        fina_df: Optional[pd.DataFrame] = None,
        trade_dates: Optional[List[str]] = None,
    ) -> List[Signal]:
        """Generate trading signals. Must be implemented by subclasses."""
        ...

    def get_rebalance_dates(self, trade_dates: List[str]) -> List[str]:
        """Filter trade dates to only rebalance dates based on frequency."""
        if self.config.rebalance_freq == "D":
            return trade_dates

        dates = pd.to_datetime(trade_dates)
        if self.config.rebalance_freq == "W":
            df = pd.DataFrame({"d": dates})
            df["week"] = dates.isocalendar().week.astype(int)
            df["year"] = dates.year
            result = [str(d.strftime("%Y%m%d")) for d in df.groupby(["year", "week"])["d"].max()]
        elif self.config.rebalance_freq == "M":
            df = pd.DataFrame({"d": dates})
            df["month"] = dates.month
            df["year"] = dates.year
            result = [str(d.strftime("%Y%m%d")) for d in df.groupby(["year", "month"])["d"].max()]
        else:
            result = sorted(dates.strftime("%Y%m%d").tolist())

        return sorted(result)

    def equal_weight(self, sigs: List[Signal], n: int) -> List[Signal]:
        """Apply equal weight to top N signals."""
        if n <= 0:
            return []
        weight = min(1.0 / n, self.config.max_weight)
        for s in sigs[:n]:
            s.weight = weight
        return sigs[:n]
