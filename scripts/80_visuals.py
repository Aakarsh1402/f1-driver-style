"""P6.4: the mid-eval figures (docs/VISUALS.md §1). Each figure's title is its finding, as measured.

    python scripts/80_visuals.py --fig V6 V4 V3                 -> results/figures/V6_answer.png, ...
    python scripts/80_visuals.py --fig V6 --target report       (6.5 in wide, no title)
    python scripts/80_visuals.py --fig V6 V4 V3 --quick         (72 dpi, output discarded)
    python scripts/80_visuals.py --fig V1 --anim                (also results/figures/anim/V1_duel.gif)
    python scripts/80_visuals.py --fig V1 --session 2023_09_R --lap 42 --drivers LEC SAI
    python scripts/80_visuals.py --fig F22                      (T03: accuracy against the teammates' pace gap)
    python scripts/80_visuals.py --fig F24                      (T17: the 10 zone features on one braking window)

V5 reads fold 0's PCA from E09 (results/tables/E09_pca_f0.npz, data/processed/e09_lap_pcs_f0.csv.gz), which
aren't committed: run `python scripts/10_classical.py --exp E09 --folds 0` first on a fresh clone.

Accuracy numbers come only from results/summary.csv or from evaluate.pair_table on the prediction files.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402
from matplotlib.animation import FuncAnimation, PillowWriter                  # noqa: E402
from matplotlib.collections import LineCollection                             # noqa: E402
from matplotlib.colors import Normalize                                       # noqa: E402
from matplotlib.lines import Line2D                                           # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, lineups, plots, zones as zn   # noqa: E402
from f1style.clean import GRID                                                # noqa: E402
from f1style.paths import DATA, proc, results                                 # noqa: E402

# V6's ladder: (label, exp, model, variant, family); variant None = the experiment's only one (N's rows)
LADDER = [("lap time only (C0)", "E01", "C0", "style", "base"), ("logistic regression", "E01", "C1-LR", "style", "cl"),
          ("LDA", "E01", "C1-LDA", "style", "cl"), ("RBF-SVM", "E01", "C1-SVM", "style", "cl"),
          ("random forest", "E01", "C1-RF", "style", "cl"), ("one global model (C2)", "E02", "C2", "style", "cl"),
          ("logistic regression + corners", "E08", "C1-LR", "style_zf", "cl"),
          ("global model + corners", "E08", "C2", "style_zf", "cl"),
          ("eigen-braking-zones (C3)", "E09", "C3", "pca8", "cl"), ("1D CNN (M1)", "E03", "M1", "all", "mo"),
          ("bidirectional GRU", "E04", "M7-GRU", "all", "mo"), ("bidirectional LSTM", "E04", "M7-LSTM", "all_stem1", "mo"),
          ("patch Transformer (M2)", "E04", "M2", "all_uncapped", "mo"),
          ("M2, first try: 25 laps per session", "E04", "M2", "all", "mo"),
          ("InceptionTime-lite (M1b)", "E04", "M1b", "all", "mo"),
          ("triplet embedding + prototypes (M5)", "E13", "M5", "all", "mo"),
          ("pretrained CNN, fine-tuned (M4)", "E11", "M4-ft", "all", "mo")]   # T26: the RNNs, the uncapped M2, M5 and M4 (tiers.md)
COLOR = {"cl": plots.CLASSICAL, "mo": plots.MODERN, "base": plots.BASE}
# V4: groups of (label, C1-LR key, M1 key); a key is (exp, model, variant, split), or a string for a cell that is empty
# by design (drawn as "n/a"). A key whose run is missing is an error, never a blank (T03b).
CONTROLS = [
    ("Reference", [("All 12 lap features", ("E01", "C1-LR", "style", "R"), ("E03", "M1", None, "R"))]),
    ("Take information away", [
        ("Pedals only", ("E07", "C1-LR", "pedal", "R"), ("E07", "M1", "stb", "R")),
        ("Gears and RPM only", ("E07", "C1-LR", "gear_rpm", "R"), ("E07", "M1", "gear_rpm", "R")),
        ("No session centring", ("E07", "C1-LR", "style_uncentred", "R"), ("E07", "M1", "all_uncentred", "R")),
        ("200 points instead of 1024", ("E23", "C1-LR", "grid200", "R"), ("E23", "M1", "grid200", "R"))]),
    ("Change the test", [
        ("Clean-air laps only", ("E05", "C1-LR", "style", "R_clean_air"), ("E05", "M1", None, "R_clean_air")),
        ("Trained on races, tested on qualifying", ("E06", "C1-LR", "style", "Q"), ("E06", "M1", None, "Q"))]),
    ("Add information", [
        ("+ pace (lap time, speeds)", ("E07", "C1-LR", "style_pace", "R"), ("E07", "M1", "all_pace", "R")),
        ("+ corner features", ("E08", "C1-LR", "style_zf", "R"), ("E08", "M1", "all_zf", "R"))]),
    ("Baseline", [("Lap time only", ("E01", "C0", "style", "R"), "n/a"),
                  ("Lap time, top and mean speed", ("E01", "C0", "pace3", "R"), "n/a"),
                  ("Lap time corrected for fuel and tyres", ("E01", "C0", "pace_adj", "R"), "n/a")])]
HIGHLIGHT = ["FER_LEC_SAI", "MER_HAM_RUS", "HAA_HUL_MAG"]          # V3: the easy end, the middle, the hard end
V2_RACE, V2_PAIRS = "2023_08_R", ["2023_FER_LEC_SAI", "2023_HAA_HUL_MAG"]   # V2: an easy and a hard pair
# V5: hand-placed labels for the crowded middle of the 2024 plane, (dx, dy) in points, ha, va; others go
# on the side away from the teammate
V5_LABELS = {"HAM": (8, 0, "left", "center"), "ALO": (4, 6, "left", "bottom"), "MAG": (-4, 6, "right", "bottom"),
             "OCO": (8, 0, "left", "center"), "PIA": (0, -8, "center", "top"), "GAS": (-4, 6, "right", "bottom"),
             "BOT": (0, -8, "center", "top"), "NOR": (8, 0, "left", "center")}
V2_MIN_GAP = 5                 # % points; smaller throttle gaps sit on the straights (pedal calibration, not style)

ap = argparse.ArgumentParser()
ap.add_argument("--fig", nargs="+", choices=["V1", "V2", "V3", "V4", "V5", "V6", "V10", "F1", "F22", "F24"], required=True)
ap.add_argument("--target", choices=["slide", "report"], default="slide")
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="72 dpi, no animation, output discarded")
ap.add_argument("--anim", action="store_true", help="also the animated GIFs (V1, V5)")
ap.add_argument("--session", default="2023_08_R", help="V1: the race")
ap.add_argument("--lap", type=int, help="V1: the lap (default: the smallest clean-air gap in --session)")
ap.add_argument("--drivers", nargs=2, default=["LEC", "SAI"], help="V1: the two teammates")
args = ap.parse_args()
S = pd.read_csv(results(args.subset) / "summary.csv")
slide = args.target == "slide"


def save(fig, name):
    if args.quick:
        out = Path(tempfile.mkdtemp(prefix="f1v_")) / f"{name}.png"; fig.savefig(out, dpi=72)
    else:
        out = plots.save(fig, name + ("" if slide else "_report"), args.subset)
    plt.close(fig); print(f"wrote {out}")


def title(fig, text, y=0.95):
    if slide:
        fig.text(0.035, y, text, fontsize=20, color=plots.INK, va="top")


def v6_answer():
    """V6: the hero number (the best row) and the model ladder, single lap with CI and same-lap pairs, on R."""
    sz = plots.use_style(args.target)
    rows = []
    for label, exp, model, variant, fam in LADDER:
        r, p, f = (ev.report_row(S, exp, model, variant, "R", m) for m in ("single", "pairs", "f1"))
        if r is not None:
            rows.append(dict(label=label, exp=exp, fam=fam, v=r.value, lo=r.ci_lo, hi=r.ci_hi, pairs=p.value,
                             f1=f.value if f is not None else np.nan))
    T = pd.DataFrame(rows).sort_values("v").reset_index(drop=True)
    best = T.iloc[-1]
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 4.6))      # 15 rows since T26
    title(fig, "One lap is enough to tell teammates apart on an unseen circuit")
    ax = fig.add_axes([0.57, 0.13, 0.35, 0.66] if slide else [0.36, 0.11, 0.52, 0.72])   # room on the right for macro-F1
    for i, r in T.iterrows():
        plots.dot_ci(ax, i, r.v, r.lo, r.hi, COLOR[r.fam], size=10 if slide else 6)
        plots.dot_ci(ax, i, r.pairs, None, None, COLOR[r.fam], hollow=True, size=10 if slide else 6)
    for i in (0, len(T) - 1):                         # values only at the extremes
        ax.text(T.v[i], i + 0.3, f"{T.v[i]:.3f}", ha="center", va="bottom", fontsize=sz["note"], color=plots.INK)
    for i, r in T.iterrows():                         # macro-F1 (T02) as a number column, so the two metrics sit side by side
        ax.text(1.02, i, "–" if np.isnan(r.f1) else f"{r.f1:.3f}", transform=ax.get_yaxis_transform(), va="center",
                ha="left", fontsize=sz["note"] - 1, color=plots.INK2)
    ax.text(1.02, len(T) - 0.35, "macro-F1", transform=ax.get_yaxis_transform(), va="bottom", ha="left",
            fontsize=sz["note"] - 1, color=plots.INK3)
    ax.axvline(0.5, color=plots.BASE, lw=0.8, zorder=0)
    ax.text(0.505, len(T) - 0.5, "chance", color=plots.INK3, fontsize=sz["tick"], va="bottom")
    ax.set_yticks(range(len(T)), T.label); ax.set_ylim(-0.6, len(T) + 0.1)
    ax.set_xlim(0.45, 1.0); ax.set_xticks(np.arange(0.5, 1.01, 0.1))
    ax.grid(axis="x"); ax.tick_params(axis="y", length=0, colors=plots.INK2); ax.spines["left"].set_visible(False)
    ax.set_xlabel("accuracy on race laps of unseen circuits")
    fams = [f for f in ("cl", "mo", "base") if f in set(T.fam)]
    names = {"cl": "classical", "mo": "modern", "base": "pace-only baseline"}
    h = [Line2D([], [], marker="o", ls="", ms=9, mfc=COLOR[f], mec="white", label=names[f]) for f in fams]
    h += [Line2D([], [], marker="o", ls="", ms=9, mfc="white", mec=plots.INK2, mew=1.8,
                 label="same-lap pair (hollow)"),
          Line2D([], [], color=plots.INK2, lw=1.5, label="single lap, 95% CI")]
    ax.legend(handles=h, loc="lower left", bbox_to_anchor=(-0.02, 1.01), ncol=2, columnspacing=1.2,
              fontsize=sz["tick"] - (0 if slide else 1))
    # the hero number, read from summary.csv: the best row on the ladder
    ref = ev.report_row(S, best.exp, *next((m, v) for lab, e, m, v, _ in LADDER if lab == best.label), "R")
    hx = 0.035
    if slide:
        fig.text(hx, 0.78, f"{best.v:.1%}", fontsize=72, color=plots.INK, va="top")
        fig.text(hx, 0.56, "of single race laps go to the right\nteammate, on circuits the model\nnever saw",
                 fontsize=15, color=plots.INK2, va="top", linespacing=1.4)
        fig.text(hx, 0.37, f"{best.pairs:.1%} when the two teammates'\nsame lap is compared", fontsize=15,
                 color=plots.INK2, va="top", linespacing=1.4)
        fig.text(hx, 0.04, f"Best model: {best.label} ({best.exp}).\n{int(ref.n_laps):,} race laps, "
                 f"{int(ref.n_pair_seasons)} pair-seasons, 5 circuit folds;\n95% CIs from a bootstrap over "
                 "circuits.", fontsize=11, color=plots.INK3, va="bottom", linespacing=1.4)
    assert best.v == ref.value                        # the hero number is summary.csv's best row
    save(fig, "V6_answer")


F22_LABELS = [(2025, "TSU", "VER"), (2019, "GAS", "VER"), (2024, "PER", "VER"), (2023, "LEC", "SAI"),
              (2024, "NOR", "PIA"), (2025, "HAM", "LEC")]


def f22_pace():
    """F22 (T03): single-lap accuracy against the pair's |pace gap|, one dot per eligible pair-season: C0 (lap time
    only) in grey, its same-lap pairs hollow, M1 in colour. Lap time works only where the gap is big."""
    sz = plots.use_style(args.target)
    laps = lp.load_laps(proc(args.subset)); root = results(args.subset)
    def rows(exp, model, variant):
        files = sorted((root / "preds").glob(f"{exp}__{model}__{variant}__f*__s0.csv.gz"))
        e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
        return ev.pair_table(e[e.ses == "R"]).set_index("pair_season")
    c0, m1 = rows("E01", "C0", "style"), rows("E03", "M1", "all")
    keep = c0.index[c0.eligible]
    for t, exp, model, variant in [(c0, "E01", "C0", "style"), (m1, "E03", "M1", "all")]:
        assert abs(t.single[keep].mean() - ev.summary_row(S, exp, model, variant, "R").value) < 1e-9
    gap = lineups.pace_gaps(laps).gap.reindex(keep).abs()
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 4.2))
    title(fig, "Lap time tells teammates apart only when one is much faster; the CNN doesn't need a gap")
    ax = fig.add_axes([0.07, 0.12, 0.88, 0.72] if slide else [0.10, 0.12, 0.86, 0.84])
    ms = 8 if slide else 5
    ax.plot(gap, c0.pairs[keep], "o", ms=ms, mfc="white", mec=plots.BASE, mew=1.4, label="lap time only, same-lap pairs")
    ax.plot(gap, c0.single[keep], "o", ms=ms, mfc=plots.INK3, mec="white", mew=0.8, label="lap time only, one lap (C0)")
    ax.plot(gap, m1.single[keep], "o", ms=ms, mfc=plots.MODERN, mec="white", mew=0.8, label="CNN, one lap (M1)")
    for year, a, b in F22_LABELS:
        ps = [p for p in keep if p.startswith(f"{year}_") and set(p.split("_")[2:]) == {a, b}]
        for p in ps:
            ax.annotate(f"{a}–{b} {year}", (gap[p], c0.single[p]), xytext=(6, -10), textcoords="offset points",
                        fontsize=sz["note"] - 2, color=plots.INK2)
    f26 = root / "tables" / "E01_pace_2026.csv"           # T13: the 2026 pairs, within the season (not T1's split)
    if f26.exists():
        W = pd.read_csv(f26).set_index("pair_season"); W = W[W["C0 lap time|eligible"].eq(True)]
        ax.plot(W.gap.abs(), W["C0 lap time|single"], "D", ms=ms, mfc="white", mec=plots.INK3, mew=1.4,
                label="lap time only, one lap, 2026 within the season")
        for p in [q for q in W.index if set(q.split("_")[2:]) == {"HAD", "VER"}]:
            ax.annotate("HAD–VER 2026", (abs(W.gap[p]), W["C0 lap time|single"][p]), xytext=(6, 4),
                        textcoords="offset points", fontsize=sz["note"] - 2, color=plots.INK2)
    ax.axhline(0.5, color=plots.AXIS, lw=0.8, zorder=0)
    ax.set_xlabel("teammates' pace gap, |median lap-time difference| (s per lap)")
    ax.set_ylabel("accuracy, race laps of unseen circuits"); ax.set_ylim(0.3, 1.02); ax.grid(axis="y")
    ax.legend(loc="lower right", fontsize=sz["note"] - 1)
    if slide:
        fig.text(0.07, 0.035, f"One dot per pair-season ({len(keep)}); a same-lap pair compares the two drivers on the "
                 "same lap of the same race, which removes the race's drift in lap time.", fontsize=11, color=plots.INK3)
    save(fig, "F22_pace")


def v4_controls():
    """V4: the controls ladder, C1-LR (and M1 when it exists) single-lap accuracy with 95% CIs."""
    sz = plots.use_style(args.target)
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 4.4))
    title(fig, "Take away pace, traffic, gears or the race: teammates stay far above chance")
    ax = fig.add_axes([0.36, 0.15, 0.50, 0.69] if slide else [0.47, 0.16, 0.36, 0.78])   # room below for the note
    labels, y, plotted = [], 0, []
    have_m1 = False
    dx = 0.12 if slide else 0.22                      # M1's number column, right of C1-LR's (the report axes are narrower)
    for group, rows in CONTROLS:
        labels.append((y, group, True)); y += 1
        for lab, kc, km in rows:
            for k, color, dy in [(kc, plots.BASE if kc[1] == "C0" else plots.CLASSICAL, 0), (km, plots.MODERN, 0.28)]:
                if isinstance(k, str):                # empty by design: say so where M1's number would be
                    ax.text(1.03 + dx, y + dy, k, transform=ax.get_yaxis_transform(), va="center", ha="left",
                            color=plots.INK3, fontsize=sz["note"])
                    continue
                r = ev.report_row(S, *k)
                if r is None:
                    raise SystemExit(f"V4: no summary.csv row for {k}; run that experiment first")
                if r is not None:
                    plots.dot_ci(ax, y + dy, r.value, r.ci_lo, r.ci_hi, color, size=9 if slide else 5)
                    plotted.append((k, ax.lines[-1].get_xdata()[0]))
                    have_m1 |= color == plots.MODERN
                    ax.text(1.03 + (dx if color == plots.MODERN else 0), y + dy, f"{r.value:.3f}",
                            transform=ax.get_yaxis_transform(), va="center", ha="left", color=plots.INK,
                            fontsize=sz["note"], fontfamily="DejaVu Sans Mono")
            labels.append((y, lab, False)); y += 1
        y += 0.4
    ref = ev.summary_row(S, "E01", "C1-LR", "style", "R")
    ax.axvline(0.5, color=plots.BASE, lw=0.8, zorder=0)
    ax.axvline(ref.value, color=plots.INK, lw=0.8, zorder=0)
    ax.text(0.505, -0.9, "chance", color=plots.INK3, fontsize=sz["tick"], va="bottom")
    ax.text(ref.value - 0.005, -0.9, "reference", color=plots.INK, fontsize=sz["tick"], va="bottom", ha="right")
    ax.text(1.03, -0.9, "C1-LR", transform=ax.get_yaxis_transform(), color=plots.INK2, fontsize=sz["tick"],
            va="bottom")
    if have_m1:
        ax.text(1.03 + dx, -0.9, "M1", transform=ax.get_yaxis_transform(), color=plots.INK2, fontsize=sz["tick"],
                va="bottom")
    ax.set_yticks([t[0] for t in labels], [t[1] for t in labels])
    for tick, (_, _, is_group) in zip(ax.get_yticklabels(), labels):
        tick.set_color(plots.INK2 if is_group else plots.INK); tick.set_fontweight("bold" if is_group else "normal")
    ax.set_ylim(y - 0.6, -1.1); ax.set_xlim(0.45, 1.0); ax.set_xticks(np.arange(0.5, 1.01, 0.1))
    ax.grid(axis="x"); ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    ax.set_xlabel("single-lap accuracy (race laps unless the row says otherwise)")
    h = [Line2D([], [], marker="o", ls="", ms=9, mfc=plots.CLASSICAL, mec="white", label="C1-LR (classical)")]
    if have_m1:
        h.append(Line2D([], [], marker="o", ls="", ms=9, mfc=plots.MODERN, mec="white", label="M1 (CNN)"))
    h.append(Line2D([], [], color=plots.INK2, lw=1.5, label="95% CI"))
    if slide:
        fig.legend(handles=h, loc="upper right", bbox_to_anchor=(0.97, 0.93), ncol=len(h), fontsize=sz["tick"])
    else:
        fig.legend(handles=h, loc="lower left", bbox_to_anchor=(0.0, 0.0), ncol=len(h), fontsize=sz["tick"])
    for k, x in plotted:                             # every dot is the summary.csv number, row by row
        assert x == ev.report_row(S, *k).value, k
    print(f"V4: {len(plotted)} dots checked against summary.csv")
    g = ev.report_row(S, "E23", "C1-LR", "grid1024", "R")       # the note that separates the two grid effects
    if slide and g is not None:
        fig.text(0.36, 0.015, f"C1-LR on features from the 1024-point grid: {g.value:.3f} (raw ~4 Hz samples: "
                 f"{ev.report_row(S, 'E01', 'C1-LR', 'style', 'R').value:.3f}),\nso the 200-point row measures the "
                 "coarser grid, not the grid itself.", fontsize=10, color=plots.INK3, va="bottom")
    save(fig, "V4_controls")


def v3_pairs():
    """V3: per pair-season C1-LR accuracy by season, consecutive seasons of a pairing joined."""
    sz = plots.use_style(args.target)
    laps = lp.load_laps(proc(args.subset))
    files = sorted((results(args.subset) / "preds").glob("E01__C1-LR__style__f*__s0.csv.gz"))
    e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    t = ev.pair_table(e[e.ses == "R"]); t = t[t.eligible].copy()
    ref = ev.summary_row(S, "E01", "C1-LR", "style", "R")
    assert abs(t.single.mean() - ref.value) < 1e-9, "the dots' macro mean must equal summary.csv"
    part = t.pair_season.str.split("_", expand=True)
    t["year"] = part[0].astype(int); t["key"] = part[1] + "_" + part[2] + "_" + part[3]
    t["name"] = part[2] + "/" + part[3]
    team = laps.groupby("pair_season").team.agg(lambda s: s.mode()[0])
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 4.0))
    title(fig, f"From {t.single.min():.2f} to {t.single.max():.2f}: the pair matters more than the model")
    ax = fig.add_axes([0.07, 0.10, 0.76, 0.74] if slide else [0.10, 0.12, 0.70, 0.84])
    ms = 8 if slide else 5
    for key, g in t.sort_values("year").groupby("key"):
        hi = key in HIGHLIGHT
        for (_, a), (_, b) in zip(g.iterrows(), g.iloc[1:].iterrows()):
            if b.year - a.year == 1:
                ax.plot([a.year, b.year], [a.single, b.single], color=plots.INK if hi else plots.BASE,
                        lw=2.5 if hi else 1, zorder=3 if hi else 1)
        ax.plot(g.year, g.single, "o", ms=ms, mfc=plots.INK if hi else plots.BASE, mec="white", mew=1,
                zorder=4 if hi else 2)
        if hi:
            last = g.iloc[-1]
            ax.text(last.year + 0.15, last.single, f"{last['name']} · {team[last.pair_season]}",
                    va="center", color=plots.INK, fontsize=sz["note"])
    # the two highest and two lowest pair-seasons, merged when they sit on the same spot
    ext = pd.concat([t.nlargest(2, "single"), t.nsmallest(2, "single")])
    for (year, top), g in ext.groupby(["year", ext.single > ref.value]):
        txt = ", ".join(g.name) + f"  {g.single.mean():.2f}" if g.single.max() - g.single.min() < 0.02 else \
            "  ".join(f"{n} {v:.2f}" for n, v in zip(g.name, g.single))
        ax.annotate(txt, (year, g.single.mean()), xytext=(-12, 10 if top else -14), textcoords="offset points",
                    ha="right", va="center", color=plots.INK2, fontsize=sz["note"] - (1 if slide else 0))
    ax.axhline(ref.value, color=plots.INK2, lw=0.8, zorder=0)
    ax.text(2017.55, ref.value + 0.006, f"all pairs {ref.value:.3f} (E01 C1-LR)", color=plots.INK2,
            fontsize=sz["tick"], va="bottom")
    ax.set_xlim(2017.4, 2025.5); ax.set_xticks(range(2018, 2026))
    ax.set_ylim(0.5, 1.0); ax.set_yticks(np.arange(0.5, 1.01, 0.1)); ax.grid(axis="y")
    ax.set_ylabel("single-lap accuracy, race laps"); ax.tick_params(axis="x", length=0)
    if slide:
        fig.text(0.07, 0.035, f"One dot per teammate pair and season ({len(t)}), C1-LR on unseen circuits; lines "
                 "join the same two drivers in the same team in consecutive seasons.", fontsize=11,
                 color=plots.INK3)
    save(fig, "V3_pairs")


def v1_lap():
    """V1's two laps: --lap, or the clean, clean-air lap of --session where the two teammates' times are
    closest. A is the first driver alphabetically, as in the pair_season name."""
    laps = lp.load_laps(proc(args.subset))
    A, B = sorted(args.drivers)
    s = laps[(laps.session_id == args.session) & laps.driver.isin([A, B])]
    lap = args.lap
    if lap is None:
        j = s[s.clean & s.clean_air].pivot_table(index="lap", columns="driver", values="lap_time_s").dropna()
        lap = int((j[A] - j[B]).abs().idxmin())
    ra, rb = (s[(s.driver == d) & (s.lap == lap)].iloc[0] for d in (A, B))
    print(f"V1: {args.session} lap {lap}: {A} {ra.lap_time_s:.3f} s, {B} {rb.lap_time_s:.3f} s")
    return ra, rb


def v1_duel():
    """V1: where along one lap each of two teammates gained, on the track map and in the traces."""
    sz = plots.use_style(args.target)
    ra, rb = v1_lap()
    X = lp.load_X(proc(args.subset))
    xa, xb = np.asarray(X[ra.name], dtype=np.float64), np.asarray(X[rb.name], dtype=np.float64)
    ta, tb = plots.time_on_grid(xa, ra.length_m), plots.time_on_grid(xb, rb.length_m)
    gap = ra.lap_time_s - rb.lap_time_s
    closure = (ta[-1] - tb[-1]) - gap
    print(f"V1: integrated {ta[-1]:.3f} / {tb[-1]:.3f} s; closure error {closure:+.3f} s")
    assert abs(closure) < 0.05, "the speed-integrated times don't add up to the timed gap"
    # The integrated times drift ~0.03 s per lap (4 Hz samples, float16 speeds), enough to flip a 0.003 s gap.
    # The timing loop gives each total; the speed trace only says where along the lap it was spent.
    ta *= ra.lap_time_s / ta[-1]; tb *= rb.lap_time_s / tb[-1]
    dt = ta - tb                                      # > 0: A is behind at that point
    edges = np.concatenate([[0.0], dt])[::16]         # 65 segment edges, starting at the line
    gain = np.diff(edges)                             # > 0: B gained in that 1/64 of the lap
    assert abs(gain.sum() - (dt[-1] - 0.0)) < 1e-9
    i = np.argmax(np.abs(dt))
    print(f"V1: biggest gap {dt[i]:+.3f} s ({ra.driver} behind if > 0) at {GRID[i] * ra.length_m / 1000:.2f} km")
    x, y = plots.track_xy(ra.session_id, ra)
    pts = np.column_stack([x, y]); pts = np.vstack([pts, pts[:1]])
    z = zn.load_zones(proc(args.subset)); z = z[z.session_id == ra.session_id]
    zi = np.round(z.zone_rel.to_numpy() * len(GRID) - 0.5).astype(int)
    man = pd.read_csv(DATA / "manifest.csv")
    place = man[(man.year == ra.year) & (man.rnd == ra.rnd)].location.iloc[0]
    A, B = ra.driver, rb.driver
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 4.2))
    title(fig, f"Same car, same lap, {abs(gap):.3f} s apart: two different ways to drive {place}")
    # left: the track map, each 1/64 of the lap coloured by who gained there
    ax = fig.add_axes([0.02, 0.22, 0.50, 0.64] if slide else [0.0, 0.17, 0.46, 0.80])
    m = np.abs(gain).max() * 1000
    lc = LineCollection([pts[16 * k:16 * k + 17] for k in range(64)], cmap=plots.delta_cmap, norm=Normalize(-m, m),
                        linewidths=4 if slide else 2.5, capstyle="round")
    lc.set_array(gain * 1000); ax.add_collection(lc)
    ax.scatter(x[zi], y[zi], s=200 if slide else 70, facecolor="white", edgecolor=plots.INK2, lw=0.8, zorder=3)
    for i, cn in zip(zi, z.corner_number):
        if np.isfinite(cn):
            ax.text(x[i], y[i], f"{cn:.0f}", ha="center", va="center", fontsize=sz["tick"] - 2, color=plots.INK,
                    zorder=4)
    ax.set_aspect("equal"); ax.axis("off"); ax.autoscale_view()
    cax = fig.add_axes([0.10, 0.17, 0.34, 0.022] if slide else [0.06, 0.10, 0.34, 0.025])
    cb = fig.colorbar(lc, cax=cax, orientation="horizontal")
    cb.set_label(f"{A} gains  ←     →  {B} gains   (ms per 1/64 of the lap)" if slide else
                 f"{A} gains ← → {B} gains (ms per 1/64 lap)", color=plots.INK2)
    cb.outline.set_visible(False); cax.tick_params(length=0)
    # right: speed, throttle and brake against distance, then the running gap
    km = GRID * ra.length_m / 1000
    hs = [0.25, 0.14, 0.08, 0.14] if slide else [0.26, 0.16, 0.10, 0.18]
    y0, axes = (0.86 if slide else 0.97), []
    for h in hs:
        y0 -= h + (0.02 if slide else 0.025)
        axes.append(fig.add_axes([0.58, y0, 0.35, h] if slide else [0.57, y0, 0.33, h],
                                 sharex=axes[0] if axes else None))
    for ch, (a, name) in enumerate(zip(axes, ["speed (km/h)", "throttle (%)", "brake"])):
        a.plot(km, xa[:, ch], color=plots.DRIVER_A, lw=1.5)
        a.plot(GRID * rb.length_m / 1000, xb[:, ch], color=plots.DRIVER_B, lw=1.5)
        a.set_ylabel(name, rotation=0, ha="right", va="center")
        for i in zi:
            a.axvline(km[i], color=plots.GRID, lw=0.8, zorder=0)
        a.tick_params(axis="x", labelbottom=False)
    for i, cn in zip(zi, z.corner_number):          # corner numbers over the zones, as on the map
        if np.isfinite(cn):
            axes[0].text(km[i], 1.02, f"{cn:.0f}", transform=axes[0].get_xaxis_transform(), ha="center",
                         va="bottom", color=plots.INK3, fontsize=sz["tick"] - 2)
    for k, (d, c) in enumerate([(A, plots.DRIVER_A), (B, plots.DRIVER_B)]):      # direct labels, once
        axes[0].text(1.01, 0.85 - 0.14 * k, d, transform=axes[0].transAxes, color=c, fontsize=sz["note"],
                     weight="bold", va="center")
    axes[2].set_yticks([0, 1], ["off", "on"])
    a = axes[3]
    a.plot(km, dt, color=plots.INK, lw=1.5); a.axhline(0, color=plots.AXIS, lw=0.6, zorder=0)
    a.text(km[-1], dt[-1], f" {dt[-1]:+.3f} s", va="center", ha="left", color=plots.INK, fontsize=sz["note"])
    a.set_ylabel(f"gap (s)\n{A} behind ↑", rotation=0, ha="right", va="center")
    a.set_xlabel("distance along the lap (km)"); a.tick_params(axis="x", labelbottom=True)
    a.set_xlim(0, km[-1])
    if slide:
        fig.text(0.035, 0.03, f"{ra.year} {ra.event}, lap {ra.lap}, both in clean air: {A} {ra.lap_time_s:.3f} s, "
                 f"{B} {rb.lap_time_s:.3f} s. Circles: braking zones, with their corner numbers.", fontsize=11,
                 color=plots.INK3)
    save(fig, "V1_duel")
    if args.anim and not args.quick:
        v1_anim(ra, rb, xa, xb, ta, tb, pts, km)


def v1_anim(ra, rb, xa, xb, ta, tb, pts, km):
    """V1's animation: both cars on the map and cursors on the traces, run on one clock (8 s at 30 fps)."""
    plots.use_style("slide")
    A, B = ra.driver, rb.driver
    kb = GRID * rb.length_m / 1000
    out = results(args.subset) / "figures" / "anim" / "V1_duel.gif"; out.parent.mkdir(parents=True, exist_ok=True)
    for n_frames in (240, 160):                      # VISUALS §1: at most 4 MB, else 160 frames
        fig = plt.figure(figsize=(10, 5.2))
        ax = fig.add_axes([0.0, 0.05, 0.48, 0.80]); ax.plot(pts[:, 0], pts[:, 1], color=plots.BASE, lw=4)
        ax.set_aspect("equal"); ax.axis("off")
        # the cars are metres apart, so A is a ring around B's dot: both stay visible when they overlap
        dots = [ax.plot([], [], "o", ms=14, mfc="none", mec=plots.DRIVER_A, mew=2.5, zorder=3)[0],
                ax.plot([], [], "o", ms=7, color=plots.DRIVER_B, mec="white", mew=0.8, zorder=4)[0]]
        readout = fig.text(0.04, 0.90, "", fontsize=16, color=plots.INK)
        ax.legend(handles=[Line2D([], [], marker="o", ls="", ms=12, mfc="none", mec=plots.DRIVER_A, mew=2.5, label=A),
                           Line2D([], [], marker="o", ls="", ms=7, color=plots.DRIVER_B, label=B)],
                  loc="lower left", bbox_to_anchor=(0.02, 0.0), fontsize=12)
        cursors = []
        for k, (ch, name) in enumerate(zip(range(3), ["speed", "throttle", "brake"])):
            a = fig.add_axes([0.56, 0.66 - 0.28 * k, 0.41, 0.24 if k < 2 else 0.12])
            a.plot(km, xa[:, ch], color=plots.DRIVER_A, lw=1.2); a.plot(kb, xb[:, ch], color=plots.DRIVER_B, lw=1.2)
            a.set_ylabel(name); a.set_xlim(0, km[-1]); a.tick_params(labelbottom=k == 2)
            if k == 2:
                a.set_yticks([0, 1], ["off", "on"]); a.set_xlabel("distance along the lap (km)")
            cursors += [a.axvline(0, color=c, lw=1.2) for c in (plots.DRIVER_A, plots.DRIVER_B)]
        T = np.linspace(0, max(ta[-1], tb[-1]), n_frames)

        def draw(i):
            tau = T[i]
            fa, fb = np.interp(tau, ta, GRID), np.interp(tau, tb, GRID)     # where each car is on the lap
            for d, f in zip(dots, (fa, fb)):
                j = min(int(f * len(GRID)), len(GRID) - 1); d.set_data([pts[j, 0]], [pts[j, 1]])
            for c, f in zip(cursors, [fa, fb] * 3):
                c.set_xdata([f * km[-1]] * 2)
            if i == n_frames - 1:
                win = A if ta[-1] < tb[-1] else B
                readout.set_text(f"{win} first to the line by {abs(ta[-1] - tb[-1]):.3f} s")
            else:                                     # the trailing car's time to reach the leader's spot
                lead, f, t_trail = (A, fa, tb) if fa >= fb else (B, fb, ta)
                readout.set_text(f"{lead} ahead by {max(np.interp(f, GRID, t_trail) - tau, 0):.2f} s")
            return dots + cursors + [readout]

        FuncAnimation(fig, draw, frames=n_frames, blit=False).save(out, writer=PillowWriter(fps=30), dpi=100)
        plt.close(fig)
        mb = out.stat().st_size / 2 ** 20
        print(f"wrote {out} ({n_frames} frames, {mb:.1f} MB)")
        if mb <= 4:
            break


