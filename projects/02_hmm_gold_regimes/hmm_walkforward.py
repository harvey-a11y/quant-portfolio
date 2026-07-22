"""Honest re-evaluation of the HMM gold regime strategy (project 02).

What the original notebook did (the bug)
----------------------------------------
1. Fit a 2-state Gaussian HMM on the ENTIRE 2020-07-31..2025-07-31
   sample of gold log returns, then ``predict`` regimes on that same
   sample: every regime label is informed by the full future path.
2. The gold backtest then took the day's return whenever that same
   day's (in-sample) label was 'low-vol' - no ``shift``: the day's own
   return helps classify the day, and the strategy then 'earns' it.
3. No transaction costs.
That combination produced CAGR ~31%, Sharpe ~4.9, MaxDD ~2.6%.

What this script does instead
-----------------------------
* replicate() reproduces the original in-sample numbers so the claim's
  provenance is documented.
* walk_forward() is the honest version:
    - expanding training window, refit every 21 trading days,
    - the low-vol state is identified from the FITTED model's variances
      (training data only),
    - each out-of-sample day's regime is decoded using data up to and
      including that day only (Viterbi on the prefix, take last state),
    - the position is applied with a 1-day lag (trade at next close),
    - 5 bps per side transaction costs via harness.costs.
* Metrics via harness.metrics: simple daily returns, mean/std*sqrt(252)
  over the FULL calendar (flat days count as 0), documented there.

Run:  python hmm_walkforward.py   (from this directory; repo root on path)
"""

from __future__ import annotations

import os
import sys
import warnings

import numpy as np
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from harness.costs import apply_costs  # noqa: E402  (needs sys.path insert above)
from harness.metrics import summary  # noqa: E402
from harness.splits import purged_walk_forward  # noqa: E402

warnings.filterwarnings("ignore")

START_DATE = "2020-07-31"
END_DATE = "2025-07-31"
TICKER = "GC=F"
N_STATES = 2
REFIT_EVERY = 21          # trading days
INITIAL_TRAIN = 252       # first fit uses one year of data
COST_BPS_PER_SIDE = 5.0
SEED = 42


def load_gold_returns(start=START_DATE, end=END_DATE, ticker=TICKER) -> pd.Series:
    """Daily close-to-close log returns for gold futures."""
    import yfinance as yf

    data = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=True)
    if data is None or len(data) == 0:
        raise RuntimeError(f"yfinance returned no data for {ticker}")
    close = data["Close"]
    if isinstance(close, pd.DataFrame):  # newer yfinance returns MultiIndex cols
        close = close.iloc[:, 0]
    close = close.dropna()
    log_ret = np.log(close / close.shift(1)).dropna()
    log_ret.name = "log_ret"
    return log_ret


def _fit_hmm(x: np.ndarray, seed: int = SEED):
    """Fit a 2-state Gaussian HMM; returns (model, low_vol_state)."""
    from hmmlearn.hmm import GaussianHMM

    model = GaussianHMM(
        n_components=N_STATES,
        covariance_type="full",
        n_iter=3000,
        random_state=seed,
        tol=1e-2,
    )
    model.fit(x.reshape(-1, 1))
    variances = np.array([model.covars_[s].ravel()[0] for s in range(N_STATES)])
    return model, int(np.argmin(variances))


def replicate_original(log_ret: pd.Series) -> dict:
    """Reproduce the original notebook's in-sample backtest (the buggy one).

    Full-sample fit, same-day regime, no costs — kept ONLY to document
    where the old CAGR 31.2% / Sharpe 4.9 / MaxDD 2.6% claim came from.
    """
    from sklearn.preprocessing import StandardScaler

    x = StandardScaler().fit_transform(log_ret.values.reshape(-1, 1)).ravel()
    model, low_vol = _fit_hmm(x)
    states = model.predict(x.reshape(-1, 1))
    strat_log = np.where(states == low_vol, log_ret.values, 0.0)
    strat_simple = np.expm1(strat_log)  # metrics use simple returns
    in_market = states == low_vol
    stats = summary(strat_simple, positions=in_market.astype(float),
                    name="in-sample (original, biased)")
    stats["days_in_market"] = int(in_market.sum())
    stats["days_total"] = int(len(in_market))
    return stats


