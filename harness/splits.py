"""Purged walk-forward splitting for time-series backtests.

The splitter yields (train_indices, test_indices) pairs where the train
window always ends strictly before the test window, separated by a
purge gap.  The purge gap should be at least as long as the horizon of
any label/feature overlap (e.g. if features use a 5-bar rolling window
or labels look 1 bar ahead, purge >= that overlap) so that no
information from the test block leaks into training.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np


def purged_walk_forward(
    n_samples: int,
    initial_train: int,
    test_size: int,
    purge: int = 0,
    expanding: bool = True,
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Yield (train_idx, test_idx) for expanding (or rolling) walk-forward.

    Parameters
    ----------
    n_samples : total number of time-ordered observations.
    initial_train : size of the first training window (must be >= 1).
    test_size : size of each out-of-sample test block (must be >= 1).
    purge : number of observations dropped from the END of the training
        window before each test block, to remove label/feature overlap.
    expanding : if True the train window grows; if False it rolls with
        fixed length ``initial_train``.

    The final test block may be shorter than ``test_size``.
    """
    if initial_train < 1:
        raise ValueError("initial_train must be >= 1")
    if test_size < 1:
        raise ValueError("test_size must be >= 1")
    if purge < 0:
        raise ValueError("purge must be >= 0")
    if initial_train + purge >= n_samples:
        raise ValueError("not enough samples for one split")

    test_start = initial_train + purge
    while test_start < n_samples:
        train_end = test_start - purge  # exclusive
        train_start = 0 if expanding else max(0, train_end - initial_train)
        train_idx = np.arange(train_start, train_end)
        test_idx = np.arange(test_start, min(test_start + test_size, n_samples))
        yield train_idx, test_idx
        test_start += test_size
