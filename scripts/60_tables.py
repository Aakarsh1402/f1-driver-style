"""P3.2: summarise new prediction files into summary.csv, then write one markdown table per experiment.

    python scripts/60_tables.py --subset pilot    -> results/pilot/tables/E01.md, ...
    python scripts/60_tables.py                   -> results/tables/E01.md, ...
    python scripts/60_tables.py --mid             -> also report/midterm/tables.md and results/figures/F5.png (P6.1)
    python scripts/60_tables.py --force           -> re-summarise every experiment (T02: adds the f1 rows)

A cell is "single-lap [95% CI] / same-lap pairs"; macro-F1 (T02) gets its own column. Numbers come only from summary.csv (PLAN §4.4). Where summary.csv
has several seeds of a model, the tables report their mean ± sd (PLAN §3.10, evaluate.report_row).
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, lineups, plots, splits        # noqa: E402
from f1style.paths import ROOT, proc, results                                 # noqa: E402

SPLITS = [("R", "R"), ("Q", "Q"), ("R_clean_air", "R clean air")]
# P6.1. A variant of None means "the experiment's only variant" (for N's rows, named when they land).
T1_ROWS = [("C0: lap time only", "E01", "C0", "style"), ("C1-LR", "E01", "C1-LR", "style"),
           ("C1-LDA", "E01", "C1-LDA", "style"), ("C1-SVM (RBF)", "E01", "C1-SVM", "style"),
           ("C1-RF", "E01", "C1-RF", "style"), ("C2: global masked LR", "E02", "C2", "style"),
           ("C1-LR + zone features", "E08", "C1-LR", "style_zf"), ("C2 + zone features", "E08", "C2", "style_zf"),
           ("C3: eigen-braking-zones", "E09", "C3", "pca8"), ("M1: 1D CNN", "E03", "M1", None),
           ("M7-GRU: bidirectional GRU", "E04", "M7-GRU", "all"),
           ("M7-LSTM: bidirectional LSTM, no stem (all 1024 steps)", "E04", "M7-LSTM", "all_stem1"),
           ("M7-LSTM: bidirectional LSTM, stride-4 stem", "E04", "M7-LSTM", "all"),
           ("M2: patch Transformer, every lap", "E04", "M2", "all_uncapped"),
           ("M2: patch Transformer, <= 25 laps per driver-session", "E04", "M2", "all"),
           ("M1b: InceptionTime-lite", "E04", "M1b", None)]           # T06 added the RNNs and the uncapped M2; 12 Nov the no-stem LSTM, "the LSTM" by 5-fold validation
# (condition, what it rules out, C1-LR, C2, M1): each cell is (exp, model, variant, split), or a string for a cell that
# is empty by design ("n/a ..."). A tuple whose run is missing is an error, never a blank (T03b).
NA_BASE, NA_PAIR = "n/a (shared baseline)", "n/a (a per-pair pace baseline)"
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
     ("E07", "C2", "style_pace", "R"), ("E07", "M1", "all_pace", "R")),
    ("+ corner features", "–", ("E08", "C1-LR", "style_zf", "R"), ("E08", "C2", "style_zf", "R"),
     ("E08", "M1", "all_zf", "R")),
    ("Lap features from the 1024-point grid", "– (grid against raw ~4 Hz samples)", ("E23", "C1-LR", "grid1024", "R"),
     ("E23", "C2", "grid1024", "R"), "n/a (M1's own input: the reference row)"),
    ("200 points instead of 1024", "– (what the finer grid is worth)", ("E23", "C1-LR", "grid200", "R"),
     ("E23", "C2", "grid200", "R"), ("E23", "M1", "grid200", "R")),
    ("Lap time only (pace baseline; C1-LR column = C0)", "–", ("E01", "C0", "style", "R"), ("E01", "C2", "lap_time", "R"),
     NA_BASE),
    ("Lap time, top and mean speed (C0 pace3)", "–", ("E01", "C0", "pace3", "R"), NA_PAIR, NA_BASE),
    ("Lap time corrected for fuel and tyres (C0 pace_adj)", "–", ("E01", "C0", "pace_adj", "R"), NA_PAIR, NA_BASE)]
# E05/E06 are other experiments' rows for one split, copied (evaluate.copy_split), so a re-summary must copy them again
RESCORED = {"E05": ("R_clean_air", ["E01", "E02", "E03", "E04"]), "E06": ("Q", ["E01", "E02", "E03", "E04"])}
# F5 / per-pair table columns: (short name, exp, model, variant)
PAIR_COLS = [("C0", "E01", "C0", "style"), ("LR", "E01", "C1-LR", "style"), ("LDA", "E01", "C1-LDA", "style"),
             ("SVM", "E01", "C1-SVM", "style"), ("RF", "E01", "C1-RF", "style"), ("C2", "E02", "C2", "style"),
             ("LR+z", "E08", "C1-LR", "style_zf"), ("C2+z", "E08", "C2", "style_zf"), ("C3", "E09", "C3", "pca8"),
             ("M1", "E03", "M1", None)]


def copied(S, exp, split, sources):
    """True if every row of the sources' split is already filed under exp (E05/E06): a source added to RESCORED,
    or a model run after the last copy, makes this False even when nothing needs re-summarising (T06: E04)."""
    K = ["model", "variant", "seed", "metric"]
    src = S.loc[S.exp_id.isin(sources) & (S.split == split), K]
    return len(src.merge(S.loc[S.exp_id == exp, K].drop_duplicates(), how="left", indicator=True)
               .query("_merge == 'left_only'")) == 0


def stale(root, exp):
    """True if the experiment's prediction files changed since its rows in summary.csv were computed. Compared by
    content (summary_inputs.json), not by file dates: a fresh clone gives every file a new date, and summary.csv's
    dates are local time, which pandas reads as UTC."""
    f = root / "summary_inputs.json"
    done = json.loads(f.read_text()) if f.exists() else {}
    return done.get(exp) != ev.preds_hash(root, exp)


def cell(r, ci=True):
    s = r.get("single"); p = r.get("pairs")
    if s is None or pd.isna(s.value):
        return "–"
    txt = f"{s.value:.3f}" + (f" [{s.ci_lo:.3f}, {s.ci_hi:.3f}]" if ci else "")
    return txt + (f" / {p.value:.3f}" if p is not None and pd.notna(p.value) else "")


def pval(r):
    return "–" if r is None or pd.isna(r.perm_p) else ("≤ 0.001" if r.perm_p <= 1 / 1001 + 1e-12 else f"{r.perm_p:.3f}")


def table(summary, exp):
    t = summary[summary.exp_id == exp]
    cols = [(sp, n) for sp, n in SPLITS if sp in set(t.split)]        # E05/E06 hold one split each
    main, name = cols[0]
    lines = [f"# {exp}", "", "Single-lap accuracy [95% circuit-bootstrap CI] / same-lap pair accuracy, pooled over the "
             f"test folds. p is the permutation p of the single-lap number on {name}. Macro-F1 is the two-class F1 "
             "averaged over both drivers, per pair-season, then over pair-seasons (T02). A model run with several seeds "
             "gets a last row with the mean ± sd over them.", "",
             "| model | variant | seed | " + " | ".join(n for _, n in cols) + f" | macro-F1 ({name}) | p ({name}) | "
             f"laps ({name}) |", "|---|---|---|" + "---|" * len(cols) + "---|---|---|"]
    order = lambda m: (m != "C0", m)                  # the pace-only row always comes first
    for (model, variant), mv in sorted(t.groupby(["model", "variant"]), key=lambda x: order(x[0][0])):
        for seed, g in mv.groupby("seed"):
            by = {(r.split, r.metric): r for r in g.itertuples()}
            cells = [cell({m: by.get((sp, m)) for m in ("single", "pairs")}, ci=(sp == main)) for sp, _ in cols]
            r = by.get((main, "single")); f = by.get((main, "f1"))
            f = "–" if f is None or pd.isna(f.value) else f"{f.value:.3f}"
            lines.append(f"| {model} | {variant} | {seed} | " + " | ".join(cells) + f" | {f} | {pval(r)} | "
                         f"{'–' if r is None else f'{int(r.n_laps):,}'} |")
        if mv.seed.nunique() > 1:
            cells = [" / ".join(sd_cell(ev.report_row(summary, exp, model, variant, sp, m)) for m in ("single", "pairs"))
                     for sp, _ in cols]
            lines.append(f"| {model} | {variant} | mean ± sd ({mv.seed.nunique()} seeds) | " + " | ".join(cells)
                         + f" | {sd_cell(ev.report_row(summary, exp, model, variant, main, 'f1'))} | "
                         f"{pval(ev.report_row(summary, exp, model, variant, main))} | |")
    return "\n".join(lines) + "\n"


def sd_cell(r):
    return "–" if r is None else f"{r.value:.3f} ± {r.sd:.3f}"


NWAY_COLS = [("top1", "top-1"), ("top3", "top-3"), ("teammate_share", "errors to the teammate"),
             ("chance_share", "chance share")]


def nway_table(summary, exp):
    """E10 (T4): N-way identification among all the season's drivers, scored R laps."""
    t = summary[summary.exp_id == exp]
    lines = [f"# {exp}", "", "N-way driver identification among every driver of the lap's season (T4), on T1's scored "
             "race laps, pooled over the test folds; [95% circuit-bootstrap CI]. \"errors to the teammate\" is the share "
             "of wrong guesses that name the lap's teammate; \"chance share\" is what that share would be if wrong "
             "guesses fell evenly on the other drivers of the season, 1/(n − 1).", "",
             "| model | variant | seed | " + " | ".join(n for _, n in NWAY_COLS) + " | laps |",
             "|---|---|---|" + "---|" * (len(NWAY_COLS) + 1)]
    for (model, variant, seed), g in t.groupby(["model", "variant", "seed"]):
        by = {r.metric: r for r in g.itertuples()}
        lines.append(f"| {model} | {variant} | {seed} | " + " | ".join(
            "–" if m not in by else f"{by[m].value:.3f} [{by[m].ci_lo:.3f}, {by[m].ci_hi:.3f}]" for m, _ in NWAY_COLS)
            + f" | {int(g.n_laps.iloc[0]):,} |")
    return "\n".join(lines) + "\n"


