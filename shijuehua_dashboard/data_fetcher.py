"""
数据获取 - 仅用 120 积分 Tushare（stock_basic + daily）
"""
import time
import logging
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import tushare as ts
import pandas as pd

logger = logging.getLogger(__name__)

# ---- 会话级缓存 ----
_session_cache = {}
_CACHE_TTL = 300  # 5 分钟内复用缓存


def _cached(key, fetcher, ttl=_CACHE_TTL):
    """带过期时间的会话缓存"""
    now = time.time()
    if key in _session_cache:
        data, ts_cached = _session_cache[key]
        if now - ts_cached < ttl:
            return data
    try:
        data = fetcher()
        _session_cache[key] = (data, now)
        return data
    except Exception:
        if key in _session_cache:
            return _session_cache[key][0]
        raise

# 读取 Token
_PROJECT_ROOT = Path(__file__).parent.parent.resolve()
_env_path = _PROJECT_ROOT / ".env"
_TOKEN = None
if _env_path.exists():
    for line in _env_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("TUSHARE_TOKEN="):
            _TOKEN = line.split("=", 1)[1].strip().strip('"').strip("'")
            break
if not _TOKEN:
    from config.settings import TUSHARE_TOKEN as _TK
    _TOKEN = _TK

# 优先用环境变量（兼容 sandbox 环境）
import os as _os
if _TOKEN:
    _os.environ.setdefault("TUSHARE_TOKEN", _TOKEN)
    try:
        ts.set_token(_TOKEN)
    except PermissionError:
        # sandbox 环境下写 ~/tk.csv 可能被拦截，env var 已设置即可
        pass
else:
    ts.set_token(_TOKEN)
_pro = ts.pro_api()

_call_times = []


def _rate_limit():
    now = time.time()
    global _call_times
    _call_times = [t for t in _call_times if now - t < 60]
    if len(_call_times) >= 180:  # 保守限流
        wait = 60 - (now - _call_times[0]) + 1
        time.sleep(wait)
        _call_times = []
    _call_times.append(time.time())


def _call(func, *args, **kwargs):
    """调用 Tushare API（最多重试 3 次，但 Token/权限错误立即失败）"""
    for attempt in range(3):
        try:
            _rate_limit()
            df = func(*args, **kwargs)
            if df is not None and not df.empty:
                return df
            if attempt < 2:
                time.sleep(2)
        except Exception as e:
            msg = str(e)
            # Token 错误 / 权限不足 → 立即失败，不浪费时间重试
            if any(kw in msg for kw in ("token", "Token", "权限", "permission")):
                logger.error(f"Tushare auth/permission error: {msg}")
                return pd.DataFrame()
            if attempt < 2:
                time.sleep(3)
            else:
                logger.warning(f"Tushare call failed after 3 attempts: {e}")
    return pd.DataFrame()


# ==================== 缓存数据 ====================

_stock_cache = None


def get_stock_list():
    """获取全部 A 股列表（含 ST 标记），API 失败时从本地 DB 兜底"""
    global _stock_cache
    if _stock_cache is not None:
        return _stock_cache
    try:
        df = _call(_pro.stock_basic, exchange="", list_status="L",
                   fields="ts_code,symbol,name,area,industry,market,list_date")
    except Exception:
        df = pd.DataFrame()

    # API 失败时尝试从本地 SQLite 兜底
    if df.empty:
        try:
            import sqlite3
            db_path = _PROJECT_ROOT / "data_store" / "quant.db"
            if db_path.exists():
                conn = sqlite3.connect(str(db_path))
                df = pd.read_sql_query("SELECT * FROM stock_basic", conn)
                conn.close()
                logger.info(f"Loaded {len(df)} stocks from local DB")
        except Exception:
            pass

    if not df.empty:
        df["is_st"] = df["name"].str.match(r'\*?ST', na=False)
        _stock_cache = df
        return df

    # 失败不缓存，下次调用会重试
    return pd.DataFrame()


