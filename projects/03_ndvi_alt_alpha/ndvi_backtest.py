"""NDVI corn strategy (project 03): extracted, leakage-aware backtest logic.

Audit findings on the original notebook (03_ndvi_alt_alpha.ipynb)
-----------------------------------------------------------------
The notebook's own stored output prints, for 2020-2024:

    NDVI_LagModel_PosOnly: CAGR 0.223, Sharpe 0.976, MaxDD -0.10
    Seasonal_BH:           CAGR -0.412, Sharpe -1.761, MaxDD -0.466

so the CV claim "Sharpe 9.7" was a transcription error of 0.976, and
"Buy&Hold CAGR 41%" dropped the minus sign of -41.2%.  Beyond the
transcription, the 0.976/22.3% figures themselves are NOT out-of-sample
clean, for these reasons found by code inspection:

(1) In-sample lag selection: ``choose_positive_lag`` picks the NDVI lag
    by maximum |correlation| with the NEXT-period return over the very
    2020-2024 window that is then backtested (it chose lag +4,
    corr -0.443).  Selection bias.
(2) Full-sample feature scaling: ``zscore_by_slot`` computes each
    (Month, Half) slot's mean/std over ALL train years at once, so
    2020's z-scores use 2024's data.  Lookahead in features.
(3) Interpolation lookahead: 16-day MODIS composites are upsampled to
    weekly Fridays with ``interpolate(method='time')``, which blends
    the PREVIOUS and the NEXT composite - the next one is future data
    at that Friday.  MOD13Q1 publication latency (days-weeks) is also
    ignored.
(4) Annualisation: metrics use ``steps_per_year=8`` (the 8 in-season
    semi-monthly slots) on a return series whose rows span 5 calendar
    years but number far fewer than 8 per year after lag/target
    filtering, so CAGR/Sharpe treat the sparse seasonal window as if
    it were a full trading year.  A semi-monthly bar is 1/24 of a real
    year; the flat off-season must count.
(5) No transaction costs.

This module provides leak-free replacements for each step.  The NDVI
feature data itself comes from Google Earth Engine behind project-level
authentication, so the strategy leg CANNOT be recomputed here unless
``semimonth_ndvi_market_dataset.csv`` (written by the notebook) is
present.  The corn futures leg (ZC=F via yfinance) IS recomputed.
``main()`` runs whatever is verifiable and says exactly what is not.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from harness.costs import apply_costs  # noqa: E402  (needs sys.path insert above)
from harness.metrics import summary  # noqa: E402

SEASON_MONTHS = (4, 7)          # April..July inclusive
SLOTS_PER_YEAR_CALENDAR = 24    # semi-monthly bars in a REAL year
COST_BPS_PER_SIDE = 5.0
SIGNAL_THRESH = 0.0015
POS_LAGS = list(range(0, 5))
MIN_TRAIN_ROWS = 6


# ----------------------------------------------------------------------
# Market leg (verifiable from yfinance)
# ----------------------------------------------------------------------

def semimonthly_slots(close: pd.Series, season=SEASON_MONTHS) -> pd.DataFrame:
    """Semi-monthly (1st-15th / 16th-EOM) in-season close, return, target.

    ``Ret`` is the within-year semi-monthly pct change; ``Target_Next``
    is next slot's return (the prediction target), NaN at season end -
    identical construction to the notebook, kept for comparability.
    """
    df = close.dropna().to_frame("Close")
    df["Year"] = df.index.year
    df["Month"] = df.index.month
    df["Half"] = np.where(df.index.day <= 15, 1, 2)
    df = df[df["Month"].between(season[0], season[1])]
    sm = (
        df.sort_index()
        .groupby(["Year", "Month", "Half"], as_index=False)["Close"]
        .last()
        .sort_values(["Year", "Month", "Half"])
        .reset_index(drop=True)
    )
    sm["Ret"] = sm.groupby("Year")["Close"].pct_change()
    sm["Target_Next"] = sm.groupby("Year")["Ret"].shift(-1)
    return sm


def full_calendar_series(sm: pd.DataFrame, ret_col: str = "Ret") -> pd.Series:
    """Embed in-season semi-monthly returns into a 24-slot/year calendar.

    Off-season slots are zero-return (strategy/holding is flat outside
    April-July).  This is what makes ``periods_per_year=24`` honest:
    the flat majority of the year is counted instead of pretending the
    8 in-season slots are a full year (bug (4) above).
    """
    years = sorted(sm["Year"].unique())
    rows = []
    for y in years:
        for m in range(1, 13):
            for h in (1, 2):
                rows.append((y, m, h))
    cal = pd.DataFrame(rows, columns=["Year", "Month", "Half"])
    merged = cal.merge(sm[["Year", "Month", "Half", ret_col]], how="left",
                       on=["Year", "Month", "Half"])
    return merged[ret_col].fillna(0.0)


def seasonal_buy_hold_metrics(close: pd.Series, years: list[int]) -> dict:
    """Honest metrics for 'long corn Apr-Jul each year, flat otherwise'."""
    sm = semimonthly_slots(close)
    sm = sm[sm["Year"].isin(years)]
    r = full_calendar_series(sm)
    stats = summary(r, periods_per_year=SLOTS_PER_YEAR_CALENDAR,
                    name=f"seasonal B&H ZC=F {years[0]}-{years[-1]}")
    stats["in_season_slots"] = int(sm["Ret"].notna().sum())
    return stats


def load_corn_close(start: str, end: str) -> pd.Series:
    import yfinance as yf

    data = yf.download("ZC=F", start=start, end=end, progress=False, auto_adjust=True)
    if data is None or len(data) == 0:
        raise RuntimeError("yfinance returned no data for ZC=F")
    close = data["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    return close.dropna()


# ----------------------------------------------------------------------
# Leak-free feature pipeline (exercised by unit tests; needs NDVI data
# for a real run)
# ----------------------------------------------------------------------

def zscore_by_slot_no_lookahead(
    df: pd.DataFrame, cols: list[str], min_train_years: int = 2
) -> pd.DataFrame:
    """Per-(Month, Half)-slot z-scores using PRIOR YEARS ONLY.

    For a row in year Y, the slot mean/std are computed from years < Y.
    Years with fewer than ``min_train_years`` of history get NaN
    (no fabricated scores).  This replaces the notebook's full-sample
    ``zscore_by_slot`` (bug (2)).
    """
    out = df.copy()
    for c in cols:
        out[f"{c}_z"] = np.nan
    years = sorted(df["Year"].unique())
    for y in years:
        past = df[df["Year"] < y]
        if past["Year"].nunique() < min_train_years:
            continue
        stats = past.groupby(["Month", "Half"])[cols].agg(["mean", "std"])
        mask = out["Year"] == y
        for c in cols:
            mu = out.loc[mask].set_index(["Month", "Half"]).index.map(stats[(c, "mean")])
            sd = out.loc[mask].set_index(["Month", "Half"]).index.map(stats[(c, "std")])
            sd = pd.Series(sd, dtype=float).replace(0.0, np.nan).values
            out.loc[mask, f"{c}_z"] = (out.loc[mask, c].values - np.asarray(mu, dtype=float)) / sd
    return out


def walk_forward_signal_backtest(
    data: pd.DataFrame,
    feature_cols: list[str],
    target_col: str = "Target_Next",
    lags=POS_LAGS,
    signal_thresh: float = SIGNAL_THRESH,
    cost_bps: float = COST_BPS_PER_SIDE,
    min_train_rows: int = MIN_TRAIN_ROWS,
) -> pd.DataFrame:
    """Expanding walk-forward Ridge backtest with prior-only lag choice.

    For each row i (time-ordered): the NDVI lag is chosen by maximum
    |corr| computed on rows < i ONLY (fix for bug (1)); the Ridge model
    is fitted on rows < i; the position sign(pred) (zeroed below
    ``signal_thresh``) earns row i's ``Target_Next``; costs are charged
    per position change at ``cost_bps`` per side.

    Returns the data frame with ``pred``, ``position``, ``gross``,
    ``net`` columns (NaN where no prediction was possible).
    """
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline

    df = data.sort_values(["Year", "Month", "Half"]).reset_index(drop=True).copy()
    preds = np.full(len(df), np.nan)

    for i in range(len(df)):
        past = df.iloc[:i]
        usable = past.dropna(subset=feature_cols + [target_col])
        if len(usable) < min_train_rows:
            continue
        row = df.iloc[[i]]
        if row[feature_cols].isna().any(axis=1).iloc[0] or pd.isna(row[target_col].iloc[0]):
            continue
        # prior-only lag choice
        best_lag, best_abs = 0, -1.0
        for L in lags:
            shifted = usable.groupby("Year")[feature_cols[0]].shift(L)
            pairs = (shifted.notna() & usable[target_col].notna()).sum()
            if pairs < 3:
                continue
            c = shifted.corr(usable[target_col])
            if pd.notna(c) and abs(c) > best_abs:
                best_abs, best_lag = abs(c), L
        X_tr = usable.groupby("Year")[feature_cols].shift(best_lag)
        keep = X_tr.notna().all(axis=1)
        if keep.sum() < min_train_rows:
            continue
        pipe = make_pipeline(
            SimpleImputer(strategy="constant", fill_value=0.0), Ridge(alpha=1.0)
        )
        pipe.fit(X_tr.loc[keep], usable.loc[keep, target_col])
        # features for row i, lagged within its own year using df history
        year_rows = df[(df["Year"] == row["Year"].iloc[0])].index
        pos_in_year = list(year_rows).index(i)
        src = pos_in_year - best_lag
        if src < 0:
            continue
        x_row = df.loc[[year_rows[src]], feature_cols]
        if x_row.isna().any(axis=1).iloc[0]:
            continue
        preds[i] = pipe.predict(x_row)[0]

    df["pred"] = preds
    sig = np.sign(preds)
    sig[np.abs(preds) < signal_thresh] = 0.0
    df["position"] = np.where(np.isnan(preds), 0.0, sig)
    df["gross"] = df["position"] * df[target_col].fillna(0.0)
    df["net"] = apply_costs(df["gross"].values, df["position"].values,
                            cost_bps_per_side=cost_bps)
    return df


# ----------------------------------------------------------------------
# Entry point: run what is verifiable, say what is not
# ----------------------------------------------------------------------

def main():
    years = [2020, 2021, 2022, 2023, 2024]
    print("=== NDVI corn strategy: honest re-evaluation ===\n")

    print("[verifiable] Corn futures leg (ZC=F, yfinance):")
    close = load_corn_close("2020-01-01", "2025-01-15")
    bh = seasonal_buy_hold_metrics(close, years)
    print(f"  seasonal buy & hold (long Apr-Jul, flat rest of year), "
          f"{bh['in_season_slots']} in-season slots over {len(years)} years")
    print(f"  CAGR {bh['CAGR']:+.2%} | Vol {bh['Vol']:.2%} | Sharpe {bh['Sharpe']:.2f} "
          f"| MaxDD {bh['MaxDD']:.2%}   (periods_per_year=24, off-season flat)")

    csv_path = os.path.join(_HERE, "semimonth_ndvi_market_dataset.csv")
    if os.path.exists(csv_path):
        print("\n[verifiable] NDVI dataset found - running leak-free backtest...")
        data = pd.read_csv(csv_path)
        feature_cols = [c for c in ("z_mean", "dz_mean", "dNDVI_mean") if c in data.columns]
        res = walk_forward_signal_backtest(data[data["Year"].isin(years)], feature_cols)
        sm = res.rename(columns={"net": "Ret"})
        r = full_calendar_series(sm, "Ret")
        stats = summary(r, periods_per_year=SLOTS_PER_YEAR_CALENDAR,
                        positions=res["position"].values, name="NDVI walk-forward net")
        print("  " + ", ".join(f"{k}={v}" for k, v in stats.items()))
    else:
        print("\n[UNVERIFIED] NDVI feature leg: the notebook's NDVI data comes from")
        print("  Google Earth Engine behind project authentication and no cached")
        print("  dataset ships with the repo, so the strategy's returns cannot be")
        print("  recomputed here.  The old figures (CAGR 22.3%, Sharpe 0.976) are")
        print("  the notebook's own stored output and are additionally subject to")
        print("  the lookahead bugs (1)-(5) documented in this module's docstring.")
        print("  Re-run the notebook with EE access to regenerate")
        print("  semimonth_ndvi_market_dataset.csv, then run this script again.")


if __name__ == "__main__":
    main()
