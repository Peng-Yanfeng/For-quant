"""
Data pipeline orchestrator.
Coordinates data collection, cleaning, and storage for the quant system.
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, List

import pandas as pd

from data.collector import TushareCollector
from data.database import Database
from data.cleaner import (
    filter_st_stocks,
    filter_new_stocks,
    fill_suspended_prices,
    align_to_trade_dates,
)
from config.settings import (
    STOCK_INDEX,
    EXCLUDE_NEW_DAYS,
)

logger = logging.getLogger(__name__)


class DataPipeline:
    """Orchestrates the full data pipeline: collect -> clean -> store."""

    def __init__(
        self,
        collector: Optional[TushareCollector] = None,
        database: Optional[Database] = None,
    ):
        self._collector = collector or TushareCollector()
        self._db = database or Database()

    @property
    def collector(self) -> TushareCollector:
        return self._collector

    @property
    def db(self) -> Database:
        return self._db

    # ---- Stock Basic ----

    def sync_stock_basic(self, market: str = "") -> pd.DataFrame:
        """Download and store stock basic info. Returns the DataFrame."""
        logger.info("Syncing stock basic info ...")
        df = self._collector.get_stock_basic(market=market)
        if df.empty:
            logger.warning("stock_basic returned empty")
            return df

        df = filter_st_stocks(df)
        self._db.write_df(df, "stock_basic")
        logger.info(f"Stored {len(df)} stocks in stock_basic table")
        return df

    def get_stock_pool(
        self,
        index_code: str = "",
        trade_date: Optional[str] = None,
    ) -> List[str]:
        """Build a filtered stock pool.

        Tries index constituents first; falls back to all stocks from stock_basic
        if index_weight is not available (free tier limitation).
        """
        if not index_code:
            index_code = _resolve_index_code()

        if not trade_date:
            trade_date = _latest_trade_date(self._collector)

        logger.info(f"Building stock pool (index hint: {index_code}, date: {trade_date})")

        ts_codes = []

        # Try index constituents first
        if index_code:
            try:
                constituents = self._collector.get_index_weight(
                    index_code=index_code, trade_date=trade_date
                )
                if not constituents.empty and "con_code" in constituents.columns:
                    ts_codes = constituents["con_code"].unique().tolist()
                    logger.info(f"Got {len(ts_codes)} stocks from index constituents")
            except Exception as e:
                logger.info(f"index_weight unavailable ({e}), falling back to stock_basic")

        # Fallback: use all stocks from stock_basic
        if not ts_codes and self._db.table_exists("stock_basic"):
            stock_info = self._db.get_stock_list()
            ts_codes = stock_info["ts_code"].unique().tolist()
            logger.info(f"Fell back to stock_basic: {len(ts_codes)} stocks")

        # Filter ST and new stocks
        if ts_codes and self._db.table_exists("stock_basic"):
            stock_info = self._db.get_stock_list()
            stock_info = filter_st_stocks(stock_info)
            stock_info = filter_new_stocks(
                stock_info, min_days=EXCLUDE_NEW_DAYS, ref_date=trade_date
            )
            valid_codes = set(stock_info["ts_code"].values)
            ts_codes = [c for c in ts_codes if c in valid_codes]

        logger.info(f"Final stock pool: {len(ts_codes)} stocks")
        return ts_codes

    # ---- Daily Quotes ----

    def sync_daily(
        self,
        start_date: str,
        end_date: str,
        ts_codes: Optional[List[str]] = None,
        index_code: str = "",
        trade_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """Download and store daily quotes.

        Args:
            start_date: YYYYMMDD format.
            end_date: YYYYMMDD format.
            ts_codes: explicit stock list. If None, resolved from index_code.
            index_code: index code to build pool from.
            trade_date: reference date for index constituents.
        """
        if ts_codes is None:
            ts_codes = self.get_stock_pool(
                index_code=index_code, trade_date=trade_date
            )

        if not ts_codes:
            logger.warning("No ts_codes to fetch daily data for")
            return pd.DataFrame()

        logger.info(
            f"Syncing daily data for {len(ts_codes)} stocks, "
            f"{start_date} ~ {end_date}"
        )

        df = self._collector.get_daily_batch(ts_codes, start_date, end_date)
        if df.empty:
            logger.warning("Daily data returned empty")
            return df

        df = fill_suspended_prices(df)
        self._db.write_df(df, "daily")
        logger.info(f"Stored {len(df)} daily rows")
        return df

    def sync_daily_incremental(
        self,
        ts_codes: Optional[List[str]] = None,
        index_code: str = "",
        lookback_days: int = 7,
    ) -> pd.DataFrame:
        """Incrementally update daily data. Fetches only recent missing days."""
        if ts_codes is None:
            ts_codes = self.get_stock_pool(index_code=index_code)

        if not ts_codes:
            logger.warning("No ts_codes to update")
            return pd.DataFrame()

        trade_dates: List[str] = []
        try:
            trade_cal = self._collector.get_trade_cal(
                start_date=(datetime.now() - timedelta(days=lookback_days + 30)).strftime(
                    "%Y%m%d"
                ),
                end_date=datetime.now().strftime("%Y%m%d"),
            )
            if not trade_cal.empty and "is_open" in trade_cal.columns:
                valid_dates = set(
                    trade_cal[trade_cal["is_open"].astype(str) == "1"]["cal_date"].values
                )
                trade_dates = sorted(valid_dates)
        except Exception:
            pass

        if not trade_dates:
            from pandas import bdate_range
            start = datetime.now() - timedelta(days=lookback_days + 30)
            end = datetime.now()
            trade_dates = [d.strftime("%Y%m%d") for d in bdate_range(start, end).tolist()]

        valid_dates = set(trade_dates)

        if self._db.table_exists("daily"):
            existing = self._db.read_sql(
                "SELECT DISTINCT trade_date FROM daily ORDER BY trade_date"
            )
            existing_dates = set(existing["trade_date"].astype(str).values)
        else:
            existing_dates = set()

        missing_dates = sorted(valid_dates - existing_dates)
        if not missing_dates:
            logger.info("Daily data is up to date")
            return pd.DataFrame()

        # Focus on recent dates only
        recent_cutoff = (
            datetime.now() - timedelta(days=lookback_days + 3)
        ).strftime("%Y%m%d")
        missing_dates = [d for d in missing_dates if d >= recent_cutoff]

        logger.info(f"Incremental update: {len(missing_dates)} new trading days")
        frames = []
        for date_str in missing_dates:
            logger.info(f"  Fetching {date_str} ...")
            df = self._collector.get_daily_batch(ts_codes, date_str, date_str)
            if not df.empty:
                frames.append(df)

        if not frames:
            return pd.DataFrame()

        result = pd.concat(frames, ignore_index=True)
        result = fill_suspended_prices(result)
        self._db.write_df(result, "daily", if_exists="append")
        logger.info(f"Appended {len(result)} daily rows")
        return result

    # ---- Financial Data ----

    def sync_financials(
        self,
        start_date: str,
        end_date: Optional[str] = None,
        ts_codes: Optional[List[str]] = None,
        index_code: str = "",
    ) -> dict:
        """Download and store financial statements and indicators.

        Returns a dict of DataFrames: {'income', 'balancesheet', 'cashflow', 'fina_indicator'}.
        Gracefully handles permission errors - skips unavailable tables.
        """
        if ts_codes is None:
            ts_codes = self.get_stock_pool(index_code=index_code)

        if not ts_codes:
            logger.warning("No ts_codes for financial data")
            return {}

        if end_date is None:
            end_date = datetime.now().strftime("%Y%m%d")

        logger.info(
            f"Syncing financials for {len(ts_codes)} stocks, {start_date} ~ {end_date}"
        )

        result = {}
        fetchers = {
            "income": self._collector.get_income,
            "balancesheet": self._collector.get_balancesheet,
            "cashflow": self._collector.get_cashflow,
            "fina_indicator": self._collector.get_fina_indicator,
        }

        for table, fetcher in fetchers.items():
            frames = []
            for code in ts_codes:
                try:
                    df = fetcher(ts_code=code, end_date=start_date)
                    if not df.empty:
                        frames.append(df)
                except Exception as e:
                    msg = str(e)[:80]
                    if "权限" in msg or "permission" in msg.lower():
                        logger.info(f"{table} API unavailable (permission), skipping")
                        break
                    logger.warning(f"Failed to fetch {table} for {code}: {msg}")

            if frames:
                df_all = pd.concat(frames, ignore_index=True)
                self._db.write_df(df_all, table)
                logger.info(f"Stored {len(df_all)} rows in {table}")
                result[table] = df_all
            else:
                logger.info(f"No data for {table}, skipping")
                result[table] = pd.DataFrame()

        return result

    # ---- Convenience: get clean data ----

    def get_clean_daily(
        self,
        ts_codes: Optional[List[str]] = None,
        start_date: str = "",
        end_date: str = "",
    ) -> pd.DataFrame:
        """Get cleaned daily data from local DB, ready for strategy use."""
        if ts_codes is None and self._db.table_exists("stock_basic"):
            stock_info = self._db.get_stock_list()
            stock_info = filter_st_stocks(stock_info)
            ts_codes = stock_info["ts_code"].tolist()

        df = self._db.get_daily_data(
            ts_codes=ts_codes, start_date=start_date, end_date=end_date
        )
        if df.empty:
            return df

        # Align with trade calendar if available
        if self._db.table_exists("trade_cal"):
            trade_cal = self._db.read_sql("SELECT * FROM trade_cal")
            df = align_to_trade_dates(df, trade_cal)

        return fill_suspended_prices(df)

    def get_clean_financials(
        self,
        ts_codes: Optional[List[str]] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """Get financial indicators from local DB."""
        return self._db.get_fina_indicator(ts_codes=ts_codes, end_date=end_date)


# ---- Helpers ----


def _resolve_index_code() -> str:
    """Map STOCK_INDEX config key to Tushare index code."""
    mapping = {
        "hs300": "000300.SH",
        "zz500": "000905.SH",
        "zz800": "000906.SH",
        "zz1000": "000852.SH",
        "sz50": "000016.SH",
        "gem": "399006.SZ",
        "all": "",
    }
    return mapping.get(STOCK_INDEX, "000300.SH")


def _latest_trade_date(collector: TushareCollector) -> str:
    """Get the most recent trading day.
    Falls back to local date calculation if trade_cal API is unavailable.
    """
    today = datetime.now()
    try:
        cal = collector.get_trade_cal(
            start_date=(today - timedelta(days=10)).strftime("%Y%m%d"),
            end_date=today.strftime("%Y%m%d"),
        )
        if not cal.empty and "is_open" in cal.columns:
            open_days = cal[cal["is_open"].astype(str) == "1"]["cal_date"].values
            if len(open_days) > 0:
                return str(open_days[-1])
    except Exception:
        pass
    d = today
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.strftime("%Y%m%d")
