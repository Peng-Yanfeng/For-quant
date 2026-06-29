"""
SQLAlchemy database layer.
Stores stock basic info, daily quotes, and financial data in SQLite.
"""

import logging
from typing import Optional, List

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, DeclarativeBase

from config.settings import DATABASE_URL

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


class Database:
    """SQLite database manager for quant data."""

    def __init__(self, url: str = DATABASE_URL):
        self._engine = create_engine(url, echo=False)
        self._url = url

    @property
    def engine(self):
        return self._engine

    def get_session(self) -> Session:
        return Session(self._engine)

    # ---- Generic write / read ----

    def write_df(
        self,
        df: pd.DataFrame,
        table: str,
        if_exists: str = "replace",
        index: bool = False,
    ):
        """Write a DataFrame to a table."""
        with self._engine.begin() as conn:
            df.to_sql(table, conn, if_exists=if_exists, index=index)
        logger.info(f"Wrote {len(df)} rows to table '{table}' (if_exists={if_exists})")

    def read_sql(self, query: str, params: Optional[dict] = None) -> pd.DataFrame:
        """Execute SQL and return DataFrame."""
        with self._engine.connect() as conn:
            return pd.read_sql_query(text(query), conn, params=params or {})

    def table_exists(self, table: str) -> bool:
        insp = __import__("sqlalchemy").inspect(self._engine)
        return insp.has_table(table)

    def get_table_names(self) -> List[str]:
        insp = __import__("sqlalchemy").inspect(self._engine)
        return insp.get_table_names()

    # ---- Specific queries ----

    def get_stock_list(
        self,
        list_status: str = "L",
        market: Optional[str] = None,
    ) -> pd.DataFrame:
        """Get stock basic info from local DB."""
        if not self.table_exists("stock_basic"):
            return pd.DataFrame()
        df = self.read_sql("SELECT * FROM stock_basic")
        if "list_status" in df.columns:
            df = df[df["list_status"] == list_status]
        if market and "market" in df.columns:
            df = df[df["market"] == market]
        return df

    def get_daily_data(
        self,
        ts_codes: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """Get daily quotes from local DB."""
        if not self.table_exists("daily"):
            return pd.DataFrame()
        sql = "SELECT * FROM daily WHERE 1=1"
        params = {}
        if ts_codes:
            placeholders = ",".join(f":code_{i}" for i in range(len(ts_codes)))
            sql += f" AND ts_code IN ({placeholders})"
            for i, c in enumerate(ts_codes):
                params[f"code_{i}"] = c
        if start_date:
            sql += " AND trade_date >= :start_date"
            params["start_date"] = start_date
        if end_date:
            sql += " AND trade_date <= :end_date"
            params["end_date"] = end_date
        sql += " ORDER BY ts_code, trade_date"
        return self.read_sql(sql, params)

    def get_fina_indicator(
        self,
        ts_codes: Optional[List[str]] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """Get financial indicators from local DB."""
        if not self.table_exists("fina_indicator"):
            return pd.DataFrame()
        sql = "SELECT * FROM fina_indicator WHERE 1=1"
        params = {}
        if ts_codes:
            placeholders = ",".join(f":code_{i}" for i in range(len(ts_codes)))
            sql += f" AND ts_code IN ({placeholders})"
            for i, c in enumerate(ts_codes):
                params[f"code_{i}"] = c
        if end_date:
            sql += " AND end_date >= :end_date"
            params["end_date"] = end_date
        sql += " ORDER BY ts_code, end_date"
        return self.read_sql(sql, params)
