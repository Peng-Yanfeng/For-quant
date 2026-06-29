"""
可视化看板配置
读取项目全局配置，并提供 Dash 专用参数
"""
import sys
from pathlib import Path

# 将项目根目录加入 sys.path，确保能导入现有模块
_PROJECT_ROOT = Path(__file__).parent.parent.resolve()
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config.settings import (
    PROJECT_ROOT,
    DATA_STORE,
    DB_PATH,
    DATABASE_URL,
    STOCK_INDEX,
    TOP_N_STOCKS,
    BENCHMARK,
    RISK_FREE_RATE,
)

# ---------- Dash 专用配置 ----------
APP_TITLE = "量化选股可视化看板"
APP_PORT = 8050
APP_HOST = "127.0.0.1"

# 因子分析默认参数
DEFAULT_IC_WINDOW = 60       # IC 滚动窗口
DEFAULT_QUANTILE_N = 10      # 分组数量

# 回测默认参数
DEFAULT_INITIAL_CAPITAL = 1_000_000
DEFAULT_COMMISSION = 0.0003

# 策略配色
COLORS = {
    "primary": "#1f77b4",
    "secondary": "#ff7f0e",
    "positive": "#2ca02c",
    "negative": "#d62728",
    "benchmark": "#7f7f7f",
    "bg_light": "#f8f9fa",
}

# 指数代码映射
INDEX_MAP = {
    "hs300": "000300.SH",
    "zz500": "000905.SH",
    "zz1000": "000852.SH",
    "sz50": "000016.SH",
}

BENCHMARK_NAME_MAP = {
    "000300.SH": "沪深300",
    "000905.SH": "中证500",
    "000852.SH": "中证1000",
    "000016.SH": "上证50",
}