def team_table(summary, exp):
    """E10b (P5.5 step 2): the team-ID CNN, identifying the lap's lineage among the season's lineages."""
    t = summary[summary.exp_id == exp]
    lines = [f"# {exp}", "", "Team identification among the lineages of the lap's season (P5.5 step 2), on T1's scored race "
             "laps of unseen circuits, pooled over the test folds; [95% circuit-bootstrap CI]. Chance = 1/(number of "
             "lineages that season).", "", "| model | variant | seed | top-1 | top-3 | chance | laps |", "|---|---|---|---|---|---|---|"]
    for (model, variant, seed), g in t.groupby(["model", "variant", "seed"]):
        by = {r.metric: r for r in g.itertuples()}
        lines.append(f"| {model} | {variant} | {seed} | " + " | ".join(
            "–" if m not in by else f"{by[m].value:.3f} [{by[m].ci_lo:.3f}, {by[m].ci_hi:.3f}]" for m in ["top1", "top3"])
            + f" | {by['chance_top1'].value:.3f} | {int(g.n_laps.iloc[0]):,} |")
    return "\n".join(lines) + "\n"


lookup = ev.summary_row


def control_row(S, key):
    """A controls cell's summary row; a missing run is an error, so a blank never stands for a result (T03b)."""
    r = ev.report_row(S, *key)
    if r is None:
        raise SystemExit(f"Table 2: no summary.csv row for {key}; run that experiment first (n/a cells are strings)")
    return r


