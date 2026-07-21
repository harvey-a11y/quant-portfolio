"""Credibility checks for the options pricing tool (project 04).

- Monte Carlo converges to the Black-Scholes price within a stated
  tolerance (seeded, antithetic, 400k paths -> tolerance 0.15% of spot).
- Put-call parity holds exactly for Black-Scholes and within MC noise
  for the Monte Carlo pricer.
- Implied vol round-trips the pricing sigma.
- Greeks match finite-difference derivatives of the price.
"""

import math

import numpy as np
import pytest

from options_pricing import (
    black_scholes,
    calculate_greeks,
    implied_volatility,
    monte_carlo_option,
)

S, K, T, R, SIGMA = 100.0, 105.0, 0.5, 0.05, 0.25


class TestMonteCarloConvergence:
    MC_TOL = 0.15  # absolute $ tolerance on a $100 spot, stated in README

    @pytest.mark.parametrize("otype", ["call", "put"])
    def test_mc_matches_black_scholes(self, otype):
        bs = black_scholes(S, K, T, R, SIGMA, otype)
        mc = monte_carlo_option(S, K, T, R, SIGMA, otype, simulations=400_000, seed=7)
        assert mc == pytest.approx(bs, abs=self.MC_TOL)

    def test_mc_error_shrinks_with_paths(self):
        bs = black_scholes(S, K, T, R, SIGMA, "call")
        err_small = abs(
            monte_carlo_option(S, K, T, R, SIGMA, "call", simulations=2_000, seed=11) - bs
        )
        errs_large = [
            abs(monte_carlo_option(S, K, T, R, SIGMA, "call", simulations=500_000, seed=s) - bs)
            for s in (1, 2, 3)
        ]
        assert np.mean(errs_large) < max(err_small, 0.02)


class TestPutCallParity:
    def test_bs_parity_exact(self):
        call = black_scholes(S, K, T, R, SIGMA, "call")
        put = black_scholes(S, K, T, R, SIGMA, "put")
        assert call - put == pytest.approx(S - K * math.exp(-R * T), abs=1e-10)

    def test_mc_parity_within_noise(self):
        call = monte_carlo_option(S, K, T, R, SIGMA, "call", simulations=400_000, seed=3)
        put = monte_carlo_option(S, K, T, R, SIGMA, "put", simulations=400_000, seed=3)
        assert call - put == pytest.approx(S - K * math.exp(-R * T), abs=0.25)


class TestImpliedVol:
    @pytest.mark.parametrize("otype", ["call", "put"])
    def test_round_trip(self, otype):
        price = black_scholes(S, K, T, R, SIGMA, otype)
        assert implied_volatility(price, S, K, T, R, otype) == pytest.approx(SIGMA, abs=1e-6)


class TestGreeks:
    def test_delta_and_gamma_match_finite_difference(self):
        h = 0.01
        greeks = calculate_greeks(S, K, T, R, SIGMA, "call")
        up = black_scholes(S + h, K, T, R, SIGMA, "call")
        down = black_scholes(S - h, K, T, R, SIGMA, "call")
        mid = black_scholes(S, K, T, R, SIGMA, "call")
        assert greeks["Delta"] == pytest.approx((up - down) / (2 * h), abs=1e-6)
        assert greeks["Gamma"] == pytest.approx((up - 2 * mid + down) / h**2, abs=1e-6)

    def test_call_put_delta_relation(self):
        c = calculate_greeks(S, K, T, R, SIGMA, "call")["Delta"]
        p = calculate_greeks(S, K, T, R, SIGMA, "put")["Delta"]
        assert c - p == pytest.approx(1.0, abs=1e-12)

    def test_invalid_type_raises(self):
        with pytest.raises(ValueError):
            black_scholes(S, K, T, R, SIGMA, "straddle")
