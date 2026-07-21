"""Transaction-cost application.

Default cost: 5 basis points per side (0.05% of traded notional for
each buy and each sell).  This is a deliberately simple, conservative
model for liquid futures/ETFs at student scale; it ignores market
impact.  All net-of-cost numbers in this repo state the bps used.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_COST_BPS_PER_SIDE = 5.0


def apply_costs(
    returns,
    positions,
    cost_bps_per_side: float = DEFAULT_COST_BPS_PER_SIDE,
):
    """Subtract transaction costs from a gross strategy return series.

    Parameters
    ----------
    returns : array-like
        Gross periodic simple returns of the strategy (position already
        applied), aligned with ``positions``.
    positions : array-like
        Exposure held DURING each period (e.g. -1/0/+1 or weights).
        The trade that establishes period ``t``'s position is assumed to
        happen at the start of period ``t``, so its cost is charged to
        period ``t``.  The initial entry from flat is charged.
    cost_bps_per_side : float
        Cost in basis points per side.  A position change of size
        ``|dp|`` trades ``|dp|`` units of notional and costs
        ``|dp| * cost_bps_per_side / 10_000``.
        A flip from +1 to -1 therefore costs 2 * cost_bps_per_side.

    Returns
    -------
    Same type as ``returns`` (pandas Series in → pandas Series out):
    net returns after costs.
    """
    is_series = isinstance(returns, pd.Series)
    r = np.asarray(returns, dtype=float)
    p = np.nan_to_num(np.asarray(positions, dtype=float), nan=0.0)
    if r.shape != p.shape:
        raise ValueError(f"returns {r.shape} and positions {p.shape} must align")
    prev = np.concatenate([[0.0], p[:-1]])
    cost = np.abs(p - prev) * cost_bps_per_side / 10_000.0
    net = r - cost
    if is_series:
        return pd.Series(net, index=returns.index, name="net_returns")
    return net