def get_daily_data(ts_codes, start_date, end_date):
    """获取日线数据（分批）"""
    frames = []
    for i in range(0, len(ts_codes), 100):
        chunk = ts_codes[i:i + 100]
        df = _call(_pro.daily, ts_code=",".join(chunk),
                   start_date=start_date, end_date=end_date)
        if not df.empty:
            frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def get_latest_daily_all():
    """获取所有股票最新一日行情（5分钟缓存，失败不缓存）"""
    def _fetch():
        for offset in range(5):
            d = (datetime.now() - pd.Timedelta(days=offset)).strftime("%Y%m%d")
            df = _call(_pro.daily, trade_date=d)
            if not df.empty:
                return df
        return pd.DataFrame()
    result = _cached("latest_daily_all", _fetch, ttl=300)
    if result is None or result.empty:
        _session_cache.pop("latest_daily_all", None)  # 失败不缓存，下次重试
    return result if result is not None else pd.DataFrame()


def get_latest_daily_for_codes(ts_codes):
    """获取指定股票最新一日行情"""
    today = datetime.now().strftime("%Y%m%d")
    for offset in range(5):
        d = (datetime.now() - pd.Timedelta(days=offset)).strftime("%Y%m%d")
        df = _call(_pro.daily, ts_code=",".join(ts_codes[:200]), trade_date=d,
                   start_date="", end_date="")
        if not df.empty:
            return df, d
    return pd.DataFrame(), today


def get_daily_by_date(trade_date: str):
    """
    获取指定交易日（YYYYMMDD 或 YYYY-MM-DD）的全市场行情
    支持 5 分钟缓存
    """
    date_str = trade_date.replace("-", "")[:8]
    cache_key = f"daily_{date_str}"

    def _fetch():
        df = _call(_pro.daily, trade_date=date_str)
        return df if not df.empty else pd.DataFrame()

    result = _cached(cache_key, _fetch, ttl=300)
    return result if result is not None else pd.DataFrame()


# ==================== 行业数据 ====================

def get_industry_summary(period="1d", trade_date=None):
    """
    按行业汇总：股票数量、平均涨跌幅
    period: "1d"=日, "5d"=周, "20d"=月, "252d"=年, "1260d"=5年
    trade_date: YYYYMMDD 或 YYYY-MM-DD，None=最新交易日
    """
    stocks = get_stock_list()
    if stocks.empty:
        return pd.DataFrame()

    if trade_date:
        trade_date = trade_date.replace("-", "")[:8]

    if period == "1d":
        return _industry_summary_1d(stocks, trade_date)
    return _industry_summary_period(stocks, period, trade_date)


def _industry_summary_1d(stocks, trade_date=None):
    """日涨跌幅（直接用 pct_chg）—— trade_date 指定日期，None=最新"""
    if trade_date:
        latest = get_daily_by_date(trade_date)
    else:
        latest = get_latest_daily_all()
    if latest.empty:
        return _industry_summary_from_db(stocks, 1)
    latest["pct_chg"] = pd.to_numeric(latest["pct_chg"], errors="coerce")
    return _build_summary(stocks, latest, "pct_chg")


