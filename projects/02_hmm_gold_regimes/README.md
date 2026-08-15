# Regime-Switching Volatility in Gold (HMM)

**Idea.** Fit a 2-state Gaussian HMM to gold (GC=F) daily log returns, label regimes (low/high volatility), hold gold only in the low-vol regime, compare against buy-and-hold.

## Honest results (walk-forward, out-of-sample, net of costs)

The original notebook fitted the HMM on the **entire 2020-07-31 to 2025-07-31 sample** and then "predicted" regimes on that same sample, and the gold backtest applied the regime label **on the same day it was inferred** (no `shift`). Both are lookahead: every label knows the full future path of returns, and the day being traded helped classify itself. That in-sample construction produced **CAGR 31.2%, Sharpe 4.9, MaxDD -2.6%** — the numbers that previously appeared on my CV. They are reproduced (to the decimal) by `replicate_original()` in [`hmm_walkforward.py`](hmm_walkforward.py) purely to document their provenance; they are not a tradeable result.

The corrected evaluation (`walk_forward()` in the same file):

- expanding training window, first fit on 252 days, refit every 21 trading days;
- the low-vol state is identified from the fitted model's variances (training data only);
- each out-of-sample day's regime is decoded using data up to and including that day only, and the position is taken at the **next** close (1-day execution lag);
- transaction costs of **5 bps per side** via the shared [`harness`](../../harness) package;
- metrics: simple daily returns, Sharpe = mean/std x sqrt(252) over the full calendar (flat days count as zero-return days — see `harness/metrics.py`).

### Before / after (GC=F daily, OOS window 2021-08-03 to 2025-07-30)

| Version | CAGR | Vol | Sharpe | Sortino | MaxDD |
|---|---|---|---|---|---|
| Original in-sample (full-sample fit, same-day label, no costs) | +31.2% | 5.6% | 4.91 | 10.6 | -2.6% |
| Walk-forward OOS, gross | +10.6% | 12.5% | 0.87 | 1.27 | -14.6% |
| **Walk-forward OOS, net (5 bps/side)** | **+4.1%** | **12.5%** | **0.38** | **0.55** | **-22.4%** |
| Buy & hold gold (same OOS window) | +16.1% | 15.4% | 1.05 | 1.52 | -20.4% |

**Conclusion: the full-sample fit inflated the Sharpe to 4.9; the honest walk-forward out-of-sample Sharpe is 0.87 gross and 0.38 net of 5 bps/side costs — and the strategy underperforms simply holding gold over the same window.** Regime flapping drives ~480 one-way position changes over 1,004 OOS days, so costs eat roughly 6 percentage points of CAGR. The interesting finding is negative: daily 2-state HMM regime timing on gold, evaluated honestly, has no edge here.

## How to run

Install the dependencies once from the repo root (`pip install -r requirements.txt`), then reproduce the corrected numbers with:

```bash
python hmm_walkforward.py   # fixed seed (42), fixed date window, yfinance GC=F
```

The script puts the repo root on `sys.path` itself, so it runs either from this directory or from the repo root as `python projects/02_hmm_gold_regimes/hmm_walkforward.py`. It downloads GC=F through yfinance, so it needs network access.

[`walkforward_results.csv`](walkforward_results.csv) is the frozen reference output of that script (daily positions and net returns), committed so re-runs can be verified against it.

Numbers above were computed 2026-07-21; yfinance can revise history slightly, so re-runs may differ in the last decimal. One further honest caveat: the harness splitter's purge/embargo was not applied in this run (`purge=0`), so each training window runs right up to the day before its test block.

**Data terms.** GC=F prices -- and the 39 tickers the notebook's multi-asset sweep downloads -- come from Yahoo Finance through the unofficial `yfinance` scraper, and `walkforward_results.csv` is a committed Yahoo-derived series kept only as a verification reference, not as redistributable market data. Upstream terms are documented in [`../../DATA_SOURCES.md`](../../DATA_SOURCES.md).

## Notebook

[`02_hmm_gold_regimes.ipynb`](02_hmm_gold_regimes.ipynb) keeps the original narrative (regime plots below, multi-asset sweep) with an audit note at the top plus inline comments marking the three lookahead sites in the code. Its multi-asset sweep shares the same full-sample-fit flaw and its ROI table should be read as in-sample description, not performance.

Open it from this directory with `jupyter lab 02_hmm_gold_regimes.ipynb` (JupyterLab is declared in the repo-root `requirements.txt`, so the install above covers it). The notebook installs nothing itself: its `!pip` line is commented out and the dependencies come from the repo-root `requirements.txt`. Re-running it needs network access and overwrites the stored outputs, which are committed deliberately as the provenance of the in-sample numbers above.

![Regime vs Buy & Hold](../../assets/02_regime_vs_buy_and_hold.png)

*The chart above is the original in-sample backtest — retained as an illustration of how convincing lookahead can look.*
