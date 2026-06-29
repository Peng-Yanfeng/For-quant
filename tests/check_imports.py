"""
修改后完整性检查脚本
验证所有模块能否正常导入（不含Tushare API调用）
用法: py tests/check_imports.py
"""
import sys
import traceback
from pathlib import Path

_PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(_PROJECT_ROOT))
sys.path.insert(0, str(_PROJECT_ROOT / "shijuehua_dashboard"))

errors = []
ok = []

def check(name, import_stmt):
    """执行一次导入并记录结果"""
    try:
        exec(import_stmt, {"__name__": "__main__"})
        ok.append(name)
        print(f"  OK  {name}")
    except Exception:
        errors.append((name, traceback.format_exc()))
        print(f"  FAIL {name}")
        # 只打印最后一行关键错误
        lines = traceback.format_exc().strip().split('\n')
        for line in lines[-3:]:
            print(f"       {line.strip()}")

print("=" * 60)
print("量化选股系统 — 模块导入完整性检查")
print("=" * 60)

# ==== 基础设施 ====
print("\n[基础设施]")
check("config.settings",      "import config.settings")
check("config.factor_config", "from factors.composite import load_factor_config")

# ==== 数据处理层 ====
print("\n[数据处理层]")
check("data.cleaner",  "from data.cleaner import zscore_normalize, winsorize_series, filter_st_stocks")
check("data.database", "from data.database import Database")

# ==== 因子计算层 ====
print("\n[因子计算层]")
check("factors.technical",   "import factors.technical")
check("factors.fundamental", "import factors.fundamental")
check("factors.composite",   "from factors.composite import compute_factor_scores, compute_factor_ic")

# ==== 策略层 ====
print("\n[策略层]")
check("strategy.base",         "from strategy.base import BaseStrategy, StrategyConfig, Signal")
check("strategy.multi_factor", "from strategy.multi_factor import MultiFactorStrategy")
check("strategy.momentum",     "from strategy.momentum import MomentumStrategy")
check("strategy.rotation",     "from strategy.rotation import SectorRotationStrategy")

# ==== 新增模块（v1.1）====
print("\n[新增模块 v1.1]")
check("backtest.engine", "from backtest.engine import run_backtest")
check("risk.metrics",    "from risk.metrics import compute_metrics, compute_sharpe_ratio, compute_max_drawdown")
check("output.visualization", "from output.visualization import empty_fig, format_date_str, RED, GREEN, BLUE")

# ==== 看板组件 ====
print("\n[看板组件]")
check("dash_config",    "import dash_config")
check("components.date_picker", "from components.date_picker import render_date_picker")

# ==== 看板页面（纯语法检查，不触发数据加载）====
print("\n[看板页面 — 语法检查]")
for page_name in ["chaxun", "zhangfu", "hangye", "shaixuan",
                   "yinzi_fenxi", "celve_huice", "zuhe_toushi", "xinhao_jiance"]:
    module_path = f"pages.{page_name}"
    try:
        compile(
            (_PROJECT_ROOT / "shijuehua_dashboard" / "pages" / f"{page_name}.py").read_text(encoding="utf-8"),
            f"{page_name}.py", "exec"
        )
        ok.append(module_path)
        print(f"  OK  {module_path}")
    except SyntaxError as e:
        errors.append((module_path, str(e)))
        print(f"  FAIL {module_path} -> {e}")

# ==== 主入口语法检查 ====
print("\n[主入口语法检查]")
for fname in ["app.py", "data_fetcher.py", "data_loader.py"]:
    path = _PROJECT_ROOT / "shijuehua_dashboard" / fname
    label = f"shijuehua_dashboard/{fname}"
    try:
        compile(path.read_text(encoding="utf-8"), fname, "exec")
        ok.append(label)
        print(f"  OK  {label}")
    except SyntaxError as e:
        errors.append((label, str(e)))
        print(f"  FAIL {label} -> {e}")

# ==== 测试文件 ====
print("\n[测试文件]")
test_path = _PROJECT_ROOT / "tests" / "test_risk.py"
try:
    compile(test_path.read_text(encoding="utf-8"), "test_risk.py", "exec")
    ok.append("tests/test_risk.py")
    print(f"  OK  tests/test_risk.py")
except SyntaxError as e:
    errors.append(("tests/test_risk.py", str(e)))
    print(f"  FAIL tests/test_risk.py -> {e}")

# ==== 报告 ====
print("\n" + "=" * 60)
print(f"结果: {len(ok)} 通过, {len(errors)} 失败")
if errors:
    print("\n失败详情:")
    for name, err in errors:
        print(f"  [{name}]")
        # 只显示关键错误行
        err_lines = str(err).strip().split('\n')
        for line in err_lines[-5:]:
            print(f"    {line}")
    print("\n请修复以上错误后重新运行。")
    sys.exit(1)
else:
    print("全部通过！系统模块完整性检查完成。")
    sys.exit(0)
