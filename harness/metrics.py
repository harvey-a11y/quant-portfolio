"""Performance metrics with explicit, documented conventions.

Conventions used throughout this repo
-------------------------------------
* Inputs are **periodic simple returns** (not log returns, not cumulative
  equity).  Convert log returns with ``np.expm1`` before calling.
* ``periods_per_year`` defaults to 252 (daily bars).  Pass 52 for weekly
  bars, 24 for semi-monthly bars, etc.  Never annualise a seasonal
  sub-year window as if it were a full year.
* **Active-days handling (important for sparse/timing strategies).**
  A strategy that is flat most of the time still exposes the investor to
  a full calendar of days; dropping the flat days before computing the
  Sharpe ratio overstates it (the denominator loses all the zero-return
  days while the annualisation factor still pretends they exist).  The
  default here therefore computes mean/std over the FULL return series,
  counting flat days as zero excess return.  ``active_only=True`` is
  available as a *diagnostic only* and is labelled as such in reports —
  it answers "how good is the strategy while it is in the market", not
  "what Sharpe would an investor have experienced".
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252


def _as_array(returns) -> np.ndarray:
    r = np.asarray(returns, dtype=float)
    return r[~np.isnan(r)]


def sharpe_ratio(
    returns,
    periods_per_year: int = TRADING_DAYS_PER_YEAR,
    risk_free_rate: float = 0.0,
    active_only: bool = False,
) -> float:
    """Annualised Sharpe ratio: mean(excess) / std(excess) * sqrt(periods_per_year).

    ``returns`` are periodic simple returns.  ``risk_free_rate`` is the
    per-period risk-free rate (default 0).  ``std`` uses ddof=1.

    ``active_only=True`` restricts to non-zero-return periods
    (diagnostic only — see module docstring).  A constant return series
    has zero variance; we return ``inf`` (sign of the mean) rather than
    raise, and ``nan`` for series shorter than 2 periods.
    """
    r = _as_array(returns) - risk_free_rate
    if active_only:
        r = r[r != 0.0]
    if r.size < 2:
        return float("nan")
    sd = r.std(ddof=1)
    m = r.mean()
    # Treat numerically-zero variance (e.g. a constant series, whose
    # float std is ~1e-19 rather than exactly 0) as zero variance.
    if sd <= max(abs(m), 1.0) * 1e-12:
        if m == 0.0:
            return float("nan")
        return float(np.sign(m) * np.inf)
    return float(m / sd * np.sqrt(periods_per_year))


def sortino_ratio(
    returns,
    periods_per_year: int = TRADING_DAYS_PER_YEAR,
    risk_free_rate: float = 0.0,
) -> float:
    """Annualised Sortino ratio: mean(excess) / downside_std * sqrt(periods_per_year).

    Downside deviation is the root mean square of negative excess
    returns, with the mean taken over ALL periods (full-series
    convention, ddof=0 on the downside leg as is standard).
    """
    r = _as_array(returns) - risk_free_rate
    if r.size < 2:
        return float("nan")
    downside = np.minimum(r, 0.0)
    dd = np.sqrt(np.mean(downside**2))
    if dd == 0.0:
        m = r.mean()
        if m == 0.0:
            return float("nan")
        return float(np.sign(m) * np.inf)
    return float(r.mean() / dd * np.sqrt(periods_per_year))


def max_drawdown(returns) -> float:
    """Maximum peak-to-trough drawdown of the compounded equity curve.

    Returned as a negative number (e.g. -0.25 for a 25% drawdown).
    """
    r = _as_array(returns)
    if r.size == 0:
        return float("nan")
    equity = np.cumprod(1.0 + r)
    peaks = np.maximum.accumulate(equity)
    return float(np.min(equity / peaks - 1.0))


def cagr(returns, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    """Compound annual growth rate from periodic simple returns.

    ``periods_per_year`` must reflect the true calendar density of the
    series.  For a seasonal strategy evaluated only on its in-season
    periods, either (a) pass the full-calendar series including the flat
    off-season periods, or (b) pass ``periods_per_year`` equal to the
    number of such periods in a REAL year (e.g. 24 for semi-monthly
    bars), never the number of in-season periods.
    """
    r = _as_array(returns)
    if r.size == 0:
        return float("nan")
    total_growth = float(np.prod(1.0 + r))
    if total_growth <= 0.0:
        return -1.0
    years = r.size / periods_per_year
    return float(total_growth ** (1.0 / years) - 1.0)


def annualised_vol(returns, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    r = _as_array(returns)
    if r.size < 2:
        return float("nan")
    return float(r.std(ddof=1) * np.sqrt(periods_per_year))


def turnover_from_positions(positions) -> float:
    """Total one-way turnover implied by a position series.

    ``positions`` are portfolio exposures (e.g. -1/0/+1, or weights).
    Turnover is the sum of absolute position changes, counting the
    initial entry from flat.  Each unit of turnover is one 'side'
    (a buy or a sell) of one unit of notional.
    """
    p = np.asarray(positions, dtype=float)
    p = np.nan_to_num(p, nan=0.0)
    if p.size == 0:
        return 0.0
    prev = np.concatenate([[0.0], p[:-1]])
    return float(np.sum(np.abs(p - prev)))


def summary(
    returns,
    periods_per_year: int = TRADING_DAYS_PER_YEAR,
    positions=None,
    name: str = "strategy",
) -> dict:
    """One-line dict of the headline metrics for a return series."""
    out = {
        "name": name,
        "periods": int(_as_array(returns).size),
        "CAGR": cagr(returns, periods_per_year),
        "Vol": annualised_vol(returns, periods_per_year),
        "Sharpe": sharpe_ratio(returns, periods_per_year),
        "Sortino": sortino_ratio(returns, periods_per_year),
        "MaxDD": max_drawdown(returns),
    }
    if positions is not None:
        out["Turnover"] = turnover_from_positions(positions)
    return out
