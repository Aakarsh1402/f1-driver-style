"""P3.2: summarise new prediction files into summary.csv, then write one markdown table per experiment.

    python scripts/60_tables.py --subset pilot    -> results/pilot/tables/E01.md, ...
    python scripts/60_tables.py                   -> results/tables/E01.md, ...
    python scripts/60_tables.py --mid             -> also report/midterm/tables.md and results/figures/F5.png (P6.1)

A cell is "single-lap [95% CI] / same-lap pairs". Numbers come only from summary.csv (PLAN §4.4).
"""
import argparse
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, plots, splits                 # noqa: E402
from f1style.paths import ROOT, proc, results                                 # noqa: E402

SPLITS = [("R", "R"), ("Q", "Q"), ("R_clean_air", "R clean air")]
# P6.1. A variant of None means "the experiment's only variant" (for N's rows, named when they land).
T1_ROWS = [("C0: lap time only", "E01", "C0", "style"), ("C1-LR", "E01", "C1-LR", "style"),
           ("C1-LDA", "E01", "C1-LDA", "style"), ("C1-SVM (RBF)", "E01", "C1-SVM", "style"),
           ("C1-RF", "E01", "C1-RF", "style"), ("C2: global masked LR", "E02", "C2", "style"),
           ("C1-LR + zone features", "E08", "C1-LR", "style_zf"), ("C2 + zone features", "E08", "C2", "style_zf"),
           ("C3: eigen-braking-zones", "E09", "C3", "pca8"), ("M1: 1D CNN", "E03", "M1", None),
           ("M2: patch Transformer", "E04", "M2", None), ("M1b: InceptionTime-lite", "E04", "M1b", None)]
# (condition, what it rules out, C1-LR, C2, M1), each (exp, model, variant, split) or None
CONTROL_ROWS = [
    ("All 12 lap features (reference)", "–", ("E01", "C1-LR", "style", "R"), ("E02", "C2", "style", "R"),
     ("E03", "M1", None, "R")),
    ("Clean-air laps only", "traffic and dirty air", ("E05", "C1-LR", "style", "R_clean_air"),
     ("E05", "C2", "style", "R_clean_air"), ("E05", "M1", None, "R_clean_air")),
    ("Trained on races, tested on qualifying", "fuel, tyre wear, race strategy", ("E06", "C1-LR", "style", "Q"),
     ("E06", "C2", "style", "Q"), ("E06", "M1", None, "Q")),
    ("Pedal features only (M1: speed, throttle, brake)", "gears and RPM, which can be engine maps",
     ("E07", "C1-LR", "pedal", "R"), ("E07", "C2", "pedal", "R"), ("E07", "M1", "stb", "R")),
    ("Gear and RPM features only", "– (what the car-side features carry)", ("E07", "C1-LR", "gear_rpm", "R"),
     ("E07", "C2", "gear_rpm", "R"), ("E07", "M1", "gear_rpm", "R")),
    ("No session centring", "– (what centring is worth)", ("E07", "C1-LR", "style_uncentred", "R"),
     ("E07", "C2", "style_uncentred", "R"), ("E07", "M1", "all_uncentred", "R")),
    ("+ pace (lap time, top and mean speed)", "– (what pace adds)", ("E07", "C1-LR", "style_pace", "R"),
     ("E07", "C2", "style_pace", "R"), None),
    ("+ corner features", "–", ("E08", "C1-LR", "style_zf", "R"), ("E08", "C2", "style_zf", "R"), None),
    ("200 points instead of 1024", "– (what the finer grid is worth)", None, None, ("E23", "M1", "grid200", "R")),
    ("Lap time only (pace baseline)", "–", ("E01", "C0", "style", "R"), None, None)]
# F5 / per-pair table columns: (short name, exp, model, variant)
PAIR_COLS = [("C0", "E01", "C0", "style"), ("LR", "E01", "C1-LR", "style"), ("LDA", "E01", "C1-LDA", "style"),
             ("SVM", "E01", "C1-SVM", "style"), ("RF", "E01", "C1-RF", "style"), ("C2", "E02", "C2", "style"),
             ("LR+z", "E08", "C1-LR", "style_zf"), ("C2+z", "E08", "C2", "style_zf"), ("C3", "E09", "C3", "pca8"),
             ("M1", "E03", "M1", None)]


def stale(root, exp, summary):
    """True if the experiment has prediction files newer than its rows in summary.csv."""
    files = list((root / "preds").glob(f"{exp}__*.csv.gz"))
    rows = summary[summary.exp_id == exp] if len(summary) else summary
    if not len(rows):
        return True
    return max(f.stat().st_mtime for f in files) > pd.Timestamp(rows.date.max()).timestamp()


