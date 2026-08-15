# Geopolitical Risk-Adjusted Regime Strategy

**Idea.** Combine a Google-Trends geopolitical-risk proxy with an 8-week realised-volatility "thermometer" built from USO and EEM only, to classify Calm/Neutral/Stress regimes and tilt a six-ETF allocation (GLD/USO/XAR/EEM/VWO/IEMG), weekly bars from 2020. Those two z-scored series are the only inputs to the headline strategy whose figures are reported below; VIX/OVX/TLT/DXY are not (see the note on STEP 5).

## Honest result

The notebook already charges transaction costs on turnover (note: the constant is named `TRANSACTION_COST_BPS = 0.001`, which is actually **10 bps** per unit of turnover — conservative, and kept).

- Recorded run (stored output, data through July 2025, live Google Trends): strategy **net Sharpe 0.70, CAGR 10.3%, MaxDD -23.9%** vs equal-weight buy & hold Sharpe 0.52, MaxDD -33.5%.
- Re-run 2026-07-21 in the repo venv: Google Trends was rate-limited, so the notebook took its volatility-proxy fallback. **That run therefore contained no geopolitical signal at all** - on the fallback path the "GeoRisk" proxy is a rescaling of the same USO/EEM volatility thermometer, so the two z-scored inputs are perfectly correlated and the quantile-based regimes come out identical to thermometer-only - pure volatility timing. Read its net Sharpe 0.66 vs buy & hold 0.72 (window extends to 2026) as a volatility-timing result, not a geopolitical-risk one. The notebook now prints a banner, marks every chart title and renames its signal column and output CSV whenever that path is taken.

**What VIX/OVX/TLT/DXY actually do (STEP 5).** Those four cross-asset series feed a separate composite-signal experiment, not the headline strategy: STEP 5 averages z-scores of VIX, OVX, TLT realised vol, DXY realised vol, the USO/EEM thermometer and, on a live-Trends run only, the Trends proxy - six inputs live, five on a fallback run, where the duplicated GeoRisk component is dropped. Its stored net result is CAGR 10.37%, Sharpe 0.70, MaxDD -24.24%, against the headline two-input version's CAGR 10.33%, Sharpe 0.70, MaxDD -23.93%. Four extra risk factors changed essentially nothing. That near-identity is the finding worth reporting: on this universe and sample the regime tilt is insensitive to how the risk signal is assembled, so the added complexity is not earning its keep. If those four tickers fail to download and Google Trends is unavailable in the same run, only one input survives and the "composite" is just the STEP 3 signal again; the notebook prints a degeneracy warning when that happens.

**Conclusion:** returns are in line with equal-weight buy & hold rather than clearly better; the regime tilt's real contribution is a smaller drawdown. Known caveats, stated rather than hidden: the regime thresholds use full-sample quantiles and full-sample z-scores (mild lookahead in signal calibration), and Google Trends normalisation is window-dependent, so runs are not bit-reproducible.

## Backtest

![Backtest](../../assets/01_strategy_performance.png)
