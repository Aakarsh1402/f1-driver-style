"""T21 step 0: the T1 models in tiers, not in a ladder (TODO §3.2, decisions 16 Nov).

Every comparison is evaluate.paired_diff on R single-lap accuracy: the circuit bootstrap draws the same circuits for
both models, so the interval is for the difference. No training; it reads the prediction files on disk.

The rule, fixed before the first number (decisions.md, 16 Nov):
    value      a model's R single, the mean over the seeds it has
    floor      the largest |paired difference| between two seeds of one model (today only the CNN has three)
    different  two models differ when the 95% interval excludes 0 on the same side for EVERY pair of their seeds,
               and the mean of those differences is outside the floor. Otherwise they are in one tier.
    walk       down the ranking by value; a model joins the current tier unless it differs from the tier's first
               model, in which case it starts the next tier.

    python scripts/61_tiers.py --quick           (50 draws, output discarded)
    python scripts/61_tiers.py --subset pilot    (only the models whose pilot files are on this laptop)
    python scripts/61_tiers.py                   -> results/tables/tiers.md, tiers.csv
"""
import argparse
import itertools
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits                        # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

# Table 1's rows (60_tables.T1_ROWS), plus the two models trained another way that T1 also scores
MODELS = [("C0: lap time only", "E01", "C0", "style"), ("C1-LR", "E01", "C1-LR", "style"),
          ("C1-LDA", "E01", "C1-LDA", "style"), ("C1-SVM (RBF)", "E01", "C1-SVM", "style"),
          ("C1-RF", "E01", "C1-RF", "style"), ("C2: global masked LR", "E02", "C2", "style"),
          ("C1-LR + zone features", "E08", "C1-LR", "style_zf"), ("C2 + zone features", "E08", "C2", "style_zf"),
          ("C3: eigen-braking-zones", "E09", "C3", "pca8"), ("M1: 1D CNN", "E03", "M1", "all"),
          ("M7-GRU: bidirectional GRU", "E04", "M7-GRU", "all"),
          ("M7-LSTM, no stem", "E04", "M7-LSTM", "all_stem1"), ("M7-LSTM, stride-4 stem", "E04", "M7-LSTM", "all"),
          ("M2: patch Transformer, every lap", "E04", "M2", "all_uncapped"),
          ("M2: patch Transformer, <= 25 laps per driver-session", "E04", "M2", "all"),
          ("M1b: InceptionTime-lite", "E04", "M1b", "all"),
          ("M5: triplet embedding + prototypes", "E13", "M5", "all"),
          ("M4: pretrained CNN, fine-tuned", "E11", "M4-ft", "all"),
          ("M4: pretrained CNN, linear probe", "E11", "M4-probe", "all")]
CNN = "M1: 1D CNN"
# the CNN with another input: compared with the CNN, not ranked (they are inputs, not models)
INPUTS = [("M1, team-centred input", "E07", "M1", "team_centred"), ("M1 + zone features", "E08", "M1", "all_zf"),
          ("M1 + pace", "E07", "M1", "all_pace")]

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="50 bootstrap draws, output discarded")
args = ap.parse_args()
t0 = time.time()
root = results(args.subset)
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else root / "tables"
draws = 50 if args.quick else 1000

laps = lp.load_laps(proc(args.subset))
scored = ev.scored_laps(laps, splits.load_split("t1_folds.json"))
need = set(laps.lap_uid[laps.lap_uid.isin(scored.lap_uid) & (laps.ses == "R")])       # T1's scored race laps
S = pd.read_csv(root / "summary.csv")


def load(exp, model, variant):
    """{seed: the model's scored R laps, ready for paired_diff}. Every seed must score T1's scored R laps once,
    as summarise_exp demands, and reproduce its summary.csv row."""
    files = sorted((root / "preds").glob(f"{exp}__{model}__{variant}__f*__s*.csv.gz"))
    P = pd.concat([pd.read_csv(f, float_precision="round_trip") for f in files]) if files else pd.DataFrame()
    got = {}
    for seed, g in (P.groupby("seed") if len(P) else []):
        e = ev.join_laps(g[g.lap_uid.isin(need)][["lap_uid", "s"]], laps)
        if set(e.lap_uid) != need or e.lap_uid.duplicated().any():
            if args.subset:                           # a pilot run of some folds only: not comparable, skip
                continue
            raise SystemExit(f"{exp} {model} {variant} s{seed}: doesn't score T1's scored R laps exactly once")
        got[int(seed)] = e
    return got


def compare(A, B):
    """One paired_diff per pair of seeds of two models; the verdict by the rule in the docstring (the floor is
    applied later, once it's known)."""
    rows = [dict(seed_a=sa, seed_b=sb, **ev.paired_diff(A[sa], B[sb], n_boot=draws, seed=0))
            for sa, sb in itertools.product(sorted(A), sorted(B))]
    T = pd.DataFrame(rows)
    side = bool(((T.single_lo > 0).all() or (T.single_hi < 0).all()))
    return T, dict(diff=T.single_diff.mean(), lo=T.single_lo.min(), hi=T.single_hi.max(), ci_excludes_0=side, n=len(T))


def differ(c, floor):
    return c["ci_excludes_0"] and abs(c["diff"]) > floor


P, missing = {}, []
for name, exp, model, variant in MODELS + INPUTS:
    g = load(exp, model, variant)
    if g:
        P[name] = g
    else:
        missing.append(name)
if missing and not args.subset:
    raise SystemExit(f"no prediction files for: {', '.join(missing)}")
if missing:
    print(f"skipped (no pilot prediction files on this laptop): {', '.join(missing)}")
key = {name: (exp, model, variant) for name, exp, model, variant in MODELS + INPUTS}
value, detail, n_ps = {}, [], 0                        # detail: every paired_diff, for tiers.csv


