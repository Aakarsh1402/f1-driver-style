"""P6.4: the mid-eval figures (docs/VISUALS.md §1). Each figure's title is its finding, as measured.

    python scripts/80_visuals.py --fig V6 V4 V3                 -> results/figures/V6_answer.png, ...
    python scripts/80_visuals.py --fig V6 --target report       (6.5 in wide, no title)
    python scripts/80_visuals.py --fig V6 V4 V3 --quick         (72 dpi, output discarded)

Accuracy numbers come only from results/summary.csv or from evaluate.pair_table on the prediction files.
"""
import argparse
import sys
import tempfile
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402
from matplotlib.lines import Line2D                                           # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, plots                         # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

# V6's ladder: (label, exp, model, variant, family); variant None = the experiment's only one (N's rows)
LADDER = [("lap time only (C0)", "E01", "C0", "style", "base"), ("logistic regression", "E01", "C1-LR", "style", "cl"),
          ("LDA", "E01", "C1-LDA", "style", "cl"), ("RBF-SVM", "E01", "C1-SVM", "style", "cl"),
          ("random forest", "E01", "C1-RF", "style", "cl"), ("one global model (C2)", "E02", "C2", "style", "cl"),
          ("logistic regression + corners", "E08", "C1-LR", "style_zf", "cl"),
          ("global model + corners", "E08", "C2", "style_zf", "cl"),
          ("eigen-braking-zones (C3)", "E09", "C3", "pca8", "cl"), ("1D CNN (M1)", "E03", "M1", None, "mo"),
          ("patch Transformer (M2)", "E04", "M2", None, "mo"), ("InceptionTime-lite (M1b)", "E04", "M1b", None, "mo")]
COLOR = {"cl": plots.CLASSICAL, "mo": plots.MODERN, "base": plots.BASE}
# V4: groups of (label, C1-LR key, M1 key); a key is (exp, model, variant, split)
CONTROLS = [
    ("Reference", [("All 12 lap features", ("E01", "C1-LR", "style", "R"), ("E03", "M1", None, "R"))]),
    ("Take information away", [
        ("Pedals only", ("E07", "C1-LR", "pedal", "R"), ("E07", "M1", "stb", "R")),
        ("Gears and RPM only", ("E07", "C1-LR", "gear_rpm", "R"), ("E07", "M1", "gear_rpm", "R")),
        ("No session centring", ("E07", "C1-LR", "style_uncentred", "R"), ("E07", "M1", "all_uncentred", "R")),
        ("200 points instead of 1024", None, ("E23", "M1", "grid200", "R"))]),
    ("Change the test", [
        ("Clean-air laps only", ("E05", "C1-LR", "style", "R_clean_air"), ("E05", "M1", None, "R_clean_air")),
        ("Trained on races, tested on qualifying", ("E06", "C1-LR", "style", "Q"), ("E06", "M1", None, "Q"))]),
    ("Add information", [
        ("+ pace (lap time, speeds)", ("E07", "C1-LR", "style_pace", "R"), None),
        ("+ corner features", ("E08", "C1-LR", "style_zf", "R"), None)]),
    ("Baseline", [("Lap time only", ("E01", "C0", "style", "R"), None)])]
HIGHLIGHT = ["FER_LEC_SAI", "MER_HAM_RUS", "HAA_HUL_MAG"]          # V3: the easy end, the middle, the hard end

ap = argparse.ArgumentParser()
ap.add_argument("--fig", nargs="+", choices=["V3", "V4", "V6"], required=True)
ap.add_argument("--target", choices=["slide", "report"], default="slide")
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="72 dpi, no animation, output discarded")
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
        r, p = (ev.summary_row(S, exp, model, variant, "R", m) for m in ("single", "pairs"))
        if r is not None:
            rows.append(dict(label=label, exp=exp, fam=fam, v=r.value, lo=r.ci_lo, hi=r.ci_hi, pairs=p.value))
    T = pd.DataFrame(rows).sort_values("v").reset_index(drop=True)
    best = T.iloc[-1]
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 3.6))
    title(fig, "One lap is enough to tell teammates apart on an unseen circuit")
    ax = fig.add_axes([0.57, 0.13, 0.40, 0.66] if slide else [0.36, 0.14, 0.60, 0.74])
    for i, r in T.iterrows():
        plots.dot_ci(ax, i, r.v, r.lo, r.hi, COLOR[r.fam], size=10 if slide else 6)
        plots.dot_ci(ax, i, r.pairs, None, None, COLOR[r.fam], hollow=True, size=10 if slide else 6)
    for i in (0, len(T) - 1):                         # values only at the extremes
        ax.text(T.v[i], i + 0.3, f"{T.v[i]:.3f}", ha="center", va="bottom", fontsize=sz["note"], color=plots.INK)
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
    ref = ev.summary_row(S, best.exp, *next((m, v) for lab, e, m, v, _ in LADDER if lab == best.label), "R")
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


def v4_controls():
    """V4: the controls ladder, C1-LR (and M1 when it exists) single-lap accuracy with 95% CIs."""
    sz = plots.use_style(args.target)
    fig = plt.figure(figsize=sz["fig"] if slide else (6.5, 4.4))
    title(fig, "Take away pace, traffic, gears or the race: teammates stay far above chance")
    ax = fig.add_axes([0.36, 0.10, 0.50, 0.74] if slide else [0.47, 0.16, 0.40, 0.78])
    labels, y, plotted = [], 0, []
    have_m1 = False
    for group, rows in CONTROLS:
        shown = [(lab, kc, km) for lab, kc, km in rows
                 if any(k and ev.summary_row(S, *k) is not None for k in (kc, km))]
        if not shown:
            continue
        labels.append((y, group, True)); y += 1
        for lab, kc, km in shown:
            for k, color, dy in [(kc, plots.BASE if kc and kc[1] == "C0" else plots.CLASSICAL, 0),
                                 (km, plots.MODERN, 0.28)]:
                r = ev.summary_row(S, *k) if k else None
                if r is not None:
                    plots.dot_ci(ax, y + dy, r.value, r.ci_lo, r.ci_hi, color, size=9 if slide else 5)
                    plotted.append((k, ax.lines[-1].get_xdata()[0]))
                    have_m1 |= color == plots.MODERN
                    ax.text(1.03 + (0.12 if color == plots.MODERN else 0), y + dy, f"{r.value:.3f}",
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
        ax.text(1.15, -0.9, "M1", transform=ax.get_yaxis_transform(), color=plots.INK2, fontsize=sz["tick"],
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
        assert x == ev.summary_row(S, *k).value, k
    print(f"V4: {len(plotted)} dots checked against summary.csv")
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


for f in args.fig:
    {"V3": v3_pairs, "V4": v4_controls, "V6": v6_answer}[f]()
