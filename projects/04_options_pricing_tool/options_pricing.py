"""Options pricing library extracted from 04_options_pricing_tool.ipynb.

Pure functions only (no data fetching), so they can be unit-tested:
Black-Scholes prices, Monte Carlo pricer (seedable), Greeks, implied vol.
The notebook keeps the narrative/example layer and imports nothing from
here to stay standalone; this module is the tested reference
implementation and matches the notebook's formulas.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm


def black_scholes(S, K, T, r, sigma, option_type: str = "call") -> float:
    """European option price under Black-Scholes (no dividends)."""
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    if option_type.lower() == "call":
        return float(S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2))
    if option_type.lower() == "put":
        return float(K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1))
    raise ValueError("Invalid option type. Choose 'call' or 'put'.")


def monte_carlo_option(
    S, K, T, r, sigma,
    option_type: str = "call",
    simulations: int = 100_000,
    seed: int | None = None,
    antithetic: bool = True,
) -> float:
    """Monte Carlo price of a European option under GBM.

    ``seed`` makes the estimate reproducible; ``antithetic`` variates
    halve the variance for the same number of paths.
    """
    rng = np.random.default_rng(seed)
    if antithetic:
        half = simulations // 2
        z = rng.standard_normal(half)
        z = np.concatenate([z, -z])
    else:
        z = rng.standard_normal(simulations)
    ST = S * np.exp((r - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * z)
    if option_type.lower() == "call":
        payoff = np.maximum(ST - K, 0.0)
    elif option_type.lower() == "put":
        payoff = np.maximum(K - ST, 0.0)
    else:
        raise ValueError("Invalid option type. Choose 'call' or 'put'.")
    return float(np.exp(-r * T) * payoff.mean())


def calculate_greeks(S, K, T, r, sigma, option_type: str = "call") -> dict:
    """Black-Scholes Greeks (Vega/Rho per 1%, Theta per calendar day)."""
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    pdf_d1 = norm.pdf(d1)
    gamma = pdf_d1 / (S * sigma * np.sqrt(T))
    vega = (S * pdf_d1 * np.sqrt(T)) / 100
    if option_type.lower() == "call":
        delta = norm.cdf(d1)
        theta_annual = -(S * pdf_d1 * sigma) / (2 * np.sqrt(T)) - r * K * np.exp(-r * T) * norm.cdf(d2)
        rho = (K * T * np.exp(-r * T) * norm.cdf(d2)) / 100
    elif option_type.lower() == "put":
        delta = norm.cdf(d1) - 1
        theta_annual = -(S * pdf_d1 * sigma) / (2 * np.sqrt(T)) + r * K * np.exp(-r * T) * norm.cdf(-d2)
        rho = (-K * T * np.exp(-r * T) * norm.cdf(-d2)) / 100
    else:
        raise ValueError("Invalid option type. Choose 'call' or 'put'.")
    return {
        "Delta": delta,
        "Gamma": gamma,
        "Vega (per 1% vol)": vega,
        "Theta (per day)": theta_annual / 365,
        "Rho (per 1% rate)": rho,
    }


def implied_volatility(market_price, S, K, T, r, option_type: str = "call") -> float:
    """Invert Black-Scholes for sigma via Brent's method; NaN if no root."""
    def objective(sigma):
        return black_scholes(S, K, T, r, sigma, option_type) - market_price

    try:
        return float(brentq(objective, 1e-4, 5.0))
    except ValueError:
        return float("nan")
