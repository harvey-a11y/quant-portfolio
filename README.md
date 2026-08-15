# Quant Portfolio — Harvey Sohal

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions)
![Python](https://img.shields.io/badge/Python-3.11--3.13-blue)
![License](https://img.shields.io/badge/License-MIT-green)

A compact portfolio of four finance/quant projects. Each project runs in Jupyter and includes code, data notes, and a short write-up.

> ### Read this first: [`DATA_SOURCES.md`](DATA_SOURCES.md)
>
> The upstream sources, their terms and what is and is not redistributable are documented there. The MIT licence in [`LICENSE`](LICENSE) covers the code in this repository only; the market, search-trend and satellite data it uses are not mine to relicense. Reusing any project means meeting its data terms as well: project 01 is bound by Yahoo and Google ToS, and **project 03 carries a NASA LP DAAC citation request** for the MODIS NDVI product, with the exact citation given in that file.

> **Author:** Harvey Sohal — MEng Civil Engineering, Imperial College London (First-year First; 90% in Computational Methods).

---

## Honest headline metrics

In July 2026 I audited every backtest in this repo (branch `honest-metrics`), found the bugs behind two implausible CV claims, and recomputed what could be recomputed. Corrected numbers use the shared **[`harness/`](harness)** package — performance metrics with documented annualisation conventions (including how flat days are handled for sparse strategies), transaction-cost application at **5 bps per side**, and a purged walk-forward splitter — all unit-tested against hand-computed answers in [`tests/`](tests), which CI runs on every push. Anything that could not be independently recomputed is labelled unverified, not estimated.

| Project | Old claim | Corrected, honest result | Costs |
|---|---|---|---|
| [01 Geopolitical risk regimes](projects/01_georisk_regime) (weekly ETFs) | none | Only one run actually contains geopolitical input. Live-Trends run (stored output, data through July 2025): net Sharpe **0.70**, CAGR 10.3%, MaxDD -23.9%, vs equal-weight buy & hold Sharpe 0.52. The 2026-07-21 re-run hit a Trends rate limit and took the volatility-proxy fallback, so it **contained no geopolitical signal at all**: read its net Sharpe 0.66 vs buy & hold 0.72 as a volatility-timing result, not a geopolitical one. Either way returns are in line with buy & hold and the tilt's real value is the smaller drawdown. Run-by-run detail in the [project README](projects/01_georisk_regime) | 10 bps per unit turnover (in-notebook) |
| [02 HMM gold regimes](projects/02_hmm_gold_regimes) (daily GC=F) | CAGR 31.2%, Sharpe 4.9, MaxDD 2.6% | Old claim was full-sample HMM fit + same-day labels (lookahead; reproduced to the decimal, then retired). Walk-forward out-of-sample 2021–2025: **Sharpe 0.38 net** (0.87 gross), CAGR +4.1% net, MaxDD -22.4% — underperforms buy-and-hold gold (Sharpe 1.05) | 5 bps/side |
| [03 NDVI → corn futures](projects/03_ndvi_alt_alpha) (seasonal, semi-monthly) | "Sharpe 9.7, vs B&H +41%" | Both were transcription errors: the notebook's own output prints Sharpe **0.976** and seasonal B&H CAGR **-41.2%** (a loss). Verified leg: honest seasonal ZC=F buy & hold = **CAGR -13.7%/yr, MaxDD -61%** (2020–2024). Strategy leg **unverified** (Earth Engine auth required) and its pipeline contains documented lookahead — see the project post-mortem | 5 bps/side in the rebuilt pipeline |
| [04 Options pricing tool](projects/04_options_pricing_tool) | — | Monte Carlo converges to Black–Scholes within $0.15 on a $100 spot (seeded, 400k paths); put–call parity holds to 1e-10 — enforced by CI tests | n/a |

Details, bug evidence and before/after tables live in each project's README.

---

## Projects

1. **Geopolitical Risk–Adjusted Regime Strategy**
   ▶️ **Code/Report:** [`projects/01_georisk_regime`](projects/01_georisk_regime)

2. **Regime-Switching Volatility in Gold (HMM)**
   ▶️ **Code/Report:** [`projects/02_hmm_gold_regimes`](projects/02_hmm_gold_regimes)

3. **Satellite-Based Alternative Alpha (NDVI → Corn Futures)**
   ▶️ **Code/Report:** [`projects/03_ndvi_alt_alpha`](projects/03_ndvi_alt_alpha)

4. **Options Pricing & Hedging Tool**
   ▶️ **Code/Report:** [`projects/04_options_pricing_tool`](projects/04_options_pricing_tool)

## Running locally

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # (Scripts -> bin on Unix)
python -m pytest tests -q
python projects/02_hmm_gold_regimes/hmm_walkforward.py   # corrected gold backtest
python projects/03_ndvi_alt_alpha/ndvi_backtest.py       # corrected corn evaluation
```

### Opening the notebooks

`requirements.txt` already includes JupyterLab and ipykernel, so the install above covers them:

```bash
.venv/Scripts/jupyter lab   # (Scripts -> bin on Unix)
```

| Notebook | What it needs to re-run |
|---|---|
| [`projects/01_georisk_regime/01_georisk_regime.ipynb`](projects/01_georisk_regime/01_georisk_regime.ipynb) | Network: yfinance prices **and** Google Trends. Trends is aggressively rate-limited; when it returns 429 the notebook falls back to the documented volatility proxy |
| [`projects/02_hmm_gold_regimes/02_hmm_gold_regimes.ipynb`](projects/02_hmm_gold_regimes/02_hmm_gold_regimes.ipynb) | Network: yfinance (`GC=F`) |
| [`projects/03_ndvi_alt_alpha/03_ndvi_alt_alpha.ipynb`](projects/03_ndvi_alt_alpha/03_ndvi_alt_alpha.ipynb) | Credentials **and** network: an authenticated Google Earth Engine project (`earthengine authenticate` against an EE-enabled cloud project) supplies the NDVI data; yfinance supplies `ZC=F`. Without EE access this notebook cannot be re-run at all |
| [`projects/04_options_pricing_tool/04_options_pricing_tool.ipynb`](projects/04_options_pricing_tool/04_options_pricing_tool.ipynb) | Network only for the live AAPL spot; the pricing maths itself is offline. CI tests the separate `options_pricing.py` module, not this notebook's own copy of the pricers |

Notebook outputs are committed on purpose, so every project is readable end to end without running anything. Re-runs will not reproduce the stored numbers exactly: Yahoo revises history and Google Trends renormalises per window (see [`DATA_SOURCES.md`](DATA_SOURCES.md)).

**The stored outputs predate the current source cells.** They come from the original runs; later edits to the notebooks were made without re-executing, deliberately, because re-running would overwrite the audit evidence those outputs are here to preserve. One of those edits removes a duplicated signal component from project 01's STEP 5 composite on the fallback path, so a fallback re-run of that step can produce different numbers from the stored ones. Expect execution counts and printed output not to line up cell-for-cell with a fresh run.
