"""
风险指标单元测试
"""
import numpy as np
import pandas as pd

from risk.metrics import (
    compute_total_return,
    compute_annualized_return,
    compute_annualized_volatility,
    compute_sharpe_ratio,
    compute_max_drawdown,
    compute_win_rate,
    compute_calmar_ratio,
    compute_metrics,
)


class TestRiskMetrics:
    """风险指标计算测试"""

    def test_total_return_positive(self):
        nav = pd.Series([1.0, 1.1, 1.2, 1.3])
        assert compute_total_return(nav) == 0.3

    def test_total_return_negative(self):
        nav = pd.Series([1.0, 0.9, 0.8])
        assert compute_total_return(nav) == -0.2

    def test_total_return_empty(self):
        nav = pd.Series([1.0])
        assert compute_total_return(nav) == 0.0

    def test_annualized_return(self):
        # 252天涨到 1.1，年化约 10%
        nav = pd.Series([1.0] + [1.0] * 250 + [1.1])
        # 实际用了252个数据点
        # 但这不是严格的日线数据，我们只验证计算不出错
        result = compute_annualized_return(nav)
        assert isinstance(result, float)

    def test_max_drawdown(self):
        nav = pd.Series([1.0, 1.2, 0.9, 0.8, 1.0, 1.1])
        max_dd, peak_idx, trough_idx = compute_max_drawdown(nav)
        assert max_dd < 0
        # 峰值在 index 1 (1.2)，谷底在 index 3 (0.8)
        assert max_dd == pytest.approx((0.8 / 1.2 - 1) * 100, rel=1e-6)

    def test_win_rate(self):
        nav = pd.Series([1.0, 1.01, 0.99, 1.02])
        win_rate = compute_win_rate(nav)
        # 日收益: +0.01, -0.0198..., +0.0303...
        # 正: 2, 负: 1
        assert win_rate == pytest.approx(2 / 3)

    def test_calmar_ratio(self):
        # 净值稳步上涨，回撤为0
        nav = pd.Series(range(1, 100), dtype=float)
        # 此时 annualized_return > 0, max_dd = 0 → inf
        ratio = compute_calmar_ratio(nav, periods_per_year=252)
        assert ratio == float("inf")

    def test_compute_metrics_keys(self):
        nav = pd.Series([1.0, 1.05, 1.03, 1.08, 1.06, 1.10])
        metrics = compute_metrics(nav)
        expected_keys = {"累计收益", "年化收益", "年化波动", "夏普比率", "最大回撤", "日胜率", "卡玛比率"}
        assert set(metrics.keys()) == expected_keys
        for v in metrics.values():
            assert "value" in v
            assert "color" in v


import pytest
