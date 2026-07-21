# Satellite-Based Alternative Alpha (NDVI -> Corn Futures)

**Idea.** Use MODIS NDVI over corn pixels in five US states (Google Earth Engine, USDA CDL corn mask) to build semi-monthly crop-growth features for the April-July growing season, and trade corn futures (ZC=F) on a Ridge model of next-half-month returns, 2020-2024.

## Honest results, and a correction to my earlier claim

My CV previously cited "CAGR +22.3%, **Sharpe 9.7**, MaxDD 10% vs Buy&Hold CAGR 41%". Two of those numbers were transcription errors, visible directly in the notebook's stored output block "`=== Backtest metrics (semi-monthly, 2020-2024) ===`":

- the strategy's printed Sharpe is **0.976** — "9.7" misplaced the decimal point;
- the printed seasonal buy-and-hold CAGR is **-41.2%** (a *loss*; seasonal long-corn was a bad trade in 2020-2024) — "+41%" dropped the sign. The strategy did **not** underperform a +41% benchmark; the benchmark itself lost money, and mostly by avoiding it the model printed +22.3%.

### What the notebook actually printed (2020-2024, its own conventions)

| Series | CAGR | Sharpe | MaxDD | Hit rate |
|---|---|---|---|---|
| NDVI lag model | +22.3% | 0.98 | -10.0% | 40% |
| Seasonal buy & hold (long Apr-Jul) | -41.2% | -1.76 | -46.6% | 20% |

### Why even those numbers are not out-of-sample clean (post-mortem)

Found by code audit (each with its one-line evidence trail; details in [`ndvi_backtest.py`](ndvi_backtest.py)):

1. **In-sample lag selection** — `choose_positive_lag` picks the NDVI lag by max |correlation| with the *next-period return over the same 2020-2024 window that is then backtested* (it chose lag +4, corr -0.443). Selection bias.
2. **Full-sample feature scaling** — `zscore_by_slot` computes each (month, half) slot's mean/std across *all* years at once, so 2020's z-scores use 2024's data.
3. **Interpolation lookahead** — 16-day MODIS composites are upsampled to weekly with `interpolate(method='time')`, which blends the previous and the **next** composite (future data at that date); MOD13Q1 publication latency is also ignored.
4. **Seasonal annualisation** — metrics use `steps_per_year=8` on rows that span 5 calendar years but number far fewer than 8 per year after lag/target filtering, treating a sparse 4-month window as a full trading year and inflating both CAGR and Sharpe (a semi-monthly bar is 1/24 of a real year; the flat off-season must count).
5. **No transaction costs.**

### What is verified vs unverified

- **Verified (recomputed here, 2026-07-21):** the corn futures leg. Long ZC=F April-July each year 2020-2024, flat otherwise, honest calendar annualisation (24 semi-monthly periods/year): **CAGR -13.7%/yr, Sharpe -0.55, MaxDD -61.3%** across the five seasons. This confirms the direction of the notebook's -41.2% figure (which used the flawed 8-periods-per-"year" convention on a lag-filtered subset of slots). Run `python ndvi_backtest.py` to reproduce.
- **Unverified:** the strategy leg. The NDVI features come from Google Earth Engine behind project-level authentication and no cached dataset ships with this repo, so the +22.3% / 0.98 figures are the notebook's stored output, **not independently reproduced** — and bugs 1-5 mean they overstate what the signal would have delivered live. I am not publishing a "corrected" strategy Sharpe I could not actually compute.

### Leak-free rebuild

[`ndvi_backtest.py`](ndvi_backtest.py) contains drop-in replacements: prior-years-only slot z-scores, walk-forward lag selection and Ridge fitting (strictly past data at every step), 5 bps/side costs, and honest annualisation via the shared [`harness`](../../harness). The no-lookahead properties are unit-tested on synthetic data in `tests/test_ndvi_pipeline.py` (tampering with future data provably cannot change past signals). If `semimonth_ndvi_market_dataset.csv` (written by the notebook under an authenticated EE session) is placed next to the script, it runs the full corrected backtest and prints honest strategy metrics.

## NDVI features by state (original notebook output)

![NDVI by State](../../assets/03_NDVI_by_state.png)