def ci(r):
    """A mid-eval cell from evaluate.report_row: CI, plus ± sd when the number is a mean over seeds."""
    if r is None:
        return "–"
    return f"{r.value:.3f} [{r.ci_lo:.3f}, {r.ci_hi:.3f}]" + (f" ± {r.sd:.3f} ({r.n_seeds} seeds)" if r.n_seeds > 1 else "")


def per_pair(root, S, laps):
    """R single-lap accuracy and macro-F1 per eligible pair-season and model (evaluate.pair_table on the prediction
    files). Each column's mean is checked against the model's macro number in summary.csv."""
    cols, f1 = {}, {}
    for name, exp, model, variant in PAIR_COLS:
        files = sorted((root / "preds").glob(f"{exp}__{model}__{variant or '*'}__f*__s0.csv.gz"))
        if not files:
            continue
        P = pd.concat([pd.read_csv(f) for f in files])
        e = ev.join_laps(P[["lap_uid", "s"]], laps)
        t = ev.pair_table(e[e.ses == "R"]).set_index("pair_season")
        cols[name] = t.single[t.eligible]; f1[name] = t.f1[t.eligible]
        n = t.nA + t.nB                               # the same scored laps for every model
        for col, metric in [(cols, "single"), (f1, "f1")]:
            r = lookup(S, exp, model, variant, "R", metric)
            assert r is not None and abs(col[name].mean() - r.value) < 1e-9, f"{name}: per-pair {metric} mean != summary.csv"
    T = pd.DataFrame(cols).sort_values("LR", ascending=False)
    T["laps"] = n.reindex(T.index).astype(int)
    return T, pd.DataFrame(f1).reindex(T.index)