def mean_diff_band(DA, DB, n_boot=1000):
    """Mean(A) - mean(B) per grid point, with a 95% band from resampling laps within each driver (seed 0).
    Multinomial lap counts times the lap matrix is the same resample as drawing indices, without the copies."""
    rng = np.random.default_rng(0)
    WA = rng.multinomial(len(DA), np.full(len(DA), 1 / len(DA)), n_boot)
    WB = rng.multinomial(len(DB), np.full(len(DB), 1 / len(DB)), n_boot)
    lo, hi = np.percentile(WA @ DA / len(DA) - WB @ DB / len(DB), [2.5, 97.5], axis=0)
    return DA.mean(0) - DB.mean(0), lo, hi


def v2_fingerprints():
    """V2: every clean lap of an easy and a hard pair in one race as a barcode of throttle minus the field's
    mean lap, and the mean difference between the two teammates with its band."""
    sz = plots.use_style(args.target)
    laps = lp.load_laps(proc(args.subset)); X = lp.load_X(proc(args.subset))
    m = lp.load_session_means(proc(args.subset))[V2_RACE]
    z = zn.load_zones(proc(args.subset)); z = z[z.session_id == V2_RACE]
    files = sorted((results(args.subset) / "preds").glob("E01__C1-LR__style__f*__s0.csv.gz"))
    e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    acc = ev.pair_table(e[e.ses == "R"]).set_index("pair_season").single
    s = laps[(laps.session_id == V2_RACE) & laps.clean]
    km = GRID * s.length_m.median() / 1000
    zk = km[np.round(z.zone_rel.to_numpy() * len(GRID) - 0.5).astype(int)]
    # (channel, name, colour limit): the slide shows throttle; the report stacks brake under it
    chans = [(1, "throttle", 30)] + ([] if slide else [(2, "brake", 0.5)])
    hs = ([0.06, 0.37, 0.16] if slide else [0.05, 0.27, 0.19, 0.15])
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 6.4))
    title(fig, "Easy pairs differ at the same corners every lap; hard pairs differ less")
    if slide:
        fig.text(0.035, 0.885, f"Every clean lap of two pairs in one race ({s.year.iloc[0]} {s.event.iloc[0]}): "
                 "throttle minus the field's mean lap at the same point on track.", fontsize=12, color=plots.INK3)
    cmap = plots.dev_cmap.copy(); cmap.set_bad("white")                     # the gap between the two drivers
    marked, diff_axes = {}, []
    for c, ps in enumerate(V2_PAIRS):
        A, B = ps.split("_")[2:]
        rows = [s[(s.driver == d) & (s.pair_season == ps)].sort_values("lap") for d in (A, B)]
        x0, y0 = (0.10 + 0.46 * c if slide else 0.13 + 0.45 * c), (0.82 if slide else 0.97)
        w = 0.38 if slide else 0.38
        axes = []
        for h in hs:
            y0 -= h + (0.025 if slide else 0.03)
            axes.append(fig.add_axes([x0, y0, w, h], sharex=axes[0] if axes else None))
        # row 1: where on the lap we are (the field's mean speed, zones with their corner numbers)
        a = axes[0]; a.plot(km, m[:, 0], color=plots.INK3, lw=1)
        for k, cn in zip(zk, z.corner_number):
            a.axvline(k, color=plots.GRID, lw=0.8, zorder=0)
            if np.isfinite(cn):
                a.text(k, 1.04, f"{cn:.0f}", transform=a.get_xaxis_transform(), ha="center", va="bottom",
                       color=plots.INK3, fontsize=sz["tick"] - 2)
        a.set_yticks([]); a.spines["left"].set_visible(False); a.tick_params(labelbottom=False, length=0)
        a.set_title(f"{A} vs {B} · single-lap accuracy {acc[ps]:.2f}", loc="left", pad=18 if slide else 12,
                    fontsize=sz["label"], color=plots.INK)
        # the barcodes: one row per lap, A's laps on top in lap order, a 3-row gap, then B's
        for a, (ch, name, lim) in zip(axes[1:], chans):
            D = [np.asarray(X[r.index.to_numpy()][:, :, ch], dtype=np.float64) - m[:, ch] for r in rows]
            img = np.vstack([D[0], np.full((3, len(GRID)), np.nan), D[1]])
            clipped = (np.abs(np.vstack(D)) > lim).mean()
            print(f"V2 {A}/{B} {name}: {len(D[0])} + {len(D[1])} laps, {clipped:.1%} of cells clipped at ±{lim}")
            assert [len(d) for d in D] == [len(r) for r in rows]
            im = a.imshow(img, cmap=cmap, vmin=-lim, vmax=lim, aspect="auto", interpolation="nearest",
                          extent=[0, km[-1], len(img), 0])
            for d, ymid in [(A, len(D[0]) / 2), (B, len(D[0]) + 3 + len(D[1]) / 2)]:
                a.text(-0.01, ymid, d, transform=a.get_yaxis_transform(), ha="right", va="center",
                       color=plots.INK, fontsize=sz["note"])
            a.set_yticks([]); a.tick_params(labelbottom=False, length=0)
            [sp.set_visible(False) for sp in a.spines.values()]
            if not slide:
                a.text(1.01, 0.5, name, transform=a.transAxes, rotation=-90, va="center", color=plots.INK2)
            if ch == 1:
                DA, DB = D
        # the mean difference with its band; grey wash where the band excludes 0 and the gap is >= V2_MIN_GAP.
        # Without the floor 839 and 608 of 1024 points were marked, mostly straights where both sit at ~100%
        # and a sub-point gap repeats every lap
        a = axes[-1]; diff, lo, hi = mean_diff_band(DA, DB)
        sig = ((lo > 0) | (hi < 0)) & (np.abs(diff) >= V2_MIN_GAP); marked[ps] = int(sig.sum())
        peaks = [diff[w][np.argmax(np.abs(diff[w]))] for w in ((km >= k - 0.3) & (km <= k) for k in zk)]
        print(f"V2 {A}-{B}: biggest throttle gap in the 300 m into each zone (the lift):",
              " ".join(f"{v:+.0f}" for v in peaks))
        a.fill_between(km, 0, 1, where=sig, transform=a.get_xaxis_transform(), color=plots.GRID, lw=0, zorder=0)
        a.fill_between(km, lo, hi, color=plots.INK2, alpha=0.2, lw=0)
        a.plot(km, diff, color=plots.INK, lw=1.2); a.axhline(0, color=plots.AXIS, lw=0.6)
        a.text(0.01, 0.95, f"{A} − {B}", transform=a.transAxes, va="top", color=plots.INK2, fontsize=sz["tick"])
        a.set_xlim(0, km[-1]); a.set_xlabel("distance along the lap (km)")
        if c == 0:
            a.set_ylabel("throttle gap\n(% points)")
        diff_axes.append(a)
    lim = max(abs(v) for a in diff_axes for v in a.get_ylim())
    for a in diff_axes:                               # one scale, so the two pairs' gaps compare by eye
        a.set_ylim(-lim, lim)
    cax = fig.add_axes([0.10, 0.035, 0.16, 0.018] if slide else [0.13, 0.085, 0.25, 0.012])
    cb = fig.colorbar(im if slide else axes[1].images[0], cax=cax, orientation="horizontal", extend="both")
    cb.outline.set_visible(False); cax.tick_params(length=0)
    fig.text(0.275 if slide else 0.40, 0.044 if slide else 0.091, "barcodes: throttle vs the field (% points), "
             "violet below, amber above" if slide else "barcodes vs the field: throttle (% points; brake ±0.5)\n"
             "violet below, amber above", va="center", fontsize=sz["tick"] - (1 if slide else 0), color=plots.INK2)
    if slide:
        fig.text(0.965, 0.03, f"grey wash: the mean gap is ≥ {V2_MIN_GAP} points and its 95% band\n(1000 "
                 "resamples of laps) excludes 0", ha="right", va="bottom", fontsize=10, color=plots.INK3)
    easy, hard = (marked[p] for p in V2_PAIRS)
    print(f"V2: marked points (gap >= {V2_MIN_GAP}, band excludes 0): {easy} ({V2_PAIRS[0]}) vs {hard} "
          f"({V2_PAIRS[1]}) of {len(GRID)}")
    if easy <= hard:
        print("V2: WARNING the easy pair doesn't have more marked points: the title isn't supported")
    save(fig, "V2_fingerprints")