def cell(r, ci=True):
    s = r.get("single"); p = r.get("pairs")
    if s is None or pd.isna(s.value):
        return "–"
    txt = f"{s.value:.3f}" + (f" [{s.ci_lo:.3f}, {s.ci_hi:.3f}]" if ci else "")
    return txt + (f" / {p.value:.3f}" if p is not None and pd.notna(p.value) else "")


def table(summary, exp):
    t = summary[summary.exp_id == exp]
    cols = [(sp, n) for sp, n in SPLITS if sp in set(t.split)]        # E05/E06 hold one split each
    main, name = cols[0]
    lines = [f"# {exp}", "", "Single-lap accuracy [95% circuit-bootstrap CI] / same-lap pair accuracy, pooled over the "
             f"test folds. p is the permutation p of the single-lap number on {name}.", "",
             "| model | variant | seed | " + " | ".join(n for _, n in cols) + f" | p ({name}) | laps ({name}) |",
             "|---|---|---|" + "---|" * len(cols) + "---|---|"]
    order = lambda m: (m != "C0", m)                  # the pace-only row always comes first
    for (model, variant, seed), g in sorted(t.groupby(["model", "variant", "seed"]), key=lambda x: order(x[0][0])):
        by = {(r.split, r.metric): r for r in g.itertuples()}
        cells = [cell({m: by.get((sp, m)) for m in ("single", "pairs")}, ci=(sp == main)) for sp, _ in cols]
        r = by.get((main, "single"))
        p = "–" if r is None or pd.isna(r.perm_p) else ("≤ 0.001" if r.perm_p <= 1 / 1001 + 1e-12 else f"{r.perm_p:.3f}")
        lines.append(f"| {model} | {variant} | {seed} | " + " | ".join(cells) + f" | {p} | "
                     f"{'–' if r is None else f'{int(r.n_laps):,}'} |")
    return "\n".join(lines) + "\n"


def lookup(S, exp, model, variant, split, metric="single", seed=0):
    t = S[(S.exp_id == exp) & (S.model == model) & (S.split == split) & (S.metric == metric) & (S.seed == seed)]
    if variant is not None:
        t = t[t.variant == variant]
    elif t.variant.nunique() > 1:
        raise ValueError(f"{exp} {model} has variants {sorted(t.variant.unique())}: name one in 60_tables.py")
    return t.iloc[0] if len(t) and pd.notna(t.iloc[0].value) else None


def ci(r):
    return "–" if r is None else f"{r.value:.3f} [{r.ci_lo:.3f}, {r.ci_hi:.3f}]"


def per_pair(root, S, laps):
    """R single-lap accuracy per eligible pair-season and model (evaluate.pair_table on the prediction files).
    Each column's mean is checked against the model's macro number in summary.csv."""
    cols = {}
    for name, exp, model, variant in PAIR_COLS:
        files = sorted((root / "preds").glob(f"{exp}__{model}__{variant or '*'}__f*__s0.csv.gz"))
        if not files:
            continue
        P = pd.concat([pd.read_csv(f) for f in files])
        e = ev.join_laps(P[["lap_uid", "s"]], laps)
        t = ev.pair_table(e[e.ses == "R"]).set_index("pair_season")
        cols[name] = t.single[t.eligible]
        n = t.nA + t.nB                               # the same scored laps for every model
        r = lookup(S, exp, model, variant, "R")
        assert r is not None and abs(cols[name].mean() - r.value) < 1e-9, f"{name}: per-pair mean != summary.csv"
    T = pd.DataFrame(cols).sort_values("LR", ascending=False)
    T["laps"] = n.reindex(T.index).astype(int)
    return T


def f5(T, subset):
    """F5: the per-pair table as a heatmap, rows sorted by C1-LR."""
    plots.use_style("report")
    M = T.drop(columns="laps")
    fig, ax = plt.subplots(figsize=(6.5, 0.11 * len(M) + 1.3))
    im = ax.imshow(M.to_numpy(), cmap=plots.seq_cmap, vmin=0.5, vmax=1.0, aspect="auto", interpolation="nearest")
    ax.set_xticks(range(M.shape[1]), M.columns); ax.xaxis.tick_top()
    labels = [f"{p[:4]} {p.split('_')[1]} {p.split('_')[2]}/{p.split('_')[3]}" for p in M.index]
    ax.set_yticks(range(len(M)), labels, fontsize=5.5)
    ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02, extend="min")       # C0 dips below 0.5
    cb.set_label("R single-lap accuracy"); cb.outline.set_visible(False)
    fig.tight_layout()
    path = plots.save(fig, "F5", subset); plt.close(fig)
    return path