# T03's pace table: (column, exp, model, variant)
PACE_COLS = [("C0 lap time", "E01", "C0", "style"), ("C0 pace3", "E01", "C0", "pace3"),
             ("C0 pace_adj", "E01", "C0", "pace_adj"), ("C1-LR", "E01", "C1-LR", "style"), ("M1", "E03", "M1", "all")]


def pair_rows(root, laps, exp, model, variant, split="R"):
    """evaluate.pair_table of one model's seed-0 prediction files, indexed by pair-season."""
    files = sorted((root / "preds").glob(f"{exp}__{model}__{variant}__f*__s0.csv.gz"))
    if not files:
        raise SystemExit(f"{exp} {model} {variant}: no seed-0 prediction files in {root / 'preds'}")
    e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    return ev.pair_table(e[e.ses == split]).set_index("pair_season")


def pace_table(root, S, laps):
    """T03: results/tables/E01_pace.md. Why one lap's time says little about who drove it, and where it works:
    per eligible pair-season, the pace gap next to single / pairs / F1 of C0 (3 variants), C1-LR and M1."""
    acc = {name: pair_rows(root, laps, exp, model, variant) for name, exp, model, variant in PACE_COLS}
    keep = acc["C0 lap time"].index[acc["C0 lap time"].eligible]
    for name, exp, model, variant in PACE_COLS:          # the rows behind the macro numbers, checked against them
        r = lookup(S, exp, model, variant, "R")
        assert abs(acc[name].single[keep].mean() - r.value) < 1e-9, f"{name}: per-pair mean != summary.csv"
    T = lineups.pace_gaps(laps).reindex(keep)
    T["abs_gap"] = T.gap.abs(); T = T.sort_values("abs_gap", ascending=False)
    r = laps[laps.clean & (laps.ses == "R")]
    sd = r.groupby(["session_id", "driver"]).lap_time_s.std().median()
    c0 = acc["C0 lap time"].single[T.index]
    rho = spearmanr(c0, T.abs_gap).statistic
    q1, q3 = T.abs_gap.quantile([0.25, 0.75])
    big = T.index[:4]
    lines = ["# E01: the pace baseline explained (T03)", "",
             f"{'Pilot subset' if root.name == 'pilot' else 'Full data'}, R laps of unseen circuits (T1), {len(T)} eligible "
             "pair-seasons (>= 20 test laps per driver). Every number here is recomputed by `scripts/60_tables.py` from "
             "the prediction files (`evaluate.pair_table`); each column's mean equals its row in summary.csv.", "",
             f"- **One lap's time is a noisy measure of pace.** Within one race, a driver's clean lap times have a "
             f"median SD of {sd:.2f} s (fuel burn, tyre wear, traffic). Half of the teammate gaps are between "
             f"{q1:.2f} and {q3:.2f} s a lap.",
             f"- **C0 follows the pace gap:** Spearman ρ = {rho:.2f} between C0's single-lap accuracy and the pair's "
             "|median gap|.",
             f"- **Elsewhere it is close to chance:** {int((c0 >= 0.6).sum())} of {len(T)} pair-seasons reach 0.60 "
             f"single-lap, and {int((c0 < 0.5).sum())} are below 0.5.",
             f"- **Where the gap is big, lap time works, mostly on same-lap pairs:** "
             + "; ".join(f"{p.split('_')[2]}–{p.split('_')[3]} {p[:4]} (gap {T.gap[p]:+.2f} s) {c0[p]:.3f} single, "
                         f"{acc['C0 lap time'].pairs[p]:.3f} pairs" for p in big) + ". A same-lap pair removes the "
             "race's drift in lap time, which a single threshold on one lap can't.",
             "- **Stronger pace baselines barely help:** "
             + ", ".join(f"{name} {lookup(S, exp, model, variant, 'R').value:.3f}" for name, exp, model, variant in PACE_COLS[:3])
             + " (R single-lap, summary.csv). `pace3` adds top and mean speed; `pace_adj` is the lap time minus a "
             "per-session OLS fit on time in session, tyre age and compound over every driver's laps (no labels).", "",
             "Cells: single-lap / same-lap pairs / macro-F1. gap = A − B in s per lap (A = first name; negative = A "
             "faster), the median over team-sessions of each driver's median clean race lap time; `A faster` = share of "
             "team-sessions. Sorted by |gap|.", "",
             "| pair-season | gap (s) | A faster | " + " | ".join(n for n, *_ in PACE_COLS) + " |",
             "|---|---|---|" + "---|" * len(PACE_COLS)]
    for p, g in T.iterrows():
        cells = [f"{acc[n].single[p]:.3f} / {acc[n].pairs[p]:.3f} / {acc[n].f1[p]:.3f}" for n, *_ in PACE_COLS]
        lines.append(f"| {p} | {g.gap:+.2f} | {g.a_faster:.0%} | " + " | ".join(cells) + " |")
    f26 = root / "tables" / "E01_pace_2026.csv"           # T13: 10_classical.py --exp E01 --season 2026
    if f26.exists():
        W = pd.read_csv(f26).set_index("pair_season")
        W = W[W["C0 lap time|eligible"].eq(True)].assign(abs_gap=lambda d: d.gap.abs()).sort_values("abs_gap", ascending=False)
        cols = [n for n, *_ in PACE_COLS if f"{n}|single" in W.columns]
        lines += ["", "## 2026, within the season (not T1's split)", "",
                  f"Leave-one-circuit-out over the 2026 circuits: each circuit's laps are scored by C0 and C1-LR trained on "
                  f"the season's other circuits. Unlike T1, these models have seen the same cars and drivers that season, so "
                  f"the numbers are a within-season bound and don't compare with the table above. {len(W)} eligible "
                  "pair-seasons, sorted by |gap|; cells as above.", "",
                  "| pair-season | gap (s) | A faster | " + " | ".join(cols) + " |", "|---|---|---|" + "---|" * len(cols)]
        for p, g in W.iterrows():
            lines.append(f"| {p} | {g.gap:+.2f} | {g.a_faster:.0%} | " + " | ".join(
                f"{g[f'{c}|single']:.3f} / {g[f'{c}|pairs']:.3f} / {g[f'{c}|f1']:.3f}" for c in cols) + " |")
    path = root / "tables" / "E01_pace.md"; path.write_text("\n".join(lines) + "\n")
    return path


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
         f"`results/{subset + '/' if subset else ''}summary.csv`; nothing here is typed by hand. "
         "Single-lap accuracy [95% circuit-bootstrap CI]; T1, so every test circuit is unseen in training. A model "
         "with several seeds shows their mean, the average of their CIs, and ± the sd over seeds.", "",
         "## Table 1: one lap, unseen circuits (Q1/Q2)", "",
         f"Races: {int(ref.n_laps):,} laps, {int(ref.n_pair_seasons)} pair-seasons; qualifying: "
         f"{int(refq.n_laps):,} laps, {int(refq.n_pair_seasons)} pair-seasons.", "",
         "| model | R single | R same-lap pairs | R macro-F1 | Q single | Q same-lap pairs | p (R single) | source |",
         "|---|---|---|---|---|---|---|---|"]
    for label, exp, model, variant in T1_ROWS:
        cells = [ci(ev.report_row(S, exp, model, variant, sp, m)) for sp, m in
                 [("R", "single"), ("R", "pairs"), ("R", "f1"), ("Q", "single"), ("Q", "pairs")]]
        r = ev.report_row(S, exp, model, variant, "R")
        L.append(f"| {label} | " + " | ".join(cells) + f" | {pval(r)} | {exp if r is not None else exp + ' (pending)'} |")
    L += ["", "## Table 2: is it really style? (controls)", "",
          "R single-lap accuracy unless the condition says otherwise. Each row changes one thing against the "
          "reference.", "",
          "| condition | what it rules out | C1-LR | C2 | M1 | source |", "|---|---|---|---|---|---|"]
    for label, rules, *keys in CONTROL_ROWS:
        cells = [k if isinstance(k, str) else ci(control_row(S, k)) for k in keys]
        src = ", ".join(sorted({k[0] for k in keys if not isinstance(k, str)}))
        L.append(f"| {label} | {rules} | " + " | ".join(cells) + f" | {src} |")
    L += ["", "## Table 3: is it the car? (E10, T4)", "",
          "One model over every driver of the season, not just the two teammates. If a driver were recognised by "
          "the car, the wrong guesses would pile up on the teammate, who drives the same car. Race laps of unseen "
          "circuits [95% circuit-bootstrap CI].", "",
          "| model | top-1 | top-3 | errors that name the teammate | if errors were spread evenly | source |",
          "|---|---|---|---|---|---|"]
    for label, model, variant in [("C2 (unmasked): multinomial LR", "C2", "style"), ("M1: CNN, all-driver head", "M1", None)]:
        cells = [ci(ev.report_row(S, "E10", model, variant, "R", m)) for m, _ in NWAY_COLS]
        L.append(f"| {label} | " + " | ".join(cells) + f" | {'E10' if cells[0] != '–' else 'E10 (pending)'} |")
    L.append("")
    T, F = per_pair(root, S, laps)
    path = f5(T, subset)
    L += ["## Per pair-season (the rows behind F5)", "",
          f"R single-lap accuracy per eligible pair-season (>= 20 test laps per driver), from `evaluate.pair_table` "
          f"on the prediction files; each column's mean equals its macro number above (checked by the script). "
          f"Sorted by C1-LR. Figure: `{path.relative_to(ROOT)}`.", "",
          "| pair-season | " + " | ".join(T.columns[:-1]) + " | test laps |", "|---|" + "---|" * len(T.columns)]
    for ps_, r in T.iterrows():
        L.append(f"| {ps_} | " + " | ".join("–" if pd.isna(v) else f"{v:.3f}" for v in r.iloc[:-1])
                 + f" | {int(r.laps):,} |")
    L += ["", "## Per pair-season macro-F1 (T02)", "", "The same pair-seasons and order; the column means equal the "
          "macro-F1 rows of summary.csv (checked).", "", "| pair-season | " + " | ".join(F.columns) + " |",
          "|---|" + "---|" * len(F.columns)]
    for ps_, r in F.iterrows():
        L.append(f"| {ps_} | " + " | ".join("–" if pd.isna(v) else f"{v:.3f}" for v in r) + " |")
    out = (ROOT / "report" / "midterm" / "tables.md") if not subset else root / "tables" / "midterm.md"
    out.write_text("\n".join(L) + "\n")
    print(f"wrote {out} and {path}")


ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--mid", action="store_true", help="also write the mid-eval tables and F5 (P6.1)")
ap.add_argument("--force", action="store_true", help="re-summarise every experiment, changed or not (T02)")
args = ap.parse_args()

