"""Equity-curve plotting helper (matplotlib, Agg-safe)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg", force=False)  # never require a GUI in CI/scripts

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def plot_equity_curves(
    returns_dict: dict,
    title: str = "Equity curves",
    save_path: str | None = None,
    log_scale: bool = False,
):
    """Plot compounded equity curves (base 1.0) for named return series.

    Parameters
    ----------
    returns_dict : mapping of label -> periodic simple-return Series.
    save_path : if given, the figure is saved there and closed instead
        of shown (safe for headless CI).

    Returns the matplotlib Figure.
    """
    fig, ax = plt.subplots(figsize=(11, 5))
    for label, r in returns_dict.items():
        r = pd.Series(r).fillna(0.0)
        equity = (1.0 + r).cumprod()
        ax.plot(equity.index, equity.values, label=label, linewidth=1.4)
    ax.set_title(title)
    ax.set_ylabel("Growth of 1.0")
    if log_scale:
        ax.set_yscale("log")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=130)
        plt.close(fig)
    return fig
