"""Shared validation harness for the portfolio's backtests.

Modules
-------
metrics   : annualised Sharpe/Sortino, CAGR, max drawdown, turnover.
costs     : transaction-cost application (default 5 bps per side).
splits    : purged walk-forward splitter.
plotting  : equity-curve plot helper.

Every backtest in this repo reports metrics through this package so that
annualisation conventions, cost assumptions and out-of-sample discipline
are identical across projects and unit-tested in ``tests/``.
"""

from harness.metrics import (
    sharpe_ratio,
    sortino_ratio,
    max_drawdown,
    cagr,
    annualised_vol,
    turnover_from_positions,
    summary,
)
from harness.costs import apply_costs
from harness.splits import purged_walk_forward
from harness.plotting import plot_equity_curves

__all__ = [
    "sharpe_ratio",
    "sortino_ratio",
    "max_drawdown",
    "cagr",
    "annualised_vol",
    "turnover_from_positions",
    "summary",
    "apply_costs",
    "purged_walk_forward",
    "plot_equity_curves",
]