root = results(args.subset)
f = root / "summary.csv"
summary = pd.read_csv(f) if f.exists() else pd.DataFrame()
# E28 trains on a subsample and skips pair-seasons, and E17 scores first-time pairings in later seasons (T3), so
# neither scores T1's set: 70_questions.py and 40_q3.py write their own tables from evaluate.pair_table. E30 (T09)
# scores wet-clean laps per condition: 72_wet.py writes its summary rows and E30.md
OWN = {"E28", "E17", "E30", "E31", "E25", "E32"}     # E31 (T10) scores dry laps by stratum; E25 (T13) 2026 laps;
# E32 (T32) scores T1's laps, but 74_seat.py writes E32.md itself: the seat placebo is in the same file
exps = sorted({p.name.split("__")[0] for p in (root / "preds").glob("*.csv.gz")} - OWN)
todo = [e for e in exps if args.force or stale(root, e)]
if todo:
    laps = lp.load_laps(proc(args.subset))
    sc = ev.scored_laps(laps, splits.load_split("t1_folds.json"))   # T1's scored set (E01-E10)
    for e in todo:
        print(f"summarising {e} ...")
        s = sc if e != "E16" else ev.scored_laps(laps, splits.load_split("t1_folds.json"),    # T11: T2a's subset
                                                 t2a=splits.load_split("t2a.json"))
        (ev.summarise_nway if e in ev.NWAY else ev.summarise_team if e in ev.TEAM else ev.summarise_exp)(e, laps, s, out=root)
    summary = pd.read_csv(f)
