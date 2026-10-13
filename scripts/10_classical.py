"""P4.1-P4.3: classical models on T1 (unseen circuits). E01 = pace baseline C0 and per-pair C1; E02 = global
teammate-masked logistic regression C2; E05/E06 = E01/E02 on the clean-air and Q splits (no retraining);
E07 = C1-LR and C2 trained on each feature family.

    python scripts/10_classical.py --exp E01 E02 E05 E06 E07 --subset pilot   (compare with PLAN Appendix G3)
    python scripts/10_classical.py --exp E01 E02 E05 E06 E07                  (full data)
    python scripts/10_classical.py --exp E01 E02 --subset pilot --quick   (fold 0, 50 draws, nothing kept)
"""
import argparse
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits                        # noqa: E402
from f1style.classical import c2_scores, centre, fit_c2, fit_pair_models, teammate_mask   # noqa: E402
from f1style.features import GEAR_RPM, PACE, PEDAL, STYLE                                            # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

LAMBDAS = (0.0, 1e-5, 1e-4, 1e-3)                    # PLAN §3.8
# PLAN Appendix G3 (pilot subset): single-lap / same-lap pairs, for R, Q and R clean air
G3 = {"C0": [(.530, .592), (.554, .618), (.521, .604)], "C1-LR": [(.851, .926), (.770, .848), (.841, .910)],
      "C1-LDA": [(.857, .932), (.779, .841), (.846, .915)], "C1-SVM": [(.838, .913), (.777, .843), (.830, .897)],
      "C1-RF": [(.836, .910), (.761, .825), (.829, .895)], "C2": [(.834, .923), (.764, .818), (.831, .915)]}
FAMILIES = {"pedal": PEDAL, "gear_rpm": GEAR_RPM, "style": STYLE, "style_pace": STYLE + PACE,     # E07
            "style_uncentred": [f + "_u" for f in STYLE]}

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E01", "E02", "E05", "E06", "E07"], required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0 only, 50 bootstrap/permutation draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--folds", default="0-4", help="e.g. 0-4 or 0,2")
args = ap.parse_args()
torch.set_num_threads(8)
run_folds = [0] if args.quick else (list(range(int(args.folds[0]), int(args.folds[-1]) + 1)) if "-" in args.folds
                                    else [int(k) for k in args.folds.split(",")])
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)

t0 = time.time()
laps = lp.load_laps(proc(args.subset))
folds = splits.load_split("t1_folds.json")
sc = ev.scored_laps(laps, folds)
split_of = sc.set_index("lap_uid").split
c = laps[laps.clean].copy()
u = c[STYLE].fillna(c.groupby("session_id")[STYLE].transform("mean"))      # E07's uncentred copy; NaN as in centre()
c[STYLE + PACE] = centre(c, STYLE + PACE).to_numpy()                        # centred by the session's clean laps
c[FAMILIES["style_uncentred"]] = u.to_numpy()
drivers = sorted(laps.driver.unique()); D = {d: i for i, d in enumerate(drivers)}
mask = teammate_mask(c, drivers); c["row"] = np.arange(len(c))
print(f"{len(c)} clean laps, {len(drivers)} drivers, scored set {len(sc)} laps ({time.time() - t0:.0f} s)")


def train_val_test(k):
    f = folds[str(k)]
    tr = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["train"])]
    va = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["val"])]
    te = c[c.lap_uid.isin(sc[sc.fold == k].lap_uid)]
    return tr, va, te


def pick_lambda(name, cols):
    """λ for C2 from fold 0's validation circuits only (masked accuracy), then fixed for every fold."""
    tr, va, _ = train_val_test(0)
    ss = StandardScaler().fit(tr[cols]); acc = {}
    for lam in LAMBDAS:
        W = fit_c2(ss.transform(tr[cols]), tr.driver.map(D).to_numpy(), mask[tr.row], lam)
        L = ss.transform(va[cols]) @ W; L[~mask[va.row]] = -np.inf
        acc[lam] = float((L.argmax(1) == va.driver.map(D).to_numpy()).mean())
    print(f"C2 lambda ({name}) on fold-0 validation:", {k: round(v, 4) for k, v in acc.items()}, "->",
          max(acc, key=acc.get))
    return max(acc, key=acc.get)