def mid_tables(root, S, laps, subset):
    """P6.1: report/midterm/tables.md (the full data) or results/pilot/tables/midterm.md."""
    ref = lookup(S, "E01", "C1-LR", "style", "R"); refq = lookup(S, "E01", "C1-LR", "style", "Q")
    L = ["# Mid-eval tables", "",
         f"{'Pilot subset' if subset else 'Full data'}. Generated by `scripts/60_tables.py --mid` from "
         f"`results/{subset + '/' if subset else ''}summary.csv` (seed 0); nothing here is typed by hand. "
         "Single-lap accuracy [95% circuit-bootstrap CI]; T1, so every test circuit is unseen in training.", "",
         "## Table 1: one lap, unseen circuits (Q1/Q2)", "",
         f"Races: {int(ref.n_laps):,} laps, {int(ref.n_pair_seasons)} pair-seasons; qualifying: "
         f"{int(refq.n_laps):,} laps, {int(refq.n_pair_seasons)} pair-seasons.", "",
         "| model | R single | R same-lap pairs | Q single | Q same-lap pairs | p (R single) | source |",
         "|---|---|---|---|---|---|---|"]
    for label, exp, model, variant in T1_ROWS:
        cells = [ci(lookup(S, exp, model, variant, sp, m)) for sp in ("R", "Q") for m in ("single", "pairs")]
        r = lookup(S, exp, model, variant, "R")
        p = "–" if r is None else ("≤ 0.001" if r.perm_p <= 1 / 1001 + 1e-12 else f"{r.perm_p:.3f}")
        L.append(f"| {label} | " + " | ".join(cells) + f" | {p} | {exp if r is not None else exp + ' (pending)'} |")
    L += ["", "## Table 2: is it really style? (controls)", "",
          "R single-lap accuracy unless the condition says otherwise. Each row changes one thing against the "
          "reference.", "",
          "| condition | what it rules out | C1-LR | C2 | M1 | source |", "|---|---|---|---|---|---|"]
    for label, rules, *keys in CONTROL_ROWS:
        cells = [ci(lookup(S, *k)) if k else "–" for k in keys]
        src = (", ".join(sorted({k[0] for k, cell in zip(keys, cells) if k and cell != "–"}))
               or ", ".join(sorted({k[0] for k in keys if k})) + " (pending)")
        L.append(f"| {label} | {rules} | " + " | ".join(cells) + f" | {src} |")
    L += ["", "The N-way car confound (E10, T4) is a different metric (the share of errors that go to the "
          "teammate) and gets its own table when it lands.", ""]
    T = per_pair(root, S, laps)
    path = f5(T, subset)
    L += ["## Per pair-season (the rows behind F5)", "",
          f"R single-lap accuracy per eligible pair-season (>= 20 test laps per driver), from `evaluate.pair_table` "
          f"on the prediction files; each column's mean equals its macro number above (checked by the script). "
          f"Sorted by C1-LR. Figure: `{path.relative_to(ROOT)}`.", "",
          "| pair-season | " + " | ".join(T.columns[:-1]) + " | test laps |", "|---|" + "---|" * len(T.columns)]
    for ps_, r in T.iterrows():
        L.append(f"| {ps_} | " + " | ".join("–" if pd.isna(v) else f"{v:.3f}" for v in r.iloc[:-1])
                 + f" | {int(r.laps):,} |")
    out = (ROOT / "report" / "midterm" / "tables.md") if not subset else root / "tables" / "midterm.md"
    out.write_text("\n".join(L) + "\n")
    print(f"wrote {out} and {path}")


ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--mid", action="store_true", help="also write the mid-eval tables and F5 (P6.1)")
args = ap.parse_args()

root = results(args.subset)
f = root / "summary.csv"
summary = pd.read_csv(f) if f.exists() else pd.DataFrame()
# E28 trains on a subsample and skips pair-seasons, so it doesn't score all of T1's set: 70_questions.py
# writes its own table from evaluate.pair_table
exps = sorted({p.name.split("__")[0] for p in (root / "preds").glob("*.csv.gz")} - {"E28"})
todo = [e for e in exps if stale(root, e, summary)]
if todo:
    laps = lp.load_laps(proc(args.subset))
    sc = ev.scored_laps(laps, splits.load_split("t1_folds.json"))   # T1's scored set (E01-E07)
    for e in todo:
        print(f"summarising {e} ...")
        ev.summarise_exp(e, laps, sc, out=root)
    summary = pd.read_csv(f)
(root / "tables").mkdir(parents=True, exist_ok=True)
for e in sorted(summary.exp_id.unique()):
    (root / "tables" / f"{e}.md").write_text(table(summary, e))
    print(f"wrote {root / 'tables' / f'{e}.md'}")
if args.mid:
    mid_tables(root, summary, lp.load_laps(proc(args.subset)), args.subset)