def walk_forward(log_ret: pd.Series, cost_bps: float = COST_BPS_PER_SIDE) -> dict:
    """Out-of-sample walk-forward regime strategy.

    For each 21-day block: fit on all data strictly before the block
    (expanding window).  Within the block, day t's regime is decoded
    with model.predict on returns[0..t] (no future data), and the
    position is taken on day t+1 (1-day execution lag).
    """
    from sklearn.preprocessing import StandardScaler

    n = len(log_ret)
    values = log_ret.values
    regime_is_lowvol = np.full(n, np.nan)  # decoded regime per day, OOS only

    for window_i, (train_idx, test_idx) in enumerate(purged_walk_forward(
        n, initial_train=INITIAL_TRAIN, test_size=REFIT_EVERY
    )):
        # Scaler fit on training data only (the original fit it full-sample).
        scaler = StandardScaler().fit(values[train_idx].reshape(-1, 1))
        x_all = scaler.transform(values.reshape(-1, 1)).ravel()
        try:
            model, low_vol = _fit_hmm(x_all[train_idx])
        except Exception as exc:
            # Not silent: a failed fit means this block trades flat, which
            # would otherwise be indistinguishable from a deliberate signal.
            # (printed to stderr because warnings are filtered above)
            print(
                f"WARNING: HMM fit failed on walk-forward window {window_i} "
                f"(test days {test_idx[0]}..{test_idx[-1]}): {exc!r}; "
                "regimes stay NaN for this block (treated as flat)",
                file=sys.stderr,
            )
            continue
        for t in test_idx:
            # Viterbi decode on the prefix ending at t; last state = day t's
            # regime estimate using information available at close of day t.
            state_t = model.predict(x_all[: t + 1].reshape(-1, 1))[-1]
            regime_is_lowvol[t] = 1.0 if state_t == low_vol else 0.0

    # Trade next day: position for day t+1 = regime estimate at close of t.
    position = pd.Series(regime_is_lowvol, index=log_ret.index).shift(1).fillna(0.0)
    gross_simple = position.values * np.expm1(values)
    net = apply_costs(gross_simple, position.values, cost_bps_per_side=cost_bps)

    oos_start = log_ret.index[INITIAL_TRAIN]
    stats_gross = summary(gross_simple[INITIAL_TRAIN:], positions=position.values[INITIAL_TRAIN:],
                          name="walk-forward OOS (gross)")
    stats_net = summary(net[INITIAL_TRAIN:], positions=position.values[INITIAL_TRAIN:],
                        name=f"walk-forward OOS (net {cost_bps:.0f}bps/side)")
    bh = summary(np.expm1(values[INITIAL_TRAIN:]), name="buy & hold gold (same OOS window)")
    return {
        "oos_start": str(oos_start.date()),
        "oos_days": n - INITIAL_TRAIN,
        "days_in_market": int(position.values[INITIAL_TRAIN:].sum()),
        "gross": stats_gross,
        "net": stats_net,
        "buy_hold": bh,
        "position": position,
        "net_returns": pd.Series(net, index=log_ret.index),
    }


def _fmt(stats: dict) -> str:
    return (f"CAGR {stats['CAGR']:+7.2%} | Vol {stats['Vol']:6.2%} | "
            f"Sharpe {stats['Sharpe']:5.2f} | Sortino {stats['Sortino']:5.2f} | "
            f"MaxDD {stats['MaxDD']:7.2%}")


def main():
    print(f"Loading {TICKER} {START_DATE}..{END_DATE} via yfinance...")
    log_ret = load_gold_returns()
    print(f"{len(log_ret)} daily returns, {log_ret.index[0].date()}..{log_ret.index[-1].date()}\n")

    print("=== 1. Replication of the ORIGINAL (biased) backtest ===")
    print("    full-sample HMM fit + same-day regime + no costs")
    rep = replicate_original(log_ret)
    print("    " + _fmt(rep) + f" | in market {rep['days_in_market']}/{rep['days_total']} days")
    print("    (this is where the old 'CAGR 31.2%, Sharpe 4.9, MaxDD 2.6%' came from)\n")

    print("=== 2. Honest walk-forward out-of-sample backtest ===")
    print(f"    expanding window, refit every {REFIT_EVERY}d, first fit {INITIAL_TRAIN}d,")
    print("    regime decoded with data <= t only, traded at t+1, "
          f"{COST_BPS_PER_SIDE:.0f} bps per side")
    wf = walk_forward(log_ret)
    print(f"    OOS window: {wf['oos_start']} onward ({wf['oos_days']} days, "
          f"{wf['days_in_market']} in market)")
    print("    gross : " + _fmt(wf["gross"]))
    print("    net   : " + _fmt(wf["net"]))
    print("    B&H   : " + _fmt(wf["buy_hold"]))
    print(f"    turnover (one-way, OOS): {wf['net']['Turnover']:.0f} position-unit sides")

    out_csv = os.path.join(_HERE, "walkforward_results.csv")
    pd.DataFrame({
        "position": wf["position"],
        "net_return": wf["net_returns"],
    }).to_csv(out_csv)
    print(f"\nSaved daily positions/net returns: {out_csv}")
    return rep, wf


if __name__ == "__main__":
    main()