def zone_trace(Z, k, alpha):
    """The typical zone moved alpha * 2 sd along PC k (0-based), in real units: (100, 3) speed, throttle, brake."""
    v = Z["components"][k].reshape(100, 3) * 2 * np.sqrt(Z["explained_variance"][k])
    return Z["base"] + Z["sd"] * (Z["mean"].reshape(100, 3) + alpha * v)


def driver_pcs(laps, P, year=2024, min_races=8):
    """Mean PC1 and PC3 per driver of each pair-season of `year` where both drivers did >= min_races races
    (one full-time pairing per team; stand-ins drop out), over their clean race laps, with a 95% CI from
    1000 bootstrap draws of races (seed 0), as in E09_pcs.md."""
    r = laps[laps.clean & (laps.ses == "R") & (laps.year == year) & laps.pair_season.notna()].merge(P, on="lap_uid")
    races = r.groupby(["pair_season", "driver"]).session_id.nunique().groupby("pair_season").min()
    r = r[r.pair_season.isin(races[races >= min_races].index)]
    rng, rows = np.random.default_rng(0), []
    for (ps, drv), g in r.groupby(["pair_season", "driver"]):
        S = g.groupby("session_id")[["pc1", "pc3"]].sum().to_numpy(); n = g.groupby("session_id").size().to_numpy()
        i = rng.integers(0, len(n), (1000, len(n)))
        lo, hi = np.percentile(S[i].sum(1) / n[i].sum(1)[:, None], [2.5, 97.5], axis=0)
        m = S.sum(0) / n.sum()
        rows.append(dict(pair_season=ps, team=ps.split("_")[1], driver=drv, pc1=m[0], pc3=m[1], pc1_lo=lo[0],
                         pc1_hi=hi[0], pc3_lo=lo[1], pc3_hi=hi[1]))
    return pd.DataFrame(rows)


