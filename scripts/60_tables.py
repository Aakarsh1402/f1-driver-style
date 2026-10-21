"""P3.2: summarise new prediction files into summary.csv, then write one markdown table per experiment.

    python scripts/60_tables.py --subset pilot    -> results/pilot/tables/E01.md, ...
    python scripts/60_tables.py                   -> results/tables/E01.md, ...

A cell is "single-lap [95% CI] / same-lap pairs". Numbers come only from summary.csv (PLAN §4.4).
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits                        # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

SPLITS = [("R", "R"), ("Q", "Q"), ("R_clean_air", "R clean air")]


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


ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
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