for e, (split, sources) in RESCORED.items():
    if len(summary) and (set(sources) & set(todo) or not copied(summary, e, split, sources)):
        ev.copy_split(e, sources, split, out=root)
        print(f"{e}: {split} rows of {', '.join(sources)} copied again")
        summary = pd.read_csv(f)
(root / "tables").mkdir(parents=True, exist_ok=True)
for e in sorted(set(summary.exp_id.unique()) - OWN):
    (root / "tables" / f"{e}.md").write_text((nway_table if e in ev.NWAY else team_table if e in ev.TEAM else table)(summary, e))
    print(f"wrote {root / 'tables' / f'{e}.md'}")
if ((summary.exp_id == "E01") & (summary.variant == "pace_adj")).any():            # T03
    gone = [f"{e} {m} {v}" for _, e, m, v in PACE_COLS if not any((root / "preds").glob(f"{e}__{m}__{v}__f*__s0.csv.gz"))]
    if gone and args.subset:                          # the pilot CNN files are on machine B (decisions, 11 Nov)
        print(f"E01_pace.md skipped: no pilot prediction files for {', '.join(gone)}")
    else:
        print(f"wrote {pace_table(root, summary, lp.load_laps(proc(args.subset)))}")
if args.mid:
    mid_tables(root, summary, lp.load_laps(proc(args.subset)), args.subset)