def between_share(T, pc):
    """Share of the spread in one PC that lies between teams: var(team means) / (that + mean ((A - B) / 2)^2)."""
    g = T.groupby("pair_season")[pc]
    between = g.mean().var(ddof=0); within = (g.agg(lambda x: (x.iloc[0] - x.iloc[1]) / 2) ** 2).mean()
    return between / (between + within)


def v5_eigen():
    """V5: what PC1 and PC3 do to a corner, and where each 2024 driver sits on the two."""
    sz = plots.use_style(args.target)
    Z = dict(np.load(results(args.subset) / "tables" / "E09_pca_f0.npz"))
    P = pd.read_csv(proc(args.subset) / "e09_lap_pcs_f0.csv.gz")
    T = driver_pcs(lp.load_laps(proc(args.subset)), P)
    share = {pc: between_share(T, pc) for pc in ("pc1", "pc3")}
    print(f"V5: {T.pair_season.nunique()} pair-seasons; between-team share PC1 {share['pc1']:.0%}, PC3 {share['pc3']:.0%}")
    # checks: the dots of the pairs in E09_pcs.md are the table's means; alpha = +-1 is F-PCA's +-2 sd
    for line in (results(args.subset) / "tables" / "E09_pcs.md").read_text().splitlines():
        if line.startswith("| 20"):
            ps, drv, pc1, _, pc3 = [c.strip() for c in line.strip("|").split("|")][:5]
            r = T[(T.pair_season == ps) & (T.driver == drv)].iloc[0]
            assert f"{r.pc1:+.2f}" == pc1.split()[0] and f"{r.pc3:+.2f}" == pc3.split()[0], (ps, drv)
    for k in (0, 2):
        v = Z["components"][k].reshape(100, 3) * 2 * np.sqrt(Z["explained_variance"][k])
        m = Z["mean"].reshape(100, 3)
        assert np.allclose(zone_trace(Z, k, 1), Z["base"] + Z["sd"] * (m + v))
        assert np.allclose(zone_trace(Z, k, -1), Z["base"] + Z["sd"] * (m - v))
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 4.2))
    title(fig, f"Braking later is mostly the car ({share['pc1']:.0%} between teams); braking deeper less so "
               f"({share['pc3']:.0%})")
    if slide:
        fig.text(0.035, 0.885, "Eigen-braking-zones (E09, fold 0): what the two shapes do to a corner, and where each "
                 "2024 driver sits on them.", fontsize=12, color=plots.INK3)
    # panel A: what a positive score does to a corner
    names = {0: "PC1 · brakes later", 2: "PC3 · brakes deeper into the corner" if slide else "PC3 · brakes deeper"}
    first = {}                                        # column 0's axes, so each row shares its y scale
    for c, k in enumerate((0, 2)):
        x0 = (0.08 + 0.20 * c) if slide else (0.08 + 0.21 * c)
        for ch, (h, y0, lab) in enumerate([(0.22, 0.58, "speed\n(km/h)"), (0.17, 0.37, "throttle\n(%)"),
                                           (0.13, 0.20, "brake")] if slide else
                                          [(0.25, 0.66, "speed"), (0.20, 0.42, "throttle"), (0.16, 0.22, "brake")]):
            a = fig.add_axes([x0, y0, 0.17 if slide else 0.18, h], sharey=first.get(ch))
            first.setdefault(ch, a)
            a.plot(zn.OFF, Z["base"][:, ch], color=plots.BASE, lw=2.5)
            a.plot(zn.OFF, zone_trace(Z, k, 1)[:, ch], color=plots.INK, lw=1.5)
            a.axvline(0, color=plots.GRID, lw=0.8, zorder=0)
            a.tick_params(labelbottom=ch == 2, labelleft=c == 0)
            if c == 0:
                a.set_ylabel(lab, fontsize=sz["tick"])
            if ch == 0:
                a.set_title(f"{names[k]}\n{Z['ratio'][k]:.0%} of the variance", loc="left", fontsize=sz["tick"],
                            color=plots.INK)
            if ch == 2:
                a.set_xlabel("m from the corner", fontsize=sz["tick"])
    fig.legend(handles=[Line2D([], [], color=plots.BASE, lw=2.5, label="typical corner"),
                        Line2D([], [], color=plots.INK, lw=1.5, label="a score of +2 sd on that PC")],
               loc="lower left", bbox_to_anchor=(0.07, 0.02 if slide else 0.0), ncol=2, fontsize=sz["tick"] - 1)
    # panel B: each driver's mean PC1 and PC3; teammates joined
    ax = fig.add_axes([0.56, 0.20, 0.41, 0.63] if slide else [0.56, 0.12, 0.42, 0.84])
    rx, ry = np.ptp(T.pc1), np.ptp(T.pc3)
    hi_teams = {"FER", "MER"}
    for ps, g in T.groupby("pair_season"):
        hl = g.team.iloc[0] in hi_teams; col = plots.INK if hl else plots.BASE
        ax.plot(g.pc1, g.pc3, color=col, lw=1.5, zorder=2 if hl else 1)
        for r, mate in zip(g.itertuples(), g.iloc[::-1].itertuples()):
            ax.plot([r.pc1_lo, r.pc1_hi], [r.pc3, r.pc3], color=col, lw=0.8, zorder=1)
            ax.plot([r.pc1, r.pc1], [r.pc3_lo, r.pc3_hi], color=col, lw=0.8, zorder=1)
            ax.plot(r.pc1, r.pc3, "o", ms=8 if slide else 5, mfc=col, mec="white", mew=1, zorder=3)
            ux, uy = (r.pc1 - mate.pc1) / rx, (r.pc3 - mate.pc3) / ry   # label on the side away from the teammate
            u = np.hypot(ux, uy) or 1.0; ux, uy = ux / u, uy / u
            dx, dy, ha, va = V5_LABELS.get(r.driver, (7 * ux, 7 * uy, "left" if ux >= 0 else "right",
                                                      "bottom" if uy >= 0 else "top"))
            ax.annotate(r.driver, (r.pc1, r.pc3), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                        color=plots.INK if hl else plots.INK2, fontsize=sz["tick"] - (1 if slide else 0),
                        weight="bold" if hl else "normal")
    ax.axhline(0, color=plots.GRID, lw=0.6, zorder=0); ax.axvline(0, color=plots.GRID, lw=0.6, zorder=0)
    ax.set_xlabel("mean PC1 score (brakes later →)"); ax.set_ylabel("mean PC3 score (brakes deeper →)")
    if slide:
        fig.text(0.56, 0.02, "One dot per 2024 driver (clean race laps, each team's full-time pair); 95% CIs\n"
                 "from a bootstrap over races. 0 is the field's average at that corner.\n"
                 "Between-team share = var(team means) / (that + mean ((A − B) / 2)²).", fontsize=10,
                 color=plots.INK3, va="bottom")
    save(fig, "V5_eigen")
    if args.anim and not args.quick:
        v5_anim(Z)


