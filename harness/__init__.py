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

from harness.costs import apply_costs
from harness.metrics import (
    annualised_vol,
    cagr,
    max_drawdown,
    sharpe_ratio,
    sortino_ratio,
    summary,
    turnover_from_positions,
)
from harness.splits import purged_walk_forward

# Plotting needs matplotlib, which is optional: the metrics/costs/splits
# modules must stay importable without it (e.g. minimal CI or headless use).
try:
    from harness.plotting import plot_equity_curves
except ImportError as _exc:  # matplotlib (or a dependency of it) missing
    _PLOTTING_IMPORT_ERROR = _exc

    def plot_equity_curves(*args, **kwargs):
        """Stub raised when matplotlib is unavailable."""
        raise ImportError(
            "harness.plotting could not be imported (matplotlib is required "
            "for plot_equity_curves; install it with 'pip install matplotlib'). "
            f"Original error: {_PLOTTING_IMPORT_ERROR}"
        ) from _PLOTTING_IMPORT_ERROR

__all__ = [
    "annualised_vol",
    "apply_costs",
    "cagr",
    "max_drawdown",
    "plot_equity_curves",
    "purged_walk_forward",
    "sharpe_ratio",
    "sortino_ratio",
    "summary",
    "turnover_from_positions",
]
