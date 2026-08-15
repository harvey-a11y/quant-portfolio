# Options Pricing & Hedging Tool

**Features**

- Black-Scholes and Monte Carlo pricers (the tested module's MC is seedable with antithetic variates)
- Greeks (Delta, Gamma, Vega, Theta, Rho)
- Implied volatility solver (Brent root-finding)
- Price-vs-strike plots

*A "delta-hedging toy backtest" listed in an earlier version of this README was never implemented and has been removed from the feature list.*

## Correctness tests

`options_pricing.py` is the unit-tested reference implementation (same formulas as the notebook); `tests/test_options.py` runs in CI and asserts:

- Monte Carlo converges to the Black-Scholes price within **$0.15 on a $100 spot** (seeded, 400k antithetic paths), and the error shrinks as paths increase;
- **put-call parity** holds to 1e-10 for Black-Scholes and within stated MC noise for the simulator;
- implied volatility round-trips the pricing sigma to 1e-6;
- Delta and Gamma match central finite differences of the price.

The notebook remains the standalone demo (fetches a live AAPL spot via yfinance).

## How to run

Install the dependencies once from the repo root (`pip install -r requirements.txt`), then run the tests from the repo root:

```bash
python -m pytest tests/test_options.py -q
```

[`options_pricing.py`](options_pricing.py) is an importable module rather than a script - it has no `__main__` block and nothing to execute. Use it as `from options_pricing import black_scholes, monte_carlo_option, calculate_greeks, implied_volatility` with `projects/04_options_pricing_tool` on `sys.path` (the repo-root `conftest.py` does this for the test suite).

The runnable demo is the notebook [`04_options_pricing_tool.ipynb`](04_options_pricing_tool.ipynb). Open it from this directory with `jupyter lab 04_options_pricing_tool.ipynb` (JupyterLab is declared in the repo-root `requirements.txt`, so the install above covers it), then run its single cell. It needs network access for the yfinance spot lookup. It installs nothing itself: its `!pip install` line is commented out and the dependencies come from the repo-root `requirements.txt`.

**Data terms.** The only external data this project touches is a live AAPL spot pulled from Yahoo Finance through the unofficial `yfinance` scraper. Upstream terms are documented in [`../../DATA_SOURCES.md`](../../DATA_SOURCES.md).

## Example Output

![AAPL Call Option — Price vs Strike](../../assets/04_AAPL_call_option_price_vs_strike_price.png)