def _industry_summary_period(stocks, period, trade_date=None):
    """多周期涨跌幅 —— trade_date 指定截止日期，None=自动找最新交易日"""
    days = int(period.replace("d", ""))

    # 截止日期
    if trade_date:
        end_date = trade_date
        end_data = _call(_pro.daily, trade_date=end_date)
    else:
        end_date = _latest_trade_date()
        end_data = _call(_pro.daily, trade_date=end_date)

    # 估算 N 个交易日前（日历日 ≈ 交易天数 × 1.4）
    import datetime as _dt
    candidate_dt = _dt.datetime.strptime(end_date, "%Y%m%d") - _dt.timedelta(days=int(days * 1.6))
    candidate = candidate_dt.strftime("%Y%m%d")
    start_data = _call(_pro.daily, trade_date=candidate)

    # 如果当天无数据（非交易日），前后试几天
    if start_data.empty:
        for offset in range(1, 4):
            for sign in [-1, 1]:
                try_d = (_dt.datetime.strptime(candidate, "%Y%m%d") + _dt.timedelta(days=offset * sign)).strftime("%Y%m%d")
                start_data = _call(_pro.daily, trade_date=try_d)
                if not start_data.empty:
                    break
            if not start_data.empty:
                break

    if end_data.empty or start_data.empty:
        return _industry_summary_from_db(stocks, days)

    end_data["close"] = pd.to_numeric(end_data["close"], errors="coerce")
    start_data["close"] = pd.to_numeric(start_data["close"], errors="coerce")

    merged = start_data[["ts_code", "close"]].rename(columns={"close": "close_start"}).merge(
        end_data[["ts_code", "close"]].rename(columns={"close": "close_end"}),
        on="ts_code", how="inner"
    )
    merged["pct_chg"] = (merged["close_end"] / merged["close_start"] - 1) * 100
    merged = merged[["ts_code", "pct_chg"]]

    return _build_summary(stocks, merged, "pct_chg")


def _latest_trade_date():
    """返回最近一个交易日的 YYYYMMDD，API 失败则本地估算"""
    today = datetime.now().strftime("%Y%m%d")
    for offset in range(5):
        d = (datetime.now() - pd.Timedelta(days=offset)).strftime("%Y%m%d")
        df = _call(_pro.daily, trade_date=d)
        if not df.empty:
            return d
    d = datetime.now()
    while d.weekday() >= 5:
        d -= pd.Timedelta(days=1)
    return d.strftime("%Y%m%d")


def _industry_summary_from_db(stocks, lookback_days):
    """从本地数据库计算行业周期涨跌幅"""
    try:
        import sqlite3
        db_path = _PROJECT_ROOT / "data_store" / "quant.db"
        if not db_path.exists():
            return pd.DataFrame()

        conn = sqlite3.connect(str(db_path))

        # 获取有数据的日期范围
        dates_df = pd.read_sql_query(
            "SELECT DISTINCT trade_date FROM daily ORDER BY trade_date", conn
        )
        conn.close()

        if dates_df.empty:
            return pd.DataFrame()

        all_dates = sorted(dates_df["trade_date"].astype(str).tolist())
        end_date = all_dates[-1]

        # 找到 N 个交易日前的日期
        if lookback_days <= 1:
            start_date = end_date
        else:
            idx = max(0, len(all_dates) - lookback_days)
            start_date = all_dates[idx]

        # 查询起止日收盘价
        conn = sqlite3.connect(str(db_path))
        end_prices = pd.read_sql_query(
            f"SELECT ts_code, close FROM daily WHERE trade_date = '{end_date}'", conn
        )
        start_prices = pd.read_sql_query(
            f"SELECT ts_code, close FROM daily WHERE trade_date = '{start_date}'", conn
        )
        conn.close()

        if end_prices.empty or start_prices.empty:
            return pd.DataFrame()

        end_prices["close"] = pd.to_numeric(end_prices["close"], errors="coerce")
        start_prices["close"] = pd.to_numeric(start_prices["close"], errors="coerce")

        merged = start_prices.rename(columns={"close": "close_start"}).merge(
            end_prices.rename(columns={"close": "close_end"}),
            on="ts_code", how="inner"
        )
        merged["pct_chg"] = (merged["close_end"] / merged["close_start"] - 1) * 100
        merged = merged[["ts_code", "pct_chg"]]

        return _build_summary(stocks, merged, "pct_chg")

    except Exception:
        return pd.DataFrame()


