import os
from pathlib import Path

# ---------- Paths ----------
PROJECT_ROOT = Path(__file__).parent.parent.resolve()
DATA_STORE = PROJECT_ROOT / "data_store"
DATA_STORE.mkdir(parents=True, exist_ok=True)


# ---------- 加载 .env 文件 ----------
def _load_env() -> dict:
    """读取 .env 文件中的配置（不覆盖已有的环境变量）"""
    env_file = PROJECT_ROOT / ".env"
    if not env_file.exists():
        return {}
    result = {}
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip()
            if key and key not in os.environ:  # 优先使用系统环境变量
                result[key] = value
    return result


_env = _load_env()

# ---------- Tushare Pro ----------
# 优先级：系统环境变量 > .env 文件 > 默认值
TUSHARE_TOKEN = os.environ.get("TUSHARE_TOKEN") or _env.get("TUSHARE_TOKEN") or "your_token_here"
TUSHARE_RETRY_COUNT = 3
TUSHARE_RETRY_SLEEP = 5     # seconds between retries
TUSHARE_CALL_LIMIT = 200    # max calls per minute for free tier

# ---------- Database ----------
DB_PATH = str(DATA_STORE / "quant.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

# ---------- Stock Pool ----------
# Stock pools: hs300, zz500, all
STOCK_INDEX = "hs300"
# Exclude ST stocks, new stocks (< 60 days), ChiNext (optional)
EXCLUDE_ST = True
EXCLUDE_NEW_DAYS = 60

# ---------- Backtest Defaults ----------
INITIAL_CAPITAL = 1_000_000
COMMISSION_RATE = 0.0003       # 万3
SLIPPAGE_RATE = 0.001          # 0.1%
STAMP_TAX = 0.001              # 印花税 (sell only)
BENCHMARK = "000300.SH"        # CSI 300
RISK_FREE_RATE = 0.03          # 3%

# ---------- Rebalance ----------
REBALANCE_FREQ = "M"           # M: monthly, W: weekly
TOP_N_STOCKS = 20
MAX_WEIGHT = 0.10              # 10% max per stock
MIN_WEIGHT = 0.01              # 1% min per stock
