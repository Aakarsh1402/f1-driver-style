"""Shared figure style: track maps, bar charts with CIs, learning curves (PLAN §9)."""
import numpy as np


def track_map(ax, x, y, on=None, on_color="tab:red"):
    """One lap's X/Y trace in grey, drawn over in `on_color` where `on` is True (e.g. the brake is on)."""
    ax.plot(x, y, color="0.8", lw=2.5, zorder=1)
    if on is not None:
        ax.plot(x, np.where(on, y, np.nan), color=on_color, lw=2.5, zorder=2)
    ax.set_aspect("equal"); ax.axis("off")


def bar_with_ci(*args, **kwargs):
    raise NotImplementedError("P6.1")


def learning_curve(*args, **kwargs):
    raise NotImplementedError("P6.1")