def _build_summary(stocks, price_data, value_col):
    """通用汇总：合并行业 + 分组统计"""
    merged = stocks[["ts_code", "name", "industry"]].merge(
        price_data[["ts_code", value_col]], on="ts_code", how="inner"
    )
    merged[value_col] = pd.to_numeric(merged[value_col], errors="coerce")
    merged = merged.dropna(subset=[value_col])

    if "vol" in price_data.columns:
        agg_dict = {
            "stock_count": ("ts_code", "count"),
            "avg_pct_chg": (value_col, "mean"),
            "total_vol": ("vol", "sum"),
        }
        merged2 = merged.merge(price_data[["ts_code", "vol"]], on="ts_code", how="left")
    else:
        agg_dict = {
            "stock_count": ("ts_code", "count"),
            "avg_pct_chg": (value_col, "mean"),
        }
        merged2 = merged

    summary = merged2.groupby("industry").agg(**agg_dict).reset_index()
    summary = summary.sort_values("stock_count", ascending=False)
    return summary


# ==================== 涨幅榜 ====================

def _try_get_stock_list():
    """
    多层回退获取股票列表（最可靠的放前面）：
    1. Database 类       → SQLAlchemy（本地DB，不限流）
    2. get_stock_list()  → API + raw sqlite3
    3. _pro.stock_basic  → 直接调 API
    """
    # 第一层：Database 类（最可靠，本地读取不限流）
    try:
        from data.database import Database
        db = Database()
        stocks = db.get_stock_list()
        if not stocks.empty:
            logger.info(f"Stock list via Database: {len(stocks)} stocks")
            return stocks
    except Exception as e:
        logger.warning(f"Database fallback failed: {e}")

    # 第二层：get_stock_list
    stocks = get_stock_list()
    if not stocks.empty:
        return stocks

    # 第三层：直接调 API
    try:
        raw = _call(_pro.stock_basic, exchange="", list_status="L",
                     fields="ts_code,symbol,name,area,industry,market,list_date")
        if not raw.empty:
            raw["is_st"] = raw["name"].str.match(r'\*?ST', na=False)
            logger.info(f"Stock list via direct API: {len(raw)} stocks")
            return raw
    except Exception as e:
        logger.warning(f"Direct API fallback failed: {e}")

    return pd.DataFrame()


def get_gainers(top_n=30, trade_date=None):
    """涨幅榜 Top N，返回 (gainers_df, losers_df, trade_date)
    trade_date: YYYYMMDD 或 YYYY-MM-DD，None=最新交易日
    """
    if trade_date:
        df = get_daily_by_date(trade_date)
    else:
        df = get_latest_daily_all()
    if df.empty:
        return pd.DataFrame(), pd.DataFrame(), ""

    trade_date_out = str(df["trade_date"].iloc[0]) if "trade_date" in df.columns else ""

    df["pct_chg"] = pd.to_numeric(df["pct_chg"], errors="coerce")
    gainers = df.nlargest(top_n, "pct_chg")
    losers = df.nsmallest(top_n, "pct_chg")

    stocks = _try_get_stock_list()

    if not stocks.empty:
        gainers = gainers.merge(stocks[["ts_code", "name", "industry"]], on="ts_code", how="left")
        losers = losers.merge(stocks[["ts_code", "name", "industry"]], on="ts_code", how="left")
        # 诊断日志
        g_matched = gainers["name"].notna().sum()
        l_matched = losers["name"].notna().sum()
        logger.info(f"Gainers merge: {g_matched}/{len(gainers)} matched names")
        logger.info(f"Losers merge: {l_matched}/{len(losers)} matched names")

    # 针对性补查：收集所有未匹配代码，合并为一次批量 API 查询
    all_missing = set()
    for df_out in [gainers, losers]:
        if "name" not in df_out.columns:
            df_out["name"] = None
        if "industry" not in df_out.columns:
            df_out["industry"] = None
        missing = df_out.loc[df_out["name"].isna(), "ts_code"].unique()
        all_missing.update(missing.tolist())

    if all_missing:
        try:
            codes_str = ",".join(sorted(all_missing))
            info = _call(_pro.stock_basic, ts_code=codes_str,
                         fields="ts_code,name,industry")
            if not info.empty:
                for df_out in [gainers, losers]:
                    for _, row in info.iterrows():
                        mask = df_out["ts_code"] == row["ts_code"]
                        df_out.loc[mask, "name"] = row["name"]
                        df_out.loc[mask, "industry"] = row.get("industry", None)
                logger.info(f"Targeted batch lookup: {len(info)}/{len(all_missing)} found")
        except Exception as e:
            logger.warning(f"Targeted batch lookup failed: {e}")

    # 回填缺失的名称
    for df_out in [gainers, losers]:
        if "name" in df_out.columns:
            df_out["name"] = df_out["name"].fillna("未匹配名称")
        else:
            df_out["name"] = "未匹配名称"
        if "industry" in df_out.columns:
            df_out["industry"] = df_out["industry"].fillna("未匹配行业")
        else:
            df_out["industry"] = "未匹配行业"

    cols = ["ts_code", "name", "industry", "close", "pct_chg", "vol", "amount", "trade_date"]
    g = gainers[[c for c in cols if c in gainers.columns]]
    l = losers[[c for c in cols if c in losers.columns]]
    return g, l, trade_date_out


