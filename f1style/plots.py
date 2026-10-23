"""Shared figure style: colour roles, slide/report sizes, saving, track maps and dot-with-CI marks
(PLAN §9, docs/VISUALS.md §0)."""
import matplotlib as mpl
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from .clean import GRID as LAP_GRID, clean_car          # GRID below is the gridline colour
from .paths import RAW, results
from .zones import session_distance

# colour roles (VISUALS §0.3): colour follows the role, never the rank
DRIVER_A, DRIVER_B = "#2a78d6", "#eb6834"            # A = first driver in the pair_season name
CLASSICAL, MODERN, BASE = "#2a78d6", "#1baf7a", "#c3c2b7"
INK, INK2, INK3 = "#0b0b0b", "#52514e", "#898781"    # primary, secondary, muted text
GRID, AXIS = "#e1e0d9", "#c3c2b7"
delta_cmap = LinearSegmentedColormap.from_list("delta", [DRIVER_A, "#f0efec", DRIVER_B])   # who gains
dev_cmap = LinearSegmentedColormap.from_list("dev", ["#6250d6", "#f0efec", "#c98500"])     # vs the field
seq_cmap = LinearSegmentedColormap.from_list("seq", ["#cde2fb", "#0d366b"])               # magnitude

SIZES = {"slide": dict(fig=(13.33, 7.5), title=20, label=14, tick=12, note=12),
         "report": dict(fig=(6.5, 4.0), title=0, label=9, tick=8, note=8)}


def use_style(target="slide"):
    """Set matplotlib's defaults for a slide (16:9) or a report figure (6.5 in wide, no title)."""
    s = SIZES[target]
    mpl.rcParams.update({
        "figure.figsize": s["fig"], "figure.facecolor": "white", "savefig.facecolor": "white",
        "font.family": "DejaVu Sans", "font.size": s["note"], "axes.titlesize": s["title"] or s["label"],
        "axes.labelsize": s["label"], "xtick.labelsize": s["tick"], "ytick.labelsize": s["tick"],
        "axes.titlecolor": INK, "axes.labelcolor": INK2, "text.color": INK2,
        "xtick.color": INK3, "ytick.color": INK3, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
        "grid.color": GRID, "grid.linewidth": 0.6, "grid.linestyle": "-", "axes.axisbelow": True,
        "lines.linewidth": 1.5, "lines.solid_capstyle": "round", "legend.frameon": False})
    return s


def save(fig, name, subset=None, dpi=200, pdf=True):
    """results/figures/<name>.png (and .pdf for LaTeX); returns the png path."""
    d = results(subset) / "figures"; d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / f"{name}.png", dpi=dpi)
    if pdf:
        fig.savefig(d / f"{name}.pdf", metadata={"CreationDate": None})     # no timestamp: reruns don't churn git
    return d / f"{name}.png"


def dot_ci(ax, y, value, lo, hi, color, hollow=False, size=9, zorder=3):
    """One horizontal dot with a 95% CI whisker (1.5 pt), ringed in white where marks overlap."""
    if lo is not None and np.isfinite(lo) and np.isfinite(hi):
        ax.plot([lo, hi], [y, y], color=color, lw=1.5, solid_capstyle="butt", zorder=zorder - 1)
    ax.plot([value], [y], "o", ms=size, mfc="white" if hollow else color, mec=color if hollow else "white",
            mew=1.8 if hollow else 1.2, zorder=zorder)


def track_map(ax, x, y, on=None, on_color="tab:red"):
    """One lap's X/Y trace in grey, drawn over in `on_color` where `on` is True (e.g. the brake is on)."""
    ax.plot(x, y, color="0.8", lw=2.5, zorder=1)
    if on is not None:
        ax.plot(x, np.where(on, y, np.nan), color=on_color, lw=2.5, zorder=2)
    ax.set_aspect("equal"); ax.axis("off")


def track_xy(sid, lap):
    """One lap's X/Y position on the 1024-point grid (VISUALS §0.5); `lap` is a row of laps.csv.gz.
    The position feed has its own clock, so each sample is placed by the car's distance at that time."""
    raw = np.load(RAW / f"{sid}.npz")
    car = clean_car(raw[f"car_{lap.driver_number}"]); pos = raw[f"pos_{lap.driver_number}"].astype(np.float64)
    cum = session_distance(car); d0 = np.interp(lap.t_start, car[:, 0], cum)
    p = pos[(pos[:, 0] >= lap.t_start) & (pos[:, 0] <= lap.t_end)]
    rel = (np.interp(p[:, 0], car[:, 0], cum) - d0) / lap.length_m
    return np.interp(LAP_GRID, rel, p[:, 1]), np.interp(LAP_GRID, rel, p[:, 2])


def time_on_grid(x_row, length_m):
    """Seconds since the line at each of the 1024 grid points: each bin's length over its speed."""
    v = np.asarray(x_row[:, 0], dtype=np.float64)
    return np.cumsum((length_m / len(v)) / (v / 3.6))


def bar_with_ci(*args, **kwargs):
    raise NotImplementedError("not needed so far: the ladders use dot_ci")


def learning_curve(*args, **kwargs):
    raise NotImplementedError("P7.2")
