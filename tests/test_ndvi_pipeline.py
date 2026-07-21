"""No-lookahead property tests for the NDVI pipeline (project 03).

The real NDVI data needs Earth Engine access, so these tests exercise
the extracted pipeline on synthetic data and assert the properties the
original notebook violated: changing FUTURE data must not change past
features, predictions or positions.
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 "projects", "03_ndvi_alt_alpha"),
)

from ndvi_backtest import (
    full_calendar_series,
    semimonthly_slots,
    walk_forward_signal_backtest,
    zscore_by_slot_no_lookahead,
)


def _synthetic_sm(seed=0, years=range(2020, 2025)):
    rng = np.random.default_rng(seed)
    rows = []
    for y in years:
        for m in range(4, 8):
            for h in (1, 2):
                rows.append({
                    "Year": y, "Month": m, "Half": h,
                    "ndvi": 0.5 + 0.05 * np.sin(m + h) + rng.normal(0, 0.02),
                })
    df = pd.DataFrame(rows)
    df["Target_Next"] = rng.normal(0, 0.02, len(df))
    df.loc[df.groupby("Year").tail(1).index, "Target_Next"] = np.nan
    return df


class TestSemimonthlySlots:
    def test_hand_built_prices(self):
        idx = pd.to_datetime(["2022-04-05", "2022-04-14", "2022-04-20", "2022-04-29"])
        close = pd.Series([100.0, 110.0, 121.0, 133.1], index=idx)
        sm = semimonthly_slots(close)
        assert len(sm) == 2  # (Apr,1) and (Apr,2)
        assert sm["Close"].tolist() == [110.0, 133.1]  # last close per half
        assert sm["Ret"].iloc[1] == pytest.approx(133.1 / 110.0 - 1)
        assert np.isnan(sm["Ret"].iloc[0])  # no prior slot within the year

    def test_off_season_excluded(self):
        idx = pd.to_datetime(["2022-03-31", "2022-08-01"])
        close = pd.Series([100.0, 101.0], index=idx)
        assert len(semimonthly_slots(close)) == 0


class TestFullCalendarSeries:
    def test_24_slots_per_year_off_season_flat(self):
        sm = _synthetic_sm()
        sm = sm.rename(columns={"Target_Next": "junk"})
        sm["Ret"] = 0.01
        r = full_calendar_series(sm)
        assert len(r) == 24 * sm["Year"].nunique()
        # 8 in-season slots/year carry returns; 16 are exactly flat
        assert (r != 0).sum() == 8 * sm["Year"].nunique()


class TestZscoreNoLookahead:
    def test_future_years_do_not_change_past_zscores(self):
        df = _synthetic_sm()
        z1 = zscore_by_slot_no_lookahead(df, ["ndvi"])
        tampered = df.copy()
        tampered.loc[tampered["Year"] >= 2023, "ndvi"] += 5.0  # rewrite the future
        z2 = zscore_by_slot_no_lookahead(tampered, ["ndvi"])
        past1 = z1.loc[z1["Year"] < 2023, "ndvi_z"]
        past2 = z2.loc[z2["Year"] < 2023, "ndvi_z"]
        pd.testing.assert_series_equal(past1, past2)

    def test_first_years_have_no_scores(self):
        z = zscore_by_slot_no_lookahead(_synthetic_sm(), ["ndvi"], min_train_years=2)
        assert z.loc[z["Year"] <= 2021, "ndvi_z"].isna().all()
        assert z.loc[z["Year"] == 2024, "ndvi_z"].notna().all()

    def test_zscore_value_correct(self):
        # year 2022 slot stats must equal mean/std of 2020-2021 only
        df = _synthetic_sm()
        z = zscore_by_slot_no_lookahead(df, ["ndvi"])
        past = df[df["Year"] < 2022]
        stats = past.groupby(["Month", "Half"])["ndvi"].agg(["mean", "std"])
        row = z[(z["Year"] == 2022) & (z["Month"] == 5) & (z["Half"] == 1)].iloc[0]
        mu, sd = stats.loc[(5, 1), "mean"], stats.loc[(5, 1), "std"]
        assert row["ndvi_z"] == pytest.approx((row["ndvi"] - mu) / sd)


class TestWalkForwardBacktest:
    def test_future_target_does_not_change_past_positions(self):
        df = _synthetic_sm(seed=3)
        res1 = walk_forward_signal_backtest(df, ["ndvi"], min_train_rows=4)
        tampered = df.copy()
        last_year = tampered["Year"].max()
        tampered.loc[tampered["Year"] == last_year, "Target_Next"] = 0.5  # huge fake future
        res2 = walk_forward_signal_backtest(tampered, ["ndvi"], min_train_rows=4)
        past1 = res1.loc[res1["Year"] < last_year, ["pred", "position"]]
        past2 = res2.loc[res2["Year"] < last_year, ["pred", "position"]]
        pd.testing.assert_frame_equal(past1, past2)

    def test_produces_some_predictions(self):
        res = walk_forward_signal_backtest(_synthetic_sm(seed=1), ["ndvi"],
                                           min_train_rows=4)
        assert res["pred"].notna().sum() > 5

    def test_costs_charged_on_position_changes(self):
        res = walk_forward_signal_backtest(_synthetic_sm(seed=1), ["ndvi"],
                                           min_train_rows=4, cost_bps=5.0)
        drag = (res["gross"] - res["net"]).sum()
        prev = res["position"].shift(1).fillna(0.0)
        expected = (res["position"] - prev).abs().sum() * 5.0 / 1e4
        assert drag == pytest.approx(expected)
