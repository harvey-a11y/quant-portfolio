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

Found by code audit (each with its one-line evidence trail; details for (1)-(5) in [`ndvi_backtest.py`](ndvi_backtest.py)):

1. **In-sample lag selection** — `choose_positive_lag` picks the NDVI lag by max |correlation| with the *next-period return over the same 2020-2024 window that is then backtested* (it chose lag +4, corr -0.443). Selection bias.
2. **Full-sample feature scaling** — `zscore_by_slot` computes each (month, half) slot's mean/std across *all* years at once, so 2020's z-scores use 2024's data.
3. **Interpolation lookahead** — 16-day MODIS composites are upsampled to weekly with `interpolate(method='time')`, which blends the previous and the **next** composite (future data at that date); MOD13Q1 publication latency is also ignored.
4. **Seasonal annualisation** — metrics use `steps_per_year=8` on rows that span 5 calendar years but number far fewer than 8 per year after lag/target filtering, treating a sparse 4-month window as a full trading year and inflating both CAGR and Sharpe (a semi-monthly bar is 1/24 of a real year; the flat off-season must count).
5. **No transaction costs.**
6. **Fixed-year crop mask**: the sample universe is drawn from a single hard-coded CDL year (`cdl_year = '2022'`, then `corn_mask = cdl.select('cropland').eq(1)`), built once above the `for y in YEARS_ALL:` loop, and the single set of sample points it yields is reused for every season in `YEARS_ALL` (2020-2025). For the 2020 and 2021 seasons that is future information: the pixels measured are the ones that turned out to be corn in 2022. This biases *which* pixels enter the sample rather than shifting a given pixel's returns; the strategy leg is unverified in any case.

### What is verified vs unverified

- **Verified (recomputed here, 2026-07-21):** the corn futures leg. Long ZC=F April-July each year 2020-2024, flat otherwise, honest calendar annualisation (24 semi-monthly periods/year): **CAGR -13.7%/yr, Sharpe -0.55, MaxDD -61.3%** across the five seasons. This confirms the direction of the notebook's -41.2% figure (which used the flawed 8-periods-per-"year" convention on a lag-filtered subset of slots). Run `python ndvi_backtest.py` to reproduce.
- **Unverified:** the strategy leg. The NDVI features come from Google Earth Engine behind project-level authentication and no cached dataset ships with this repo, so the +22.3% / 0.98 figures are the notebook's stored output, **not independently reproduced** — and bugs 1-5 mean they overstate what the signal would have delivered live. I am not publishing a "corrected" strategy Sharpe I could not actually compute.

### Leak-free rebuild

[`ndvi_backtest.py`](ndvi_backtest.py) contains drop-in replacements: prior-years-only slot z-scores, walk-forward lag selection and Ridge fitting (strictly past data at every step), 5 bps/side costs, and honest annualisation via the shared [`harness`](../../harness). The no-lookahead properties are unit-tested on synthetic data in `tests/test_ndvi_pipeline.py` (tampering with future data provably cannot change past signals). If `semimonth_ndvi_market_dataset.csv` (written by the notebook under an authenticated EE session) is placed next to the script, it runs the full corrected backtest and prints honest strategy metrics.

It does **not** fix (6). The script starts from that CSV, whose rows were already sampled through the notebook's fixed 2022 corn mask, so the leak-free rebuild inherits the same sample universe. Fixing it means re-sampling points per season in Earth Engine, which is notebook-side work and has not been done.

## How to run

Install the dependencies once from the repo root (`pip install -r requirements.txt`), then:

```bash
python ndvi_backtest.py                            # verified corn leg; leak-free strategy leg if the CSV is present
python -m pytest tests/test_ndvi_pipeline.py -q    # from the repo root: no-lookahead property tests
```

`ndvi_backtest.py` puts the repo root on `sys.path` itself, so it runs either from this directory or from the repo root as `python projects/03_ndvi_alt_alpha/ndvi_backtest.py`. It downloads ZC=F through yfinance, so it needs network access. Without `semimonth_ndvi_market_dataset.csv` next to it, it prints the verified corn leg and says plainly which figures it cannot recompute.

The notebook [`03_ndvi_alt_alpha.ipynb`](03_ndvi_alt_alpha.ipynb) is the original pipeline and the source of the stored NDVI output. Open it from this directory with `jupyter lab 03_ndvi_alt_alpha.ipynb` (JupyterLab is declared in the repo-root `requirements.txt`, so the install above covers it). It can also be uploaded to a hosted runtime such as Colab. Re-running it requires an authenticated Google Earth Engine project: set `GEE_PROJECT_ID` in the environment before running, otherwise it uses the placeholder `your-project-id`. The notebook installs nothing itself: its `!pip install` line is commented out and the dependencies come from the repo-root `requirements.txt`; on a hosted runtime, uncomment that line at the top of its first code cell. Re-running overwrites the stored outputs, which are committed as the provenance of the figures above.

**Data terms.** NDVI is NASA MOD13Q1 (`MODIS/061/MOD13Q1`) read through Google Earth Engine, the corn mask is USDA NASS CDL and ZC=F prices come from Yahoo Finance via the unofficial `yfinance` scraper. NASA LP DAAC asks that the product be cited: Didan, K. (2021), *MODIS/Terra Vegetation Indices 16-Day L3 Global 250m SIN Grid V061*, NASA EOSDIS LP DAAC, https://doi.org/10.5067/MODIS/MOD13Q1.061. That citation and the Earth Engine terms are in [`../../DATA_SOURCES.md`](../../DATA_SOURCES.md).

## NDVI features by state (original notebook output)

![NDVI by State](../../assets/03_NDVI_by_state.png)