def v5_anim(Z, n=60):
    """V5's morph: the typical corner pushed back and forth along PC1, then PC3 (alpha = sin of the phase)."""
    plots.use_style("slide")
    out = results(args.subset) / "figures" / "anim" / "V5_morph.gif"; out.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(3, 1, figsize=(8, 5.6), sharex=True, gridspec_kw=dict(height_ratios=[3, 2, 1.5]))
    lines = []
    for ch, (a, lab) in enumerate(zip(axes, ["speed (km/h)", "throttle (%)", "brake"])):
        a.plot(zn.OFF, Z["base"][:, ch], color=plots.BASE, lw=2.5)
        lines.append(a.plot([], [], color=plots.INK, lw=1.8)[0])
        lim = np.concatenate([zone_trace(Z, k, s)[:, ch] for k in (0, 2) for s in (-1, 1)])
        a.set_ylim(lim.min() - 0.05 * np.ptp(lim), lim.max() + 0.05 * np.ptp(lim))
        a.set_ylabel(lab, fontsize=12); a.axvline(0, color=plots.GRID, lw=0.8, zorder=0)
    axes[-1].set_xlabel("m from the corner"); axes[0].set_xlim(zn.OFF[0], zn.OFF[-1])
    cap = fig.text(0.10, 0.95, "", fontsize=16, color=plots.INK, va="top")
    fig.subplots_adjust(top=0.86, left=0.14, right=0.97, bottom=0.10)
    names = {0: "PC1 · brakes later", 2: "PC3 · brakes deeper into the corner"}

    def draw(i):
        k = (0, 2)[i // n]; alpha = np.sin(2 * np.pi * (i % n) / n)
        tr = zone_trace(Z, k, alpha)
        for ch, ln in enumerate(lines):
            ln.set_data(zn.OFF, tr[:, ch])
        cap.set_text(f"{names[k]}   (score {2 * alpha:+.1f} sd)")
        return lines + [cap]

    FuncAnimation(fig, draw, frames=2 * n, blit=False).save(out, writer=PillowWriter(fps=20), dpi=100)
    plt.close(fig); print(f"wrote {out} ({2 * n} frames, {out.stat().st_size / 2 ** 20:.1f} MB)")


F24_CASE = ("2021_01_R", 3, "VER", "brake_onset_m", "2021_RBR_PER_VER")   # session, zone, driver drawn, E21 row shown


def f24_zone():
    """F24 (T17): one real braking window (speed, throttle, gear and RPM, -300 m to +195 m around the zone) with each
    of the 10 F-zone features (Appendix C2) drawn where zones.zone_features measures it, and E21's readable
    difference for that corner underneath."""
    sid, zi, drv, feat, ps = F24_CASE
    sz = plots.use_style(args.target); out_ = proc(args.subset)
    laps = lp.load_laps(out_); idx = pd.read_csv(out_ / "zone_index.csv.gz"); Xz = zn.load_X_zone(out_)
    L = laps[(laps.session_id == sid) & (laps.driver == drv) & laps.clean & (laps.ses == "R")]
    rows = idx.index[(idx.zone_idx == zi) & idx.lap_uid.isin(L.lap_uid)].to_numpy()
    F = pd.DataFrame([zn.zone_features(Xz[r].astype(float)) or {} for r in rows], index=rows).dropna()
    r = (F.brake_onset_m - F.brake_onset_m.median()).abs().idxmin()          # VER's most typical lap here
    w = Xz[r].astype(float); f = F.loc[r]; v, thr, brk, gear, rpm = w.T
    ia = zn.APEX.start + int(np.argmin(v[zn.APEX])); x = zn.OFF - zn.OFF[ia]              # metres from the apex
    on = brk > 0.5; b0 = ia - int(f.brake_onset_m / 5)
    fig, (a1, a2, a3) = plt.subplots(3, 1, sharex=True, figsize=sz["fig"] if slide else (6.5, 6.0),
                                     gridspec_kw=dict(height_ratios=[2.2, 1.2, 1.2]))
    title(fig, f"Ten numbers per corner: the zone features on one of {drv}'s laps into {laps.circuit[L.index[0]]} "
          f"T8 ({sid[:4]})")
    for a in (a1, a2, a3):
        a.fill_between(x, 0, 1, where=on, transform=a.get_xaxis_transform(), color="#f6d8d0", step="mid", zorder=0)
        a.axvline(0, color=plots.INK3, lw=0.8, ls=":")
    a1.plot(x, v, color=plots.INK, lw=2)
    a1.plot([0], [f.v_apex], "o", color=plots.DRIVER_B, ms=8)
    a1.annotate(f"v_apex {f.v_apex:.0f} km/h", (0, f.v_apex), (14, 4), textcoords="offset points", fontsize=sz["note"],
                color=plots.DRIVER_B)
    y = v.max() + 8
    a1.annotate("", (x[b0], y), (0, y), arrowprops=dict(arrowstyle="<->", color=plots.DRIVER_A))
    a1.text(x[b0] / 2, y + 4, f"brake_onset_m {f.brake_onset_m:.0f} m before the apex", ha="center", fontsize=sz["note"],
            color=plots.DRIVER_A)
    a1.text(x[0] + 5, v[:b0].min() - 30, f"braking (shaded): brake_len_s {f.brake_len_s:.2f} s\n"
            f"decel_mean {f.decel_mean:.0f} m/s², decel_peak {f.decel_peak:.0f} m/s²", fontsize=sz["note"], va="center")
    a1.set_ylabel("speed (km/h)"); a1.set_ylim(v.min() - 15, y + 18)
    a2.plot(x, thr, color=plots.MODERN, lw=2); a2.set_ylabel("throttle (%)"); a2.set_ylim(-5, 115)
    coast = (thr <= 10) & ~on & (np.arange(len(v)) < ia)
    if coast.any():
        a2.fill_between(x, 0, 100, where=coast, color="#e1e0d9", step="mid")
        a2.text(x[coast].mean(), 50, f"coast_m {f.coast_m:.0f} m", ha="center", fontsize=sz["note"])
    for name, val, yy in [("thr_on_m", f.thr_on_m, 30), ("thr_full_m", f.thr_full_m, 85)]:
        if np.isfinite(val):
            a2.axvline(val, color=plots.MODERN, lw=1, ls="--")
            a2.text(val + 3, yy, f"{name} {val:.0f} m after the apex", fontsize=sz["note"], color=plots.MODERN)
    a3.step(x, np.round(gear), where="mid", color=plots.INK2, lw=2); a3.set_ylabel("gear")
    a3.text(6, np.round(gear).min() + 0.25, f"gear_min {f.gear_min:.0f}", ha="left", fontsize=sz["note"])
    r3 = a3.twinx(); r3.plot(x, rpm, color=plots.INK3, lw=1); r3.set_ylabel("rpm", color=plots.INK3)
    dn = np.flatnonzero(np.diff(np.round(gear)) < 0) + 1
    r3.plot(x[dn], rpm[dn], "v", color=plots.DRIVER_B, ms=7)
    r3.text(x[dn].min() - 8 if len(dn) else 0, rpm[dn].mean() if len(dn) else rpm.max(),
            f"downshift_rpm {f.downshift_rpm:.0f}\n(mean rpm at ▼)", ha="right", va="center", fontsize=sz["note"],
            color=plots.DRIVER_B)
    a3.set_xlabel("metres from the apex (the speed minimum)")
    D = pd.read_csv(results(args.subset) / "tables" / "E21_differences.csv")
    d = D[(D.pair_season == ps) & (D.session_id == sid) & (D.zone_idx == zi) & (D.feature == feat)]
    if len(d):
        d = d.iloc[0]
        txt = (f"E21 at this corner: {d.A} starts braking {abs(d['diff']):.1f} ± {d.se:.1f} m "
               f"{'earlier' if d['diff'] > 0 else 'later'} than {d.B} (n = {d.n} laps, t = {d.t:.1f})")
        fig.text(0.035 if slide else 0.01, 0.02, txt, fontsize=sz["label"], color=plots.INK)
    fig.subplots_adjust(top=0.86 if slide else 0.97, bottom=0.12, left=0.08, right=0.92, hspace=0.12)
    save(fig, "F24_zone_features")


def f1_pipeline():
    """F1 (T26): the pipeline as six boxes, with the counts read from BUILD_INFO.json and the T1 folds."""
    sz = plots.use_style(args.target)
    info = json.loads((proc(args.subset) / "BUILD_INFO.json").read_text())
    folds = len(json.loads((Path(__file__).resolve().parent.parent / "splits" / "t1_folds.json").read_text()))
    steps = [("FastF1 telemetry", f"{info['sessions']} sessions, 2018–2025:\nraces, sprints, qualifying"),
             ("Clean laps", f"{info['relaxed']:,} laps, {info['clean']:,}\nafter the lap filters (F2)"),
             ("One lap, two views", "speed, throttle, brake, gear, RPM\non 1024 distance points, and\n12 lap features; centred per session"),
             ("Unseen circuits", f"{info['pair_seasons']} teammate pair-seasons;\n{folds} folds, each tested on circuits\nthe model never trained on"),
             ("Models", "classical: lap time, LR, LDA, SVM,\nRF, one global model; deep: CNN,\nGRU, LSTM, Transformer"),
             ("Score", "which teammate drove this lap?\naccuracy and macro-F1,\n95% CI over circuits")]
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 3.0))
    title(fig, "From telemetry to one question: which teammate drove this lap?")
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.80] if slide else [0.0, 0.0, 1.0, 1.0]); ax.set_axis_off()
    ax.set_xlim(0, 3); ax.set_ylim(0, 2)
    w, h, top, bot = 0.88, 0.70, 1.24, 0.06
    for i, (head, body) in enumerate(steps):
        x, y = 0.06 + (i % 3), top if i < 3 else bot
        ax.add_patch(plt.Rectangle((x, y), w, h, fc="white", ec=plots.INK3, lw=0.8))
        ax.text(x + 0.04, y + h - 0.07, f"{i + 1}  {head}", fontsize=sz["note"], color=plots.INK, va="top", weight="bold")
        ax.text(x + 0.04, y + h - 0.25, body, fontsize=sz["note"] - 2, color=plots.INK2, va="top", linespacing=1.35)
        if i % 3 < 2:
            ax.annotate("", (x + w + 0.11, y + h / 2), (x + w + 0.01, y + h / 2),
                        arrowprops=dict(arrowstyle="-|>", color=plots.INK3, lw=0.8))
    mid = (top + bot + h) / 2                         # box 3 down, left along the gap, down into box 4
    ax.plot([2.06 + w / 2, 2.06 + w / 2, 0.06 + w / 2], [top - 0.01, mid, mid], color=plots.INK3, lw=0.8)
    ax.annotate("", (0.06 + w / 2, bot + h + 0.01), (0.06 + w / 2, mid), arrowprops=dict(arrowstyle="-|>", color=plots.INK3, lw=0.8))
    save(fig, "F1_pipeline")

