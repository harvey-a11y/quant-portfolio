# Geopolitical Risk-Adjusted Regime Strategy

**Idea.** Combine a Google-Trends geopolitical-risk proxy with market volatility (VIX/OVX/TLT/DXY + EM/oil realised vol) to classify Calm/Neutral/Stress regimes and tilt a six-ETF allocation (GLD/USO/XAR/EEM/VWO/IEMG), weekly bars from 2020.

## Honest result

The notebook already charges transaction costs on turnover (note: the constant is named `TRANSACTION_COST_BPS = 0.001`, which is actually **10 bps** per unit of turnover — conservative, and kept).

- Recorded run (stored output, data through July 2025, live Google Trends): strategy **net Sharpe 0.70, CAGR 10.3%, MaxDD -23.9%** vs equal-weight buy & hold Sharpe 0.52, MaxDD -33.5%.
- Re-run 2026-07-21 in the repo venv (Google Trends rate-limited, so the documented volatility-proxy fallback was used; window extends to 2026): strategy net Sharpe 0.66 vs buy & hold 0.72.

**Conclusion:** returns are in line with equal-weight buy & hold rather than clearly better; the regime tilt's real contribution is a smaller drawdown. Known caveats, stated rather than hidden: the regime thresholds use full-sample quantiles and full-sample z-scores (mild lookahead in signal calibration), and Google Trends normalisation is window-dependent, so runs are not bit-reproducible.

## Backtest

![Backtest](../../assets/01_strategy_performance.png)