# ==================== 个股查询 ====================

def get_stock_history(ts_code, start_date, end_date):
    """获取单只股票历史行情"""
    df = _call(_pro.daily, ts_code=ts_code, start_date=start_date, end_date=end_date)
    if df.empty:
        return df
    df = df.sort_values("trade_date")
    numeric_cols = ["open", "high", "low", "close", "pre_close", "change", "pct_chg", "vol", "amount"]
    for c in numeric_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def search_stock(keyword):
    """按代码或名称搜索股票"""
    stocks = get_stock_list()
    if stocks.empty:
        return pd.DataFrame()
    kw = keyword.strip().upper()
    mask = stocks["ts_code"].str.contains(kw, na=False) | stocks["name"].str.contains(kw, na=False)
    return stocks[mask].head(30)


# ==================== 筛选器 ====================

def screen_stocks(pct_min=None, pct_max=None, vol_min=None, consecutive_days=None):
    """条件选股"""
    latest = get_latest_daily_all()
    if latest.empty:
        return pd.DataFrame(), "未获取到最新行情"

    stocks = get_stock_list()
    if stocks.empty:
        return pd.DataFrame(), "未获取到股票列表"

    df = latest.merge(stocks[["ts_code", "name", "industry"]], on="ts_code", how="inner")
    for c in ["pct_chg", "vol", "amount", "close"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    df = df.dropna(subset=["pct_chg"])

    # 涨跌幅过滤
    if pct_min is not None:
        df = df[df["pct_chg"] >= pct_min]
    if pct_max is not None:
        df = df[df["pct_chg"] <= pct_max]

    # 成交量过滤（大于 N 日均量）
    if vol_min is not None:
        if "vol" in df.columns:
            df = df[df["vol"] >= vol_min]

    # 连涨/连跌
    if consecutive_days and consecutive_days > 1:
        filtered = []
        for code in df["ts_code"].unique():
            hist = get_stock_history(code, "", datetime.now().strftime("%Y%m%d"))
            if len(hist) < consecutive_days:
                continue
            recent = hist.tail(consecutive_days)
            if "pct_chg" in recent.columns:
                recent["pct_chg"] = pd.to_numeric(recent["pct_chg"], errors="coerce")
                if (recent["pct_chg"] > 0).all():
                    filtered.append(code)
        df = df[df["ts_code"].isin(filtered)]

    cols = ["ts_code", "name", "industry", "close", "pct_chg", "vol", "amount"]
    return df[[c for c in cols if c in df.columns]].head(50), f"共 {len(df)} 只符合条件"


def get_stock_with_history(ts_code, days=120):
    """获取个股最新数据 + 历史K线"""
    end = datetime.now().strftime("%Y%m%d")
    start = (datetime.now() - pd.Timedelta(days=days + 30)).strftime("%Y%m%d")
    hist = get_stock_history(ts_code, start, end)
    return hist


# ==================== 行业个股详情 ====================

def get_industry_stocks(industry_name, period="1d", trade_date=None):
    """
    获取指定行业下所有个股的行情数据
    period: "1d"=日涨跌幅, 其他周期同 get_industry_summary
    trade_date: YYYYMMDD 或 YYYY-MM-DD，None=最新交易日
    返回 DataFrame，包含 ts_code, name, close, pct_chg, vol, amount
    """
    stocks = get_stock_list()
    if stocks.empty:
        return pd.DataFrame()

    # 筛选该行业的股票
    ind_stocks = stocks[stocks["industry"] == industry_name]
    if ind_stocks.empty:
        return pd.DataFrame()

    if trade_date:
        trade_date = trade_date.replace("-", "")[:8]

    if period == "1d":
        return _industry_stocks_1d(ind_stocks, trade_date)
    return _industry_stocks_period(ind_stocks, period, trade_date)


def _industry_stocks_1d(ind_stocks, trade_date=None):
    """日涨跌幅：trade_date 指定日期，None=最新"""
    if trade_date:
        latest = get_daily_by_date(trade_date)
    else:
        latest = get_latest_daily_all()
    if latest.empty:
        return pd.DataFrame()

    latest["pct_chg"] = pd.to_numeric(latest["pct_chg"], errors="coerce")
    for c in ["close", "vol", "amount"]:
        if c in latest.columns:
            latest[c] = pd.to_numeric(latest[c], errors="coerce")

    merged = ind_stocks[["ts_code", "name", "industry"]].merge(latest, on="ts_code", how="inner")
    cols = ["ts_code", "name", "industry", "close", "pct_chg", "vol", "amount"]
    result = merged[[c for c in cols if c in merged.columns]].copy()
    result = result.sort_values("pct_chg", ascending=False)
    return result


def _industry_stocks_period(ind_stocks, period, trade_date=None):
    """多周期涨跌幅：trade_date 指定截止日期，None=自动找最新"""
    days = int(period.replace("d", ""))

    if trade_date:
        end_date = trade_date
        end_data = _call(_pro.daily, trade_date=end_date)
    else:
        end_date = _latest_trade_date()
        end_data = _call(_pro.daily, trade_date=end_date)

    import datetime as _dt
    candidate_dt = _dt.datetime.strptime(end_date, "%Y%m%d") - _dt.timedelta(days=int(days * 1.6))
    candidate = candidate_dt.strftime("%Y%m%d")
    start_data = _call(_pro.daily, trade_date=candidate)

    if start_data.empty:
        for offset in range(1, 4):
            for sign in [-1, 1]:
                try_d = (_dt.datetime.strptime(candidate, "%Y%m%d") + _dt.timedelta(days=offset * sign)).strftime("%Y%m%d")
                start_data = _call(_pro.daily, trade_date=try_d)
                if not start_data.empty:
                    break
            if not start_data.empty:
                break

    if end_data.empty or start_data.empty:
        return pd.DataFrame()

    end_data["close"] = pd.to_numeric(end_data["close"], errors="coerce")
    start_data["close"] = pd.to_numeric(start_data["close"], errors="coerce")

    merged = start_data[["ts_code", "close"]].rename(columns={"close": "close_start"}).merge(
        end_data[["ts_code", "close", "vol", "amount"]],
        on="ts_code", how="inner"
    )
    merged["pct_chg"] = (merged["close"] / merged["close_start"] - 1) * 100
    merged = merged.rename(columns={"close": "close_end"})

    result = ind_stocks[["ts_code", "name", "industry"]].merge(merged, on="ts_code", how="inner")
    cols = ["ts_code", "name", "industry", "close_end", "pct_chg", "vol", "amount"]
    result = result[[c for c in cols if c in result.columns]].rename(
        columns={"close_end": "close"}
    )
    result = result.sort_values("pct_chg", ascending=False)
    return result