def v10_follow():
    """V10 (T26): does style follow the driver? A: first-time pairings (E17, M1 full) against their T1 accuracy, ordered
    by distance in the teammate graph. B: the continuing 2026 pairs, 2025 T1 accuracy to 2026 accuracy (E25, M1 full).
    The shares kept are the portability ladder's (portability.csv), so the slide and F26 quote one number."""
    sz = plots.use_style(args.target)
    tab = results(args.subset) / "tables"
    P = pd.read_csv(tab / "portability.csv")
    share = lambda src: P[(P.source == src) & (P.model == "M1") & (P.input == "full")].iloc[0]
    s17, s25 = share("E17"), share("E25")
    A = pd.read_csv(tab / "E17.csv")
    A = A[(A.model == "M1") & (A.variant == "full") & (A.split == "R") & A.eligible]
    A = A.sort_values(["graph_distance", "season", "pairing"], ascending=[False, True, True]).reset_index(drop=True)
    B = pd.read_csv(tab / "E25.csv")
    B = B[(B.model == "M1") & (B.variant == "full") & (B.split == "R") & B.eligible & (B.group == "continuing")]
    B = B[B.t1_2025.notna()].sort_values("single").reset_index(drop=True)   # LAW/VER has no 2025 bound (under 20 laps)
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 3.8))
    title(fig, f"Style follows the driver, in part: {s17.share:.0%} survives a new teammate, {s25.share:.0%} the 2026 cars")
    a = fig.add_axes([0.20, 0.13, 0.36, 0.62] if slide else [0.26, 0.12, 0.36, 0.76])
    b = fig.add_axes([0.68, 0.13, 0.20, 0.62] if slide else [0.73, 0.12, 0.15, 0.76])
    ms = 9 if slide else 5
    for i, r in A.iterrows():
        if np.isfinite(r.t1_e03):
            a.plot([r.t1_e03], [i], "|", ms=ms * 1.6, mew=2, color=plots.INK3)
        else:                                         # under 20 T1 laps for a driver: no bound, left out of the share
            a.text(r.single + 0.02, i, "no T1 bound (too few laps); not in the share", va="center",
                   fontsize=sz["note"] - 3, color=plots.INK3)
        plots.dot_ci(a, i, r.single, None, None, plots.MODERN, size=ms)
    a.axvline(0.5, color=plots.BASE, lw=0.8, zorder=0)
    a.set_yticks(range(len(A)), [f"{r.pairing.replace('/', '–')} {r.season} · distance {r.graph_distance}" for r in A.itertuples()])
    a.set_xlim(0.35, 1.0); a.set_ylim(-0.7, len(A) - 0.3); a.grid(axis="x")
    a.tick_params(axis="y", length=0, colors=plots.INK2); a.spines["left"].set_visible(False)
    a.set_xlabel("single-lap accuracy, race laps")
    a.set_title((f"A  First-time teammates, predicted from earlier pairings\n● CNN    | the same pair's T1 accuracy\n"
                 f"{s17.score:.3f} of {s17.bound:.3f}: " if slide else "A  First-time teammates (●), T1 (|)\n") +
                f"{s17.share:.0%} kept [{s17.lo:.0%}, {s17.hi:.0%}]",
                loc="left", fontsize=sz["note"], color=plots.INK2)
    ly = list(B.single)
    for k in range(1, len(ly)):                       # labels at least 0.022 apart, pushed upwards
        ly[k] = max(ly[k], ly[k - 1] + 0.022)
    for r, y in zip(B.itertuples(), ly):
        b.plot([0, 1], [r.t1_2025, r.single], "-o", color=plots.MODERN, ms=ms * 0.7, lw=1.2, mec="white")
        b.text(1.06, y, r.pair.replace("/", "–"), va="center", fontsize=sz["note"] - 2, color=plots.INK2)
    b.axhline(0.5, color=plots.BASE, lw=0.8, zorder=0)
    b.set_xticks([0, 1], ["2025 (T1)", "2026"]); b.set_xlim(-0.15, 1.0)
    b.set_ylim(0.45, 1.0); b.grid(axis="y"); b.spines["bottom"].set_visible(False); b.tick_params(axis="x", length=0)
    b.set_title((f"B  The same pairs in the 2026 cars,\nwith a CNN trained on 2018–25\n{s25.score:.3f} of {s25.bound:.3f}: "
                 if slide else "B  The 2026 cars\n") + f"{s25.share:.0%} kept [{s25.lo:.0%}, {s25.hi:.0%}]", loc="left", fontsize=sz["note"], color=plots.INK2)
    if slide:
        fig.text(0.035, 0.02, f"Share kept = (mean accuracy − 0.5) / (mean T1 accuracy − 0.5) over the pairs, 95% CI from resampling pairs "
                 f"({int(s17.pairs)} and {int(s25.pairs)} pairs). Distance: steps in the teammate graph between the two drivers.",
                 fontsize=10, color=plots.INK3)
    save(fig, "V10_follow")


for f in args.fig:
    {"V1": v1_duel, "V2": v2_fingerprints, "V3": v3_pairs, "V4": v4_controls, "V5": v5_eigen, "V6": v6_answer,
     "F22": f22_pace, "F24": f24_zone, "F1": f1_pipeline, "V10": v10_follow}[f]()
