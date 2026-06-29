"""
Tushare Pro data collector.
Handles API authentication, rate limiting, and data fetching.
"""

import time
import logging
from typing import Optional, List

import pandas as pd
import tushare as ts

from config.settings import (
    TUSHARE_TOKEN,
    TUSHARE_RETRY_COUNT,
    TUSHARE_RETRY_SLEEP,
    TUSHARE_CALL_LIMIT,
)

logger = logging.getLogger(__name__)


class TushareCollector:
    """Wrapper around Tushare Pro API with rate limiting and retry logic."""

    def __init__(self, token: Optional[str] = None):
        token = token or TUSHARE_TOKEN
        if not token or token == "your_token_here":
            raise ValueError(
                "Tushare token not set. Export TUSHARE_TOKEN or pass it directly."
            )
        ts.set_token(token)
        self._pro = ts.pro_api()
        self._call_times: List[float] = []

    def _rate_limit(self):
        """Enforce rate limit based on TUSHARE_CALL_LIMIT (calls per minute)."""
        now = time.time()
        self._call_times = [t for t in self._call_times if now - t < 60]
        limit = max(1, int(TUSHARE_CALL_LIMIT * 0.9))
        if len(self._call_times) >= limit:
            wait = 60 - (now - self._call_times[0]) + 1
            logger.info(f"Rate limit approaching, sleeping {wait:.0f}s")
            time.sleep(wait)
            self._call_times = []
        self._call_times.append(time.time())

    def _call_with_retry(self, func, *args, **kwargs) -> pd.DataFrame:
        """Call a Tushare function with retry logic.
        Auth/permission errors fail immediately to avoid pointless retries.
        """
        fname = getattr(func, "__name__", str(func))
        for attempt in range(1, TUSHARE_RETRY_COUNT + 1):
            try:
                self._rate_limit()
                df = func(*args, **kwargs)
                if df is None or df.empty:
                    logger.warning(f"Empty result from {fname}, args={args}")
                    return pd.DataFrame()
                return df
            except Exception as e:
                msg = str(e)
                # Token 错误 / 权限不足 → 立即失败，不重试
                if any(kw in msg for kw in ("token", "Token", "权限", "permission")):
                    logger.error(f"Tushare auth/permission error: {msg}")
                    return pd.DataFrame()
                logger.warning(
                    f"Tushare call failed (attempt {attempt}/{TUSHARE_RETRY_COUNT}): {e}"
                )
                if attempt < TUSHARE_RETRY_COUNT:
                    time.sleep(TUSHARE_RETRY_SLEEP)
        raise RuntimeError(f"Tushare call {fname} failed after {TUSHARE_RETRY_COUNT} attempts")

    @property
    def pro(self):
        return self._pro

    # ---- Stock Basic Info ----

    def get_stock_basic(
        self,
        exchange: str = "",
        list_status: str = "L",
        fields: Optional[str] = None,
        market: str = "",
    ) -> pd.DataFrame:
        """Fetch stock basic information."""
        return self._call_with_retry(
            self._pro.stock_basic,
            exchange=exchange,
            list_status=list_status,
            fields=fields or "ts_code,symbol,name,area,industry,market,list_status,list_date",
            market=market,
        )

    # ---- Daily Quotes ----

    def get_daily(
        self,
        ts_code: str = "",
        trade_date: str = "",
        start_date: str = "",
        end_date: str = "",
    ) -> pd.DataFrame:
        """Fetch daily market data."""
        return self._call_with_retry(
            self._pro.daily,
            ts_code=ts_code,
            trade_date=trade_date,
            start_date=start_date,
            end_date=end_date,
        )

    def get_daily_batch(
        self,
        ts_codes: List[str],
        start_date: str,
        end_date: str,
    ) -> pd.DataFrame:
        """Fetch daily data for multiple stocks (chunked to avoid API limit)."""
        frames = []
        for i in range(0, len(ts_codes), 50):
            chunk = ts_codes[i : i + 50]
            codes_str = ",".join(chunk)
            df = self._call_with_retry(
                self._pro.daily,
                ts_code=codes_str,
                start_date=start_date,
                end_date=end_date,
            )
            if not df.empty:
                frames.append(df)
        return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

    # ---- Adj Factor (for复权) ----

    def get_adj_factor(
        self,
        ts_code: str = "",
        trade_date: str = "",
        start_date: str = "",
        end_date: str = "",
    ) -> pd.DataFrame:
        """Fetch adjustment factors for forward/backward price adjustment."""
        return self._call_with_retry(
            self._pro.adj_factor,
            ts_code=ts_code,
            trade_date=trade_date,
            start_date=start_date,
            end_date=end_date,
        )

    # ---- Trade Calendar ----

    def get_trade_cal(
        self,
        exchange: str = "SSE",
        start_date: str = "",
        end_date: str = "",
    ) -> pd.DataFrame:
        """Fetch trading calendar."""
        return self._call_with_retry(
            self._pro.trade_cal,
            exchange=exchange,
            start_date=start_date,
            end_date=end_date,
        )

    # ---- Index Constituents ----

    def get_index_weight(
        self,
        index_code: str,
        trade_date: str = "",
        start_date: str = "",
        end_date: str = "",
    ) -> pd.DataFrame:
        """Fetch index constituent weights."""
        return self._call_with_retry(
            self._pro.index_weight,
            index_code=index_code,
            trade_date=trade_date,
            start_date=start_date,
            end_date=end_date,
        )

    # ---- Financial Data ----

    def get_income(
        self,
        ts_code: str = "",
        end_date: str = "",
        report_type: str = "1",
        fields: Optional[str] = None,
    ) -> pd.DataFrame:
        """Fetch income statement."""
        return self._call_with_retry(
            self._pro.income,
            ts_code=ts_code,
            end_date=end_date,
            report_type=report_type,
            fields=fields or "ts_code,end_date,revenue,operate_profit,total_profit,n_income,basic_eps",
        )

    def get_balancesheet(
        self,
        ts_code: str = "",
        end_date: str = "",
        report_type: str = "1",
        fields: Optional[str] = None,
    ) -> pd.DataFrame:
        """Fetch balance sheet."""
        return self._call_with_retry(
            self._pro.balancesheet,
            ts_code=ts_code,
            end_date=end_date,
            report_type=report_type,
            fields=fields or "ts_code,end_date,total_assets,total_liab,total_hldr_eqy_exc_min_int",
        )

    def get_cashflow(
        self,
        ts_code: str = "",
        end_date: str = "",
        report_type: str = "1",
        fields: Optional[str] = None,
    ) -> pd.DataFrame:
        """Fetch cash flow statement."""
        return self._call_with_retry(
            self._pro.cashflow,
            ts_code=ts_code,
            end_date=end_date,
            report_type=report_type,
            fields=fields or "ts_code,end_date,free_cashflow,cash_from_operating",
        )

    def get_fina_indicator(
        self,
        ts_code: str = "",
        end_date: str = "",
        fields: Optional[str] = None,
    ) -> pd.DataFrame:
        """Fetch financial indicators (PE, PB, ROE, ROA, etc.)."""
        return self._call_with_retry(
            self._pro.fina_indicator,
            ts_code=ts_code,
            end_date=end_date,
            fields=fields or "ts_code,end_date,pe,pb,ps,roe,roa,grossprofit_margin,netprofit_margin,"
            "basic_eps,diluted_eps,debt_to_assets,current_ratio,quick_ratio",
        )

    # ---- Daily Basic (PE/PB on daily level) ----

    def get_daily_basic(
        self,
        ts_code: str = "",
        trade_date: str = "",
        start_date: str = "",
        end_date: str = "",
    ) -> pd.DataFrame:
        """Fetch daily basic data (PE_TTM, PB, turnover rate, etc.)."""
        return self._call_with_retry(
            self._pro.daily_basic,
            ts_code=ts_code,
            trade_date=trade_date,
            start_date=start_date,
            end_date=end_date,
        )

    # ---- Margin (融资融券) ----

    def get_margin_detail(
        self,
        trade_date: str = "",
        ts_code: str = "",
    ) -> pd.DataFrame:
        """Fetch margin trading details."""
        return self._call_with_retry(
            self._pro.margin_detail,
            trade_date=trade_date,
            ts_code=ts_code,
        )

    # ---- Index Daily ----

    def get_index_daily(
        self,
        ts_code: str = "",
        start_date: str = "",
        end_date: str = "",
    ) -> pd.DataFrame:
        """Fetch index daily data (for benchmark)."""
        return self._call_with_retry(
            self._pro.index_daily,
            ts_code=ts_code,
            start_date=start_date,
            end_date=end_date,
        )
