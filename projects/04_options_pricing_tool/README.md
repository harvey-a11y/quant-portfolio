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

## Example Output

![AAPL Call Option — Price vs Strike](../../assets/04_APPL_call_option_price_vs_strike_price.png)
