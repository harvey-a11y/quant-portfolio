"""Unit tests for harness.metrics with hand-computed known answers."""

import math

import numpy as np
import pandas as pd
import pytest

from harness.metrics import (
    annualised_vol,
    cagr,
    max_drawdown,
    sharpe_ratio,
    sortino_ratio,
    turnover_from_positions,
)


class TestSharpe:
    def test_two_value_series_exact(self):
        # r = [1%, 3%] repeated 126 times: mean = 0.02, sample std with
        # ddof=1 of the 252-long series is sqrt(sum((r-mean)^2)/251).
        r = np.array([0.01, 0.03] * 126)
        mean = 0.02
        sd = math.sqrt((252 * 0.01**2) / 251)
        expected = mean / sd * math.sqrt(252)
        assert sharpe_ratio(r) == pytest.approx(expected, rel=1e-12)

    def test_constant_series_is_inf_with_mean_sign(self):
        # Zero variance -> Sharpe undefined; we document inf.
        assert sharpe_ratio([0.001] * 100) == math.inf
        assert sharpe_ratio([-0.001] * 100) == -math.inf

    def test_all_zero_series_is_nan(self):
        assert math.isnan(sharpe_ratio([0.0] * 100))

    def test_active_only_drops_flat_days(self):
        # Half flat days: full-series Sharpe must be LOWER than
        # active-only Sharpe when active days have positive mean —
        # this is exactly the sparse-strategy inflation the docstring
        # warns about.
        rng = np.random.default_rng(0)
        active = rng.normal(0.001, 0.01, 500)
        full = np.zeros(1000)
        full[::2] = active
        assert sharpe_ratio(full) < sharpe_ratio(full, active_only=True)

    def test_periods_per_year_scaling(self):
        r = [0.01, -0.005, 0.02, 0.0, 0.007]
        assert sharpe_ratio(r, periods_per_year=52) == pytest.approx(
            sharpe_ratio(r, periods_per_year=252) * math.sqrt(52 / 252)
        )

    def test_nan_ignored(self):
        r = [0.01, np.nan, 0.03]
        assert sharpe_ratio(r) == pytest.approx(sharpe_ratio([0.01, 0.03]))


class TestSortino:
    def test_known_answer(self):
        # r = [2%, -1%]: mean = 0.005, downside RMS over ALL periods =
        # sqrt((0 + 0.01^2)/2)
        r = [0.02, -0.01]
        dd = math.sqrt(0.01**2 / 2)
        expected = 0.005 / dd * math.sqrt(252)
        assert sortino_ratio(r) == pytest.approx(expected, rel=1e-12)

    def test_no_negative_returns_is_inf(self):
        assert sortino_ratio([0.01, 0.02, 0.03]) == math.inf


class TestMaxDrawdown:
    def test_hand_built_path(self):
        # equity: 1.10 -> 0.55 -> 0.66 ; peak 1.10, trough 0.55 -> -50%
        r = [0.10, -0.50, 0.20]
        assert max_drawdown(r) == pytest.approx(-0.50)

    def test_monotonic_up_is_zero(self):
        assert max_drawdown([0.01, 0.02, 0.03]) == pytest.approx(0.0)


class TestCagr:
    def test_constant_daily_return_exact(self):
        # 252 days of exactly 0.1%/day over exactly one year.
        r = [0.001] * 252
        assert cagr(r) == pytest.approx(1.001**252 - 1, rel=1e-12)

    def test_two_year_series(self):
        # 504 days doubling overall -> CAGR = sqrt(2) - 1
        r = [2 ** (1 / 504) - 1] * 504
        assert cagr(r) == pytest.approx(math.sqrt(2) - 1, rel=1e-9)

    def test_wrong_seasonal_annualisation_would_inflate(self):
        # 15 semi-monthly in-season returns of 1% spread over 5 years.
        # Correct: periods_per_year=24 with the flat off-season periods
        # included (or equivalently 3 periods/year here -> use the
        # actual calendar).  Annualising the 15 periods at 8/year (the
        # bug in the original NDVI notebook) claims the growth happened
        # in under 2 years instead of 5.
        r = [0.01] * 15
        inflated = (1.01**15) ** (8 / 15) - 1
        honest_5y = (1.01**15) ** (1 / 5) - 1
        assert inflated > honest_5y * 2  # the bug matters, materially


class TestTurnover:
    def test_entry_flip_exit(self):
        # 0 -> +1 (1 side) -> -1 (2 sides) -> 0 (1 side) = 4
        assert turnover_from_positions([1, -1, 0]) == pytest.approx(4.0)

    def test_constant_position_counts_entry_only(self):
        assert turnover_from_positions([1, 1, 1]) == pytest.approx(1.0)


class TestVol:
    def test_known_answer(self):
        r = np.array([0.01, 0.03] * 126)
        sd = math.sqrt((252 * 0.01**2) / 251)
        assert annualised_vol(r) == pytest.approx(sd * math.sqrt(252), rel=1e-12)
