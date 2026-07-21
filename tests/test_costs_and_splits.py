"""Unit tests for cost application and the purged walk-forward splitter."""

import numpy as np
import pandas as pd
import pytest

from harness.costs import apply_costs
from harness.splits import purged_walk_forward


class TestApplyCosts:
    def test_hand_built_two_trade_series(self):
        # Positions: enter long on day 1, hold day 2, exit day 3 (flat).
        # Gross returns while long: 1%, 2%; day 3 flat: 0%.
        # 5 bps per side: entry (day1) 0.0005, exit (day3) 0.0005.
        gross = np.array([0.01, 0.02, 0.0])
        pos = np.array([1.0, 1.0, 0.0])
        net = apply_costs(gross, pos, cost_bps_per_side=5.0)
        assert net == pytest.approx([0.01 - 0.0005, 0.02, 0.0 - 0.0005])
        # total drag is exactly 2 sides * 5 bps
        assert (gross - net).sum() == pytest.approx(0.0010)

    def test_flip_costs_two_sides(self):
        gross = np.array([0.0, 0.0])
        pos = np.array([1.0, -1.0])  # entry = 1 side, flip = 2 sides
        net = apply_costs(gross, pos, cost_bps_per_side=5.0)
        assert net == pytest.approx([-0.0005, -0.0010])

    def test_zero_cost_is_identity(self):
        gross = np.array([0.01, -0.02, 0.03])
        pos = np.array([1.0, 0.0, 1.0])
        assert apply_costs(gross, pos, cost_bps_per_side=0.0) == pytest.approx(gross)

    def test_series_in_series_out(self):
        idx = pd.date_range("2024-01-01", periods=3, freq="B")
        gross = pd.Series([0.01, 0.02, 0.0], index=idx)
        pos = pd.Series([1.0, 1.0, 0.0], index=idx)
        net = apply_costs(gross, pos)
        assert isinstance(net, pd.Series)
        assert list(net.index) == list(idx)

    def test_misaligned_raises(self):
        with pytest.raises(ValueError):
            apply_costs([0.01, 0.02], [1.0])


class TestPurgedWalkForward:
    def test_shapes_and_order(self):
        splits = list(purged_walk_forward(100, initial_train=40, test_size=20))
        assert len(splits) == 3  # tests at [40:60), [60:80), [80:100)
        for train, test in splits:
            assert train.max() < test.min()  # strictly out of sample
        assert splits[0][1][0] == 40
        assert splits[-1][1][-1] == 99

    def test_expanding_window_grows(self):
        splits = list(purged_walk_forward(100, initial_train=40, test_size=20))
        assert len(splits[1][0]) > len(splits[0][0])
        assert splits[1][0][0] == 0

    def test_purge_gap_enforced(self):
        splits = list(purged_walk_forward(100, initial_train=40, test_size=20, purge=5))
        for train, test in splits:
            # nothing within `purge` bars before the test block is trained on
            assert test.min() - train.max() > 5

    def test_all_test_indices_covered_once(self):
        splits = list(purged_walk_forward(90, initial_train=30, test_size=25))
        seen = np.concatenate([t for _, t in splits])
        assert len(seen) == len(set(seen.tolist()))
        assert seen.min() == 30 and seen.max() == 89

    def test_rolling_window_fixed_length(self):
        splits = list(
            purged_walk_forward(100, initial_train=40, test_size=20, expanding=False)
        )
        assert all(len(train) == 40 for train, _ in splits)

    def test_too_few_samples_raises(self):
        with pytest.raises(ValueError):
            list(purged_walk_forward(10, initial_train=10, test_size=5))