def c2_preds(tr, te, cols, lam):
    ss = StandardScaler().fit(tr[cols])
    W = fit_c2(ss.transform(tr[cols]), tr.driver.map(D).to_numpy(), mask[tr.row], lam)
    a = te.pair_season.str.split("_").str[2].map(D).to_numpy(); b = te.pair_season.str.split("_").str[3].map(D).to_numpy()
    s = c2_scores(ss.transform(te[cols]), W, a, b)
    return pd.DataFrame({"lap_uid": te.lap_uid.to_numpy(), "s": s, "split": te.ses.to_numpy()})


c2_variants = ({"style": STYLE} if "E02" in args.exp else {}) | (FAMILIES if "E07" in args.exp else {})
lam = {v: pick_lambda(v, cols) for v, cols in c2_variants.items()}
for k in run_folds:
    tk = time.time(); tr, va, te = train_val_test(k)
    if "E01" in args.exp:
        P = fit_pair_models(tr, te, STYLE, seed=args.seed)
        for model, g in P.groupby("model"):
            ev.write_preds(g.assign(split=g.lap_uid.map(split_of)), "E01", model, "style", k, args.seed, out=out)
    if "E02" in args.exp:
        ev.write_preds(c2_preds(tr, te, STYLE, lam["style"]), "E02", "C2", "style", k, args.seed, out=out)
    if "E07" in args.exp:
        for v, cols in FAMILIES.items():
            P = fit_pair_models(tr, te, cols, seed=args.seed, models=["C1-LR"])
            ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E07", "C1-LR", v, k, args.seed, out=out)
            ev.write_preds(c2_preds(tr, te, cols, lam[v]), "E07", "C2", v, k, args.seed, out=out)
    print(f"fold {k}: {len(tr)} training laps, {len(te)} test laps, {time.time() - tk:.0f} s")

scored = sc[sc.fold.isin(run_folds)] if args.quick else sc
draws = 50 if args.quick else 1000
rows = []
for exp in [e for e in args.exp if e in ("E01", "E02", "E07")]:
    have = {int(f.name.split("__f")[1].split("__")[0]) for f in (out / "preds").glob(f"{exp}__*.csv.gz")}
    if not set(scored.fold) <= have:
        print(f"{exp}: folds {sorted(set(scored.fold) - have)} have no predictions yet; summary skipped"); continue
    rows.append(ev.summarise_exp(exp, laps, scored, out=out, n_boot=draws, n_perm=draws))
for exp, split in [("E05", "R_clean_air"), ("E06", "Q")]:                  # rescored, not retrained
    if exp in args.exp:
        rows.append(ev.copy_split(exp, ["E01", "E02"], split, out=out))
print(f"\n{' '.join(args.exp)} done in {time.time() - t0:.0f} s{' (quick: output discarded)' if args.quick else ''}\n")
if rows:
    T = pd.concat(rows).pivot_table(index=["exp_id", "model", "variant", "split"], columns="metric",
                                     values=["value", "ci_lo", "ci_hi", "perm_p", "n_laps"], aggfunc="first")
    worst = 0.0
    for (exp, model, variant, split), r in T.iterrows():
        line = (f"{exp} {model:7s} {variant:15s} {split:12s} single {r[('value', 'single')]:.3f} [{r[('ci_lo', 'single')]:.3f}, "
                f"{r[('ci_hi', 'single')]:.3f}] pairs {r[('value', 'pairs')]:.3f} p {r[('perm_p', 'single')]:.3f} "
                f"n {int(r[('n_laps', 'single')])}")
        if args.subset == "pilot" and not args.quick and variant == "style":
            g = G3[model][["R", "Q", "R_clean_air"].index(split)]
            d = max(abs(r[("value", "single")] - g[0]), abs(r[("value", "pairs")] - g[1])); worst = max(worst, d)
            line += f" | G3 {g[0]:.3f}/{g[1]:.3f} diff {d:.3f}"
        print(line)
    if args.subset == "pilot" and not args.quick:
        print(f"\nlargest difference from Appendix G3: {worst:.4f} (must be <= 0.01)")