def note(kind, a, b):
    T, c = compare(P[a], P[b])
    detail.append(T.assign(kind=kind, a=a, b=b)); return c


for name, g in P.items():                              # a model's value, checked against summary.csv (AGENTS rule 11)
    exp, model, variant = key[name]; v = []
    for seed, e in g.items():
        d = ev.paired_diff(e, e, n_boot=2, seed=0)
        r = ev.summary_row(S, exp, model, variant, "R", "single", seed)
        assert r is not None and abs(d["single_a"] - r["value"]) < 1e-9, f"{name} s{seed}: {d['single_a']} is not summary.csv's row"
        v.append(d["single_a"]); n_ps = d["n_pair_seasons"]
    value[name] = float(np.mean(v))

# the floor: seed against seed, within a model
seed_rows = []
for name, g in P.items():
    for sa, sb in itertools.combinations(sorted(g), 2):
        d = ev.paired_diff(g[sa], g[sb], n_boot=draws, seed=0)
        seed_rows.append(dict(kind="seed", a=name, b=name, seed_a=sa, seed_b=sb, **d))
floor = max((abs(r["single_diff"]) for r in seed_rows), default=0.0)
if seed_rows:
    detail.append(pd.DataFrame(seed_rows))

ranked = sorted([n for n, *_ in MODELS if n in P], key=lambda n: -value[n])
rows, tier, head = [], 0, None
for i, name in enumerate(ranked):
    c_head = note("head", name, head) if head else None
    c_prev = None
    if head is None or differ(c_head, floor):
        tier += 1; head = name; c_prev, c_head = c_head, None      # c_prev: the difference that started this tier
    c_cnn = note("cnn", name, CNN) if CNN in P and name != CNN else None
    c_up = note("neighbour", name, ranked[i - 1]) if i else None
    rows.append(dict(tier=tier, model=name, single=value[name], seeds=len(P[name]), vs_cnn=c_cnn, vs_up=c_up, vs_head=c_head,
                     vs_prev=c_prev))
in_rows = [dict(model=n, single=value[n], seeds=len(P[n]), vs_cnn=note("input", n, CNN)) for n, *_ in INPUTS if n in P and CNN in P]

fmt = lambda c: "–" if c is None else f"{c['diff']:+.3f} [{c['lo']:+.3f}, {c['hi']:+.3f}]"
verdict = lambda c: "–" if c is None else ("differs" if differ(c, floor) else "same")
L = ["# The T1 models in tiers (T21 step 0)", "",
     f"{'Pilot subset' if args.subset else 'Full data'}, race laps, single-lap accuracy, {n_ps} pair-seasons. Every "
     "difference is `evaluate.paired_diff`: a circuit bootstrap that draws the same circuits for both models, so the "
     f"interval is for the difference ({draws} draws).", "",
     "**The rule** (written in decisions.md before the first number). A model's value is the mean over its seeds. Two "
     "models differ when the 95% interval excludes 0 on the same side for every pair of their seeds and the mean "
     "difference is outside the seed noise floor; otherwise they are in one tier. Walking down the ranking, a model "
     "joins the current tier unless it differs from the tier's first model. With several seeds, the difference shown "
     "is the mean over the seed pairs and the interval runs from the lowest lower bound to the highest upper bound.", "",
     f"**Seed noise floor: {floor:.4f}**, the largest difference between two seeds of one model:", ""]
L += [f"- {r['a']}, seed {r['seed_a']} − seed {r['seed_b']}: {r['single_diff']:+.4f} [{r['single_lo']:+.4f}, {r['single_hi']:+.4f}]"
      for r in seed_rows] or ["- no model has two seeds here"]
L += ["", "## Tiers", "", "| tier | model | R single (seeds) | − CNN | | − the model above | | − the tier's first model |",
      "|---|---|---|---|---|---|---|---|"]
for r in rows:
    L.append(f"| {r['tier']} | {r['model']} | {r['single']:.3f} ({r['seeds']}) | {fmt(r['vs_cnn'])} | {verdict(r['vs_cnn'])} | "
             f"{fmt(r['vs_up'])} | {verdict(r['vs_up'])} | "
             + (f"starts tier {r['tier']}: {fmt(r['vs_prev'])} from tier {r['tier'] - 1}'s first" if r["vs_prev"] else fmt(r["vs_head"])) + " |")
one = [r["model"] for r in rows if r["seeds"] == 1 and r["model"].startswith("M")]
L += ["", f"Provisional for the models with one seed ({', '.join(one)}): against a one-seed model the rule can only use that "
      "seed. The GRU's seeds 1 and 2 are on machine B's list (NEEL_TASKS B1); rerun this script when they land.", "",
      "## The CNN with another input (not ranked: these are inputs, not models)", "",
      "| input | R single (seeds) | − CNN | |", "|---|---|---|---|"]
L += [f"| {r['model']} | {r['single']:.3f} ({r['seeds']}) | {fmt(r['vs_cnn'])} | {verdict(r['vs_cnn'])} |" for r in in_rows]
L += ["", "Every paired difference behind this file, one row per pair of seeds, with macro-F1 and same-lap pairs: `tiers.csv`."]
out.mkdir(parents=True, exist_ok=True)
(out / "tiers.md").write_text("\n".join(L) + "\n")
D = pd.concat(detail, ignore_index=True)
cols = ["kind", "a", "seed_a", "b", "seed_b", "n_pair_seasons", "n_circuits"]
D[cols + [c for c in D.columns if c not in cols]].to_csv(out / "tiers.csv", index=False)
print("\n".join(L))
print(f"\nwrote {out / 'tiers.md'} ({time.time() - t0:.0f} s)")
