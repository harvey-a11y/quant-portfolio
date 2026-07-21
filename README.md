# Quant Portfolio — Harvey Sohal

[![CI](https://github.com/harvey-a11y/quant-portfolio/actions/workflows/ci.yml/badge.svg)](../../actions)
![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

A compact portfolio of four finance/quant projects. Each project runs in Jupyter and includes code, data notes, and a short write-up.

> **Author:** Harvey Sohal — MEng Civil Engineering, Imperial College London (First-year First; 90% in Computational Methods).

---

## Honest headline metrics

In July 2026 I audited every backtest in this repo (branch `honest-metrics`), found the bugs behind two implausible CV claims, and recomputed what could be recomputed. Corrected numbers use the shared **[`harness/`](harness)** package — performance metrics with documented annualisation conventions (including how flat days are handled for sparse strategies), transaction-cost application at **5 bps per side**, and a purged walk-forward splitter — all unit-tested against hand-computed answers in [`tests/`](tests), which CI runs on every push. Anything that could not be independently recomputed is labelled unverified, not estimated.

| Project | Old claim | Corrected, honest result | Costs |
|---|---|---|---|
| [01 Geopolitical risk regimes](projects/01_georisk_regime) (weekly ETFs) | — | Net Sharpe 0.66–0.70 across runs, CAGR ~10%, MaxDD -24% — in line with equal-weight buy & hold (Sharpe 0.52–0.72 depending on window); the tilt's real value is the smaller drawdown | 10 bps per unit turnover (in-notebook) |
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
python -m pytest tests -q                        # harness + options + NDVI-pipeline tests
python projects/02_hmm_gold_regimes/hmm_walkforward.py   # corrected gold backtest
python projects/03_ndvi_alt_alpha/ndvi_backtest.py       # corrected corn evaluation
```
